import unittest
import zlib

from biomed.novelty import PubMedCounts
from research import run_pubmed_bridge as bridge


def synthetic(term):
    """Deterministic fake PubMed: a few known zeros, otherwise a hash-derived count."""
    if term.count("[tiab]") == 2 and ('"a1"' in term and '"b1"' in term or '"a2"' in term and '"c1"' in term):
        return 0 if "1800:" in term else 4
    return 3 + zlib.crc32(term.encode()) % 40


class Bridge(unittest.TestCase):
    fields = {"a1": "x", "a2": "x", "b1": "y", "b2": "y", "c1": "z", "c2": "z"}

    def test_path_score_sums_bridges(self):
        weight = {"a": {"b": 0.5, "d": 0.2}, "c": {"b": 0.4, "d": 0.5}}
        self.assertAlmostEqual(bridge.path_score(weight, "a", "c"), 0.5 * 0.4 + 0.2 * 0.5)

    def test_only_unexplored_cross_field_pairs_are_proposed(self):
        counts = PubMedCounts(fetch=synthetic)
        result = bridge.run(counts, self.fields, 2022, 2025, top=1, resamples=50)
        for pair in result["proposed_pairs"]:
            self.assertNotEqual(*pair["fields"])
        proposed = {tuple(p["pair"]) for p in result["proposed_pairs"]}
        self.assertLessEqual(proposed, {("a1", "b1"), ("a2", "c1")})
        self.assertTrue(all(p["studied_later"] for p in result["proposed_pairs"]))

    def test_queries_are_order_independent(self):
        self.assertEqual(bridge.pair_query("b", "a", 1800, 2022), bridge.pair_query("a", "b", 1800, 2022))



class CommittedBridge(unittest.TestCase):
    def test_committed_results_rerun_offline(self):
        import json

        fields = json.loads(bridge.FIELDS.read_text(encoding="utf-8"))["fields"]
        counts = PubMedCounts(bridge.CACHE, offline=True)
        for cutoff, through in ((2022, 2025), (2020, 2023)):
            with self.subTest(cutoff=cutoff):
                path = bridge.ROOT / "benchmarks" / "aggregate" / f"pubmed_bridge_{cutoff}.json"
                committed = json.loads(path.read_text(encoding="utf-8"))
                rerun = bridge.rounded(bridge.run(counts, fields, cutoff, through))
                self.assertEqual(committed, json.loads(json.dumps(rerun)))


if __name__ == "__main__":
    unittest.main()
