import json
from pathlib import Path
import unittest

try:
    from research.run_discovery_benchmark import ARMS, check_review, eligible, review_packet, score_history, validate
except ModuleNotFoundError as error:
    raise unittest.SkipTest(f"Optional retrieval dependency unavailable: {error.name}") from error


RESEARCH = Path(__file__).resolve().parents[1] / "research"


class DiscoveryBenchmarkTest(unittest.TestCase):
    def setUp(self):
        self.panel = json.loads((RESEARCH / "discovery_panel.json").read_bytes())
        self.outcomes = json.loads((RESEARCH / "discovery_outcomes.json").read_bytes())

    def test_cutoffs_and_cross_paper_identity(self):
        validate(self.panel)
        early = self.panel["historical"][0]
        candidates = eligible(early, self.panel["methods"], self.panel["sources"])
        self.assertNotIn("phase_comparison", {m["id"] for m in candidates})
        self.assertNotIn(early["limitation"], {m["source"] for m in candidates})
        for case in self.panel["historical"]:
            with self.subTest(case=case["id"]):
                methods = eligible(case, self.panel["methods"], self.panel["sources"])
                self.assertIn(self.outcomes[case["id"]]["method"], {m["id"] for m in methods})

    def test_historical_scorer_rejects_public_outcome(self):
        rows = []
        for case in self.panel["historical"]:
            methods = eligible(case, self.panel["methods"], self.panel["sources"])
            options = [m["id"] for m in methods]
            rows.append({"id": case["id"], "eligible": options, "rankings": {arm: options for arm in ARMS}})
        outcome = next(iter(self.outcomes.values()))
        outcome["date"] = "2019-01-01"
        with self.assertRaisesRegex(ValueError, "public at the cutoff"):
            score_history(self.panel, rows, self.outcomes)

    def test_blind_packet_deduplicates_methods_and_keeps_the_key_separate(self):
        # Exercise packet assignments with a fixture unrelated to the pending blind review.
        task = {**self.panel["historical"][0], "id": "synthetic-review"}
        self.panel["prospective"] = [task]
        rows = [{"id": task["id"], "rankings": {arm: ["edit_alignment"] for arm in ARMS}}]
        cards, key = review_packet(self.panel, rows)
        self.assertEqual(len(cards), len(self.panel["prospective"]))
        for card in cards:
            self.assertNotIn("arms", card)
            self.assertEqual(len(key[card["proposal_id"]]["arms"]), 3)

    def test_independent_review_completion_and_prior_art_evidence(self):
        cards = [{"proposal_id": "P01-one"}]
        key = {"P01-one": {"arms": ["hybrid", "nested", "shuffled_nested"]}}
        record = {"proposal_id": "P01-one", "reviewer": "r1", "source_support": "2", "transfer_fit": "2",
                  "feasibility": "2", "falsifiability": "2", "prior_art": "no_exact_match_found",
                  "prior_art_urls": "", "prior_art_search": "", "reason": "Sufficient."}
        with self.assertRaisesRegex(ValueError, "dated search record"):
            check_review(cards, key, [record])
        record["prior_art_search"] = "2026-12-03, public catalog, exact task and method combination"
        with self.assertRaisesRegex(ValueError, "two completed"):
            check_review(cards, key, [record])
        second = {**record, "reviewer": "r2", "falsifiability": "1"}
        result = check_review(cards, key, [record, second])
        self.assertEqual(result["by_arm"]["nested"]["passes_quality"], 0)
