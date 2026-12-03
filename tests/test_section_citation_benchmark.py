from itertools import product
from types import SimpleNamespace
import unittest
from xml.etree import ElementTree as ET

try:
    import numpy as np

    from research.run_section_citation_benchmark import Article, citation_queries, route_pools, scores_from_rank
except ModuleNotFoundError as error:
    raise unittest.SkipTest(f"Optional benchmark dependency unavailable: {error.name}") from error


BASE = "A public human benchmark uses a fixed evaluation region and stable truth counts across participating methods"


class CitationBenchmarkTests(unittest.TestCase):
    def test_mask_and_resolve_citations_across_120_scenarios(self):
        cite = '<xref ref-type="bibr" rid="R1">12</xref>'
        conditions = {
            "single": (f"{BASE} {cite}.", True),
            "repeat": (f"{BASE} {cite}. Another report describes a related benchmark with stable truth counts and fixed scoring regions {cite}.", True),
            "uncited": (f"{BASE}.", False),
            "multiple": (f'{BASE} <xref ref-type="bibr" rid="R1 R2">12,13</xref>.', False),
            "unknown": (f'{BASE} <xref ref-type="bibr" rid="R9">12</xref>.', False),
            "self": (f'{BASE} <xref ref-type="bibr" rid="Self">12</xref>.', False),
            "surname": (f"Stanson reported that {BASE.lower()} {cite}.", False),
            "title": (f"The report Defining reliable genomic scoring regions demonstrates that {BASE.lower()} {cite}.", False),
            "raw_id": (f"{BASE} DOI 10.12345/identifier {cite}.", False),
            "corpus_duplicate": (f"{BASE} {cite}.", False),
        }
        identifiers = [frozenset({("pmc", "2")}), frozenset({("pmid", "22")}),
                       frozenset({("doi", "10.1234/benchmark")}),
                       frozenset({("pmc", "2"), ("doi", "10.1234/benchmark")})]
        for ids, heading, (case, (text, expected)) in product(identifiers, ("Methods", "Results", "Introduction"),
                                                               conditions.items()):
            with self.subTest(ids=ids, heading=heading, case=case):
                source_id = frozenset({("pmc", "1")})
                body = ET.fromstring(f"<body><sec><title>{heading}</title><p>{text}</p></sec></body>")
                source = Article("PMC1", "Study of reporting", source_id, body,
                                 {"R1": (ids, {"stanson"}), "Self": (source_id, set())})
                target = Article("PMC2", "Defining reliable genomic scoring regions", ids, ET.Element("body"), {})
                duplicates = [SimpleNamespace(paper_id="PMC2", text=BASE)] if case == "corpus_duplicate" else []
                result = list(citation_queries([source, target], duplicates))
                self.assertEqual(len(result), int(expected))
                if expected:
                    self.assertEqual(result[0]["gold"], "PMC2")
                    self.assertNotIn("12", result[0]["query"])
                    self.assertNotIn("⟦", result[0]["query"])

    def test_route_and_placebo_preserve_budget_and_exclude_citing_paper(self):
        rng = np.random.default_rng(23)
        vectors = rng.random((30, 5))
        route, two_hops, placebo = route_pools(vectors[0], list(range(1, 30)), dict(enumerate(vectors)), vectors,
                                               {i: [i] for i in range(30)}, vectors @ vectors[0], rng)
        self.assertEqual(route[:4], placebo[:4])
        self.assertEqual(route[:4], two_hops[:4])
        for arm in (route, two_hops, placebo):
            self.assertEqual(len(set(arm)), 20)
            self.assertNotIn(0, arm)

    def test_missing_rank_never_counts_as_hit(self):
        self.assertEqual(scores_from_rank(0), {"hit@5": 0, "hit@10": 0, "hit@20": 0, "mrr@20": 0})
        self.assertEqual(scores_from_rank(10), {"hit@5": 0, "hit@10": 1, "hit@20": 1, "mrr@20": .1})
