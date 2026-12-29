import importlib.util
import unittest

NUMPY = importlib.util.find_spec("numpy") is not None


@unittest.skipUnless(NUMPY, "numpy is needed for the graph-versus-similarity test")
class GraphVsSimilarityTests(unittest.TestCase):
    def setUp(self):
        import numpy as np

        from research import run_graph_vs_similarity as module
        self.np, self.m = np, module

    def test_top_orders_by_score_then_index(self):
        scores = self.np.array([1.0, 3.0, 3.0, 2.0, 0.0])
        self.assertEqual(self.m.top(scores, 3).tolist(), [1, 2, 3])
        self.assertEqual(self.m.ranks(scores).tolist(), [4, 1, 2, 3, 5])

    def test_control_is_eligible_unused_and_within_the_caliper(self):
        np = self.np
        logn = np.log(np.concatenate([np.linspace(100, 110, 60), [5000.0]]))
        eligible, picks = np.arange(61), np.array([3, 30, 60])
        for seed in range(20):
            out = self.m.control(np.random.default_rng(seed), picks, eligible, logn)
            self.assertEqual(out[2], -1)  # nothing is as common as the last concept
            self.assertFalse(set(out[:2]) & set(picks))
            self.assertEqual(len(set(out[:2])), 2)
            self.assertTrue((abs(logn[out[:2]] - logn[picks[:2]]) <= np.log(1.25)).all())

    def test_control_pool_is_the_nearest_twenty(self):
        np = self.np
        logn = np.log(100 + np.arange(100) / 10)
        drawn = {int(self.m.control(np.random.default_rng(s), np.array([50]), np.arange(100), logn)[0]) for s in range(500)}
        self.assertEqual(len(drawn), 20)
        self.assertLessEqual(max(abs(d - 50) for d in drawn), 11)

    def test_shortlist_marks_modern_only_candidates(self):
        np = self.np
        size, eligible = 400, np.arange(10, 400)
        rng = np.random.default_rng(1)
        graph, safe, logn = rng.random(size), rng.random(size), rng.random(size)
        modern = np.zeros(size)
        modern[[5, 200]] = 1
        candidates, extra = self.m.shortlist(eligible, graph, modern, safe, logn)
        self.assertEqual(len(candidates), len(set(candidates.tolist())))
        self.assertNotIn(5, candidates)  # not eligible
        self.assertIn(200, candidates)
        self.assertTrue(set(self.m.top(np.where(np.arange(size) < 10, -1, graph), 30)) <= set(candidates[~extra]))

    def test_pairs_count_once_in_either_direction(self):
        np = self.np
        concept = np.array([7, 9, 11])
        candidate, later = np.array([[1, 2], [0, 2], [65535, 1]]), np.array([[4, 0], [4, 1], [0, 1]])
        pairs, counts = self.m.unique(concept, candidate, later, candidate != 65535)
        self.assertEqual(pairs.tolist(), [[7, 9], [7, 11], [9, 11]])
        self.assertEqual(counts.tolist(), [4, 0, 1])

    def test_verdict_rules(self):
        def row(low, high, positive):
            return {"concept_bootstrap_95": [low, high], "windows_positive": positive}
        names = list(self.m.CONTRASTS)
        k = {n: row(.01, .02, 6) for n in names}
        self.assertEqual(self.m.verdicts(k)["graph_vs_modern_similarity"], "graph wins")
        self.assertEqual(self.m.verdicts(k)["learning"], "learning helps")
        k["graph_minus_modern_after_controls"] = row(-.01, .02, 4)
        k["learned_minus_combined_after_controls"] = row(-.01, .02, 3)
        self.assertEqual(self.m.verdicts(k)["graph_vs_modern_similarity"], "no clear winner")
        self.assertEqual(self.m.verdicts(k)["learning"], "learning mostly picks common concepts")
        k["graph_minus_modern"] = row(-.02, -.01, 0)
        self.assertEqual(self.m.verdicts(k)["graph_vs_modern_similarity"], "similarity wins")

    def test_analysis_recovers_a_planted_difference(self):
        np = self.np
        rng, data = np.random.default_rng(0), {}
        for cutoff in (2007, 2010):
            data[cutoff] = {}
            for arm in {a for parts in self.m.CONTRASTS.values() for a, _ in parts}:
                if cutoff == 2007 and arm.startswith("learned"):
                    continue
                pairs = np.unique(np.sort(rng.integers(0, 400, (3000, 2)), axis=1), axis=0)
                chance = .3 if arm in ("graph", "graph_matched") else .1
                data[cutoff][arm] = (pairs, (rng.random(len(pairs)) < chance).astype(int))
        primary, strict = self.m.analyse(data, (1, 3), resamples=50)
        found = primary["contrasts"]["graph_minus_modern"]
        self.assertAlmostEqual(found["mean_difference"], .2, delta=.04)
        self.assertGreater(found["concept_bootstrap_95"][0], 0)
        self.assertEqual(list(primary["contrasts"]["learned_minus_graph"]["by_window"]), ["2010"])
        self.assertEqual(strict["contrasts"]["graph_minus_modern"]["mean_difference"], 0)


if __name__ == "__main__":
    unittest.main()
