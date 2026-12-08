"""Decompose apparent changes in variant-calling accuracy between benchmark releases into reference components.

The caller output (query VCF), comparator, scoring policy and reference FASTA are held fixed within each sample. Only the
benchmark release changes. Following the version-vector idea of Lin (2026, doi:10.21203/rs.3.rs-10833905/v1), the
release is treated as two separable components:

  scope   which genomic coordinates are assessable (the release BED)
  truth   which truth records and representations the release asserts inside those coordinates

The headline change, new release on its own BED minus old release on its own BED, is split exactly into three terms:

  old scope restriction   old truth, shared BED  minus  old truth, old BED
  truth change            new truth, shared BED  minus  old truth, shared BED
  new scope expansion     new truth, new BED     minus  new truth, shared BED

The three terms sum to the headline change. The middle term is the only one in which the same coordinates are compared,
so it is the closest available estimate of how much the truth assertions themselves moved.

Reads only committed receipts: research/hg002_release_results.json and research/replication_results.json (DRAGEN), and
research/second_caller_results.json (DeepVariant 1.10.0 on HG003, preregistered in research/PREREG_SECOND_CALLER.md),
and research/hg002_v332_v421_results.json (DRAGEN on HG002, v3.3.2 -> v4.2.1; plan research/PREREG_HG002_READ_SUPPORT.md).
"""

import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "benchmarks" / "aggregate" / "reference_version_uncertainty.json"
CLASSES = ("snp", "indel")


# Google's published hap.py summary for the same callset, METRIC.Recall rows (ALL filter), from
# https://storage.googleapis.com/deepvariant/case-study-outputs/1.10.0/wgs/wgs_HG003.happy.summary.csv
HAPPY_V421_RECALL = {"snp": 0.993756, "indel": 0.994238}


def load():
    hg002 = json.loads((ROOT / "research" / "hg002_release_results.json").read_text(encoding="utf-8"))["scores"]
    others = json.loads((ROOT / "research" / "replication_results.json").read_text(encoding="utf-8"))["samples"]
    pairs = {"HG002": ("v4.2.1", "v5.0q", hg002)}
    for sample, releases in others.items():
        pairs[sample] = ("3.3.2", "4.2.1", releases)
    return pairs


def wilson_halfwidth(successes, n, z=1.959963984540054):
    p = successes / n
    return z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)


def decompose(old, new, variant, metric):
    value = {(release, scope): blocks[scope]["metrics"][variant][metric]
             for release, blocks in (("old", old), ("new", new)) for scope in ("all", "shared")}
    terms = {
        "old_scope_restriction": value["old", "shared"] - value["old", "all"],
        "truth_change_on_shared": value["new", "shared"] - value["old", "shared"],
        "new_scope_expansion": value["new", "all"] - value["new", "shared"],
    }
    headline = value["new", "all"] - value["old", "all"]
    if abs(sum(terms.values()) - headline) > 1e-12:
        raise ValueError("decomposition does not sum to the headline change")
    scope = terms["old_scope_restriction"] + terms["new_scope_expansion"]
    return {
        "old_all": value["old", "all"], "old_shared": value["old", "shared"],
        "new_shared": value["new", "shared"], "new_all": value["new", "all"],
        "headline_change": headline, **terms,
        "scope_total": scope,
        "share_of_absolute_movement_from_scope": abs(scope) / (abs(scope) + abs(terms["truth_change_on_shared"]))
        if scope or terms["truth_change_on_shared"] else None,
    }


def sample_row(old_label, new_label, releases):
    old, new = releases[old_label], releases[new_label]
    row = {"old_release": old_label, "new_release": new_label, "classes": {}}
    for variant in CLASSES:
        counts = {f"{r}_{s}_truth": blocks[s]["metrics"][variant]["truth_total"]
                  for r, blocks in (("old", old), ("new", new)) for s in ("all", "shared")}
        shared_old = old["shared"]["metrics"][variant]
        shared_new = new["shared"]["metrics"][variant]
        row["classes"][variant] = {
            "recall_pp": {k: v * 100 for k, v in decompose(old, new, variant, "recall").items()
                          if isinstance(v, float) and k != "share_of_absolute_movement_from_scope"}
            | {"share_of_absolute_movement_from_scope":
               decompose(old, new, variant, "recall")["share_of_absolute_movement_from_scope"]},
            "precision_pp": {k: v * 100 for k, v in decompose(old, new, variant, "precision").items()
                             if isinstance(v, float) and k != "share_of_absolute_movement_from_scope"},
            "truth_counts": counts,
            "truth_growth_from_scope": counts["new_all_truth"] / counts["old_all_truth"] - 1,
            "shared_false_negatives": {"old": shared_old["FN"], "new": shared_new["FN"]},
            "shared_recall_binomial_halfwidth_pp": {
                "old": 100 * wilson_halfwidth(shared_old["TPBaseline"], shared_old["truth_total"]),
                "new": 100 * wilson_halfwidth(shared_new["TPBaseline"], shared_new["truth_total"]),
            },
        }
    return row


def build():
    out = {"description": __doc__.strip().splitlines()[0],
           "framework": "Lin 2026, specification-anchored framework for version-defined qualitative properties",
           "fixed_within_sample": ["query VCF", "RTG Tools 3.12.1 and scoring policy", "reference FASTA"],
           "samples": {sample: sample_row(*pair) for sample, pair in load().items()}}
    second = json.loads((ROOT / "research" / "second_caller_results.json").read_text(encoding="utf-8"))["samples"]
    row = sample_row("3.3.2", "4.2.1", second["HG003"])
    row["caller"] = "DeepVariant 1.10.0 WGS (Google case-study output)"
    row["sanity_check_vs_published_happy"] = {
        v: {"rtg_recall": second["HG003"]["4.2.1"]["all"]["metrics"][v]["recall"], "happy_recall": HAPPY_V421_RECALL[v],
            "difference_pp": 100 * (second["HG003"]["4.2.1"]["all"]["metrics"][v]["recall"] - HAPPY_V421_RECALL[v])}
        for v in CLASSES}
    out["second_caller"] = {"HG003": row}
    # Same release pair as HG003-HG007, on HG002 (inputs frozen in research/replication_manifest_hg002.json).
    extra = json.loads((ROOT / "research" / "hg002_v332_v421_results.json").read_text(encoding="utf-8"))["samples"]
    out["hg002_v332_v421"] = sample_row("3.3.2", "4.2.1", extra["HG002"])
    return rounded(out)


def rounded(value):
    if isinstance(value, float):
        return round(value, 10)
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
            raise SystemExit(f"{OUTPUT} differs from the receipts")
        print(f"{OUTPUT.relative_to(ROOT)} matches the receipts")
        return
    OUTPUT.write_text(text, encoding="utf-8")
    data = json.loads(text)
    print(f"{'sample':7} {'class':5} {'headline':>9} {'old scope':>9} {'truth':>8} {'new scope':>9} {'scope %':>7}")
    rows = list(data["samples"].items()) + [(f"{k}-DV", v) for k, v in data["second_caller"].items()]
    for sample, row in rows:
        for variant, block in row["classes"].items():
            r = block["recall_pp"]
            print(f"{sample:7} {variant:5} {r['headline_change']:9.3f} {r['old_scope_restriction']:9.3f} "
                  f"{r['truth_change_on_shared']:8.3f} {r['new_scope_expansion']:9.3f} "
                  f"{100 * r['share_of_absolute_movement_from_scope']:6.1f}%")


if __name__ == "__main__":
    main()
