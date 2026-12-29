"""Genotype-aware recount of newly asserted GIAB v4.2.1 SNVs in PacBio HiFi (Revio) and Element AVITI reads.

Plan: research/PREREG_GENOTYPE_RECOUNT.md. Sites come from the committed nanopore receipts, so no truth files are
needed. Reads are streamed by region from public BAMs; no variant-calling model is involved.

  python3 -m research.run_genotype_recount count --sample HG002 --tech hifi --work DIR
  python3 -m research.run_genotype_recount explore --sample HG002 --work DIR   # post hoc: Element without MAPQ filter
  python3 -m research.run_genotype_recount placement --work DIR --fasta GRCH38      # post hoc: where ALT reads fit
  python3 -m research.run_genotype_recount evaluate [--check]
"""

import argparse
import gzip
import hashlib
import json
import math
import time
import urllib.request
from collections import Counter
from itertools import combinations_with_replacement
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S3 = "https://giab.s3.amazonaws.com/data/AshkenazimTrio/"
FTP = "https://ftp-trace.ncbi.nlm.nih.gov/ReferenceSamples/giab/data/AshkenazimTrio/"
BAMS = {
    ("HG002", "hifi"): S3 + "HG002_NA24385_son/PacBio_HiFi-Revio_20231031/"
                            "HG002_PacBio-HiFi-Revio_20231031_48x_GRCh38-GIABv3.bam",
    ("HG003", "hifi"): S3 + "HG003_NA24149_father/PacBio_HiFi-Revio_20231031/"
                            "HG003_PacBio-HiFi-Revio_20231031_46x_GRCh38-GIABv3.bam",
    ("HG002", "element"): FTP + "HG002_NA24385_son/Element_AVITI_20240920/"
                                "HG002_Element-StdInsert_80x_GRCh38-GIABv3.bam",
    ("HG003", "element"): FTP + "HG003_NA24149_father/Element_AVITI_20240920/"
                                "HG003_Element-StdInsert_79x_GRCh38-GIABv3.bam",
}
OUTPUT = ROOT / "benchmarks" / "aggregate" / "genotype_recount.json"
BASES = "ACGT"
GENOTYPES = ["".join(g) for g in combinations_with_replacement(BASES, 2)]
MIN_MAPQ, MIN_BASEQ, MIN_DEPTH, MIN_PHRED, ERROR = 20, 10, 10, 20, 0.01
FLANK = 75
PLACEMENT = "benchmarks/receipts/genotype_recount_placement.json"
STRATA = ("difficult", "not_difficult")


def receipt_path(sample, tech):
    return ROOT / "benchmarks" / "receipts" / f"genotype_recount_{sample.lower()}_{tech}.json.gz"


def load(path):
    with gzip.open(path, "rt") as stream:
        return json.load(stream)


def sites(sample):
    """[(chrom, pos, ref, alt, gt, stratum)] for the newly asserted and the control set of the nanopore check."""
    source = load(ROOT / "benchmarks" / "receipts" / f"read_support_{sample.lower()}.json.gz")
    return [[tuple(r[:6]) for r in source[k]] for k in ("newly_asserted", "long_standing_control")]


def call(counts):
    """Most likely diploid genotype from A/C/G/T counts, or None (depth < 10 or lead < 20 Phred)."""
    if sum(counts) < MIN_DEPTH:
        return None
    scores = []
    for g in GENOTYPES:
        p = [sum((1 - ERROR) if b == a else ERROR / 3 for a in g) / 2 for b in BASES]
        scores.append((10 * sum(n * math.log10(q) for n, q in zip(counts, p)), g))
    scores.sort(reverse=True)
    return scores[0][1] if scores[0][0] - scores[1][0] >= MIN_PHRED else None


def asserted(ref, alt, gt):
    alleles = [ref, *alt.split(",")]
    return "".join(sorted(alleles[int(i)] for i in gt.replace("|", "/").split("/")))


_BAM = {}


def _open(url, index):
    import pysam

    _BAM.update(url=url, index=index, handle=pysam.AlignmentFile(url, "rb", index_filename=index))


