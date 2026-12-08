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


if __name__ == "__main__":
    unittest.main()
