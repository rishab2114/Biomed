"""Mechanism split of the truth term and block-bootstrap intervals for the three decomposition terms (HG003).

Reads only the committed receipt benchmarks/receipts/truth_mechanism.json.gz (from research/run_truth_mechanism.py)
and the committed ROC receipts, following research/PREREG_TRUTH_MECHANISM.md.

  python3 -m research.evaluate_truth_mechanism            # write benchmarks/aggregate/truth_mechanism.json
  python3 -m research.evaluate_truth_mechanism --check    # recompute and compare
"""

import argparse
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = ROOT / "benchmarks" / "receipts" / "truth_mechanism.json.gz"
OUTPUT = ROOT / "benchmarks" / "aggregate" / "truth_mechanism.json"
CLASSES = ("snp", "indel")
LABELS = ("identical", "genotype_differs", "allele_or_representation_differs", "absent_in_other_release")
RUNS = (("3.3.2", "all"), ("3.3.2", "shared"), ("4.2.1", "all"), ("4.2.1", "shared"))
SEED = 20261208
RESAMPLES = 2000
STOP_RULE_PP = 0.05


def roc_receipts():
    dragen = json.loads((ROOT / "research" / "replication_results.json").read_text())["samples"]["HG003"]
    deepvariant = json.loads((ROOT / "research" / "second_caller_results.json").read_text())["samples"]["HG003"]
    return {"dragen": dragen, "deepvariant": deepvariant}


def terms(recall):
    """recall maps (release, scope) to a recall; returns the exact three-term split in percentage points."""
    out = {"headline": recall["4.2.1", "all"] - recall["3.3.2", "all"],
           "old_scope_restriction": recall["3.3.2", "shared"] - recall["3.3.2", "all"],
           "truth_change_on_shared": recall["4.2.1", "shared"] - recall["3.3.2", "shared"],
           "new_scope_expansion": recall["4.2.1", "all"] - recall["4.2.1", "shared"]}
    out["scope_total"] = out["old_scope_restriction"] + out["new_scope_expansion"]
    return {k: 100 * v for k, v in out.items()}


def block_matrix(runs, variant):
    """Return (block keys, array blocks x runs x [TP, FN])."""
    import numpy as np

    keys = sorted({k for release, scope in RUNS for k in runs[release][scope]["blocks_tp_fn"]})
    matrix = np.zeros((len(keys), len(RUNS), 2), dtype=np.int64)
    for j, (release, scope) in enumerate(RUNS):
        blocks = runs[release][scope]["blocks_tp_fn"]
        for i, key in enumerate(keys):
            if key in blocks:
                matrix[i, j] = blocks[key][variant]
    return keys, matrix


def bootstrap(matrix, rng):
    import numpy as np

    draws = rng.integers(0, matrix.shape[0], size=(RESAMPLES, matrix.shape[0]))
    sums = matrix[draws].sum(axis=1)  # resamples x runs x 2
    recall = sums[..., 0] / (sums[..., 0] + sums[..., 1])
    samples = [terms({run: recall[b, j] for j, run in enumerate(RUNS)}) for b in range(RESAMPLES)]
    out = {}
    for name in samples[0]:
        values = np.array([s[name] for s in samples])
        out[name] = [float(np.percentile(values, 2.5)), float(np.percentile(values, 97.5))]
    return out


def recall_split(totals):
    """Exact split of the shared-BED recall change (added 9 Dec after an audit): recall = 1 - FN/N, so
    delta = -(FN_new - FN_old)/N_new [false-negative change] + FN_old * (1/N_old - 1/N_new) [truth-count change]."""
    (tp1, fn1), (tp2, fn2) = (totals[RUNS.index((r, "shared"))] for r in ("3.3.2", "4.2.1"))
    n1, n2 = tp1 + fn1, tp2 + fn2
    return {"truth_records": [int(n1), int(n2)], "delta": 100 * float(fn1 / n1 - fn2 / n2),
            "from_false_negative_change": 100 * float(-(fn2 - fn1) / n2),
            "from_truth_count_change": 100 * float(fn1 * (1 / n1 - 1 / n2))}


def build():
    import numpy as np

    with gzip.open(RECEIPT, "rt") as stream:
        receipt = json.load(stream)
    roc = roc_receipts()
    rng = np.random.default_rng(SEED)
    out = {"description": __doc__.strip().splitlines()[0], "plan": receipt["plan"], "sample": receipt["sample"],
           "block_bp": receipt["block_bp"], "resamples": RESAMPLES, "seed": SEED, "callers": {}}
    for caller in ("dragen", "deepvariant"):
        runs = receipt["runs"][caller]
        row = {}
        for variant in CLASSES:
            keys, matrix = block_matrix(runs, variant)
            totals = matrix.sum(axis=0)
            split_recall = {run: totals[j, 0] / totals[j].sum() for j, run in enumerate(RUNS)}
            roc_recall = {(r, s): roc[caller][r][s]["metrics"][variant]["recall"] for r, s in RUNS}
            gap = {f"{r} {s}": 100 * (float(split_recall[r, s]) - roc_recall[r, s]) for r, s in RUNS}
            if max(abs(v) for v in gap.values()) > STOP_RULE_PP:
                raise SystemExit(f"stop rule: split and ROC recall differ by more than {STOP_RULE_PP} pp: {caller} {variant} {gap}")
            mech = {release: receipt["mechanism"][caller][release]["fn_by_class"][variant] for release in ("3.3.2", "4.2.1")}
            change = {label: mech["4.2.1"].get(label, 0) - mech["3.3.2"].get(label, 0) for label in LABELS}
            fn_old = sum(mech["3.3.2"].values())
            fn_new = sum(mech["4.2.1"].values())
            if sum(change.values()) != fn_new - fn_old:
                raise ValueError("mechanism accounting does not sum")
            row[variant] = {
                "blocks": len(keys),
                "split_counts_tp_fn": {f"{r} {s}": [int(x) for x in totals[j]] for j, (r, s) in enumerate(RUNS)},
                "split_minus_roc_recall_pp": gap,
                "terms_pp_from_split": {k: float(v) for k, v in terms({k: float(v) for k, v in split_recall.items()}).items()},
                "terms_pp_from_roc": terms(roc_recall),
                "bootstrap_95_interval_pp": bootstrap(matrix, rng),
                "shared_fn_by_mechanism": mech,
                "shared_fn_change": {"old": fn_old, "new": fn_new, "change": fn_new - fn_old, "by_mechanism": change},
                "truth_term_recall_split_pp": recall_split(totals),
            }
        out["callers"][caller] = row
    return rounded(out)


def rounded(value):
    if isinstance(value, float):
        return round(value, 8)
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    if isinstance(value, list):
        return [rounded(v) for v in value]
    return value


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    text = json.dumps(build(), indent=1, sort_keys=True) + "\n"
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != text:
            raise SystemExit(f"{OUTPUT} differs from the receipt")
        print(f"{OUTPUT.relative_to(ROOT)} matches the receipt")
        return
    OUTPUT.write_text(text, encoding="utf-8")
    data = json.loads(text)
    for caller, row in data["callers"].items():
        for variant, block in row.items():
            t, ci = block["terms_pp_from_split"], block["bootstrap_95_interval_pp"]
            print(f"{caller:11} {variant:5} truth {t['truth_change_on_shared']:+.3f} {ci['truth_change_on_shared']} "
                  f"scope {t['scope_total']:+.3f} {ci['scope_total']}  FN change {block['shared_fn_change']}")


if __name__ == "__main__":
    main()