def _keep(read):
    return not (read.is_secondary or read.is_supplementary or read.is_duplicate or read.is_qcfail) \
        and read.mapping_quality >= MIN_MAPQ


def base_at(read, pos):
    """(base, quality) a read shows at a 0-based reference position, or None if deleted, skipped or not covered."""
    ref, query = read.reference_start, 0
    for op, length in read.cigartuples:
        if op in (0, 7, 8):
            if pos < ref + length:
                i = query + pos - ref
                return read.query_sequence[i], read.query_qualities[i]
            ref, query = ref + length, query + length
        elif op in (2, 3):
            ref += length
            if pos < ref:
                return None
        elif op in (1, 4):
            query += length
    return None


def _coverage(handle, chrom, pos):
    """Same counts as pysam's count_coverage at one position, without expanding every long read."""
    counts = [0, 0, 0, 0]
    for read in handle.fetch(chrom, pos - 1, pos):
        if read.is_unmapped or not _keep(read):
            continue
        seen = base_at(read, pos - 1)
        if seen and seen[1] >= MIN_BASEQ and seen[0] in BASES:
            counts[BASES.index(seen[0])] += 1
    return counts


def _count(site):
    """ACGT counts. A zero or an error gets a fresh handle and up to 3 more tries (network dropouts)."""
    chrom, pos = site
    for attempt in range(4):
        try:
            counts = _coverage(_BAM["handle"], chrom, pos)
            if sum(counts):
                return chrom, pos, counts
        except (OSError, ValueError):
            if attempt == 3:
                raise
        time.sleep(attempt)
        _open(_BAM["url"], _BAM["index"])
    return chrom, pos, [0, 0, 0, 0]


def count(sample, tech, work, workers):
    url = BAMS[sample, tech]
    work.mkdir(parents=True, exist_ok=True)
    index = work / f"{sample}.{tech}.bai"
    if not index.exists():
        urllib.request.urlretrieve(url + ".bai", index)
    with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as response:
        source = {"url": url, "bytes": int(response.headers["Content-Length"]),
                  "etag": response.headers.get("ETag", "").strip('"'),
                  "bai_sha256": hashlib.sha256(index.read_bytes()).hexdigest()}
    new, control = sites(sample)
    cache = work / f"{sample}.{tech}.{source['bytes']}.{MIN_MAPQ}.{MIN_BASEQ}.jsonl"
    done = {}
    if cache.exists():
        done = {(c, p): n for c, p, n in map(json.loads, cache.read_text().splitlines())}
    todo = sorted({s[:2] for s in new + control} - set(done))
    start = time.time()
    with open(cache, "a") as out, Pool(workers, initializer=_open, initargs=(url, str(index))) as pool:
        for i, row in enumerate(pool.imap_unordered(_count, todo, chunksize=4), 1):
            out.write(json.dumps(row) + "\n")
            done[row[0], row[1]] = row[2]
            if i % 1000 == 0:
                out.flush()
                print(f"{sample} {tech}: {i}/{len(todo)} in {time.time() - start:.0f}s", flush=True)
    # A zero is accepted only if a fresh process also gives zero.
    zeros = sorted(k for k, v in done.items() if not sum(v))
    if zeros:
        with Pool(4, initializer=_open, initargs=(url, str(index))) as pool:
            for chrom, pos, counts in pool.imap_unordered(_count, zeros):
                done[chrom, pos] = counts
    receipt = {"plan": "research/PREREG_GENOTYPE_RECOUNT.md", "sample": sample, "technology": tech, "reads": source,
               "rules": {"min_mapq": MIN_MAPQ, "min_baseq": MIN_BASEQ, "min_depth": MIN_DEPTH,
                         "min_phred": MIN_PHRED, "base_error": ERROR},
               "columns": ["chrom", "pos", "ref", "alt", "gt", "stratum", "A", "C", "G", "T"],
               "newly_asserted": [[*s, *done[s[:2]]] for s in new],
               "long_standing_control": [[*s, *done[s[:2]]] for s in control]}
    with gzip.GzipFile(receipt_path(sample, tech), "wb", mtime=0) as stream:
        stream.write((json.dumps(receipt, separators=(",", ":")) + "\n").encode())
    print(f"{sample} {tech}: wrote receipt, {len(zeros)} zero-depth sites rechecked", flush=True)


