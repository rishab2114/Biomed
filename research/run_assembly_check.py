"""Newly asserted GIAB v4.2.1 SNVs against the complete T2T-HG002 v1.1 assembly.

Plan: research/PREREG_ASSEMBLY_CHECK.md.

  python3 -m research.run_assembly_check read --work DIR    # DIR: mat/ and pat/ chromosome FASTAs, chains, paf/
  python3 -m research.run_assembly_check evaluate [--check]
"""

import argparse
import bisect
import gzip
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

from research.run_genotype_recount import STRATA, asserted, decide, rate, sites, wilson

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = ROOT / "benchmarks" / "receipts" / "assembly_check.json.gz"
OUTPUT = ROOT / "benchmarks" / "aggregate" / "assembly_check.json"
BASE_URL = "https://s3-us-west-2.amazonaws.com/human-pangenomics/T2T/HG002/assemblies/"
CHAINS = ("v1.1_to_GRCh38.bigChain.bb", "v1.1_to_GRCh38.bigChain.link.bb")
ISSUES = "hg002v1.1_issues.v4.bed"
COPIES = {"mat": "MATERNAL", "pat": "PATERNAL"}
ALIGNMENTS = ("published_chain", "minimap2")
MAX_DELETION, MIN_ALIGNED, MIN_MAPQ, SEED = 50, 50_000, 5, 20261229
COMPLEMENT = str.maketrans("ACGT", "TGCA")


# ---------- alignments as ungapped blocks: (ref start, ref end, assembly start, strand, alignment id) ----------

def chain_blocks(work):
    import pyBigWig

    chain, link = (pyBigWig.open(str(work / name)) for name in CHAINS)
    strand = {}
    for contig, size in chain.chroms().items():
        for _, _, text in chain.entries(contig, 0, size) or []:
            f = text.split("\t")
            strand[contig, f[0]] = (f[2], f[4])
    blocks = defaultdict(list)
    for contig, size in link.chroms().items():
        for start, end, text in link.entries(contig, 0, size) or []:
            name, ref = text.split("\t")
            sign, chrom = strand[contig, name]
            if sign != "+":
                raise RuntimeError("minus-strand chain: coordinates not handled")
            blocks[chrom, contig].append((int(ref), int(ref) + end - start, start, "+", name))
    return blocks


def paf_blocks(lines):
    """Ungapped blocks of primary alignments that are long enough, from minimap2 PAF with cigars."""
    blocks = defaultdict(list)
    for i, line in enumerate(lines):
        f = line.rstrip("\n").split("\t")
        if "tp:A:P" not in f or int(f[10]) < MIN_ALIGNED or int(f[11]) < MIN_MAPQ:
            continue
        ref, minus = int(f[7]), f[4] == "-"
        at = int(f[3]) if minus else int(f[2])
        cigar = next(x for x in f if x.startswith("cg:Z:"))[5:]
        for size, op in re.findall(r"(\d+)([MIDN=X])", cigar):
            size = int(size)
            if op in "M=X":
                blocks[f[5], f[0]].append((ref, ref + size, at - size if minus else at, f[4], i))
            if op in "M=XDN":
                ref += size
            if op in "M=XI":
                at += -size if minus else size
    return blocks


def locate(blocks, starts, longest, pos):
    """Assembly (position, strand) at 0-based `pos`; '-' for a short deletion; None if not covered exactly once."""
    hi = bisect.bisect_right(starts, pos)
    near = blocks[bisect.bisect_left(starts, pos - longest - MAX_DELETION):hi]
    hits = [b for b in near if b[0] <= pos < b[1]]
    if len(hits) == 1:
        start, end, at, strand, _ = hits[0]
        return (at + pos - start, "+") if strand == "+" else (at + end - 1 - pos, "-")
    if hits:
        return None
    left = [b for b in near if b[1] <= pos and pos - b[1] < MAX_DELETION]
    right = blocks[hi:bisect.bisect_right(starts, pos + MAX_DELETION)]
    joined = {b[4] for b in left if any(c[4] == b[4] and c[0] - b[1] <= MAX_DELETION for c in right)}
    return "-" if len(joined) == 1 else None


def in_intervals(intervals, pos):
    """Whether pos lies in sorted, merged half-open intervals."""
    i = bisect.bisect_right(intervals, (pos, float("inf"))) - 1
    return i >= 0 and intervals[i][0] <= pos < intervals[i][1]


def merged(intervals):
    out = []
    for start, end in sorted(intervals):
        if out and start <= out[-1][1]:
            out[-1][1] = max(out[-1][1], end)
        else:
            out.append([start, end])
    return [tuple(x) for x in out]


