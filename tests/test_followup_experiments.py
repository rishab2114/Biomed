import random
import unittest

from research.run_genotype_recount import asserted, call, decide, tally

try:
    from research import run_frequency_matched_bridge as bridge
except ImportError:  # numpy is not part of the public checkout
    bridge = None


class Genotype(unittest.TestCase):
    def test_calls(self):
        self.assertEqual(call([20, 0, 20, 0]), "AG")
        self.assertEqual(call([0, 0, 40, 0]), "GG")
        self.assertEqual(call([38, 0, 2, 0]), "AA")
        self.assertIsNone(call([5, 0, 4, 0]))   # depth below 10
        self.assertIsNone(call([10, 0, 2, 0]))  # too close to decide

    def test_asserted(self):
        self.assertEqual(asserted("G", "A", "0|1"), "AG")
        self.assertEqual(asserted("G", "A,T", "1/2"), "AT")
        self.assertEqual(asserted("G", "A", "1/1"), "AA")

    def test_tally_separates_absent_from_zygosity(self):
        rows = [["chr1", 1, "G", "A", "0/1", "difficult", 0, 0, 40, 0],
                ["chr1", 2, "G", "A", "0/1", "difficult", 40, 0, 0, 0],
                ["chr1", 3, "G", "A", "0/1", "difficult", 20, 0, 20, 0]]
        counts, bad = tally(rows)
        self.assertEqual(counts["difficult"], {"concordant": 1, "discordant": 2})
        self.assertEqual([b["kind"] for b in bad], ["ALT absent", "zygosity or allele differs"])

    def test_decision_boundaries(self):
        self.assertEqual(decide(0.99, 0.94), "invalid")
        self.assertEqual(decide(0.95, 0.98), "confirmed")
        self.assertEqual(decide(0.95, 0.99), "intermediate")
        self.assertEqual(decide(0.89, 0.99), "not confirmed")


@unittest.skipIf(bridge is None, "needs numpy")
class FrequencyMatching(unittest.TestCase):
    def test_controls_are_matched_distinct_and_never_graph_picks(self):
        n = [100 + i for i in range(200)]
        score = [1.0 if i in (10, 50, 90) else 0.0 for i in range(200)]
        row = bridge.propose_for(0, range(1, 200), score, n, n, random.Random(1))
        self.assertEqual(row["graph"], [10, 50, 90])
        for arm in bridge.MATCHED:
            self.assertEqual(len(set(row[arm])), 3)
            self.assertFalse(set(row[arm]) & {10, 50, 90})
            self.assertTrue(all(abs(a - b) <= 21 for a, b in zip(row["graph"], row[arm])))
        self.assertEqual(row["popularity"], [199, 198, 197])

    def test_caliper_drops_the_pair_from_both_arms(self):
        n = {1: 1000, 2: 100, 3: 100, 4: 100, 5: 101, 6: 102, 7: 103}
        score = {1: 9, 2: 8, 3: 7, 4: 0, 5: 0, 6: 0, 7: 0}
        row = bridge.propose_for(0, n, score, n, n, random.Random(1))
        self.assertIsNone(row["frequency_matched"][0])
        row = {k: [None if c is None else [c, 1] for c in v] if isinstance(v, list) else v for k, v in row.items()}
        self.assertNotIn((0, 1), bridge.unique_pairs([row], "graph", "frequency_matched"))

    def test_no_effect_gives_an_interval_around_zero_and_a_real_one_does_not(self):
        rng = random.Random(3)

        def arm(p):
            return {(i, 1000 + rng.randrange(400)): rng.random() < p for i in range(900)}
        low, high = bridge.cluster_bootstrap(arm(.3), arm(.3), "x", 500)
        self.assertTrue(low < 0 < high)
        self.assertGreater(bridge.cluster_bootstrap(arm(.6), arm(.3), "x", 500)[0], 0)


if __name__ == "__main__":
    unittest.main()