def explore(sample, work, workers):
    """Post hoc, not preregistered: Element counts at the newly asserted sites with every mapping quality kept."""
    global MIN_MAPQ
    MIN_MAPQ = 0  # inherited by the forked workers
    new, _ = sites(sample)
    index = work / f"{sample}.element.bai"
    with Pool(workers, initializer=_open, initargs=(BAMS[sample, "element"], str(index))) as pool:
        got = {(c, p): n for c, p, n in pool.imap_unordered(_count, sorted({s[:2] for s in new}), chunksize=4)}
    receipt = {"status": "exploratory, added after the preregistered result was seen", "sample": sample,
               "min_mapq": 0, "newly_asserted": [[*s, *got[s[:2]]] for s in new]}
    with gzip.GzipFile(receipt_path(sample, "element_mapq0"), "wb", mtime=0) as stream:
        stream.write((json.dumps(receipt, separators=(",", ":")) + "\n").encode())


def _window(job):
    """151 bases around the site from the first HiFi read that shows the wanted allele, or None."""
    chrom, pos, allele = job
    for read in _BAM["handle"].fetch(chrom, pos - 1, pos):
        if read.is_unmapped or not _keep(read) or (base_at(read, pos - 1) or " ")[0] != allele:
            continue
        ref, query = read.reference_start, 0
        for op, length in read.cigartuples:
            if op in (0, 7, 8) and ref <= pos - 1 < ref + length:
                i = query + pos - 1 - ref
                if FLANK <= i < len(read.query_sequence) - FLANK:
                    return read.query_sequence[i - FLANK:i + FLANK + 1]
            ref += length if op in (0, 2, 3, 7, 8) else 0
            query += length if op in (0, 1, 4, 7, 8) else 0
    return None


def _best_elsewhere(job):
    """Fewest mismatches of each window at any other place on one chromosome (seeded by exact 32-mers)."""
    import numpy as np
    import pysam

    fasta, chrom, windows = job
    code = np.full(256, 255, np.uint8)
    for i, b in enumerate(BASES):
        code[ord(b)] = code[ord(b.lower())] = i
    ref = code[np.frombuffer(pysam.FastaFile(fasta).fetch(chrom).encode(), np.uint8)]
    seeds = {}
    for w, (_, _, seq) in enumerate(windows):
        if seq:
            bases = code[np.frombuffer(seq.encode(), np.uint8)]
            for query in (bases, 3 - bases[::-1]):
                for offset in range(0, len(seq) - 31, 17):
                    key = 0
                    for b in query[offset:offset + 32]:
                        key = key << 2 | int(b)
                    seeds.setdefault(key, []).append((w, offset, query))
    keys, best = np.array(sorted(seeds), np.uint64), [None] * len(windows)
    for start in range(0, len(ref) - 32, 20_000_000):
        part = ref[start:start + 20_000_031]
        kmer = (part & 3).astype(np.uint64)
        for step in (1, 2, 4, 8, 16):  # doubling: 2-, 4-, ... 32-mers
            kmer = kmer[:-step] << np.uint64(2 * step) | kmer[step:]
        slot = np.minimum(np.searchsorted(keys, kmer), len(keys) - 1)
        for at in np.flatnonzero(keys[slot] == kmer):
            for w, offset, query in seeds[int(kmer[at])]:
                left = start + int(at) - offset
                home, pos, _ = windows[w]
                if left < 0 or left + len(query) > len(ref) or (home == chrom and abs(left + FLANK + 1 - pos) < 1000):
                    continue
                miss = int((ref[left:left + len(query)] != query).sum())
                if best[w] is None or miss < best[w]:
                    best[w] = miss
    return best