def read(work):
    """One letter per copy, alignment and site: a base, '-' deleted, '!' problem region, '.' not covered once."""
    import pysam

    problem = defaultdict(list)
    for line in (work / ISSUES).read_text().splitlines():
        contig, start, end = line.split("\t")[:3]
        problem[contig].append((int(start), int(end)))
    problem = {k: merged(v) for k, v in problem.items()}
    every = [tuple(s[:2]) for sample in ("HG002", "HG003") for group in sites(sample) for s in group]
    by_chrom = defaultdict(set)
    for chrom, pos in every:
        by_chrom[chrom].add(pos)
    chains, seen, places = chain_blocks(work), defaultdict(str), {}
    for chrom in sorted(by_chrom):
        for copy, suffix in COPIES.items():
            contig = f"{chrom}_{suffix}"
            sequence = pysam.FastaFile(str(work / copy / f"{contig}.fa")).fetch(contig).upper()
            with open(work / "paf" / f"{copy}.{chrom}.paf") as stream:
                own = paf_blocks(stream)
            for source in (chains, own):
                blocks = sorted(source[chrom, contig])
                starts, longest = [b[0] for b in blocks], max(b[1] - b[0] for b in blocks)
                for pos in sorted(by_chrom[chrom]):
                    place = locate(blocks, starts, longest, pos - 1)
                    if place is None:
                        letter = "."
                    elif place == "-":
                        letter = "-"
                    elif in_intervals(problem.get(contig, []), place[0]):
                        letter = "!"
                    else:
                        letter = sequence[place[0]]
                        letter = letter if place[1] == "+" else letter.translate(COMPLEMENT)
                    seen[chrom, pos] += letter
                    if source is chains:
                        places[chrom, pos, copy] = None if place in (None, "-") else place[0]
        print(chrom, flush=True)

    def digest(path):
        with open(path, "rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()

    receipt = {"plan": "research/PREREG_ASSEMBLY_CHECK.md", "base_url": BASE_URL,
               "sha256": {n: digest(work / n) for n in
                          ("hg002v1.1.mat.fasta.gz", "hg002v1.1.pat.fasta.gz", *CHAINS, ISSUES)},
               "letters": "chain maternal, minimap2 maternal, chain paternal, minimap2 paternal; "
                          "'-' deleted, '!' assembly problem region, '.' not covered exactly once",
               "columns": ["chrom", "pos", "ref", "alt", "gt", "stratum", "letters",
                           "maternal_position_0based", "paternal_position_0based"]}
    for sample in ("HG002", "HG003"):
        for name, group in zip(("newly_asserted", "control"), sites(sample)):
            receipt[f"{sample}_{name}"] = [[*s, seen[s[:2]], places[(*s[:2], "mat")], places[(*s[:2], "pat")]]
                                           for s in group]
    with gzip.GzipFile(RECEIPT, "wb", mtime=0) as stream:
        stream.write((json.dumps(receipt, separators=(",", ":")) + "\n").encode())


# ---------- analysis ----------

def classify(row, alignment):
    """(status, called genotype) for one HG002 row."""
    _, _, ref, alt, gt, _, letters, *_ = row
    pair = letters[alignment] + letters[2 + alignment]
    if "." in pair or "!" in pair:
        return "no_call", pair
    called = "".join(sorted(pair))
    return ("concordant" if called == asserted(ref, alt, gt) else "discordant"), called


def summarize(receipt, alignment):
    counts, bad = {}, []
    for group in ("newly_asserted", "control"):
        counts[group] = {s: Counter() for s in STRATA}
        for row in receipt[f"HG002_{group}"]:
            status, called = classify(row, alignment)
            counts[group][row[5]][status] += 1
            if status == "discordant" and group == "newly_asserted":
                want = asserted(*row[2:5])
                bad.append({"site": f"{row[0]}:{row[1]} {row[2]}>{row[3]}", "asserted": want, "assembly": called,
                            "kind": "reference on both copies" if called == row[2] * 2 else "other"})
    new = counts["newly_asserted"]
    pooled = sum(new.values(), Counter())
    called = {s: new[s]["concordant"] + new[s]["discordant"] for s in STRATA}
    c_new = rate(pooled)
    c_ctrl = sum(called[s] * rate(counts["control"][s]) for s in STRATA if called[s]) / sum(called.values())
    no_call = pooled["no_call"] / sum(pooled.values())
    return {"counts": {g: {s: dict(c) for s, c in v.items()} for g, v in counts.items()},
            "agreement_newly_asserted": round(c_new, 6),
            "wilson_95": wilson(pooled["concordant"], sum(called.values())),
            "agreement_control_reweighted": round(c_ctrl, 6), "no_call_fraction": round(no_call, 6),
            "limited": no_call > 0.20, "decision": decide(c_new, c_ctrl), "discordant": bad}


def father(rows, alignment):
    """HG003 heterozygous sites with one ALT: share where HG002's paternal copy carries that ALT."""
    hits = []
    for chrom, pos, ref, alt, gt, _, letters, *_ in rows:
        base = letters[2 + alignment]
        if len(alt) == 1 and len(set(asserted(ref, alt, gt))) == 2 and base in "ACGT":
            hits.append(((chrom, pos // 1_000_000), base == alt, base not in (ref, alt)))
    blocks = defaultdict(list)
    for block, carried, _ in hits:
        blocks[block].append(carried)
    blocks, rng, values = [(sum(v), len(v)) for v in blocks.values()], random.Random(SEED), []
    for _ in range(2000):
        draw = rng.choices(blocks, k=len(blocks))
        values.append(sum(a for a, _ in draw) / sum(b for _, b in draw))
    values.sort()
    return {"het_sites": len(hits), "paternal_copy_has_alt": sum(h[1] for h in hits),
            "share": round(sum(h[1] for h in hits) / len(hits), 6), "neither_allele": sum(h[2] for h in hits),
            "blocks_1mb": len(blocks), "block_bootstrap_95": [round(values[49], 6), round(values[1949], 6)]}


def build():
    with gzip.open(RECEIPT, "rt") as stream:
        receipt = json.load(stream)
    hg002 = {name: summarize(receipt, i) for i, name in enumerate(ALIGNMENTS)}
    first, second = (hg002[a]["decision"] for a in ALIGNMENTS)
    return {"description": __doc__.strip().splitlines()[0], "plan": receipt["plan"],
            "decision": first if first == second else f"alignment-dependent ({first} / {second})", "HG002": hg002,
            "HG003_descriptive": {name: {g: father(receipt[f"HG003_{g}"], i) for g in ("newly_asserted", "control")}
                                  for i, name in enumerate(ALIGNMENTS)}}


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("action", choices=("read", "evaluate"))
    cli.add_argument("--work", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.action == "read":
        read(args.work.resolve())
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
