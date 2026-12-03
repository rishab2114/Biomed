"""Execute predeclared public human-genome benchmark reanalyses."""

import argparse
from collections import defaultdict
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import mean, median

import numpy as np

from biomed.challenge import ALL_REGIONS, DIFFICULT, VARIANT_TYPES
from biomed.qualified_comparison import SHARED_KEYS, verify_release_gap
from biomed.qualified_evidence import read_graph


def read_pairs(path):
    rows = defaultdict(dict)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            category, variant = row["challenge_cat"], row["Type"]
            if row["HG_Num"] not in {"3", "4"} or variant not in VARIANT_TYPES or category not in {ALL_REGIONS, DIFFICULT}:
                continue
            key = (row["HG_Num"], row["ID"], variant)
            recall = float(row["METRIC.Recall"])
            if not 0 <= recall <= 1 or category in rows[key]:
                raise ValueError(f"Invalid, ambiguous challenge score at {key}")
            tp, fn = int(row["TRUTH.TP"]), int(row["TRUTH.FN"])
            if tp + fn <= 0 or not math.isclose(recall, tp / (tp + fn), abs_tol=1e-6):
                raise ValueError(f"Truth counts disagree with published recall at {key}")
            rows[key][category] = recall
    return rows


def forecast(rows, train, test):
    paired = {key: values for key, values in rows.items() if len(values) == 2}
    offsets = {variant: median(v[DIFFICULT] - v[ALL_REGIONS] for (genome, _, kind), v in paired.items()
                               if genome == train and kind == variant) for variant in VARIANT_TYPES}
    by_submission = defaultdict(list)
    per_variant = defaultdict(list)
    predictions = []
    for (sample, pipeline, variant), scores in sorted(paired.items()):
        if sample != test:
            continue
        pooled, difficult = scores[ALL_REGIONS], scores[DIFFICULT]
        adjusted = float(np.clip(pooled + offsets[variant], 0, 1))
        base_error, error = 100 * abs(pooled - difficult), 100 * abs(adjusted - difficult)
        delta = base_error - error
        by_submission[pipeline].append(delta)
        per_variant[variant].append((base_error, error))
        predictions.append({"submission": pipeline, "variant": variant, "baseline": pooled,
                            "prediction": adjusted, "observed_difficult": difficult})
    if not predictions:
        raise ValueError("No held-out data")
    baseline = mean(a for cases in per_variant.values() for a, _ in cases)
    adjusted = mean(b for cases in per_variant.values() for _, b in cases)
    groups = list(by_submission.values())
    rng = np.random.default_rng(70529)
    draws = [mean(v for idx in draw for v in groups[idx]) for draw in rng.integers(len(groups), size=(2000, len(groups)))]
    lower, upper = map(float, np.quantile(draws, [.025, .975]))
    return {"training": "HG00" + train, "test": "HG00" + test, "predictions": predictions,
            "submissions": len(groups), "observations": len(predictions), "baseline_mae_pp": baseline,
            "adjusted_mae_pp": adjusted, "mae_improvement_pp": baseline - adjusted, "cluster_ci_pp": [lower, upper],
            "passes": lower > 0, "offsets_pp": {v: 100 * offset for v, offset in offsets.items()},
            "by_variant": {variant: {"baseline_mae_pp": mean(x[0] for x in values), "adjusted_mae_pp": mean(x[1] for x in values)}
                           for variant, values in per_variant.items()}}


def recall(row):
    tp = row.get("TPBaseline", row.get("true_positives_baseline"))
    fn = row.get("FN", row.get("false_negatives"))
    if min(tp, fn) < 0 or tp + fn <= 0 or tp + fn != row["truth_total"]:
        raise ValueError("Inconsistent truth counts")
    result = tp / (tp + fn)
    if not math.isclose(row["recall"], result, abs_tol=1e-6):
        raise ValueError("Invalid recorded recall")
    return result


def masks(replication):
    output = []
    for name, releases in sorted(replication["samples"].items()):
        old, new = releases["3.3.2"], releases["4.2.1"]
        for scope in ("shared", "all"):
            if not old[scope]["outputs_sha256"] or not new[scope]["outputs_sha256"]:
                raise ValueError(f"Input score receipt missing provenance for {name}")
        prepared = [score["preparation"] for score in (old, new)]
        if any(item["manifest_sha256"] != replication["manifest_sha256"] for item in prepared):
            raise ValueError(f"Unexpected benchmark manifest for {name}")
        if prepared[0]["sample_labels"]["query"] != prepared[1]["sample_labels"]["query"]:
            raise ValueError(f"Different query labels used for {name}")
        for key in ("shared.bed", f"{name}.vcf.gz.tbi"):
            matched = [{k.rsplit('/', 1)[-1]: v for k, v in item["prepared_sha256"].items()} for item in prepared]
            if not matched[0].get(key) or matched[0][key] != matched[1].get(key):
                raise ValueError(f"Missing or different {key} for {name}")
        for variant in ("snp", "indel"):
            gap = {scope: 100 * (recall(new[scope]["metrics"][variant]) - recall(old[scope]["metrics"][variant]))
                   for scope in ("all", "shared")}
            output.append({"sample": name, "variant": variant, "release_specific_pp": gap["all"],
                           "shared_pp": gap["shared"], "attenuation_pp": abs(gap["all"]) - abs(gap["shared"]),
                           "sign_flip": gap["all"] * gap["shared"] < 0})
    return output


