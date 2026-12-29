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
           f"with a scope share of {pct(indel['recall_pp']['share_of_absolute_movement_from_scope'])} "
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
    for label, key, note in (("ONT calls (model-dependent)", "ont", " (reweighted)"),
                             ("HiFi calls (shared platform)", "hifi", ""), ("Found by DRAGEN", "dragen", ""),
                             ("Found by DeepVariant (short reads)", "deepvariant", "")):
        yield f"| {label} | {pct(rate[key]['newly_asserted'])} | {pct(rate[key]['long_standing_reweighted'])}{note} |"
    indel = aggregate("orthogonal_support")["classes"]["indel"]["support_rate"]
    yield (f"ONT {pct(indel['ont']['newly_asserted'])} against {pct(indel['ont']['long_standing_reweighted'])} for the control, "
           f"DRAGEN {pct(indel['dragen']['newly_asserted'])} and DeepVariant {pct(indel['deepvariant']['newly_asserted'])}")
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


def many_callers():
    data = aggregate("many_callers")
    a, b, c = (data["rounds"][k] for k in "ABC")
    p = data["technology_test_snv_truth_term"]["one_sided_exact_rank_sum_p"]
    for text, block, key in (("| 1. Scope outweighs truth in ≥ 90% (HG003, 28 submissions) |", a, "scope_dominates"),
                             ("| 3. Truth term negative in ≥ 90% (HG003, 28 submissions) |", a, "truth_term_negative"),
                             ("| 4. Scope outweighs truth in ≥ 7 of 8 (HG004) |", b, "scope_dominates"),
                             ("| 5. Scope outweighs truth in ≥ 7 of 8 (HG002, v4.2.1 → v5.0q) |", c, "scope_dominates")):
        yield f"{text} {block['classes']['snp'][key]} | {block['classes']['indel'][key]} |"
    yield f"| p = {p:.4f} |"
    snv, indel = (a["classes"][v]["by_technology_median"] for v in ("snp", "indel"))
    for key, name in (("illumina", "Illumina"), ("pacbio", "PacBio HiFi"), ("nanopore", "Nanopore"), ("combined", "Combined")):
        yield (f"| {name} | {snv[key]['n']} | {signed(snv[key]['truth_term_pp'])} | {signed(snv[key]['precision_truth_pp'])} | "
               f"{signed(indel[key]['truth_term_pp'])} | {pct(snv[key]['scope_share'])} |")
    shares = [pct(a["classes"][v]["scope_share_median_min_max"][0]) for v in ("snp", "indel")]
    yield f"the median scope share was {shares[0]} (SNV) and {shares[1]} (indel)"
    odd = a["callsets"]["H9OJ3"]["snp"]["recall_pp"]
    yield (f"two scope terms of {signed(odd['old_scope_restriction'])} and {signed(odd['new_scope_expansion'])} points almost cancel, "
           f"leaving {signed(odd['scope_total'])} against a truth term of {signed(odd['truth_change_on_shared'])}")
    for key in ("TG5TE", "KPXT2", "W607K"):
        yield f"({signed(a['callsets'][key]['snp']['recall_pp']['truth_change_on_shared'])})"
    if not all(e[v]["recall_pp"]["truth_change_on_shared"] < 0 for e in a["callsets"].values() if e["technology"] == "illumina"
               for v in ("snp", "indel")):
        raise SystemExit("not every Illumina submission has a negative truth term")
    yield "All 12 Illumina submissions had a negative truth term for both classes"
    falls = [sorted(-e[v]["recall_pp"]["headline_change"] for e in c["callsets"].values()) for v in ("snp", "indel")]
    yield f"SNV recall fell by {falls[0][0]:.2f}–{falls[0][-1]:.2f} points and indel recall by {falls[1][0]:.1f}–{falls[1][-1]:.1f} points"
    snv, indel = (a["classes"][v] for v in ("snp", "indel"))
    yield (f"by a median of {snv['median_abs_gap_to_published_happy_pp']:.3f} (SNV) and "
           f"{indel['median_abs_gap_to_published_happy_pp']:.3f} points (indel). The largest gaps are "
           f"{snv['max_abs_gap_to_published_happy_pp']:.3f} and {indel['max_abs_gap_to_published_happy_pp']:.2f} points")
    snv = b["classes"]["snp"]["by_technology_median"]
    yield (f"{signed(snv['illumina']['truth_term_pp'])} for the 3 Illumina submissions and "
           f"{signed(snv['nanopore']['truth_term_pp'])} for the 2 nanopore ones")
    first = aggregate("reference_version_uncertainty")
    rows = [first["hg002_v332_v421"], *(first["samples"][s] for s in ("HG003", "HG005", "HG007")), first["second_caller"]["HG003"]]
    wins = [sum(abs(row["classes"][v]["recall_pp"]["old_scope_restriction"] + row["classes"][v]["recall_pp"]["new_scope_expansion"])
                > abs(row["classes"][v]["recall_pp"]["truth_change_on_shared"]) for row in rows)
            + sum(int(x["classes"][v]["scope_dominates"].split("/")[0]) for x in (a, b)) for v in ("snp", "indel")]
    total = len(rows) + a["scored"] + b["scored"]
    yield f"Scope outweighed truth in {wins[0]} of {total} callsets for SNVs and {wins[1]} of {total} for indels"


