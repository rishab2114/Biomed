"""Per-record RTG outputs for HG003 (DRAGEN and DeepVariant, GIAB v3.3.2 and v4.2.1), reduced to a compact receipt.

Plan: research/PREREG_TRUTH_MECHANISM.md. Uses the prepared BEDs, reference SDF and RTG JAR from the release
pipeline (research/run_release_replication.py and research/run_second_caller.py), and only changes
`--output-mode roc-only` to `--output-mode split`.

  python3 -m research.run_truth_mechanism run     --data DIR --common DIR   # 8 vcfeval runs
  python3 -m research.run_truth_mechanism extract --data DIR                # write the committed receipt

DIR layout is the one the release pipeline leaves: DIR/HG003/HG003.vcf.gz (DRAGEN), DIR/HG003/HG003.deepvariant.vcf.gz,
the truth files under DIR/HG003/<release>/, and the prepared BEDs under DIR/work/HG003/<release>/{all,shared}.bed.
"""

import argparse
import bisect
import gzip
import json
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from biomed.benchmark import AUTOSOMES, digest, read_bed
from research.resume import done_record, finished, fingerprint, reference_fingerprint
from research.run_phase2 import JAR_PATH, JAR_SHA256, run_tool, validate_hashes

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = ROOT / "benchmarks" / "receipts" / "truth_mechanism.json.gz"
RELEASES = ("3.3.2", "4.2.1")
SCOPES = ("all", "shared")
BLOCK = 1_000_000
WINDOW = 10
EXAMPLES = 10


def manifests():
    dragen = json.loads((ROOT / "research" / "replication_manifest.json").read_text())["samples"]["HG003"]
    deepvariant = json.loads((ROOT / "research" / "replication_manifest_deepvariant.json").read_text())["samples"]["HG003"]
    return {"dragen": dragen, "deepvariant": deepvariant}


def check_inputs(data, common):
    validate_hashes(common, {JAR_PATH: JAR_SHA256})
    validate_hashes(common, json.loads((common / "sdf_sha256.json").read_text()))
    for sample in manifests().values():
        validate_hashes(data, {sample["query"]["path"]: sample["query"]["sha256"]})
        for files in sample["releases"].values():
            validate_hashes(data, {files["truth"]["path"]: files["truth"]["sha256"]})
    shared = {digest(data / "work" / "HG003" / release / "shared.bed") for release in RELEASES}
    if len(shared) != 1:
        raise ValueError("shared BEDs differ between releases")


def output_dir(data, caller, release, scope):
    return data / "mechanism" / caller / release / scope


def run_one(data, common, caller, release, scope):
    sample = manifests()[caller]
    out = output_dir(data, caller, release, scope)
    bed = data / "work" / "HG003" / release / f"{scope}.bed"
    config = fingerprint(jar=JAR_SHA256, flags=["--output-mode", "split", "--ref-overlap", "--vcf-score-field", "QUAL"],
                         reference=reference_fingerprint(common),
                         baseline=sample["releases"][release]["truth"]["sha256"], calls=sample["query"]["sha256"])
    if finished(out, bed, config):
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    command = ["java", "-Xmx3g", "-jar", str(common / JAR_PATH), "vcfeval", "--output-mode", "split",
               "--ref-overlap", "--vcf-score-field", "QUAL", "--threads", "2",
               "--baseline", str(data / sample["releases"][release]["truth"]["path"]),
               "--calls", str(data / sample["query"]["path"]),
               "--template", str(common / "reference.sdf"),
               "--bed-regions", str(bed), "--evaluation-regions", str(bed)]
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        staged = Path(temp) / scope
        run_tool([*command, "--output", str(staged)], out.parent / f"{scope}.log")
        files = {name: digest(staged / name) for name in ("tp-baseline.vcf.gz", "fn.vcf.gz")}
        (staged / "done.json").write_text(done_record(bed, config, files))
        staged.rename(out)


def variant_class(ref, alts):
    if all(len(a) == len(ref) == 1 for a in alts):
        return "snp"
    if any(len(a) != len(ref) for a in alts):
        return "indel"
    return "other"


def records(path):
    """Yield (chrom, pos, ref, alts, genotype) for autosomal records; genotype is unphased and sorted."""
    with gzip.open(path, "rt") as stream:
        for line in stream:
            if line.startswith("#"):
                continue
            fields = line.rstrip("\n").split("\t", 10)
            if fields[0] not in AUTOSOMES:
                continue
            keys = fields[8].split(":")
            sample = fields[9].split(":")
            gt = sample[keys.index("GT")] if "GT" in keys else "."
            alleles = tuple(sorted(gt.replace("|", "/").split("/")))
            yield fields[0], int(fields[1]), fields[3], tuple(fields[4].split(",")), alleles


def span(pos, ref):
    return pos, pos + len(ref) - 1


