"""Summarize published precisionFDA V2 metrics for single-technology Illumina submissions."""

import csv
import statistics
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from itertools import combinations

ALL_REGIONS = "All Benchmark Regions"
DIFFICULT = "Difficult-to-Map Regions"
SAMPLES = {"3", "4"}
VARIANT_TYPES = {"SNP": "SNV", "INDEL": "indel"}
METRICS = {"precision": "METRIC.Precision", "recall": "METRIC.Recall"}


def _read_pairs(path, metrics, number=float):
    grouped = defaultdict(dict)
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, delimiter="\t")
        required = {"ID", "Technology", "HG_Num", "Type", "challenge_cat", *metrics.values()}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Expected the precisionFDA `anonymized_results_by_genome.tsv` columns.")
        for row in reader:
            if row["Technology"] != "ILLUMINA" or row["HG_Num"] not in SAMPLES:
                continue
            stratum = row["challenge_cat"]
            kind = row["Type"]
            if stratum not in {ALL_REGIONS, DIFFICULT} or kind not in VARIANT_TYPES:
                continue
            key = (row["ID"], row["HG_Num"], kind)
            if stratum in grouped[key]:
                raise ValueError(f"Duplicate stratum for {key}: {stratum}")
            try:
                values = {label: number(row[column]) for label, column in metrics.items()}
                valid = all(0 <= value <= 1 for value in values.values())
            except InvalidOperation:
                valid = False
            if not valid:
                raise ValueError(f"Metric outside [0, 1] for {key}: {stratum}")
            grouped[key][stratum] = values
    if not grouped:
        raise ValueError("No eligible Illumina HG003/HG004 rows were found.")
    return grouped


def summarize(path):
    """Compare the two reported strata within each submission, sample and variant type."""
    grouped = _read_pairs(path, METRICS)
    results = []
    for source_type, output_type in VARIANT_TYPES.items():
        rows = {key: strata for key, strata in grouped.items() if key[2] == source_type}
        complete = {key: strata for key, strata in rows.items() if len(strata) == 2}
        if not complete:
            raise ValueError(f"No paired strata were found for {output_type}.")
        item = {
            "variant_type": output_type,
            "submissions": len({key[0] for key in complete}),
            "paired_submission_samples": len(complete),
            "unpaired_submission_samples": len(rows) - len(complete),
        }
        for metric in METRICS:
            overall = [strata[ALL_REGIONS][metric] for strata in complete.values()]
            difficult = [strata[DIFFICULT][metric] for strata in complete.values()]
            item[metric] = {
                "median_all_benchmark_pct": 100 * statistics.median(overall),
                "median_difficult_to_map_pct": 100 * statistics.median(difficult),
                "median_paired_difference_pp": 100 * statistics.median(
                    difficult_value - overall_value
                    for difficult_value, overall_value in zip(difficult, overall)
                ),
            }
        results.append(item)
    return {"technology": "ILLUMINA", "samples": ["HG003", "HG004"], "results": results}


def ranking_stability(path, minimum_gap=Decimal("0")):
    """Compare F1 ordering for the same submissions across the two reported strata."""
    if not minimum_gap.is_finite() or not 0 <= minimum_gap <= 1:
        raise ValueError("Minimum F1 gap must be between 0 and 1.")
    grouped = _read_pairs(path, {"f1": "METRIC.F1_Score"}, Decimal)
    results = []
    for sample in sorted(SAMPLES):
        for kind, variant in VARIANT_TYPES.items():
            rows = {submission: strata for (submission, hg, vt), strata in grouped.items()
                    if hg == sample and vt == kind}
            paired = {submission: (strata[ALL_REGIONS]["f1"], strata[DIFFICULT]["f1"])
                      for submission, strata in rows.items() if len(strata) == 2}
            if not paired:
                raise ValueError(f"No paired submissions for HG00{sample} {variant}.")
            best_overall = max(score[0] for score in paired.values())
            best_difficult = max(score[1] for score in paired.values())
            comparable = reversals = ties_or_small_gaps = 0
            for first, second in combinations(paired.values(), 2):
                overall_gap = first[0] - second[0]
                difficult_gap = first[1] - second[1]
                if (not overall_gap or not difficult_gap or abs(overall_gap) < minimum_gap
                        or abs(difficult_gap) < minimum_gap):
                    ties_or_small_gaps += 1
                    continue
                comparable += 1
                reversals += (overall_gap > 0) != (difficult_gap > 0)
            results.append({
                "sample": f"HG00{sample}", "variant_type": variant,
                "matched_submissions": len(paired), "unmatched_submissions": len(rows) - len(paired),
                "overall_leaders": sorted(identifier for identifier, scores in paired.items()
                                          if scores[0] == best_overall),
                "difficult_leaders": sorted(identifier for identifier, scores in paired.items()
                                            if scores[1] == best_difficult),
                "eligible_pairs": comparable, "excluded_pairs": ties_or_small_gaps,
                "reversed_pairs": reversals,
                "reversal_share": reversals / comparable if comparable else None,
            })
    return {"technology": "ILLUMINA", "minimum_f1_gap": str(minimum_gap), "results": results}
