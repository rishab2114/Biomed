from itertools import product
from math import cos, radians, sin
import tempfile
import unittest
from pathlib import Path

from biomed.section_discovery import compare_sections, graph_from_comparison, load_passages


class ConstantVector:
    def __matmul__(self, other):
        return 1.0


class StubEncoder:
    def encode(self, texts):
        return [ConstantVector() for _ in texts]


class FixtureVector(tuple):
    def __matmul__(self, other):
        return sum(a * b for a, b in zip(self, other, strict=True))


class PathEncoder:
    """Known vector geometry isolates path search from pretrained model quality."""

    def encode(self, texts):
        vectors = []
        for text in texts:
            if "Distractor" in text:
                vectors.append(FixtureVector((0.0, 0.0, 1.0)))
                continue
            marker = next((i for i in range(1, 5) if f"Waypoint{i}" in text), 0)
            angle = radians(40 * marker)
            vectors.append(FixtureVector((cos(angle), sin(angle), 0.0)))
        return vectors


class SectionDiscoveryTest(unittest.TestCase):
    def article(self, directory, pmc, body):
        path = Path(directory) / f"{pmc}.xml"
        path.write_text(f"""<article xmlns="urn:jats-test">
          <front><article-meta><article-id pub-id-type="pmc">{pmc}</article-id>
             <title-group><article-title>Benchmark {pmc}</article-title></title-group>
             <abstract><p>However, the abstract mentions recall in several public evaluations.</p></abstract>
          </article-meta></front>{body}</article>""", encoding="utf-8")
        return path

    def test_cross_paper_pair_retains_source_and_ignores_abstract(self):
        with tempfile.TemporaryDirectory() as directory:
            method = self.article(directory, "1", """<body><sec sec-type="methods" id="method">
              <title>Methods</title><sec><title>Scoring</title>
              <p>We computed recall from matched counts on fixed public benchmarks.</p>
              </sec></sec><sec><title>Discussion</title>
              <p>However, recall could not be estimated for one empty set.</p></sec></body>""")
            result = self.article(directory, "2", """<body><sec sec-type="results" id="result">
              <title>Results</title><p>However, reported recall differed when eligible regions changed.</p>
              </sec></body>""")
            output = compare_sections([method, result], "What affects recall?", "metric", StubEncoder())
            self.assertEqual(output["section_passages"], 3)
            pair, = output["candidates"]
            self.assertEqual(pair["method"]["paper_id"], "PMC1")
            self.assertEqual(pair["method"]["section_path"], ("Methods", "Scoring"))
            self.assertTrue(pair["method"]["source_url"].endswith("#method"))
            self.assertTrue(pair["possible_limitation"]["source_url"].endswith("#result"))
            self.assertEqual(pair["possible_limitation"]["section"], "results")
            self.assertEqual(len(pair["method"]["xml_sha256"]), 64)

    def test_rejects_missing_body_and_duplicate_articles(self):
        with tempfile.TemporaryDirectory() as directory:
            abstract = self.article(directory, "1", "")
            with self.assertRaisesRegex(ValueError, "full-text body"):
                load_passages([abstract])
            full = self.article(directory, "2", "<body/>")
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                load_passages([full, full])

    def test_expansion_uses_distinct_papers_and_can_continue_from_an_added_paper(self):
        with tempfile.TemporaryDirectory() as directory:
            method = self.article(directory, "1", """<body><sec><title>Methods</title>
              <p>We computed recall from matched counts on fixed public benchmarks.</p></sec></body>""")
            result = self.article(directory, "2", """<body><sec><title>Results</title>
              <p>However, reported recall differed when eligible regions changed.</p></sec></body>""")
            extra_method = self.article(directory, "3", """<body><sec><title>Methods</title>
              <p>We computed recall separately for each region during benchmarking.</p></sec></body>""")
            extra_result = self.article(directory, "4", """<body><sec><title>Discussion</title>
              <p>We observed different recall values across these fixed regions.
                <fig><caption>Do not include the figure caption.</caption></fig>
              </p></sec></body>""")
            output = compare_sections([method, result], "What affects recall?", "metric", StubEncoder(),
                                      expansion_paths=[extra_method, extra_result], hops=2, route_width=1)
            pair, = output["candidates"]
            chain = next(chain["hops"] for chain in pair["expansion"] if len(chain["hops"]) == 2)
            self.assertEqual([hop["target"]["paper_id"] for hop in chain], ["PMC3", "PMC4"])
            self.assertEqual(chain[0]["edge"], "candidate_related_method")
            self.assertEqual(pair["via_paper"]["from"], "paper:PMC1")
            self.assertEqual(pair["via_paper"]["to"], "paper:PMC2")
            self.assertEqual(chain[1]["via_paper"]["from"], chain[0]["target"]["paper_node_id"])
            self.assertEqual(chain[1]["via_paper"]["to"], chain[1]["target"]["paper_node_id"])
            self.assertTrue(chain[1]["target"]["section_node_id"].startswith("section:PMC4:"))
            self.assertNotIn("caption", chain[1]["target"]["text"])
            graph = graph_from_comparison(output)
            self.assertEqual({node["type"] for node in graph["nodes"].values()}, {"paper", "section", "passage"})
            self.assertTrue(all(link["from"] in graph["nodes"] and link["to"] in graph["nodes"] for link in graph["edges"]))
            self.assertIn("semantic_paper_route", {link["edge"] for link in graph["edges"]})
            with self.assertRaisesRegex(ValueError, "different articles"):
                compare_sections([method, result], "What affects recall?", "metric", StubEncoder(),
                                 expansion_paths=[method])

    def test_controlled_path_recovery_across_108_scenarios(self):
        terms = {"scorer": "scorer", "region": "mappability", "metric": "recall"}
        layouts = [
            '<sec sec-type="results"><p>{text}</p></sec>',
            '<sec><title>Discussion</title><sec><title>Subgroup</title><p>{text}</p></sec></sec>',
            '<sec sec-type="methods"><p><bold>{text}</bold><fig><caption>Excluded text</caption></fig></p></sec>',
        ]
        for (dimension, term), hops, layout_id, noise in product(terms.items(), range(1, 5), range(3), (0, 2, 5)):
            with self.subTest(dimension=dimension, hops=hops, layout=layout_id, distractors=noise):
                with tempfile.TemporaryDirectory() as directory:
                    method = self.article(directory, "1", f"""<body><sec sec-type="methods">
                      <p>We measured the effect of {term} in a fixed public benchmark.</p></sec></body>""")
                    limit = self.article(directory, "2", f"""<body><sec sec-type="results">
                      <p>However, the {term} comparison had limited coverage in the benchmark.</p></sec></body>""")
                    layout = layouts[layout_id]
                    expansion = []
                    for hop in range(1, 5):
                        word = tuple(terms.values())[(hop - 1) % len(terms)]
                        sentence = (f"Waypoint{hop} reports how {word} changes the measured human benchmark result."
                                    if hop % 2 else
                                    f"Waypoint{hop} describes why several otherwise identical comparisons produced different results.")
                        expansion.append(self.article(directory, str(hop + 2), '<body>' + layout.format(text=sentence) + '</body>'))
                    for index in range(noise):
                        sentence = f"Distractor {index} mentions {term} while investigating a different public evaluation."
                        expansion.append(self.article(directory, str(index + 10), '<body>' + layout.format(text=sentence) + '</body>'))
                    result = compare_sections([method, limit], f"What changes with {term}?", dimension, PathEncoder(),
                                              expansion_paths=list(reversed(expansion)), hops=hops, route_width=9)
                    candidate, = result["candidates"]
                    self.assertEqual((candidate["method"]["paper_id"], candidate["possible_limitation"]["paper_id"]),
                                     ("PMC1", "PMC2"))
                    self.assertEqual(len(candidate["expansion"]), hops)
                    trail = candidate["expansion"][-1]["hops"]
                    self.assertEqual([edge["target"]["paper_id"] for edge in trail],
                                     [f"PMC{index + 2}" for index in range(1, hops + 1)])
                    self.assertTrue(all("Excluded text" not in edge["target"]["text"] for edge in trail))
                    if hops > 1:
                        self.assertEqual(trail[1]["matched_dimensions"], [])
