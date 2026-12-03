import unittest

from biomed.evidence_feedback import check_split, consensus, evidence_fingerprint, select_with_retries


def card(identifier, paper="PMC1", digest="a"):
    return {"proposal_id": identifier, "question": "How do benchmark conditions affect recall?", "family": "evaluation",
            "data": "Public human benchmark summaries", "metric": "Recall", "fixed": "Same reference",
            "comparator": "Existing scorer", "candidate_limitation_passage": {"pmcid": paper, "passage_sha256": digest}}


def vote(item, reviewer, verdict="supported"):
    return {"proposal_id": item["proposal_id"], "reviewer": reviewer, "verdict": verdict,
            "evidence_sha256": evidence_fingerprint(item), "reason": "Checked the exact scope."}


class EvidenceFeedbackTest(unittest.TestCase):
    def test_review_is_bound_to_comparator_and_passage(self):
        source = card("alpha")
        revised = {**source, "comparator": "A different scorer"}
        with self.assertRaisesRegex(ValueError, "exact evidence"):
            consensus([revised], [vote(source, "reviewer-1")])

    def test_agreement_and_disagreement_have_distinct_states(self):
        source = card("alpha")
        positive = vote(source, "reviewer-1")
        self.assertEqual(consensus([source], [positive])["alpha"]["state"], "awaiting_independent_reviews")
        mixed = consensus([source], [positive, vote(source, "reviewer-2", "insufficient")])
        self.assertEqual(mixed["alpha"]["state"], "review_disagreement")
        agreed = consensus([source], [positive, vote(source, "reviewer-2")])
        self.assertEqual(agreed["alpha"]["state"], "supported")
        with self.assertRaisesRegex(ValueError, "Duplicate review"):
            consensus([source], [positive, vote(source, "REVIEWER-1")])

    def test_retries_skip_repeated_evidence_and_stop_at_verified_source(self):
        first, duplicate, second = card("first"), card("duplicate"), card("second", "PMC2", "b")
        decisions = {"first": {"state": "insufficient"}, "duplicate": {"state": "supported"},
                     "second": {"state": "supported"}}
        result = select_with_retries([first, duplicate, second], decisions, budget=2)
        self.assertEqual(result["selected"], "second")
        self.assertEqual([r["proposal_id"] for r in result["attempts"]], ["first", "second"])
        self.assertEqual(select_with_retries([first, second], decisions, budget=1)["state"], "abstained")

    def test_paper_overlap_is_prohibited_even_with_different_claims(self):
        examples = [{"family": f, "paper_id": "PMC1", "passage_sha256": f, "question": f, "label": "supported"}
                    for f in ("one", "two")]
        with self.assertRaisesRegex(ValueError, "paper leakage"):
            check_split(examples, {"one": "train", "two": "test"})

    def test_each_partition_requires_support_and_non_support_examples(self):
        assignment = {"fit": "train", "tune": "calibration", "judge": "test"}
        labels = ("supported", "insufficient", "contradicted")
        examples = [{"family": f, "paper_id": f"{f}-{label}", "passage_sha256": f"{f}-{label}",
                     "question": f"{f}-{label}", "label": label} for f in assignment for label in labels]
        self.assertEqual({key: len(rows) for key, rows in check_split(examples, assignment).items()},
                         {"train": 3, "calibration": 3, "test": 3})
        with self.assertRaisesRegex(ValueError, "test needs reviewed"):
            check_split(examples[:-3], assignment)
