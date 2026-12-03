import gzip
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from biomed.benchmark import AUTOSOMES, check_inputs, digest, prepare_masks, read_roc
from biomed.evidence import check_card


ROOT = Path(__file__).resolve().parents[1]


class EvidenceGateTests(unittest.TestCase):
    def setUp(self):
        self.card = json.loads((ROOT / "research" / "phase2_experiment_card.json").read_text())
        self.documents = {entry["pmid"]: entry["quote"] for entry in self.card["evidence"]}
        self.sources = {pmid: (date(2024, 1, 1), f"lineage {pmid}") for pmid in self.documents}

    def test_rejects_unsupported_spans_and_sources_after_cutoff(self):
        self.sources["29348165"] = (date(2027, 1, 1), "late")
        self.documents["29348164"] = "This text does not contain the claimed quote."
        output = check_card(self.card, self.sources, self.documents)
        self.assertEqual(output["status"], "rejected")
        self.assertEqual(len(output["errors"]), 2)

    def test_same_lineage_does_not_supply_independent_support(self):
        self.sources = {pmid: (date(2024, 1, 1), "one series") for pmid in self.documents}
        output = check_card(self.card, self.sources, self.documents)
        self.assertEqual(output["status"], "needs_review")
        self.assertEqual(output["source_lineages"], ["one series"])

    def test_span_and_source_checks_pass_with_valid_inputs(self):
        output = check_card(self.card, self.sources, self.documents)
        self.assertEqual(output["status"], "checks_passed")


class BenchmarkTests(unittest.TestCase):
    def test_masks_are_disjoint_and_intersect_the_shared_confidence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            truth, difficult, other = [root / f"{name}.bed" for name in ("truth", "difficult", "other")]
            truth.write_text("chr1\t0\t8\nchr1\t7\t10\nchrX\t0\t10\n")
            difficult.write_text("chr1\t3\t6\n")
            other.write_text("chr1\t4\t9\n")
            sizes = prepare_masks(truth, difficult, root / "masks", other)
            self.assertEqual(sizes, {"all": 10, "shared": 5, "all-difficult": 3, "all-complement": 7,
                                     "shared-difficult": 2, "shared-complement": 3})
            self.assertEqual((root / "masks/all-complement.bed").read_text(), "chr1\t0\t3\nchr1\t6\t10\n")

    def test_benchmark_gate_rejects_wrong_sample_with_valid_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            files = {}
            contigs = "".join(f"##contig=<ID={chrom},length=100>\n" for chrom in AUTOSOMES)
            for role, sample in (("query", "HG_wrong"), ("truth", "truth_sample")):
                path = root / f"{role}.vcf.gz"
                with gzip.open(path, "wt") as stream:
                    stream.write(contigs + "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t" + sample + "\n")
                files[f"HG005_{role}"] = {"path": path.name, "sha256": digest(path)}
            manifest = {"files": files, "samples": {"HG005": {"query_sample": "HG005",
                                                               "truth_sample": "truth_sample"}}}
            receipt = check_inputs(manifest, root)
            self.assertEqual(receipt["status"], "rejected")
            self.assertEqual(receipt["errors"], ["VCF sample name mismatch for HG005"])

    def test_roc_counts_use_separate_truth_and_query_true_positives(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "indel_roc.tsv.gz"
            data = (
                "#total baseline variants: 20\n"
                "#total call variants: 10\n"
                "#score field: QUAL\n"
                "#score\ttrue_positives_baseline\tfalse_positives\ttrue_positives_call\tfalse_negatives\n"
                "20\t6\t1\t4\t14\n"
                "10\t16\t2\t8\t4\n"
            )
            with gzip.open(path, "wt") as stream:
                stream.write(data)
            result = read_roc(path)
            self.assertEqual(result["recall"], 0.8)
            self.assertEqual(result["precision"], 0.8)
            with gzip.open(path, "wt") as stream:
                stream.write(data.rsplit("10\t16", 1)[0])
            with self.assertRaisesRegex(ValueError, "does not account"):
                read_roc(path)
