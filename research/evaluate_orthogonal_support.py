"""Apply the preregistered decision rule to long-read support of variants newly asserted by GIAB v4.2.1 (HG003).

Reads only benchmarks/receipts/orthogonal_support.json.gz and the mechanism aggregate (for the stop rule).
Plan: research/PREREG_ORTHOGONAL_SUPPORT.md.

  python3 -m research.evaluate_orthogonal_support [--check]
"""

import argparse
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = ROOT / "benchmarks" / "receipts" / "orthogonal_support.json.gz"
MECHANISM = ROOT / "benchmarks" / "aggregate" / "truth_mechanism.json"
OUTPUT = ROOT / "benchmarks" / "aggregate" / "orthogonal_support.json"
STRATA = ("difficult", "not_difficult")
CALLSETS = ("dragen", "deepvariant", "ont", "hifi")
# Stop-rule exceptions, explained before any result was read: two DeepVariant false-negative deletions
# (chr3:19855745 TCCCTCAC>T, chr17:14756245 CT>C) have their VCF anchor base 1 bp outside the shared BED while the
# deleted bases overlap it. RTG evaluates them (overlap), but this plan's site sets require the start inside the BED.
EXPLAINED_BOUNDARY_RECORDS = {"deepvariant indel": 2}


def rate(cell):
    evaluated = cell["supported"] + cell["not_supported"]
    return cell["supported"] / evaluated if evaluated else None


def pooled(rows, callset):
    total = {"supported": 0, "not_supported": 0, "not_evaluated": 0}
    for row in rows:
        for k in total:
            total[k] += row[callset][k]
    return total


def decision(s_new, s_ctrl):
    """The preregistered rule, unchanged: A if s_new >= 0.9*s_ctrl, B if < 0.5*s_ctrl, else inconclusive."""
    if s_new >= 0.9 * s_ctrl:
        return "A: newly asserted SNVs are supported by ONT about as often as long-standing SNVs"
    if s_new < 0.5 * s_ctrl:
        return "B: newly asserted SNVs lack independent ONT support"
    return "inconclusive"


# Added 9 Dec after an audit counterexample (decision(0, 0) returns A). NOT part of the preregistered rule, so it is
# reported in a separate field. A ratio means nothing if the method fails on known variants, so the control must
# itself be well supported.
MIN_CONTROL_SUPPORT = 0.9


def guarded_decision(s_new, s_ctrl):
    if s_new is None or s_ctrl is None or s_ctrl < MIN_CONTROL_SUPPORT:
        return "inconclusive: the control's support rate is missing or below 0.9, so the method is not validated"
    return decision(s_new, s_ctrl)


def build():
    with gzip.open(RECEIPT, "rt") as stream:
        receipt = json.load(stream)
    mechanism = json.loads(MECHANISM.read_text())
    counts = receipt["counts"]
    out = {"description": __doc__.strip().splitlines()[0], "plan": receipt["plan"], "sample": receipt["sample"],
           "excluded": receipt["excluded"], "stop_rule": {}, "classes": {},
           "newly_asserted_not_supported_by_ont": len(receipt["newly_asserted_not_supported_by_ont"])}
    for cls in ("snp", "indel"):
        new, old = counts[cls]["newly_asserted"], counts[cls]["long_standing"]
        for caller in ("dragen", "deepvariant"):
            observed = sum(new[s][caller]["not_supported"] for s in STRATA if s in new)
            expected = mechanism["callers"][caller][cls]["shared_fn_by_mechanism"]["4.2.1"].get("absent_in_other_release", 0)
            out["stop_rule"][f"{caller} {cls}"] = {"newly_asserted_fn": observed, "mechanism_absent_fn": expected}
            if observed + EXPLAINED_BOUNDARY_RECORDS.get(f"{caller} {cls}", 0) != expected:
                raise SystemExit(f"stop rule: {caller} {cls}: {observed} newly asserted FN, mechanism says {expected}")
        n_new = sum(new[s]["sites"] for s in STRATA if s in new)
        n_old = sum(old[s]["sites"] for s in STRATA if s in old)
        weights = {s: new[s]["sites"] / n_new if s in new else 0.0 for s in STRATA}
        block = {
            "sites": {"newly_asserted": n_new, "long_standing": n_old},
            "difficult_fraction": {"newly_asserted": new.get("difficult", {"sites": 0})["sites"] / n_new,
                                   "long_standing": old.get("difficult", {"sites": 0})["sites"] / n_old},
            "support_rate": {},
        }
        for callset in CALLSETS:
            by = {}
            for s in STRATA:
                by[s] = {"newly_asserted": rate(new[s][callset]) if s in new else None,
                         "long_standing": rate(old[s][callset]) if s in old else None,
                         "newly_asserted_counts": new[s][callset] if s in new else None}
            s_new = rate(pooled([new[s] for s in STRATA if s in new], callset))
            s_ctrl = sum(weights[s] * by[s]["long_standing"] for s in STRATA if weights[s])
            block["support_rate"][callset] = {"newly_asserted": s_new, "long_standing_reweighted": s_ctrl,
                                              "ratio": s_new / s_ctrl if s_ctrl else None, "by_stratum": by}
        if cls == "snp":
            r = block["support_rate"]["ont"]
            block["preregistered_decision_ont"] = decision(r["newly_asserted"], r["long_standing_reweighted"])
            block["decision_ont_with_control_guard"] = guarded_decision(r["newly_asserted"], r["long_standing_reweighted"])
        out["classes"][cls] = block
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
    print(text)


if __name__ == "__main__":
    main()
