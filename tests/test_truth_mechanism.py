import importlib.util
import json
import unittest

from research.run_truth_mechanism import classify, variant_class


class Classification(unittest.TestCase):
    def test_variant_class(self):
        self.assertEqual(variant_class("A", ("G",)), "snp")
        self.assertEqual(variant_class("A", ("AT",)), "indel")
        self.assertEqual(variant_class("AC", ("GT",)), "other")

    def test_preregistered_mechanism_rules(self):
        fn = ("chr1", 100, "A", ("G",), ("0", "1"))
        self.assertEqual(classify(fn, [("chr1", 100, "A", ("G",), ("0", "1"))]), "identical")
        self.assertEqual(classify(fn, [("chr1", 100, "A", ("G",), ("1", "1"))]), "genotype_differs")
        self.assertEqual(classify(fn, [("chr1", 105, "AT", ("A",), ("0", "1"))]), "allele_or_representation_differs")
        self.assertEqual(classify(fn, []), "absent_in_other_release")


@unittest.skipUnless(importlib.util.find_spec("numpy"), "numpy is needed for the bootstrap")
class CommittedMechanism(unittest.TestCase):
    def test_committed_output_matches_receipt_and_accounting_sums(self):
        from research import evaluate_truth_mechanism as ev

        built = ev.build()
        self.assertEqual(json.loads(ev.OUTPUT.read_text(encoding="utf-8")), json.loads(json.dumps(built)))
        for row in built["callers"].values():
            for block in row.values():
                change = block["shared_fn_change"]
                self.assertEqual(sum(change["by_mechanism"].values()), change["change"])
                t = block["terms_pp_from_split"]
                self.assertAlmostEqual(t["headline"], t["scope_total"] + t["truth_change_on_shared"], places=6)


class CommittedOrthogonalSupport(unittest.TestCase):
    def test_committed_output_matches_and_decision_is_reading_a(self):
        from research import evaluate_orthogonal_support as ev

        built = ev.build()
        self.assertEqual(json.loads(ev.OUTPUT.read_text(encoding="utf-8")), json.loads(json.dumps(built)))
        snp = built["classes"]["snp"]
        self.assertTrue(snp["preregistered_decision_ont"].startswith("A:"))
        self.assertGreaterEqual(snp["support_rate"]["ont"]["ratio"], 0.9)
        self.assertEqual(snp["sites"]["newly_asserted"], 2850)


