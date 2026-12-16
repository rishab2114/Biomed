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
from research.resume import checkpoint_guard, done_record, finished, fingerprint, reference_fingerprint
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
    entry = manifest(sample)["samples"][sample]
    bed = data / "work" / sample / "4.2.1" / "shared.bed"
    config = fingerprint(jar=JAR_SHA256, flags=["--output-mode", "split", "--ref-overlap", "--vcf-score-field", "QUAL"],
                         reference=reference_fingerprint(common),
                         baseline=entry["releases"]["4.2.1"]["truth"]["sha256"], calls=entry["query"]["sha256"])
    if finished(out, bed, config):
        return
    validate_hashes(common, {JAR_PATH: JAR_SHA256})
    validate_hashes(data, {entry["query"]["path"]: entry["query"]["sha256"]})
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
        (staged / "done.json").write_text(done_record(bed, config, files))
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


def _handle_coverage(index, chrom, pos):
    """ACGT counts at one site from one CRAM; a zero answer gets fresh handles and up to 3 more tries."""
    import time

    for attempt in range(4):
        try:
            cov = _HANDLES[index].count_coverage(chrom, pos - 1, pos, quality_threshold=MIN_BASEQ, read_callback=_keep)
            counts = [c[0] for c in cov]
            if sum(counts):
                return counts
        except (OSError, ValueError):
            if attempt == 3:
                raise
        time.sleep(2 * attempt)
        _HANDLES[index] = _handle(_SOURCE["urls"][index], _SOURCE["reference"])
    return [0, 0, 0, 0]


def _count(site):
    """Per-CRAM ACGT counts. An htslib network reconnect can leave a handle (and its replacement) silently
    returning no reads; the 8 Dec audit found such per-CRAM dropouts in HG003. Any per-CRAM zero is therefore
    re-verified later in a fresh process (see verify_zeros) before it is accepted."""
    chrom, pos, ref, alts = site[:4]
    per = [_handle_coverage(i, chrom, pos) for i in range(len(_HANDLES))]
    return [chrom, pos, ref, list(alts), per]


def totals(per, alts):
    counts = [sum(c[i] for c in per) for i in range(4)]
    return sum(counts), sum(counts[BASES.index(a)] for a in alts if a in BASES)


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


def _verify_zeros(sites, urls, reference):
    """Recount sites with any per-CRAM zero in a brand-new worker process (new htslib state)."""
    with Pool(1, initializer=_open, initargs=(urls, reference)) as pool:
        return pool.map(_count, sites, chunksize=1)


def pileup(data, common, sample, workers):
    new, control, sizes = site_sets(data, sample)
    tp = {r[:4] for r in records(dragen_dir(data, sample) / "tp-baseline.vcf.gz")}
    sites = new + control
    reference = str(common / "grch38.fa")
    # Checkpoint with per-CRAM counts, so a stopped run resumes and per-CRAM dropouts stay visible.
    cache = data / "read_support" / f"{sample}.per_cram.jsonl"
    cache.parent.mkdir(parents=True, exist_ok=True)
    checkpoint_guard(cache, {"crams": CRAMS[sample], "min_mapq": MIN_MAPQ, "min_baseq": MIN_BASEQ,
                             "reference_fasta_sha256": digest(common / "grch38.fa")})
    done = {}
    if cache.exists():
        for line in cache.read_text().splitlines():
            if line.strip():
                c = json.loads(line)
                done[(c[0], c[1], c[2], tuple(c[3]))] = c[4]
    todo = sorted({s[:4] for s in sites} - set(done))
    print(f"{sample}: {len(done)} sites cached, {len(todo)} to count", flush=True)
    with open(cache, "a") as out:
        if todo:
            with Pool(workers, initializer=_open, initargs=(CRAMS[sample], reference)) as pool:
                for i, c in enumerate(pool.imap_unordered(_count, todo, chunksize=8), 1):
                    out.write(json.dumps(c) + "\n")
                    out.flush()
                    done[(c[0], c[1], c[2], tuple(c[3]))] = c[4]
                    if i % 500 == 0:
                        print(f"{sample}: {i}/{len(todo)} sites", flush=True)
        # Two independent fresh-process passes; a per-CRAM zero is accepted only if both also give zero.
        for round_ in (1, 2):
            zeros = sorted(k for k, per in done.items() if any(sum(c) == 0 for c in per))
            print(f"{sample}: verification pass {round_}: {len(zeros)} sites with a per-CRAM zero", flush=True)
            if not zeros:
                break
            for c in _verify_zeros(zeros, CRAMS[sample], reference):
                key = (c[0], c[1], c[2], tuple(c[3]))
                merged = [new_ if sum(old) == 0 else old for old, new_ in zip(done[key], c[4])]
                if merged != done[key]:
                    done[key] = merged
                    out.write(json.dumps([*c[:4], merged]) + "\n")
                    out.flush()
    rows = []
    for site in sites:
        chrom, pos, ref, alts, gt, stratum = site
        per = done[site[:4]]
        depth, alt = totals(per, alts)
        rows.append([chrom, pos, ref, ",".join(alts), "/".join(gt), stratum, depth, alt,
                     "found" if site[:4] in tp else "missed", [sum(c) for c in per]])
    split = len(new)
    receipt = {"plan": "research/PREREG_HG002_READ_SUPPORT.md", "sample": sample, "seed": SEED,
               "rules": {"min_mapq": MIN_MAPQ, "min_baseq": MIN_BASEQ, "min_depth": MIN_DEPTH,
                         "min_alt_reads": MIN_ALT_READS, "min_alt_fraction": MIN_ALT_FRACTION, "window_bp": WINDOW},
               "reads": provenance(CRAMS[sample]), "site_set_sizes": sizes,
               "columns": ["chrom", "pos", "ref", "alt", "gt", "stratum", "depth", "alt_reads", "dragen",
                           "depth_by_cram"],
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