def placement(work, fasta, per_group, workers):
    """Post hoc: does the ALT-carrying HiFi sequence fit another place in GRCh38 better than its own site?"""
    import random

    import pysam
    reference, windows, groups = pysam.FastaFile(fasta), [], []
    for sample in ("HG002", "HG003"):
        element = load(receipt_path(sample, "element"))
        absent = [r for r in element["newly_asserted"] if (c := call(r[6:]))
                  and not set(c) & (set(asserted(*r[2:5])) - {r[2]})]
        control = [r for r in element["long_standing_control"] if r[5] == "difficult"]
        rng = random.Random(f"20261229:{sample}")
        for group, rows in (("alt_absent_in_element", absent), ("control_difficult", control)):
            rows = rng.sample(rows, per_group)
            jobs = [(r[0], r[1], min(set(asserted(*r[2:5])) - {r[2]})) for r in rows]
            with Pool(workers, initializer=_open,
                      initargs=(BAMS[sample, "hifi"], str(work / f"{sample}.hifi.bai"))) as pool:
                for (chrom, pos, _), seq in zip(jobs, pool.map(_window, jobs, chunksize=4)):
                    windows.append((chrom, pos, seq))
                    groups.append((sample, group))
    chroms = [f"chr{c}" for c in (*range(1, 23), "X", "Y")]
    with Pool(3) as pool:
        by_chrom = pool.map(_best_elsewhere, [(fasta, c, windows) for c in chroms], chunksize=1)
    rows = []
    for w, (chrom, pos, seq) in enumerate(windows):
        found = [b[w] for b in by_chrom if b[w] is not None]
        own = seq and sum(a != b for a, b in zip(seq, reference.fetch(chrom, pos - 1 - FLANK, pos + FLANK).upper()))
        rows.append([*groups[w], chrom, pos, own, min(found) if found else None])
    receipt = {"status": "exploratory, added after the preregistered result was seen", "window": 2 * FLANK + 1,
               "columns": ["sample", "group", "chrom", "pos", "mismatches_own_site", "fewest_mismatches_elsewhere"],
               "rows": rows}
    (ROOT / PLACEMENT).write_text(json.dumps(receipt, separators=(",", ":")) + "\n")


def placement_summary():
    out = {}
    for sample, group, _, _, own, other in json.loads((ROOT / PLACEMENT).read_text())["rows"]:
        c = out.setdefault(f"{sample}_{group}", Counter())
        c["sites"] += 1
        if own is None:
            c["no_hifi_read"] += 1
        else:
            c["fits_elsewhere_better"] += other is not None and other < own
            c["fits_elsewhere_equally"] += other is not None and other == own
            c["exact_match_elsewhere"] += other == 0
    return {k: dict(v) for k, v in out.items()}


def median(values):
    values = sorted(values)
    return values[len(values) // 2]


def alt_seen(row):
    """At least 3 reads of an asserted ALT allele making up at least 20% (the nanopore check's support rule)."""
    _, _, ref, alt, gt, _, *counts = row
    n = sum(counts[BASES.index(b)] for b in set(asserted(ref, alt, gt)) - {ref})
    return n >= 3 and n >= 0.2 * sum(counts)


def exploratory(sample):
    strict, loose = load(receipt_path(sample, "element")), load(receipt_path(sample, "element_mapq0"))
    hifi, new = load(receipt_path(sample, "hifi")), strict["newly_asserted"]
    absent = [i for i, r in enumerate(new) if (c := call(r[6:])) and not set(c) & (set(asserted(*r[2:5])) - {r[2]})]

    def depth(rows):
        return median([sum(r[6:]) for r in rows])
    return {"status": loose["status"],
            "median_depth_element_mapq20": {"newly_asserted": depth(new),
                                            "control": depth(strict["long_standing_control"])},
            "median_depth_element_mapq0": {"newly_asserted": depth(loose["newly_asserted"])},
            "median_depth_hifi": {"newly_asserted": depth(hifi["newly_asserted"]),
                                  "control": depth(hifi["long_standing_control"])},
            "sites_with_alt_absent_at_mapq20": len(absent),
            "of_those_alt_seen_without_mapq_filter": sum(alt_seen(loose["newly_asserted"][i]) for i in absent)}


def decide(c_new, c_ctrl):
    if c_ctrl is None or c_ctrl < 0.95:
        return "invalid"
    if c_new is None:
        return "invalid"
    if c_new >= 0.95 and c_new >= c_ctrl - 0.03:
        return "confirmed"
    return "not confirmed" if c_new < 0.90 else "intermediate"


def tally(rows):
    out, discordant = {s: Counter() for s in STRATA}, []
    for chrom, pos, ref, alt, gt, stratum, *counts in rows:
        got, want = call(counts), asserted(ref, alt, gt)
        status = "no_call" if got is None else "concordant" if got == want else "discordant"
        out[stratum][status] += 1
        if status == "discordant":
            kind = ("ALT absent" if not set(got) & (set(want) - {ref}) else "zygosity or allele differs")
            discordant.append({"site": f"{chrom}:{pos} {ref}>{alt}", "asserted": want, "called": got,
                               "acgt": counts, "stratum": stratum, "kind": kind})
    return out, discordant


def rate(c):
    called = c["concordant"] + c["discordant"]
    return c["concordant"] / called if called else None


def wilson(k, n, z=1.959964):
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(mid - half, 6), round(mid + half, 6)]


