"""Apply the preregistered decision rule to model-free nanopore read support (HG002 primary, HG003 secondary).

Reads only benchmarks/receipts/read_support_{hg002,hg003}.json.gz (and, for HG003, the earlier DeepVariant-ONT
receipt to compare the two methods). Plan: research/PREREG_HG002_READ_SUPPORT.md.

  python3 -m research.evaluate_read_support [--check]
"""

import argparse
import gzip
import json
from collections import Counter
from pathlib import Path

from research.run_read_support import supported

ROOT = Path(__file__).resolve().parents[1]
RECEIPTS = {s: ROOT / "benchmarks" / "receipts" / f"read_support_{s.lower()}.json.gz" for s in ("HG002", "HG003")}
EARLIER_HG003 = ROOT / "benchmarks" / "receipts" / "orthogonal_support.json.gz"
OUTPUT = ROOT / "benchmarks" / "aggregate" / "read_support.json"
STRATA = ("difficult", "not_difficult")
LIMITED_NOT_EVALUABLE = 0.20


def decision(s_new, s_ctrl):
    """The preregistered rule, unchanged: A if s_new >= 0.9*s_ctrl, B if < 0.5*s_ctrl, else inconclusive."""
    if s_new >= 0.9 * s_ctrl:
        return "A: newly asserted SNVs have nanopore read support about as often as long-standing SNVs"
    if s_new < 0.5 * s_ctrl:
        return "B: newly asserted SNVs lack independent nanopore read support"
    return "inconclusive"


# Added 9 Dec after an audit counterexample (decision(0, 0) returns A). NOT part of the preregistered rule, so it is
# reported in a separate field. A ratio means nothing if the method fails on known variants, so the control must
# itself be well supported.
MIN_CONTROL_SUPPORT = 0.9


def guarded_decision(s_new, s_ctrl):
    if s_new is None or s_ctrl is None or s_ctrl < MIN_CONTROL_SUPPORT:
        return "inconclusive: the control's support rate is missing or below 0.9, so the method is not validated"
    return decision(s_new, s_ctrl)


def tally(rows):
    out = {s: Counter() for s in STRATA}
    for row in rows:
        out[row[5]][supported(row[6], row[7])] += 1
    return out


def rate(counts):
    evaluable = counts["supported"] + counts["not_supported"]
    return counts["supported"] / evaluable if evaluable else None


HET = {"0/1", "1/0", "0|1", "1|0"}