def classify(fn, other):
    """Classify one FN record against the other release's nearby truth records (preregistered rules)."""
    chrom, pos, ref, alts, gt = fn
    same_site = [r for r in other if r[1] == pos and r[2] == ref and r[3] == alts]
    if same_site:
        return "identical" if any(r[4] == gt for r in same_site) else "genotype_differs"
    return "allele_or_representation_differs" if other else "absent_in_other_release"


def nearby(truth_path, wanted, bed):
    """Return chrom -> list of truth records (start inside bed) whose start lies within any wanted window."""
    starts = {c: [w[0] for w in ws] for c, ws in wanted.items()}
    ends = {c: [w[1] for w in ws] for c, ws in wanted.items()}
    bed_ends = {c: [e for _, e in iv] for c, iv in bed.items()}
    found = defaultdict(list)
    for rec in records(truth_path):
        chrom, pos = rec[0], rec[1]
        if chrom not in wanted:
            continue
        i = bisect.bisect_right(bed_ends[chrom], pos - 1)
        if i >= len(bed[chrom]) or not bed[chrom][i][0] <= pos - 1 < bed[chrom][i][1]:
            continue
        j = bisect.bisect_right(starts[chrom], pos)
        k = j - 1
        while k >= 0 and starts[chrom][k] >= pos - 1000:
            if ends[chrom][k] >= pos:
                found[chrom].append(rec)
                break
            k -= 1
    return found


def extract(data):
    sample = manifests()["dragen"]
    shared_bed = read_bed(data / "work" / "HG003" / RELEASES[0] / "shared.bed")
    receipt = {"plan": "research/PREREG_TRUTH_MECHANISM.md", "block_bp": BLOCK, "window_bp": WINDOW,
               "sample": "HG003", "runs": {}, "mechanism": {}}
    for caller in manifests():
        receipt["runs"][caller] = {}
        fns = {}
        for release in RELEASES:
            receipt["runs"][caller][release] = {}
            for scope in SCOPES:
                out = output_dir(data, caller, release, scope)
                done = json.loads((out / "done.json").read_text())
                validate_hashes(out, done["outputs_sha256"])
                blocks = defaultdict(lambda: {"snp": [0, 0], "indel": [0, 0]})
                excluded = Counter()
                for column, name in ((0, "tp-baseline.vcf.gz"), (1, "fn.vcf.gz")):
                    for rec in records(out / name):
                        cls = variant_class(rec[2], rec[3])
                        if cls == "other":
                            excluded[name] += 1
                            continue
                        blocks[f"{rec[0]}:{rec[1] // BLOCK}"][cls][column] += 1
                        if scope == "shared" and column == 1:
                            fns.setdefault(release, []).append((*rec, cls))
                receipt["runs"][caller][release][scope] = {
                    "outputs_sha256": done["outputs_sha256"], "excluded_other_class": dict(excluded),
                    "blocks_tp_fn": dict(sorted(blocks.items()))}
        mech = {}
        for release in RELEASES:
            other = RELEASES[1 - RELEASES.index(release)]
            wanted = defaultdict(list)
            for chrom, pos, ref, _, _, _ in fns[release]:
                start, end = span(pos, ref)
                wanted[chrom].append((start - WINDOW, end + WINDOW))
            for chrom in wanted:
                wanted[chrom].sort()
            near = nearby(data / sample["releases"][other]["truth"]["path"], wanted, shared_bed)
            index = {c: sorted(rs, key=lambda r: r[1]) for c, rs in near.items()}
            counts = {"snp": Counter(), "indel": Counter()}
            examples = defaultdict(list)
            for chrom, pos, ref, alts, gt, cls in fns[release]:
                start, end = span(pos, ref)
                candidates = [r for r in index.get(chrom, []) if start - WINDOW <= r[1] <= end + WINDOW]
                label = classify((chrom, pos, ref, alts, gt), candidates)
                counts[cls][label] += 1
                key = f"{cls}:{label}"
                if len(examples[key]) < EXAMPLES:
                    examples[key].append(f"{chrom}:{pos} {ref}>{','.join(alts)} GT={'/'.join(gt)}")
            mech[release] = {"fn_by_class": {c: dict(sorted(v.items())) for c, v in counts.items()},
                             "examples": dict(sorted(examples.items()))}
        receipt["mechanism"][caller] = mech
    RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(RECEIPT, "wb", mtime=0) as stream:
        stream.write((json.dumps(receipt, sort_keys=True, indent=0) + "\n").encode())
    print(f"Wrote {RECEIPT.relative_to(ROOT)}")


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("action", choices=("run", "extract"))
    cli.add_argument("--data", type=Path, required=True)
    cli.add_argument("--common", type=Path)
    args = cli.parse_args()
    data = args.data.resolve()
    if args.action == "run":
        common = args.common.resolve()
        check_inputs(data, common)
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(run_one, data, common, c, r, s)
                    for c in manifests() for r in RELEASES for s in SCOPES]
            for job in jobs:
                job.result()
    else:
        extract(data)


if __name__ == "__main__":
    main()
