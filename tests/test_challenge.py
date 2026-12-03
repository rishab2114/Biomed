from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from biomed.challenge import ranking_stability, summarize


class ChallengeTests(unittest.TestCase):
    def test_rank_comparison_excludes_ties_and_respects_gap_threshold(self):
        header = "ID\tTechnology\tHG_Num\tType\tchallenge_cat\tMETRIC.F1_Score\n"
        all_regions = "All Benchmark Regions"
        difficult = "Difficult-to-Map Regions"
        scores = {"A": ("0.9910", "0.9700"), "B": ("0.9905", "0.9800"), "C": ("0.9800", "0.9700")}
        rows = [f"{identifier}\tILLUMINA\t{sample}\t{kind}\t{stratum}\t{score}\n"
                for sample in ("3", "4") for kind in ("SNP", "INDEL")
                for identifier, pair in scores.items()
                for stratum, score in zip((all_regions, difficult), pair)]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "example.tsv"
            path.write_text(header + "".join(rows), encoding="utf-8")
            baseline = ranking_stability(path)["results"][0]
            filtered = ranking_stability(path, Decimal("0.001"))["results"][0]
        self.assertEqual((baseline["eligible_pairs"], baseline["reversed_pairs"]), (2, 1))
        self.assertEqual((filtered["eligible_pairs"], filtered["reversed_pairs"]), (1, 0))
        self.assertEqual(baseline["overall_leaders"], ["A"])
        self.assertEqual(baseline["difficult_leaders"], ["B"])

    def test_pairs_only_eligible_samples_and_strata(self):
        header = "ID\tTechnology\tHG_Num\tType\tchallenge_cat\tMETRIC.Precision\tMETRIC.Recall\n"
        rows = [
            "test\tILLUMINA\t3\tSNP\tAll Benchmark Regions\t0.99\t0.98\n",
            "test\tILLUMINA\t3\tSNP\tDifficult-to-Map Regions\t0.94\t0.88\n",
            "test\tILLUMINA\t3\tINDEL\tAll Benchmark Regions\t0.96\t0.93\n",
            "test\tILLUMINA\t3\tINDEL\tDifficult-to-Map Regions\t0.85\t0.83\n",
            "test\tILLUMINA\t4\tINDEL\tAll Benchmark Regions\t0.92\t0.91\n",
            "test\tILLUMINA\t2\tINDEL\tAll Benchmark Regions\t1\t1\n",
            "test\tPACBIO\t3\tINDEL\tAll Benchmark Regions\t1\t1\n",
        ]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "example.tsv"
            path.write_text(header + "".join(rows), encoding="utf-8")
            snv, indel = summarize(path)["results"]
            self.assertAlmostEqual(snv["recall"]["median_paired_difference_pp"], -10)
            self.assertEqual(indel["paired_submission_samples"], 1)
            self.assertEqual(indel["unpaired_submission_samples"], 1)
            self.assertAlmostEqual(indel["precision"]["median_paired_difference_pp"], -11)
            with path.open("a", encoding="utf-8") as stream:
                stream.write(rows[0])
            with self.assertRaisesRegex(ValueError, "Duplicate stratum"):
                summarize(path)