def summarize(receipt):
    new, bad = tally(receipt["newly_asserted"])
    ctrl, ctrl_bad = tally(receipt["long_standing_control"])
    pooled = sum(new.values(), Counter())
    called = {s: new[s]["concordant"] + new[s]["discordant"] for s in STRATA}
    c_new = rate(pooled)
    c_ctrl = sum(called[s] * rate(ctrl[s]) for s in STRATA if called[s]) / sum(called.values())
    no_call = pooled["no_call"] / sum(pooled.values())
    return {"counts": {"newly_asserted": {s: dict(new[s]) for s in STRATA},
                       "control": {s: dict(ctrl[s]) for s in STRATA}},
            "concordance_newly_asserted": round(c_new, 6),
            "wilson_95": wilson(pooled["concordant"], sum(called.values())),
            "concordance_by_stratum": {s: rate(new[s]) and round(rate(new[s]), 6) for s in STRATA},
            "concordance_control_reweighted": round(c_ctrl, 6),
            "no_call_fraction": round(no_call, 6), "limited": no_call > 0.20,
            "decision": decide(c_new, c_ctrl),
            "discordant_kinds": dict(Counter(d["kind"] for d in bad)),
            "control_discordant_kinds": dict(Counter(d["kind"] for d in ctrl_bad)),
            "discordant_newly_asserted": bad}


def build():
    results = {f"{s}_{t}": summarize(load(receipt_path(s, t))) for s, t in BAMS}
    cross = {}
    for sample in ("HG002", "HG003"):
        bad = {t: {d["site"] for d in results[f"{sample}_{t}"]["discordant_newly_asserted"]}
               for t in ("hifi", "element")}
        cross[sample] = {"discordant_in_both": sorted(bad["hifi"] & bad["element"])}
    primary = {results[f"{s}_hifi"]["decision"] for s in ("HG002", "HG003")}
    return {"description": __doc__.strip().splitlines()[0], "plan": "research/PREREG_GENOTYPE_RECOUNT.md",
            "overall_hifi": primary.pop() if len(primary) == 1 else "samples disagree",
            "results": results, "cross_technology": cross,
            "exploratory_element": {s: exploratory(s) for s in ("HG002", "HG003")},
            "exploratory_placement": placement_summary()}


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("action", choices=("count", "explore", "placement", "evaluate"))
    cli.add_argument("--sample", choices=("HG002", "HG003"))
    cli.add_argument("--tech", choices=("hifi", "element"))
    cli.add_argument("--work", type=Path)
    cli.add_argument("--fasta", type=Path, help="GRCh38, for `placement`")
    cli.add_argument("--workers", type=int, default=12)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.action == "count":
        count(args.sample, args.tech, args.work.resolve(), args.workers)
        return
    if args.action == "explore":
        explore(args.sample, args.work.resolve(), args.workers)
        return
    if args.action == "placement":
        placement(args.work.resolve(), str(args.fasta), 300, args.workers)
        return
    text = json.dumps(build(), indent=1, sort_keys=True) + "\n"
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != text:
            raise SystemExit(f"{OUTPUT} differs from the committed receipts")
        print(f"{OUTPUT.relative_to(ROOT)} matches")
        return
    OUTPUT.write_text(text, encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
