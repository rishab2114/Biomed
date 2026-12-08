"""Model-free nanopore read support for SNVs newly asserted by GIAB v4.2.1 (HG002 primary, HG003 secondary).

Plan: research/PREREG_HG002_READ_SUPPORT.md. Site sets use the same rules as research/run_orthogonal_support.py.
Reads are streamed by region from the public ONT GIAB 2023.05 CRAMs; no variant-calling model is involved.

  python3 -m research.run_read_support dragen  --data DIR --common DIR --sample HG002   # RTG split run, v4.2.1 shared
  python3 -m research.run_read_support pileup  --data DIR --common DIR --sample HG002   # writes the receipt
"""

import argparse
import bisect
import gzip
import hashlib
import json
import random
import tempfile
import urllib.request
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

from biomed.benchmark import digest, read_bed
from research.run_orthogonal_support import inside
from research.run_phase2 import JAR_PATH, JAR_SHA256, run_tool, validate_hashes
from research.run_truth_mechanism import WINDOW, records, span, variant_class

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261208
CONTROL_PER_STRATUM = 3000
MIN_MAPQ, MIN_BASEQ, MIN_DEPTH, MIN_ALT_READS, MIN_ALT_FRACTION = 20, 10, 10, 3, 0.20
ONT = "https://ont-open-data.s3.amazonaws.com/giab_2023.05/analysis/"
CRAMS = {
    "HG002": [ONT + "hg002/sup/PAO83395.pass.cram", ONT + "hg002/sup/PAO89685.pass.cram"],
    "HG003": [ONT + "hg003/sup/PAO98397_289a47d8.pass.cram", ONT + "hg003/sup/PAO98397_4e702cd4.pass.cram",
              ONT + "hg003/sup/PAQ00476_291af615.pass.cram"],
}
MANIFESTS = {"HG002": "replication_manifest_hg002.json", "HG003": "replication_manifest.json"}
BASES = "ACGT"


def manifest(sample):
    return json.loads((ROOT / "research" / MANIFESTS[sample]).read_text())


def receipt_path(sample):
    return ROOT / "benchmarks" / "receipts" / f"read_support_{sample.lower()}.json.gz"


def dragen_dir(data, sample):
    return data / "mechanism" / ("dragen" if sample == "HG003" else f"dragen_{sample}") / "4.2.1" / "shared"


def dragen(data, common, sample):
    """RTG split run of DRAGEN against v4.2.1 on the shared BED (HG003 already has one from the mechanism run)."""
    out = dragen_dir(data, sample)
    if (out / "done.json").exists():
        return
    validate_hashes(common, {JAR_PATH: JAR_SHA256})
    entry = manifest(sample)["samples"][sample]
    validate_hashes(data, {entry["query"]["path"]: entry["query"]["sha256"]})
    bed = data / "work" / sample / "4.2.1" / "shared.bed"
    out.parent.mkdir(parents=True, exist_ok=True)
    command = ["java", "-Xmx3g", "-jar", str(common / JAR_PATH), "vcfeval", "--output-mode", "split",
               "--ref-overlap", "--vcf-score-field", "QUAL", "--threads", "2",
               "--baseline", str(data / entry["releases"]["4.2.1"]["truth"]["path"]),
               "--calls", str(data / entry["query"]["path"]), "--template", str(common / "reference.sdf"),
               "--bed-regions", str(bed), "--evaluation-regions", str(bed)]
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        staged = Path(temp) / "shared"
        run_tool([*command, "--output", str(staged)], out.parent / "shared.log")
        files = {f: digest(staged / f) for f in ("tp-baseline.vcf.gz", "fn.vcf.gz")}
        (staged / "done.json").write_text(json.dumps({"bed_sha256": digest(bed), "outputs_sha256": files}, indent=1))
        staged.rename(out)


def site_sets(data, sample):
    """Newly asserted and long-standing v4.2.1 SNVs on the shared BED, with stratum (preregistered rules)."""
    entry = manifest(sample)["samples"][sample]
    for release in ("3.3.2", "4.2.1"):
        validate_hashes(data, {entry["releases"][release]["truth"]["path"]: entry["releases"][release]["truth"]["sha256"]})
    shared = read_bed(data / "work" / sample / "4.2.1" / "shared.bed")
    difficult = read_bed(data / "work" / sample / "4.2.1" / "shared-difficult.bed")
    ends = {c: [e for _, e in iv] for c, iv in shared.items()}
    dends = {c: [e for _, e in iv] for c, iv in difficult.items()}
    old_starts, old_keys = defaultdict(list), set()
    for rec in records(data / entry["releases"]["3.3.2"]["truth"]["path"]):
        if inside(shared, ends, rec[0], rec[1]):
            old_starts[rec[0]].append(rec[1])
            old_keys.add(rec)
    for chrom in old_starts:
        old_starts[chrom].sort()
    new, control = [], {"difficult": [], "not_difficult": []}
    for rec in records(data / entry["releases"]["4.2.1"]["truth"]["path"]):
        chrom, pos, ref, alts, gt = rec
        if not inside(shared, ends, chrom, pos) or variant_class(ref, alts) != "snp":
            continue
        start, end = span(pos, ref)
        starts = old_starts.get(chrom, [])
        lo = bisect.bisect_left(starts, start - WINDOW)
        stratum = "difficult" if inside(difficult, dends, chrom, pos) else "not_difficult"
        if lo == len(starts) or starts[lo] > end + WINDOW:
            new.append((*rec, stratum))
        elif rec in old_keys:
            control[stratum].append((*rec, stratum))
    rng = random.Random(SEED)
    sampled = []
    for stratum in ("difficult", "not_difficult"):
        pool = sorted(control[stratum])
        sampled += rng.sample(pool, min(CONTROL_PER_STRATUM, len(pool)))
    sizes = {"newly_asserted": len(new), "long_standing": {s: len(v) for s, v in control.items()}}
    return new, sorted(sampled), sizes


