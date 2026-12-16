"""Long-read support and stratification of variants newly asserted by GIAB v4.2.1 for HG003.

Plan: research/PREREG_ORTHOGONAL_SUPPORT.md. Builds on research/run_truth_mechanism.py (same data layout, RTG
settings, BEDs and record parser) and adds two RTG runs: v4.2.1 truth against DeepVariant ONT R10.4 and PacBio HiFi
callsets on the shared BED.

  python3 -m research.run_orthogonal_support run     --data DIR --common DIR
  python3 -m research.run_orthogonal_support extract --data DIR
"""

import argparse
import bisect
import gzip
import json
import tempfile
from collections import defaultdict
from pathlib import Path

from biomed.benchmark import digest, read_bed
from research.resume import done_record, finished, fingerprint, reference_fingerprint
from research.run_phase2 import JAR_PATH, JAR_SHA256, run_tool, validate_hashes
from research.run_truth_mechanism import WINDOW, manifests, output_dir, records, span, variant_class

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = ROOT / "benchmarks" / "receipts" / "orthogonal_support.json.gz"
BASE = "https://storage.googleapis.com/deepvariant/case-study-outputs/1.10.0/"
LONG_READS = {
    "ont": {"path": "HG003/longread/ont-r104_HG003.deepvariant.vcf.gz", "url": BASE + "ont-r104/ont-r104_HG003.deepvariant.vcf.gz",
            "md5": "f568df38b7c2c3dcb768f214363288ae",
            "sha256": "e92fc8984346278ef861f1f5fb9e6f732f83b697fb928fdfb24e2b4d58472e25"},
    "hifi": {"path": "HG003/longread/pacbio_HG003.deepvariant.vcf.gz", "url": BASE + "pacbio/pacbio_HG003.deepvariant.vcf.gz",
             "md5": "430f9184356cb67ff423531f78820567",
             "sha256": "a1a6ea7f117fc74c216efd1768530ab07725886eb5c6c904c1795b9eda8351e0"},
}
CALLSETS = ("dragen", "deepvariant", "ont", "hifi")


def run(data, common):
    validate_hashes(common, {JAR_PATH: JAR_SHA256})
    validate_hashes(common, json.loads((common / "sdf_sha256.json").read_text()))
    truth = data / manifests()["dragen"]["releases"]["4.2.1"]["truth"]["path"]
    bed = data / "work" / "HG003" / "4.2.1" / "shared.bed"
    for name, item in LONG_READS.items():
        validate_hashes(data, {item["path"]: item["sha256"]})
        out = output_dir(data, name, "4.2.1", "shared")
        config = fingerprint(jar=JAR_SHA256, flags=["--output-mode", "split", "--ref-overlap", "--vcf-score-field", "QUAL"],
                         reference=reference_fingerprint(common),
                             baseline=manifests()["dragen"]["releases"]["4.2.1"]["truth"]["sha256"], calls=item["sha256"])
        if finished(out, bed, config):
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        command = ["java", "-Xmx6g", "-jar", str(common / JAR_PATH), "vcfeval", "--output-mode", "split",
                   "--ref-overlap", "--vcf-score-field", "QUAL", "--threads", "4",
                   "--baseline", str(truth), "--calls", str(data / item["path"]),
                   "--template", str(common / "reference.sdf"),
                   "--bed-regions", str(bed), "--evaluation-regions", str(bed)]
        with tempfile.TemporaryDirectory(dir=out.parent) as temp:
            staged = Path(temp) / "shared"
            run_tool([*command, "--output", str(staged)], out.parent / "shared.log")
            files = {f: digest(staged / f) for f in ("tp-baseline.vcf.gz", "fn.vcf.gz")}
            (staged / "done.json").write_text(done_record(bed, config, files))
            staged.rename(out)


