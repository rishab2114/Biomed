import unittest

from research.check_hansen_table_s8 import inside, summarize


class HansenTableS8(unittest.TestCase):
    def test_interval_ends_and_counts(self):
        spans = {"chr1": [[10, 20], [30, 40]]}
        self.assertEqual([inside(spans, "chr1", p) for p in (10, 11, 20, 21, 31, 41)], [False, True, True, False, True, False])
        self.assertFalse(inside(spans, "chr2", 15))
        rows = [("chr1", 15, "A", "G", "0|1", ".", "FN", ".", "NO"), ("chr1", 25, "A", "G", "0|1", ".", "FN", ".", "YES")]
        result = summarize(rows, spans, {"chr1": [[0, 12]]}, {"chr1": [[0, 50]]}, [("chr1", 15), ("chr1", 50)])
        self.assertEqual(result["by_in_segdup_label"]["NO"]["in_giab_segdups"], 1)
        self.assertEqual(result["by_in_segdup_label"]["YES"]["in_giab_segdups"], 0)
        self.assertEqual(result["by_in_segdup_label"]["NO"]["in_both_v3.3.2_and_v4.2.1_beds"], 0)
        self.assertEqual(result["our_newly_asserted_snvs_listed_in_table_s8"], 1)


if __name__ == "__main__":
    unittest.main()
