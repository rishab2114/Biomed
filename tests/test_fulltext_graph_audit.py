from pathlib import Path
import tempfile
import unittest

try:
    import numpy as np

    from research.index_fulltext_graph import extract_article, normalized
    from research.run_fulltext_graph_audit import compare_representatives, largest_component, neighbor_graph, query_routes
except ModuleNotFoundError as error:
    raise unittest.SkipTest(f"Optional graph audit dependency unavailable: {error.name}") from error


class FullTextGraphAuditTests(unittest.TestCase):
    def test_sections_remain_distinct_and_representatives_are_bounded_by_role(self):
        sentence = "This public human benchmark measures agreement over exactly the same fixed regions."
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "PMC10.xml"
            source.write_text(f"""<article><front><article-meta>
            <article-id pub-id-type="pmcid">PMC10</article-id><title-group><article-title>Public benchmark</article-title>
            </title-group></article-meta></front><body><sec sec-type="methods"><title>Methods</title>
            <sec><title>First</title><p>{sentence}</p></sec>
            <sec><title>Second</title><p>{sentence}</p></sec></sec><sec sec-type="results"><title>Results</title>
            <p>{sentence}</p></sec></body></article>""", encoding="utf-8")
            record = extract_article(source, "PMC10", {normalized(sentence): [0, 2]})
        self.assertEqual(record["sections"], {"methods": 2, "results": 1})
        self.assertEqual(record["passages"], {"methods": 2, "results": 1})
        self.assertEqual(record["exact_query_matches"], [0, 2])
        self.assertEqual([row["role"] for row in record["representatives"]], ["methods", "results"])

    def test_outer_graph_top_neighbors_exclude_self_and_resolve_ties(self):
        vectors = np.array([[1, 0], [0, 1], [1, 0], [0, -1]], dtype=np.float32)
        edges, scores = neighbor_graph(vectors, width=2)
        self.assertEqual(edges.tolist(), [[2, 1], [0, 2], [0, 1], [0, 2]])
        self.assertEqual(scores[0].tolist(), [1.0, 0.0])
        self.assertEqual(largest_component(4, [(0, 2), (1, 2)]),
                         {"components": 2, "largest_component_papers": 3, "isolates": 1})

    def test_bridges_respect_the_outer_pair_and_return_inner_scores(self):
        vectors = np.array([[1, 0], [0, 1], [1, 0], [0, -1]], dtype=np.float32)
        pairs, scores = compare_representatives([(0, 2)], [np.array([0, 1]), np.array([2]), np.array([3])], vectors)
        self.assertEqual(pairs.tolist(), [[0, 3], [1, 3]])
        self.assertEqual(scores.tolist(), [0.0, -1.0])

    def test_route_arms_use_same_anchors_budget_and_citing_exclusion(self):
        rng = np.random.default_rng(18)
        vectors = rng.random((25, 8))
        allowed = np.arange(1, 25)
        base = vectors @ vectors[0]
        for variant in ({}, {"depth": 2}, {"shuffle": True}, {"passage": False}):
            with self.subTest(variant=variant):
                path = query_routes(vectors, vectors, [np.array([i]) for i in range(25)], base, base, allowed,
                                    allowed, rng, **variant)
                self.assertEqual(path[:4], [1, 2, 3, 4])
                self.assertEqual(len(set(path)), 20)
                self.assertNotIn(0, path)
