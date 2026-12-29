"""Scope/truth split for many precisionFDA Truth Challenge V2 submissions. Plan: research/PREREG_MANY_CALLERS.md.

  python3 -m research.run_many_callers score --data DIR --common DIR   # needs VCFs, truth sets and the RTG setup
  python3 -m research.run_many_callers evaluate [--check]              # uses the committed receipt only

--data holds vcf/<ID>_<sample>.vcf.gz and truth/<sample>/<release>/{truth.vcf.gz,truth.vcf.gz.tbi,confident.bed}.
"""

import argparse
import csv
import json
import statistics
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from math import comb
from pathlib import Path

from biomed.benchmark import AUTOSOMES, digest, intersect, read_bed, read_roc
from research.evaluate_reference_version_uncertainty import CLASSES, decompose, rounded
from research.run_phase2 import JAR_PATH, JAR_SHA256, run_tool

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = ROOT / "benchmarks" / "receipts" / "many_callers.json"
OUTPUT = ROOT / "benchmarks" / "aggregate" / "many_callers.json"
TECHNOLOGY = {
    "illumina": "TZMTX S7K7S R9CXN ISKOS H9OJ3 4HL0B KFA0T W607K 60Z59 PGXA4 KXBR8 SEX9X".split(),
    "pacbio": "7NJ5C KPXT2 TG5TE YJN61 9DGOR Y8QR8 EIUT6".split(),
    "nanopore": "RU88N XV7ZN".split(),
    "combined": "CN36L K4GT3 YGOTK JBBK0 13678 W91C1 23O09".split(),
}
CLASS_OF = {i: t for t, ids in TECHNOLOGY.items() for i in ids}
SUBSET = "S7K7S 4HL0B W607K KPXT2 EIUT6 RU88N XV7ZN JBBK0".split()
ROUNDS = {"A": ("HG003", "3.3.2", "4.2.1", list(CLASS_OF)),
          "B": ("HG004", "3.3.2", "4.2.1", SUBSET),
          "C": ("HG002", "4.2.1", "5.0q", SUBSET)}
SCOPES = ("all", "shared")
MAX_REF_MISMATCH = 1e-4


def write_bed(regions, path):
    with path.open("w") as stream:
        for chrom in AUTOSOMES:
            for start, end in regions.get(chrom, []):
                stream.write(f"{chrom}\t{start}\t{end}\n")


def masks(data, sample, old, new):
    """{(release, scope): bed}. Shared is the intersection of both releases' autosomal regions."""
    folder = data / "masks" / f"{sample}_{old}_{new}"
    out = {(r, s): folder / (f"{r}.bed" if s == "all" else "shared.bed") for r in (old, new) for s in SCOPES}
    if not all(p.exists() for p in out.values()):
        folder.mkdir(parents=True, exist_ok=True)
        beds = {r: read_bed(data / "truth" / sample / r / "confident.bed") for r in (old, new)}
        for release in (old, new):
            write_bed(beds[release], out[release, "all"])
        write_bed({c: intersect(beds[old].get(c, []), beds[new].get(c, [])) for c in AUTOSOMES}, out[old, "shared"])
    return out


def prepare_query(data, common, name, bed):
    """Sort-check and index the callset; count REF mismatches in the assessed regions. Submitted calls are not changed."""
    source, folder = data / "vcf" / f"{name}.vcf.gz", data / "ready"
    folder.mkdir(exist_ok=True)
    ready, info = folder / f"{name}.vcf.gz", folder / f"{name}.json"
    if info.exists():
        return ready, json.loads(info.read_text())
    # Autosomes in reference order; the constant QUAL is only used when the submission has none (see the plan).
    probe = subprocess.run(["bash", "-c", f"zcat '{source}' 2>/dev/null | grep -v '^#' | head -200000 | awk '$6!=\".\"' | wc -l"],
                           capture_output=True, text=True, check=True)
    constant = int(probe.stdout) < 1000
    edit = "BEGIN{FS=OFS=\"\\t\"} /^#/{print;next} " + ("{$6=\"1\"} " if constant else "") + "{print}"
    subprocess.run(["bash", "-o", "pipefail", "-c",
                    f"zcat '{source}' | awk '{edit}' | bcftools view -Ou --no-version - 2>/dev/null "
                    f"| bcftools sort -m 1G -T '{folder}/{name}.tmp' -Oz -o '{ready}' - 2>/dev/null "
                    f"&& bcftools index -f -t '{ready}'"], check=True)
    check = subprocess.run(["bash", "-o", "pipefail", "-c",
                            f"bcftools view -Ou -T '{bed}' '{ready}' 2>/dev/null "
                            f"| bcftools norm -c w -f '{common}/grch38.fa' -Ou - 2>&1 >/dev/null | grep -c REF_MISMATCH || true"],
                           capture_output=True, text=True, check=True)
    total = subprocess.run(["bash", "-c", f"bcftools view -H -T '{bed}' '{ready}' 2>/dev/null | wc -l"],
                           capture_output=True, text=True, check=True)
    record = {"sha256": digest(source), "constant_qual": constant, "records_assessed": int(total.stdout),
              "ref_mismatches_assessed": int(check.stdout)}
    info.write_text(json.dumps(record))
    return ready, record


