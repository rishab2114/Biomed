import unittest

from research import run_many_callers as m


class ManyCallersTests(unittest.TestCase):
    def test_selection_matches_the_plan(self):
        self.assertEqual({t: len(ids) for t, ids in m.TECHNOLOGY.items()},
                         {"illumina": 12, "pacbio": 7, "nanopore": 2, "combined": 7})
        self.assertEqual(len(m.CLASS_OF), 28)
        self.assertTrue(set(m.SUBSET) <= set(m.CLASS_OF))

    def test_exact_rank_sum(self):
        self.assertAlmostEqual(m.exact_rank_sum([1, 2, 3], [4, 5, 6]), 1 / 20)
        self.assertAlmostEqual(m.exact_rank_sum([4, 5, 6], [1, 2, 3]), 1.0)
        self.assertAlmostEqual(m.exact_rank_sum([1, 1], [1, 1]), 1.0)


if __name__ == "__main__":
    unittest.main()
