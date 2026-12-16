import json
import re
import tempfile
import unittest
from pathlib import Path

from biomed import upstream
from biomed.novelty import PubMedCounts, assess, checked_count, label, phrase


def fake_pubmed(table):
    """Answer exact queries from a dict, recording each call."""
    calls = []

    def fetch(term):
        calls.append(term)
        return table[term]

    return fetch, calls


class NoveltyLabels(unittest.TestCase):
    def test_phrase_quotes_and_strips_embedded_quotes(self):
        self.assertEqual(phrase(' error  "rates" '), '"error rates"[tiab]')
        with self.assertRaises(ValueError):
            phrase('""')

    def test_label_thresholds(self):
        self.assertEqual(label({"concept_a": 4, "concept_b": 900, "together": 0}), "unmappable")
        self.assertEqual(label({"concept_a": 50, "concept_b": 900, "together": 0}), "unexplored")
        self.assertEqual(label({"concept_a": 50, "concept_b": 900, "together": 5}), "rare")
        self.assertEqual(label({"concept_a": 50, "concept_b": 900, "together": 6}), "established")

    def test_assess_before_and_after_cutoff(self):
        a, b = '"commutability"[tiab]', '"error rates"[tiab]'
        table = {
            f"{a} AND 1800:2022[pdat]": 338,
            f"{b} AND 1800:2022[pdat]": 7514,
            f"{a} AND {b} AND 1800:2022[pdat]": 0,
            "1800:2022[pdat]": 35205802,
            f"{a} AND {b} AND 2023:2025[pdat]": 1,
        }
        fetch, calls = fake_pubmed(table)
        result = assess(PubMedCounts(fetch=fetch), "commutability", "error rates", 2022, 2025)
        self.assertEqual(result["label"], "unexplored")
        self.assertTrue(result["after"]["studied_later"])
        self.assertAlmostEqual(result["expected_together_if_independent"], 338 * 7514 / 35205802)
        self.assertEqual(len(calls), len(table))
        with self.assertRaises(ValueError):
            assess(PubMedCounts(fetch=fetch), "x", "x", 2022)
        with self.assertRaises(ValueError):
            assess(PubMedCounts(fetch=fetch), "commutability", "error rates", 2022, 2022)

    def test_cache_replays_offline_and_refuses_unknown_queries(self):
        fetch, calls = fake_pubmed({'"a b"[tiab] AND 1800:2020[pdat]': 7})
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "cache.json"
            live = PubMedCounts(path, fetch=fetch)
            self.assertEqual(live.count('"a b"[tiab] AND 1800:2020[pdat]'), 7)
            live.save()
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertRegex(next(iter(saved["queries"].values()))["retrieved"], r"^\d{4}-\d{2}-\d{2}$")
            offline = PubMedCounts(path, offline=True)
            self.assertEqual(offline.count('"a b"[tiab] AND 1800:2020[pdat]'), 7)
            with self.assertRaises(KeyError):
                offline.count('"c"[tiab] AND 1800:2020[pdat]')
        self.assertEqual(len(calls), 1)

    def test_queries_use_only_exact_phrases_and_years(self):
        fetch, calls = fake_pubmed(__import__("collections").defaultdict(lambda: 10))
        assess(PubMedCounts(fetch=fetch), "graph mapping", "long reads", 2020, 2024)
        allowed = re.compile(r'^("[a-z ]+"\[tiab\] AND )*("[a-z ]+"\[tiab\] AND )?\d{4}:\d{4}\[pdat\]$')
        self.assertTrue(all(allowed.match(term) for term in calls), calls)


@unittest.skipUnless(upstream.available(), upstream.SETUP_HINT)
class CommittedReplay(unittest.TestCase):
    def test_replays_reproduce_offline_from_the_cache(self):
        from research import run_pubmed_novelty as replay

        counts = PubMedCounts(replay.CACHE, offline=True)
        for output in (replay.OUTPUT, replay.OUTPUT.with_name("pubmed_novelty_replay_2020.json")):
            with self.subTest(output=output.name):
                committed = json.loads(output.read_text(encoding="utf-8"))
                rerun = replay.run(committed["cutoff_year"], committed["studied_later_window"][1],
                                   committed["top_k_per_anchor"], committed["random_seed"], counts,
                                   committed["rare_max"])
                self.assertEqual(committed, json.loads(json.dumps(rerun)))

    def test_concept_field_is_the_majority_scope_with_name_tie_break(self):
        from research.run_pubmed_novelty import concept_fields

        papers = [{"concepts": ["a", "b"], "scope": "genomics"}, {"concepts": ["a"], "scope": "chemistry"},
                  {"concepts": ["a"], "scope": "chemistry"}, {"concepts": ["b"], "scope": "discovery"}]
        self.assertEqual(concept_fields(papers), {"a": "chemistry", "b": "discovery"})

class CheckedCount(unittest.TestCase):
    def test_accepts_normal_and_zero_with_unfound_phrase(self):
        self.assertEqual(checked_count("t", {"count": "12"}), 12)
        self.assertEqual(checked_count("t", {"count": "0", "warninglist": {"quotedphrasesnotfound": ["x"]}}), 0)

    def test_rejects_results_that_may_not_reflect_the_query(self):
        for bad in ({"count": "5", "warninglist": {"phrasesignored": ["x"]}},
                    {"count": "5", "errorlist": {"fieldsnotfound": ["x"]}},
                    {"count": "5", "errorlist": {"phrasesnotfound": ["x"]}},
                    {"count": "5", "warninglist": {"quotedphrasesnotfound": ["x"]}},
                    {"ERROR": "bad"}, {}):
            with self.assertRaises(ValueError, msg=str(bad)):
                checked_count("t", bad)


if __name__ == "__main__":
    unittest.main()
