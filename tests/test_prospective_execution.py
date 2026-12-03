import unittest

try:
    import numpy as np

    from research.run_open_discovery import add_route_scores, different_paper, eligible_bridge_routes
    from research.run_prospective_execution import forecast, recall
    from biomed.challenge import ALL_REGIONS, DIFFICULT
except ModuleNotFoundError as error:
    raise unittest.SkipTest(f"Optional evaluation dependency unavailable: {error.name}") from error


class ProspectiveExecutionTests(unittest.TestCase):
    def test_forecast_fits_offset_on_training_genome_only(self):
        rows = {(sample, "pipeline", variant): {ALL_REGIONS: .9, DIFFICULT: difficult}
                for sample, difficult in (("3", .8), ("4", .75)) for variant in ("SNP", "INDEL")}
        result = forecast(rows, "3", "4")
        self.assertAlmostEqual(result["offsets_pp"]["SNP"], -10)
        self.assertAlmostEqual(result["adjusted_mae_pp"], 5)
        self.assertAlmostEqual(result["mae_improvement_pp"], 10)
        rows["4", "pipeline", "SNP"][DIFFICULT] = 0.1
        self.assertEqual(forecast(rows, "3", "4")["offsets_pp"], result["offsets_pp"])

    def test_recall_requires_truth_denominator(self):
        row = {"TPBaseline": 90, "FN": 10, "truth_total": 100, "recall": .9}
        self.assertAlmostEqual(recall(row), .9)
        with self.assertRaisesRegex(ValueError, "truth counts"):
            recall({**row, "truth_total": 110})

    def test_route_uses_only_cross_paper_method_to_result_edges_above_cutoff(self):
        nodes = [{"representatives": [{"role": role}]} for role in ("methods", "results", "discussion")]
        graph = {"outer_neighbors": np.array([[1, 2], [0, 2], [0, 1]]),
                 "cross_pairs": np.array([[0, 1], [0, 2], [1, 2]]), "cross_cosine": np.array([.8, .6, .9])}
        routes = eligible_bridge_routes(nodes, graph)
        self.assertEqual(dict(routes), {0: {1: .8}})
        scores, via = add_route_scores(np.array([.9, .1, .2]), routes, np.arange(3))
        self.assertGreater(scores[1], .1)
        self.assertEqual(via, {1: 0})

    def test_same_paper_cannot_use_a_different_identifier_as_two_sources(self):
        article = {"pmcid": "PMC123", "pmid": "456", "doi": "10.1000/example", "title": "A study."}
        for url in ("https://doi.org/10.1000/EXAMPLE", "https://pubmed.ncbi.nlm.nih.gov/456/",
                    "https://pmc.ncbi.nlm.nih.gov/articles/PMC123/"):
            self.assertFalse(different_paper(article, {"url": url, "title": "Different shortened title"}))
        self.assertTrue(different_paper(article, {"url": "https://doi.org/10.1000/other", "title": "Other study"}))