def hansen():
    data = aggregate("hansen_table_s8")
    inside = data["by_in_segdup_label"]["NO"]
    if inside["rows"] != inside["in_giab_segdups"] or data["by_in_segdup_label"]["YES"]["in_giab_segdups"]:
        raise SystemExit("the Table S8 labels are not simply inverted")
    if data["our_newly_asserted_snvs_listed_in_table_s8"]:
        raise SystemExit("a newly asserted SNV is listed in Table S8")
    yield (f"only {inside['in_both_v3.3.2_and_v4.2.1_beds']} of the {inside['rows']:,} lie on coordinates both releases assess, "
           f"{data['our_newly_asserted_snvs_in_giab_segdups']} of our {data['our_newly_asserted_snvs']:,} HG002 SNVs")


def revision():
    from statistics import median
    from research.plot_scope_share import primary
    a, b = primary().values()
    both = sum(a[key] > .5 and b[key] > .5 for key in a)
    yield f"{both} of {len(a)} for both classes together"
    yield f"median scope shares were {pct(median(a.values()))} for SNVs and {pct(median(b.values()))} for indels"
    results = aggregate("genotype_recount")["results"]
    for tech, label, digits in [("hifi", "HiFi", 2), ("element", "Element", 1)]:
        cells = []
        for sample in ("HG002", "HG003"):
            job = results[f"{sample}_{tech}"]
            counts = job["counts"]["newly_asserted"]
            missing = sum(s.get("no_call", 0) for s in counts.values())
            total = missing + agreement(counts)[1]
            if job["limited"] != (missing / total > .20):
                raise ValueError("inconsistent missingness decision")
            cells.append(f"{missing:,} / {total:,} ({pct(missing / total, digits)})")
        yield f"| {label} no-calls | {cells[0]} | {cells[1]} |"
    if results["HG002_element"]["limited"]:
        yield "The HG002 Element result was limited"
    classes = aggregate("orthogonal_support")["classes"]
    def count(v, key):
        rates = classes[v]["support_rate"]["ont"]["by_stratum"]
        return sum(r["newly_asserted_counts"].get(key, 0) for r in rates.values())
    yield (f"{count('snp', 'not_supported')} unmatched SNVs, {count('indel', 'not_supported')} unmatched indels "
           f"and {count('indel', 'not_evaluated')} unevaluated indels")


def expected():
    return [*decomposition(), *mechanism(), *support(), *genotypes(), *many_callers(), *hansen(), *revision()]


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