def inside(regions, ends, chrom, pos):
    """True when 1-based pos lies in the half-open 0-based BED intervals."""
    if chrom not in regions:
        return False
    i = bisect.bisect_right(ends[chrom], pos - 1)
    return i < len(regions[chrom]) and regions[chrom][i][0] <= pos - 1


def status_sets(data, callset):
    out = output_dir(data, callset, "4.2.1", "shared")
    done = json.loads((out / "done.json").read_text())
    validate_hashes(out, done["outputs_sha256"])
    tp = {r[:4] for r in records(out / "tp-baseline.vcf.gz")}
    fn = {r[:4] for r in records(out / "fn.vcf.gz")}
    return tp, fn


def extract(data):
    sample = manifests()["dragen"]
    shared = read_bed(data / "work" / "HG003" / "4.2.1" / "shared.bed")
    difficult = read_bed(data / "work" / "HG003" / "4.2.1" / "shared-difficult.bed")
    ends = {c: [e for _, e in iv] for c, iv in shared.items()}
    dends = {c: [e for _, e in iv] for c, iv in difficult.items()}

    old_starts, old_keys = defaultdict(list), set()
    for chrom, pos, ref, alts, gt in records(data / sample["releases"]["3.3.2"]["truth"]["path"]):
        if inside(shared, ends, chrom, pos):
            old_starts[chrom].append(pos)
            old_keys.add((chrom, pos, ref, alts, gt))
    for chrom in old_starts:
        old_starts[chrom].sort()

    status = {name: status_sets(data, name) for name in CALLSETS}
    counts = {}
    excluded = defaultdict(int)
    unsupported = []
    for rec in records(data / sample["releases"]["4.2.1"]["truth"]["path"]):
        chrom, pos, ref, alts, gt = rec
        if not inside(shared, ends, chrom, pos):
            continue
        cls = variant_class(ref, alts)
        if cls == "other":
            excluded["other_class"] += 1
            continue
        start, end = span(pos, ref)
        starts = old_starts.get(chrom, [])
        lo = bisect.bisect_left(starts, start - WINDOW)
        if lo == len(starts) or starts[lo] > end + WINDOW:
            site_set = "newly_asserted"
        elif rec in old_keys:
            site_set = "long_standing"
        else:
            excluded["changed_record"] += 1
            continue
        stratum = "difficult" if inside(difficult, dends, chrom, pos) else "not_difficult"
        key = rec[:4]
        row = counts.setdefault(cls, {}).setdefault(site_set, {}).setdefault(stratum, {"sites": 0})
        row["sites"] += 1
        flags = {}
        for name in CALLSETS:
            tp, fn = status[name]
            state = "supported" if key in tp else "not_supported" if key in fn else "not_evaluated"
            row.setdefault(name, {"supported": 0, "not_supported": 0, "not_evaluated": 0})[state] += 1
            flags[name] = state
        if site_set == "newly_asserted" and flags["ont"] != "supported":
            unsupported.append(f"{cls} {stratum} {chrom}:{pos} {ref}>{','.join(alts)} GT={'/'.join(gt)} "
                               + " ".join(f"{n}={flags[n]}" for n in CALLSETS))
    receipt = {"plan": "research/PREREG_ORTHOGONAL_SUPPORT.md", "window_bp": WINDOW, "sample": "HG003",
               "long_read_inputs": LONG_READS, "excluded": dict(excluded), "counts": counts,
               "newly_asserted_not_supported_by_ont": unsupported}
    with gzip.GzipFile(RECEIPT, "wb", mtime=0) as stream:
        stream.write((json.dumps(receipt, sort_keys=True, indent=0) + "\n").encode())
    print(f"Wrote {RECEIPT.relative_to(ROOT)}")


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("action", choices=("run", "extract"))
    cli.add_argument("--data", type=Path, required=True)
    cli.add_argument("--common", type=Path)
    args = cli.parse_args()
    if args.action == "run":
        run(args.data.resolve(), args.common.resolve())
    else:
        extract(args.data.resolve())


if __name__ == "__main__":
    main()