def score_one(data, common, query, sample, release, scope, bed, output):
    if not output.exists():
        truth = data / "truth" / sample / release / "truth.vcf.gz"
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output.parent) as temp:
            staged = Path(temp) / scope
            run_tool(["java", "-Xmx3g", "-jar", str(common / JAR_PATH), "vcfeval", "--output-mode", "roc-only",
                      "--ref-overlap", "--vcf-score-field", "QUAL", "--roc-subset", "indel,snp", "--threads", "3",
                      "--baseline", str(truth), "--calls", str(query), "--template", str(common / "reference.sdf"),
                      "--bed-regions", str(bed), "--evaluation-regions", str(bed), "--output", str(staged)],
                     output.parent / f"{scope}.log")
            staged.rename(output)
    return {v: read_roc(output / f"{v}_roc.tsv.gz") for v in CLASSES}


def score(data, common, rounds):
    if digest(common / JAR_PATH) != JAR_SHA256:
        raise SystemExit("RTG JAR checksum mismatch")
    receipt = json.loads(RECEIPT.read_text()) if RECEIPT.exists() else {
        "plan": "research/PREREG_MANY_CALLERS.md", "source": "https://doi.org/10.18434/mds2-2336", "truth": {}, "rounds": {}}
    for key in rounds:
        sample, old, new, ids = ROUNDS[key]
        beds = masks(data, sample, old, new)
        for release in (old, new):
            folder = data / "truth" / sample / release
            receipt["truth"][f"{sample} {release}"] = {f: digest(folder / f) for f in ("truth.vcf.gz", "confident.bed")}
        union = data / "masks" / f"{sample}_{old}_{new}" / f"{new}.bed"
        block = receipt["rounds"].setdefault(key, {})

        def run(submission):
            try:
                query, info = prepare_query(data, common, f"{submission}_{sample}", union)
                if info["ref_mismatches_assessed"] > MAX_REF_MISMATCH * info["records_assessed"]:
                    return submission, {**info, "excluded": "REF mismatches"}
                scores = {r: {s: {"metrics": score_one(data, common, query, sample, r, s, beds[r, s],
                                                       data / "scores" / key / submission / r / s)}
                              for s in SCOPES} for r in (old, new)}
                return submission, {**info, "scores": scores}
            except (subprocess.CalledProcessError, ValueError) as error:
                return submission, {"excluded": f"{type(error).__name__}: {str(error)[:300]}"}

        with ThreadPoolExecutor(2) as pool:
            for submission, row in pool.map(run, ids):
                block[submission] = row
                RECEIPT.write_text(json.dumps(receipt, indent=1, sort_keys=True) + "\n")
                print(key, submission, "excluded" if "excluded" in row else "ok", flush=True)


def exact_rank_sum(low, high):
    """One-sided exact p for `low` having smaller values than `high`, from all assignments (midranks for ties)."""
    values = [*low, *high]
    ranks = [sum(w < v for w in values) + (sum(w == v for w in values) + 1) / 2 for v in values]
    observed = sum(ranks[:len(low)])
    hits = sum(sum(c) <= observed + 1e-9 for c in combinations(ranks, len(low)))
    return hits / comb(len(values), len(low))


def published_recall():
    path = ROOT / "research" / "many_callers_published_recall.csv"
    with path.open() as stream:
        return {(r["submission"], r["sample"], r["class"]): float(r["recall"]) for r in csv.DictReader(stream)}