_HANDLES = []
_SOURCE = {}


def _handle(url, reference):
    import pysam

    return pysam.AlignmentFile(url, "rc", index_filename=url + ".crai", reference_filename=reference)


def _open(urls, reference):
    _HANDLES.clear()
    _SOURCE.update(urls=list(urls), reference=reference)
    for url in urls:
        _HANDLES.append(_handle(url, reference))


def _keep(read):
    return not (read.is_secondary or read.is_supplementary or read.is_duplicate or read.is_qcfail) \
        and read.mapping_quality >= MIN_MAPQ


def _count(site):
    chrom, pos, ref, alts = site[:4]
    totals = [0, 0, 0, 0]
    for index in range(len(_HANDLES)):
        # A handle can go silently empty after an htslib network reconnect (seen in the first HG003 run: every
        # site after one reconnect returned depth 0). Zero coverage therefore triggers a fresh handle and a retry.
        for attempt in range(3):
            try:
                cov = _HANDLES[index].count_coverage(chrom, pos - 1, pos, quality_threshold=MIN_BASEQ,
                                                     read_callback=_keep)
                if sum(c[0] for c in cov) or attempt:
                    break
            except (OSError, ValueError):
                if attempt == 2:
                    raise
            _HANDLES[index] = _handle(_SOURCE["urls"][index], _SOURCE["reference"])
        for i in range(4):
            totals[i] += cov[i][0]
    depth = sum(totals)
    alt = sum(totals[BASES.index(a)] for a in alts if a in BASES)
    return [chrom, pos, ref, list(alts), depth, alt]


def supported(depth, alt):
    if depth < MIN_DEPTH:
        return "not_evaluable"
    return "supported" if alt >= MIN_ALT_READS and alt / depth >= MIN_ALT_FRACTION else "not_supported"


def provenance(urls):
    out = {}
    for url in urls:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as response:
            etag, size = response.headers.get("ETag", "").strip('"'), response.headers.get("Content-Length")
        with urllib.request.urlopen(url + ".crai", timeout=120) as response:
            crai = hashlib.sha256(response.read()).hexdigest()
        out[url] = {"etag": etag, "bytes": int(size), "crai_sha256": crai}
    return out


def pileup(data, common, sample, workers):
    new, control, sizes = site_sets(data, sample)
    tp = {r[:4] for r in records(dragen_dir(data, sample) / "tp-baseline.vcf.gz")}
    sites = new + control
    # Checkpoint: each site's counts are appended as they arrive, so a stopped run resumes where it left off.
    cache = data / "read_support" / f"{sample}.jsonl"
    cache.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if cache.exists():
        for line in cache.read_text().splitlines():
            if line.strip():
                c = json.loads(line)
                if c[4]:  # zero-depth entries are recounted (see the reconnect note in _count)
                    done[(c[0], c[1], c[2], tuple(c[3]))] = (c[4], c[5])
    todo = sorted({s[:4] for s in sites} - set(done))
    print(f"{sample}: {len(done)} sites cached, {len(todo)} to count", flush=True)
    if todo:
        with open(cache, "a") as out, \
                Pool(workers, initializer=_open, initargs=(CRAMS[sample], str(common / "grch38.fa"))) as pool:
            for i, c in enumerate(pool.imap_unordered(_count, todo, chunksize=8), 1):
                out.write(json.dumps(c) + "\n")
                out.flush()
                done[(c[0], c[1], c[2], tuple(c[3]))] = (c[4], c[5])
                if i % 500 == 0:
                    print(f"{sample}: {i}/{len(todo)} sites", flush=True)
    counts = [done[s[:4]] for s in sites]
    rows = []
    for site, (depth, alt) in zip(sites, counts):
        chrom, pos, ref, alts, gt, stratum = site
        rows.append([chrom, pos, ref, ",".join(alts), "/".join(gt), stratum, depth, alt,
                     "found" if site[:4] in tp else "missed"])
    split = len(new)
    receipt = {"plan": "research/PREREG_HG002_READ_SUPPORT.md", "sample": sample, "seed": SEED,
               "rules": {"min_mapq": MIN_MAPQ, "min_baseq": MIN_BASEQ, "min_depth": MIN_DEPTH,
                         "min_alt_reads": MIN_ALT_READS, "min_alt_fraction": MIN_ALT_FRACTION, "window_bp": WINDOW},
               "reads": provenance(CRAMS[sample]), "site_set_sizes": sizes,
               "columns": ["chrom", "pos", "ref", "alt", "gt", "stratum", "depth", "alt_reads", "dragen"],
               "newly_asserted": rows[:split], "long_standing_control": rows[split:]}
    with gzip.GzipFile(receipt_path(sample), "wb", mtime=0) as stream:
        stream.write((json.dumps(receipt, separators=(",", ":")) + "\n").encode())
    print(f"Wrote {receipt_path(sample).relative_to(ROOT)}: {len(new)} newly asserted, {len(control)} control sites")


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("action", choices=("dragen", "pileup"))
    cli.add_argument("--data", type=Path, required=True)
    cli.add_argument("--common", type=Path, required=True)
    cli.add_argument("--sample", choices=tuple(CRAMS), required=True)
    cli.add_argument("--workers", type=int, default=6)
    args = cli.parse_args()
    if args.action == "dragen":
        dragen(args.data.resolve(), args.common.resolve(), args.sample)
    else:
        pileup(args.data.resolve(), args.common.resolve(), args.sample, args.workers)


if __name__ == "__main__":
    main()