def scorers(receipt):
    by_scorer = receipt["scores"]
    output = []
    for variant in ("snp", "indel"):
        deltas = {name: 100 * (recall(by_scorer[f"{name}/difficult/draft"][variant]) -
                              recall(by_scorer[f"{name}/difficult/old"][variant])) for name in ("rtg", "xcmp")}
        difference = abs(deltas["rtg"] - deltas["xcmp"])
        output.append({"variant": variant, "release_change_pp": deltas, "absolute_difference_pp": difference,
                       "passes": difference <= .10 and deltas["rtg"] * deltas["xcmp"] > 0})
    return output


def qualifier_controls(receipt_path):
    records = {row["id"]: row for row in read_graph(receipt_path)["measurements"]}
    substitutions = {"sample": "HG003", "region_sha256": "0" * 64, "reference_sha256": "1" * 64,
                     "scorer": "different_scorer", "metric": "query_side_precision", "variant_class": "mismatched_class"}
    results = []
    for scorer in ("rtg", "xcmp"):
        for variant in ("snp", "indel"):
            old = records[f"Measurement:{scorer}/difficult/old/{variant}"]
            new = records[f"Measurement:{scorer}/difficult/draft/{variant}"]
            gap = 100 * (new["recall"] - old["recall"])
            context = {key: old["context"][key] for key in SHARED_KEYS}
            valid = {"context": context, "releases": [r["context"]["truth_release"] for r in (old, new)], "delta_pp": gap}
            cases = [("valid", valid, new, "supported"),
                     ("wrong_sign", {**valid, "delta_pp": -gap}, new, "contradicted"),
                     ("missing_endpoint", valid, None, "insufficient")]
            cases.extend((field, {**valid, "context": {**context, field: value}}, new, "wrong_context")
                         for field, value in substitutions.items())
            for name, claim, target, expected in cases:
                outcome = verify_release_gap(claim, old, target)
                numeric = bool(target and abs(claim["delta_pp"] - gap) <= .0005)
                if expected != outcome["decision"]:
                    raise ValueError(f"Qualifier control failed: {scorer}/{variant}/{name}")
                results.append({"scorer": scorer, "variant": variant, "case": name,
                                "expected": expected, "decision": outcome["decision"], "numeric_baseline_accepts": numeric})
    return {"cases": len(results), "valid": sum(row["expected"] == "supported" for row in results),
            "numeric_baseline_false_accepts": sum(row["expected"] != "supported" and row["numeric_baseline_accepts"]
                                                  for row in results), "rows": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--challenge", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    directory = Path(__file__).resolve().parent
    challenge = json.loads((directory / "datasets.json").read_bytes())[0]
    observed = sha256(args.challenge.read_bytes()).hexdigest()
    if observed != challenge["published_results_tsv_sha256"]:
        raise ValueError("Public challenge input differs from the pinned TSV")
    pairs = read_pairs(args.challenge)
    paths = [directory / p for p in ("replication_results.json", "hg002_scorer_sensitivity_autosomes.json",
                                    "PROSPECTIVE_EXECUTION_PROTOCOL.md", "replication_manifest.json")]
    replication = json.loads(paths[0].read_bytes())
    if sha256(paths[3].read_bytes()).hexdigest() != replication["manifest_sha256"]:
        raise ValueError("Recorded masks and query callsets refer to a different input manifest")
    run = {"public_challenge_url": challenge["published_results_tsv"], "public_challenge_sha256": observed,
           "project_input_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in paths},
           "forecast_primary": forecast(pairs, "3", "4"), "forecast_reverse": forecast(pairs, "4", "3"),
           "mask_harmonization": masks(replication),
           "scorer_robustness": scorers(json.loads(paths[1].read_bytes())), "qualifier_controls": qualifier_controls(paths[1])}
    args.output.write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: {a: b for a, b in v.items() if a not in {"predictions", "rows"}}
                      if k.startswith("forecast") or k == "qualifier_controls" else v
                      for k, v in run.items()}, indent=2))


if __name__ == "__main__":
    main()
