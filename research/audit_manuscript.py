"""Rebuild the tables and key sentences of the manuscript from committed results, and check that the text contains them.

  python3 -m research.audit_manuscript
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANUSCRIPT = ROOT / "manuscript" / "reference_version_note.md"
TERMS = ("headline_change", "old_scope_restriction", "truth_change_on_shared", "new_scope_expansion")


def aggregate(name):
    return json.loads((ROOT / "benchmarks" / "aggregate" / f"{name}.json").read_text(encoding="utf-8"))


def signed(value, digits=3):
    return f"{value:+.{digits}f}".replace("-", "−")


def pct(value, digits=1):
    return f"{100 * value:.{digits}f}%"


def split_cells(block):
    recall = block["recall_pp"]
    share = recall.get("share_of_absolute_movement_from_scope", block.get("scope_share"))
    return " | ".join([*(signed(recall[t]) for t in TERMS), pct(share)])


def decomposition():
    data = aggregate("reference_version_uncertainty")
    rows = {"HG002": data["hg002_v332_v421"], **{s: data["samples"][s] for s in ("HG003", "HG005", "HG007")}}
    for sample, row in rows.items():
        for key, name in (("indel", "Indel"), ("snp", "SNV")):
            yield f"| {sample} | {name} | {split_cells(row['classes'][key])} |"
    for caller, row in (("DeepVariant", data["second_caller"]["HG003"]), ("DRAGEN", rows["HG003"])):
        for key, name in (("snp", "SNV"), ("indel", "Indel")):
            yield f"| {caller} | {name} | {split_cells(row['classes'][key])} |"
    newest = data["samples"]["HG002"]["classes"]
    indel, snv = newest["indel"], newest["snp"]
    yield (f"HG002 indel recall change was {signed(indel['recall_pp']['headline_change'])} points, "
           f"{pct(indel['recall_pp']['share_of_absolute_movement_from_scope'])} of it scope "
           f"(SNV {signed(snv['recall_pp']['headline_change'])}, "
           f"{pct(snv['recall_pp']['share_of_absolute_movement_from_scope'])})")
    counts = indel["truth_counts"]
    yield f"({counts['old_all_truth']:,.0f} → {counts['new_all_truth']:,.0f})"
    old, new = (rows["HG003"]["classes"]["snp"]["shared_false_negatives"][k] for k in ("old", "new"))
    yield f"HG003 SNVs went from {old:.0f} to {new:.0f}"


def mechanism():
    data = aggregate("truth_mechanism")["callers"]
    for key, caller in (("deepvariant", "DeepVariant"), ("dragen", "DRAGEN")):
        for v, name in (("snp", "SNV"), ("indel", "Indel")):
            block = data[key][v]
            change = block["shared_fn_change"]
            by = change["by_mechanism"]
            cells = [by.get(k, 0) for k in ("identical", "genotype_differs", "allele_or_representation_differs",
                                            "absent_in_other_release")]
            text = [f"{c:+,}".replace("-", "−") if c else "0" for c in (change["change"], *cells)]
            yield f"| {caller} | {name} | " + " | ".join(text) + " |"
            shown = []
            for term in ("truth_change_on_shared", "scope_total"):
                low, high = block["bootstrap_95_interval_pp"][term]
                shown.append(f"{signed(block['terms_pp_from_roc'][term])} [{signed(low)}, {signed(high)}]")
            yield f"| {caller} | {name} | " + " | ".join(shown) + " |"


def support():
    snv = aggregate("orthogonal_support")["classes"]["snp"]
    yield f"| Sites | {snv['sites']['newly_asserted']:,} | {snv['sites']['long_standing']:,} |"
    rate = snv["support_rate"]
    for label, key, note in (("Supported by ONT (independent)", "ont", " (reweighted)"),
                             ("Supported by HiFi (not independent)", "hifi", ""), ("Found by DRAGEN", "dragen", ""),
                             ("Found by DeepVariant (short reads)", "deepvariant", "")):
        yield f"| {label} | {pct(rate[key]['newly_asserted'])} | {pct(rate[key]['long_standing_reweighted'])}{note} |"
    indel = aggregate("orthogonal_support")["classes"]["indel"]["support_rate"]
    yield (f"ONT {pct(indel['ont']['newly_asserted'])} against {pct(indel['ont']['long_standing_reweighted'])} for the control; "
           f"DRAGEN {pct(indel['dragen']['newly_asserted'])}; DeepVariant {pct(indel['deepvariant']['newly_asserted'])}")
    a, b = (aggregate("read_support")["samples"][s] for s in ("HG002", "HG003"))
    yield f"| Newly asserted | {a['sites']['newly_asserted']:,} | {b['sites']['newly_asserted']:,} |"
    yield (f"| ALT read support, newly asserted | {pct(a['support_rate']['newly_asserted'])} | "
           f"{pct(b['support_rate']['newly_asserted'])} |")
    yield f"| Ratio (threshold 0.9) | {a['support_rate']['ratio']:.3f} | {b['support_rate']['ratio']:.3f} |"
    fits = []
    for block in (a, b):
        g = block["genotype_consistency"]["newly_asserted"]
        fits.append(f"{g['het_fraction_0.2_to_0.8'] + g['hom_alt_fraction_at_least_0.8']:,} / "
                    f"{g['het_evaluable'] + g['hom_alt_evaluable']:,}")
    yield f"(descriptive) | {fits[0]} | {fits[1]} |"


def agreement(counts):
    concordant = sum(v.get("concordant", 0) for v in counts.values())
    return concordant, concordant + sum(v.get("discordant", 0) for v in counts.values())


def genotypes():
    data = aggregate("genotype_recount")
    for tech, name in (("hifi", "HiFi"), ("element", "Element")):
        cells = []
        for sample in ("HG002", "HG003"):
            block = data["results"][f"{sample}_{tech}"]
            good, total = agreement(block["counts"]["newly_asserted"])
            cells.append(f"{good:,} / {total:,}" + (f" ({pct(good / total)})" if tech == "element" else ""))
        yield f"| {name}, newly asserted | {cells[0]} | {cells[1]} |"
    placed = data["exploratory_placement"]
    yield (f"at {placed['HG002_alt_absent_in_element']['fits_elsewhere_better']} and "
           f"{placed['HG003_alt_absent_in_element']['fits_elsewhere_better']} of 300 sampled sites (difficult controls: "
           f"{placed['HG002_control_difficult']['fits_elsewhere_better']} and "
           f"{placed['HG003_control_difficult']['fits_elsewhere_better']} of 300)")
    data = aggregate("assembly_check")
    cells = ["{:,} / {:,}".format(*agreement(data["HG002"][k]["counts"]["newly_asserted"]))
             for k in ("published_chain", "minimap2")]
    yield f"| Same genotype, newly asserted | {cells[0]} | {cells[1]} |"
    new = data["HG003_descriptive"]["published_chain"]["newly_asserted"]
    low, high = new["block_bootstrap_95"]
    yield (f"{new['paternal_copy_has_alt']:,} of {new['het_sites']:,} ({pct(new['share'])}, 95% interval "
           f"{100 * low:.1f}–{pct(high)})")


def expected():
    return [*decomposition(), *mechanism(), *support(), *genotypes()]


def main():
    text = MANUSCRIPT.read_text(encoding="utf-8")
    lines = expected()
    missing = [line for line in lines if line not in text]
    for line in missing:
        print(f"NOT IN THE MANUSCRIPT: {line}")
    if missing:
        raise SystemExit(1)
    print(f"{len(lines)} table rows and sentences rebuilt from the results; all are in the manuscript")


if __name__ == "__main__":
    main()