def allele_fractions(rows):
    """Descriptive, not preregistered: ALT read fraction at evaluable difficult-region sites, by genotype.
    Paralogous mis-mapping would pull heterozygous fractions well below 0.5."""
    out = {}
    for label, keep in (("het", lambda gt: gt in HET), ("hom_alt", lambda gt: gt in {"1/1", "1|1"})):
        af = sorted(r[7] / r[6] for r in rows if r[6] >= 10 and r[5] == "difficult" and keep(r[4]))
        if af:
            out[label] = {"sites": len(af), "median": af[len(af) // 2], "q1": af[len(af) // 4],
                          "q3": af[3 * len(af) // 4], "below_0.35": sum(a < 0.35 for a in af) / len(af)}
    return out


def genotype_consistency(rows):
    """Descriptive, not preregistered (added 9 Dec after an audit): the support rule tests ALT presence only.
    Here an evaluable site counts as genotype-consistent when its ALT fraction fits the asserted genotype:
    0.2-0.8 for heterozygous, >= 0.8 for homozygous ALT. Multiallelic sites are listed apart, because the
    receipt sums reads over the asserted ALT alleles and cannot show each allele separately."""
    het = [r for r in rows if r[6] >= 10 and r[4] in HET and "," not in r[3]]
    hom = [r for r in rows if r[6] >= 10 and r[4] in {"1/1", "1|1"} and "," not in r[3]]
    return {"het_evaluable": len(het), "het_fraction_0.2_to_0.8": sum(.2 <= r[7] / r[6] <= .8 for r in het),
            "hom_alt_evaluable": len(hom), "hom_alt_fraction_at_least_0.8": sum(r[7] / r[6] >= .8 for r in hom),
            "multiallelic_sites": [f"{r[0]}:{r[1]} {r[2]}>{r[3]} GT={r[4]} depth={r[6]} alt={r[7]}"
                                   for r in rows if "," in r[3]]}


def summarize(receipt):
    new, ctrl = receipt["newly_asserted"], receipt["long_standing_control"]
    t_new, t_ctrl = tally(new), tally(ctrl)
    pooled_new = sum(t_new.values(), Counter())
    evaluable_new = {s: t_new[s]["supported"] + t_new[s]["not_supported"] for s in STRATA}
    total_eval = sum(evaluable_new.values())
    s_new = rate(pooled_new)
    # Reweight the control to the evaluable newly asserted set's stratum mix.
    s_ctrl = sum(evaluable_new[s] / total_eval * rate(t_ctrl[s]) for s in STRATA if evaluable_new[s])
    not_evaluable = pooled_new["not_evaluable"] / len(new)
    pooled_ctrl = sum(t_ctrl.values(), Counter())
    out = {
        "sites": {"newly_asserted": len(new), "control_sample": len(ctrl)},
        "site_set_sizes": receipt["site_set_sizes"],
        "difficult_fraction_newly_asserted": sum(r[5] == "difficult" for r in new) / len(new),
        "counts": {"newly_asserted": {s: dict(t_new[s]) for s in STRATA},
                   "control_sample": {s: dict(t_ctrl[s]) for s in STRATA}},
        "not_evaluable_fraction": {"newly_asserted": not_evaluable,
                                   "control_sample": pooled_ctrl["not_evaluable"] / len(ctrl),
                                   # Read-access sanity check (added after the reconnect fault, not part of the
                                   # preregistered rule): ordinary SNVs outside difficult regions should almost all
                                   # reach depth 10 in 2023.05 ONT data.
                                   "control_by_stratum": {s: t_ctrl[s]["not_evaluable"] / sum(t_ctrl[s].values())
                                                          for s in STRATA}},
        "zero_depth_sites": {"newly_asserted": sum(r[6] == 0 for r in new),
                             "control_sample": sum(r[6] == 0 for r in ctrl)},
        "support_rate": {"newly_asserted": s_new, "control_reweighted": s_ctrl, "ratio": s_new / s_ctrl,
                         "control_by_stratum": {s: rate(t_ctrl[s]) for s in STRATA},
                         "newly_asserted_by_stratum": {s: rate(t_new[s]) for s in STRATA}},
        "median_depth": {"newly_asserted": sorted(r[6] for r in new)[len(new) // 2],
                         "control_sample": sorted(r[6] for r in ctrl)[len(ctrl) // 2]},
        "dragen_found_fraction": {"newly_asserted": sum(r[8] == "found" for r in new) / len(new),
                                  "control_sample": sum(r[8] == "found" for r in ctrl) / len(ctrl)},
        "allele_fraction_difficult": {"newly_asserted": allele_fractions(new),
                                      "control_sample": allele_fractions(ctrl)},
        "genotype_consistency": {"newly_asserted": genotype_consistency(new),
                                 "control_sample": genotype_consistency(ctrl)},
        "preregistered_decision": decision(s_new, s_ctrl),
        "decision_with_control_guard": guarded_decision(s_new, s_ctrl),
        "limited": not_evaluable > LIMITED_NOT_EVALUABLE,
        "newly_asserted_not_supported": [f"{r[0]}:{r[1]} {r[2]}>{r[3]} GT={r[4]} depth={r[6]} alt={r[7]}"
                                         for r in new if supported(r[6], r[7]) == "not_supported"],
    }
    return out


def method_agreement(hg003_rows):
    """HG003: compare model-free support with the earlier DeepVariant-ONT result on the same newly asserted SNVs."""
    with gzip.open(EARLIER_HG003, "rt") as stream:
        earlier = json.load(stream)["newly_asserted_not_supported_by_ont"]
    dv_unsupported = {line.split()[2] for line in earlier if line.startswith("snp ")}
    pileup = {f"{r[0]}:{r[1]}": supported(r[6], r[7]) for r in hg003_rows}
    both = {"dv_unsupported": len(dv_unsupported),
            "pileup_status_of_dv_unsupported": dict(Counter(pileup.get(k, "absent") for k in dv_unsupported)),
            "pileup_not_supported": sum(v == "not_supported" for v in pileup.values())}
    both["pileup_not_supported_also_dv_unsupported"] = sum(
        1 for k, v in pileup.items() if v == "not_supported" and k in dv_unsupported)
    return both


def build():
    out = {"description": __doc__.strip().splitlines()[0], "plan": "research/PREREG_HG002_READ_SUPPORT.md",
           "samples": {}}
    for sample, path in RECEIPTS.items():
        with gzip.open(path, "rt") as stream:
            receipt = json.load(stream)
        out["samples"][sample] = {"rules": receipt["rules"], "reads": receipt["reads"], **summarize(receipt)}
        if sample == "HG003":
            out["samples"][sample]["agreement_with_deepvariant_ont"] = method_agreement(receipt["newly_asserted"])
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
            raise SystemExit(f"{OUTPUT} differs from the receipts")
        print(f"{OUTPUT.relative_to(ROOT)} matches the receipts")
        return
    OUTPUT.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
