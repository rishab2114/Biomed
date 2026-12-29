"""Scope/truth split for many precisionFDA Truth Challenge V2 submissions. Plan: research/PREREG_MANY_CALLERS.md.

  python3 -m research.run_many_callers score --data DIR --common DIR   # needs VCFs, truth sets and the RTG setup
  python3 -m research.run_many_callers evaluate [--check]              # uses the committed receipt only

--data holds vcf/<ID>_<sample>.vcf.gz and truth/<sample>/<release>/{truth.vcf.gz,truth.vcf.gz.tbi,confident.bed}.
"""

import argparse
import csv
import gzip
import json
import statistics
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations, islice
from math import comb
from pathlib import Path

from biomed.benchmark import AUTOSOMES, digest, intersect, read_bed, read_roc
from research.evaluate_reference_version_uncertainty import CLASSES, decompose, rounded
from research.check_many_caller_refs import check_query, reference, union_mask
from research.resume import done_record, fingerprint, finished, reference_fingerprint
from research.run_phase2 import JAR_PATH, JAR_SHA256, run_tool, validate_hashes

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
    folder.mkdir(parents=True, exist_ok=True)
    beds = {r: read_bed(data / "truth" / sample / r / "confident.bed") for r in (old, new)}
    for release in (old, new):
        write_bed(beds[release], out[release, "all"])
    shared = {c: intersect(beds[old].get(c, []), beds[new].get(c, [])) for c in AUTOSOMES}
    if not any(shared.values()):
        raise ValueError("empty shared BED")
    write_bed(shared, out[old, "shared"])
    return out, union_mask(beds[old], beds[new])


def prepare_query(data, name, mask, ref):
    source, folder = data / "vcf" / f"{name}.vcf.gz", data / "ready"
    folder.mkdir(exist_ok=True)
    ready = folder / f"{name}.vcf.gz"
    record = check_query(source, mask, ref)
    populated = 0
    with gzip.open(source, "rb") as stream:
        probe = (line for line in stream if not line.startswith(b"#"))
        for line in islice(probe, 200000):
            populated += line.split(b"\t", 6)[5] != b"."
    constant = populated < 1000
    record.update(constant_qual=constant, populated_qual_in_probe=populated)
    # Rebuild from the checked source. A legacy ready/*.json cannot certify the union.
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        src = source
        if constant:
            src = Path(temp) / "constant.vcf"
            with gzip.open(source, "rb") as incoming, src.open("wb") as out:
                for line in incoming:
                    if not line.startswith(b"#"):
                        fields = line.split(b"\t", 6)
                        fields[5] = b"1"
                        line = b"\t".join(fields)
                    out.write(line)
        subprocess.run(["bcftools", "sort", "-m", "1G", "-T", str(Path(temp) / "sort"),
                        "-Oz", "-o", str(ready), str(src)], check=True)
        subprocess.run(["bcftools", "index", "-f", "-t", str(ready)], check=True)
    record["prepared_sha256"] = digest(ready)
    return ready, record


def score_one(data, common, query, sample, release, scope, bed, output, config):
    if output.exists() and not (output / "done.json").exists():
        raise ValueError(f"legacy score without input hashes: {output}. Use a fresh score directory")
    if not finished(output, bed, config):
        truth = data / "truth" / sample / release / "truth.vcf.gz"
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output.parent) as temp:
            staged = Path(temp) / scope
            run_tool(["java", "-Xmx3g", "-jar", str(common / JAR_PATH), "vcfeval", "--output-mode", "roc-only",
                      "--ref-overlap", "--vcf-score-field", "QUAL", "--roc-subset", "indel,snp", "--threads", "3",
                      "--baseline", str(truth), "--calls", str(query), "--template", str(common / "reference.sdf"),
                      "--bed-regions", str(bed), "--evaluation-regions", str(bed), "--output", str(staged)],
                     output.parent / f"{scope}.log")
            hashes = {p.name: digest(p) for p in staged.glob("*_roc.tsv.gz")}
            if any(f"{v}_roc.tsv.gz" not in hashes for v in CLASSES):
                raise ValueError("incomplete RTG results")
            (staged / "done.json").write_text(done_record(bed, config, hashes))
            staged.rename(output)
    return {v: read_roc(output / f"{v}_roc.tsv.gz") for v in CLASSES}


def score(data, common, rounds):
    if digest(common / JAR_PATH) != JAR_SHA256:
        raise SystemExit("RTG JAR checksum mismatch")
    sdf = reference_fingerprint(common)
    if not sdf:
        raise ValueError("missing reference hashes")
    validate_hashes(common, sdf)
    with reference(common) as ref:
        score_rounds(data, common, rounds, ref, sdf)


def score_rounds(data, common, rounds, ref, sdf):
    receipt = json.loads(RECEIPT.read_text()) if RECEIPT.exists() else {
        "plan": "research/PREREG_MANY_CALLERS.md", "source": "https://doi.org/10.18434/mds2-2336", "truth": {}, "rounds": {}}
    for key in rounds:
        sample, old, new, ids = ROUNDS[key]
        beds, mask = masks(data, sample, old, new)
        for release in (old, new):
            folder = data / "truth" / sample / release
            receipt["truth"][f"{sample} {release}"] = {f: digest(folder / f) for f in ("truth.vcf.gz", "confident.bed")}
        truth = {r: receipt["truth"][f"{sample} {r}"] for r in (old, new)}
        block = receipt["rounds"].setdefault(key, {})

        def run(submission):
            try:
                query, info = prepare_query(data, f"{submission}_{sample}", mask, ref)
                if info["ref_mismatches_assessed"] > MAX_REF_MISMATCH * info["records_assessed"]:
                    return submission, {**info, "excluded": "REF mismatches"}
                config = fingerprint(query=info, truth=truth, jar=JAR_SHA256, sdf=sdf, runner=digest(Path(__file__)))
                scores = {r: {s: {"metrics": score_one(data, common, query, sample, r, s, beds[r, s],
                                                       data / "scores" / key / submission / r / s, config)}
                              for s in SCOPES} for r in (old, new)}
                return submission, {**info, "scores": scores}
            except (subprocess.CalledProcessError, ValueError) as error:
                raise RuntimeError(f"failed validation or scoring: {key}/{submission}") from error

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