class CommittedReadSupport(unittest.TestCase):
    def test_committed_output_matches_receipts_and_decision_follows_rule(self):
        from research import evaluate_read_support as ev

        built = ev.build()
        self.assertEqual(json.loads(ev.OUTPUT.read_text(encoding="utf-8")), json.loads(json.dumps(built)))
        for sample, n_new in (("HG002", 2508), ("HG003", 2850)):
            row = built["samples"][sample]
            self.assertEqual(row["sites"]["newly_asserted"], n_new)
            rate = row["support_rate"]
            self.assertEqual(row["preregistered_decision"],
                             ev.decision(rate["newly_asserted"], rate["control_reweighted"]))
            self.assertTrue(row["preregistered_decision"].startswith("A:"))
            self.assertFalse(row["limited"])
            # Read-access sanity: ordinary SNVs outside difficult regions are almost all evaluable.
            self.assertLess(row["not_evaluable_fraction"]["control_by_stratum"]["not_difficult"], 0.01)

    def test_receipts_have_no_per_cram_dropout(self):
        """Audit regression: a CRAM returning zero reads while another CRAM has depth >= 10 at the same site
        is the silent-dropout signature found on 8 Dec. Depth must also equal the per-CRAM sum."""
        import gzip

        from research import evaluate_read_support as ev

        for sample, path in ev.RECEIPTS.items():
            with gzip.open(path, "rt") as stream:
                receipt = json.load(stream)
            self.assertIn("depth_by_cram", receipt["columns"])
            for row in receipt["newly_asserted"] + receipt["long_standing_control"]:
                per = row[9]
                self.assertEqual(sum(per), row[6], f"{sample} {row[0]}:{row[1]}")
                if 0 in per:
                    self.assertLess(max(per), 10, f"{sample} {row[0]}:{row[1]} {per}")

    def test_decision_needs_a_validated_control(self):
        """Audit counterexample: with 0% support in both sets the old rule returned A."""
        from research import evaluate_orthogonal_support as eo
        from research import evaluate_read_support as ev

        for module in (ev, eo):
            # the preregistered rule is unchanged, including its known degenerate case
            self.assertTrue(module.decision(0.0, 0.0).startswith("A:"))
            self.assertTrue(module.decision(0.99, 0.999).startswith("A:"))
            self.assertTrue(module.decision(0.4, 0.999).startswith("B:"))
            self.assertEqual(module.decision(0.6, 0.999), "inconclusive")
            # the guarded variant refuses an unvalidated control
            self.assertTrue(module.guarded_decision(0.0, 0.0).startswith("inconclusive"))
            self.assertTrue(module.guarded_decision(0.5, 0.6).startswith("inconclusive"))
            self.assertTrue(module.guarded_decision(None, 0.99).startswith("inconclusive"))
            self.assertTrue(module.guarded_decision(0.99, 0.999).startswith("A:"))
            self.assertTrue(module.guarded_decision(0.4, 0.999).startswith("B:"))

    def test_resume_refuses_a_different_configuration(self):
        import tempfile
        from pathlib import Path

        from research.resume import checkpoint_guard, done_record, finished

        with tempfile.TemporaryDirectory() as tmp:
            out, bed = Path(tmp) / "run", Path(tmp) / "a.bed"
            out.mkdir()
            bed.write_text("chr1\t0\t10\n")
            (out / "x.vcf.gz").write_bytes(b"x")
            from biomed.benchmark import digest

            (out / "done.json").write_text(done_record(bed, "cfg1", {"x.vcf.gz": digest(out / "x.vcf.gz")}))
            self.assertTrue(finished(out, bed, "cfg1"))
            with self.assertRaises(SystemExit):
                finished(out, bed, "cfg2")
            bed.write_text("chr1\t0\t11\n")
            with self.assertRaises(SystemExit):
                finished(out, bed, "cfg1")
            cache = Path(tmp) / "c.jsonl"
            checkpoint_guard(cache, {"a": 1})
            cache.write_text("[]\n")
            checkpoint_guard(cache, {"a": 1})
            with self.assertRaises(SystemExit):
                checkpoint_guard(cache, {"a": 2})

    def test_configless_done_and_cache_need_an_explicit_backfill(self):
        import json
        import os
        import tempfile
        from pathlib import Path
        from unittest import mock

        from biomed.benchmark import digest
        from research.resume import BACKFILL_ENV, checkpoint_guard, finished

        with tempfile.TemporaryDirectory() as tmp:
            out, bed = Path(tmp) / "run", Path(tmp) / "a.bed"
            out.mkdir()
            bed.write_text("chr1\t0\t10\n")
            (out / "x.vcf.gz").write_bytes(b"x")
            legacy = {"bed_sha256": digest(bed), "outputs_sha256": {"x.vcf.gz": digest(out / "x.vcf.gz")}}
            (out / "done.json").write_text(json.dumps(legacy))
            cache = Path(tmp) / "c.jsonl"
            cache.write_text("[]\n")
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop(BACKFILL_ENV, None)
                with self.assertRaises(SystemExit):
                    finished(out, bed, "cfg1")
                with self.assertRaises(SystemExit):
                    checkpoint_guard(cache, {"a": 1})
            with mock.patch.dict(os.environ, {BACKFILL_ENV: "1"}):
                self.assertTrue(finished(out, bed, "cfg1"))
                checkpoint_guard(cache, {"a": 1})
            # the attested configuration is now enforced without the variable
            os.environ.pop(BACKFILL_ENV, None)
            self.assertTrue(finished(out, bed, "cfg1"))
            with self.assertRaises(SystemExit):
                finished(out, bed, "cfg2")
            with self.assertRaises(SystemExit):
                checkpoint_guard(cache, {"a": 2})

    def test_support_rule(self):
        from research.run_read_support import supported

        self.assertEqual(supported(9, 9), "not_evaluable")
        self.assertEqual(supported(10, 2), "not_supported")
        self.assertEqual(supported(20, 3), "not_supported")
        self.assertEqual(supported(15, 3), "supported")


if __name__ == "__main__":
    unittest.main()