def build():
    receipt = json.loads(RECEIPT.read_text())
    published = published_recall()
    out = {"description": __doc__.strip().splitlines()[0], "plan": receipt["plan"], "rounds": {}}
    for key, block in receipt["rounds"].items():
        sample, old, new, ids = ROUNDS[key]
        rows = {i: block[i] for i in ids if "scores" in block.get(i, {})}
        result = {"sample": sample, "old": old, "new": new, "planned": len(ids), "scored": len(rows),
                  "excluded": {i: block[i]["excluded"] for i in ids if "excluded" in block.get(i, {})},
                  "constant_qual": [i for i in rows if rows[i]["constant_qual"]], "callsets": {}, "classes": {}}
        for i, row in rows.items():
            entry = {"technology": CLASS_OF[i]}
            for v in CLASSES:
                a, b = row["scores"][old], row["scores"][new]
                recall, precision = decompose(a, b, v, "recall"), decompose(a, b, v, "precision")
                entry[v] = {"recall_pp": {k: 100 * recall[k] for k in ("headline_change", "old_scope_restriction",
                                          "truth_change_on_shared", "new_scope_expansion", "scope_total")},
                            "scope_share": recall["share_of_absolute_movement_from_scope"],
                            "precision_truth_pp": 100 * precision["truth_change_on_shared"],
                            "recall_new_all": recall["new_all"]}
                if new == "4.2.1" and (i, sample, v) in published:
                    entry[v]["minus_published_happy_pp"] = 100 * (recall["new_all"] - published[i, sample, v])
            result["callsets"][i] = entry
        for v in CLASSES:
            cells = {i: e[v] for i, e in result["callsets"].items()}
            truth = {i: c["recall_pp"]["truth_change_on_shared"] for i, c in cells.items()}
            shares = [c["scope_share"] for c in cells.values()]
            gaps = [c["minus_published_happy_pp"] for c in cells.values() if "minus_published_happy_pp" in c]
            result["classes"][v] = {
                "scope_dominates": f"{sum(abs(c['recall_pp']['scope_total']) > abs(truth[i]) for i, c in cells.items())}/{len(cells)}",
                "truth_term_negative": f"{sum(t < 0 for t in truth.values())}/{len(cells)}",
                "headline_negative": f"{sum(c['recall_pp']['headline_change'] < 0 for c in cells.values())}/{len(cells)}",
                "scope_share_median_min_max": [statistics.median(shares), min(shares), max(shares)],
                "by_technology_median": {t: {
                    "n": sum(i in truth for i in members),
                    "truth_term_pp": statistics.median([truth[i] for i in members if i in truth]),
                    "precision_truth_pp": statistics.median([cells[i]["precision_truth_pp"] for i in members if i in cells]),
                    "scope_share": statistics.median([cells[i]["scope_share"] for i in members if i in cells])}
                    for t, members in TECHNOLOGY.items() if any(i in truth for i in members)},
                "max_abs_gap_to_published_happy_pp": max(map(abs, gaps)) if gaps else None,
                "median_abs_gap_to_published_happy_pp": statistics.median(map(abs, gaps)) if gaps else None}
        out["rounds"][key] = result
    if "A" in out["rounds"]:
        sets = out["rounds"]["A"]["callsets"]
        term = {i: e["snp"]["recall_pp"]["truth_change_on_shared"] for i, e in sets.items()}
        short = [term[i] for i in TECHNOLOGY["illumina"] if i in term]
        long = [term[i] for i in TECHNOLOGY["pacbio"] + TECHNOLOGY["nanopore"] if i in term]
        out["technology_test_snv_truth_term"] = {"illumina_n": len(short), "long_read_only_n": len(long),
                                                "one_sided_exact_rank_sum_p": exact_rank_sum(short, long)}

        def share(text):
            top, bottom = map(int, text.split("/"))
            return top / bottom
        a = out["rounds"]["A"]["classes"]
        out["verdicts"] = {
            "1_scope_dominates_round_a": all(share(a[v]["scope_dominates"]) >= .9 for v in CLASSES),
            "2_technology": out["technology_test_snv_truth_term"]["one_sided_exact_rank_sum_p"] < .05,
            "3_truth_negative_round_a": {v: share(a[v]["truth_term_negative"]) >= .9 for v in CLASSES},
            **{f"{n}_scope_dominates_round_{k.lower()}": all(int(out["rounds"][k]["classes"][v]["scope_dominates"].split("/")[0]) >= 7
                                                            for v in CLASSES)
               for n, k in ((4, "B"), (5, "C")) if k in out["rounds"]}}
    return rounded(out)


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("action", choices=("score", "evaluate"))
    cli.add_argument("--data", type=Path)
    cli.add_argument("--common", type=Path)
    cli.add_argument("--rounds", default="ABC")
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.action == "score":
        score(args.data.resolve(), args.common.resolve(), args.rounds)
        return
    text = json.dumps(build(), indent=1, sort_keys=True) + "\n"
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != text:
            raise SystemExit(f"{OUTPUT} differs from the committed receipt")
        print(f"{OUTPUT.relative_to(ROOT)} matches")
        return
    OUTPUT.write_text(text, encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
