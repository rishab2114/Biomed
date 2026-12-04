import gzip
import tempfile
import unittest
from pathlib import Path

from biomed import upstream
from biomed.benchmark import read_roc
from biomed.engine import concept_graph
from research.run_phase2 import checked_result, validate_hashes
from research.summarize_phase2_proposals import summarize


class AuditRegressions(unittest.TestCase):
    @unittest.skipUnless(upstream.available(), upstream.SETUP_HINT)
    def test_tied_graph_paths_have_stable_lexical_order(self):
        rows = []
        for i, term in enumerate(("zebra", "delta", "beta", "alpha")):
            rows.append({"id": f"left{i}", "field": "x", "year": 2020, "concepts": ["start", term]})
            rows.append({"id": f"right{i}", "field": "x", "year": 2020, "concepts": ["end", term]})
        _, paths = concept_graph(rows).path_score("start", "end")
        self.assertEqual(paths, [("start", term, "end") for term in ("alpha", "beta", "delta")])

    def test_roc_rejects_nonfinite_and_negative_counts(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "roc.gz"
            for counts in ("nan\t0\t1\t0", "-1\t0\t1\t2"):
                with self.subTest(counts=counts):
                    with gzip.open(path, "wt") as handle:
                        handle.write("#total baseline variants: 1\n#total call variants: 1\n")
                        handle.write("#score\ttrue_positives_baseline\tfalse_positives\ttrue_positives_call\tfalse_negatives\n")
                        handle.write(f"1\t{counts}\n")
                    with self.assertRaisesRegex(ValueError, "invalid ROC count"):
                        read_roc(path)

    def test_changed_prepared_input_and_unsealed_results_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "mask.bed").write_text("chr1\t0\t1\n")
            with self.assertRaisesRegex(ValueError, "changed prepared artifact"):
                validate_hashes(root, {"mask.bed": "invalid"})
            with self.assertRaisesRegex(ValueError, "legacy or partial result"):
                checked_result(root, "HG005", "all", "manifest")

    def test_unblinding_rejects_matching_id_from_different_evidence_packet(self):
        audit = [{"packet_id": str(i), "pmids": ["123"]} for i in range(30)]
        cards = [{"packet_id": str(i), "source_pmids": ["456"]} for i in range(30)]
        with self.assertRaisesRegex(ValueError, "citations do not match"):
            summarize(audit, cards, {}, set(), True)
