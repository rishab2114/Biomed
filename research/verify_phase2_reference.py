"""Compare autosomal VCF REF alleles with the locked scoring FASTA."""

import argparse
import gzip
import json
from collections import Counter
from contextlib import ExitStack
from pathlib import Path

from biomed.benchmark import AUTOSOMES
from research.run_phase2 import MANIFEST


def sequences(stream):
    """Yield canonical FASTA sequences one chromosome at a time."""
    name = None
    bases = bytearray()
    chromosomes = {chrom.encode() for chrom in AUTOSOMES}
    for line in stream:
        if line.startswith(b">"):
            if name in chromosomes:
                yield name, bases
            name = line[1:].split()[0]
            bases = bytearray()
        elif name in chromosomes:
            bases.extend(line.strip())
    if name in chromosomes:
        yield name, bases


def records(stream):
    chromosomes = {chrom.encode() for chrom in AUTOSOMES}
    for line in stream:
        if not line.startswith(b"#"):
            chrom, position, _, ref, _ = line.split(b"\t", 4)
            if chrom in chromosomes:
                yield chrom, int(position), ref


def compare(reference, sources, *, include_mismatch_spans=False):
    counts = Counter({name: 0 for name in sources})
    mismatches = {name: Counter() for name in sources}
    spans = {name: [] for name in sources}
    with ExitStack() as stack:
        fasta = stack.enter_context(gzip.open(reference, "rb"))
        streams = {name: records(stack.enter_context(gzip.open(path, "rb")))
                   for name, path in sources.items()}
        next_rows = {name: next(rows, None) for name, rows in streams.items()}
        for chrom, sequence in sequences(fasta):
            for name, rows in streams.items():
                row = next_rows[name]
                while row is not None and row[0] == chrom:
                    position, allele = row[1:]
                    start = position - 1
                    counts[name] += 1
                    if start < 0 or sequence[start:start + len(allele)].upper() != allele.upper():
                        mismatches[name][chrom.decode()] += 1
                        if include_mismatch_spans:
                            spans[name].append((chrom.decode(), start, start + len(allele)))
                    row = next(rows, None)
                next_rows[name] = row
    if any(row is not None for row in next_rows.values()) or not all(counts.values()):
        raise ValueError("VCF and FASTA primary chromosome order does not agree")
    audit = {"autosomal_records_checked": dict(counts), "ref_mismatches_by_chromosome": mismatches}
    if include_mismatch_spans:
        audit["ref_mismatch_spans"] = spans
    return audit


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", type=Path, required=True)
    args = cli.parse_args()
    manifest = json.loads(MANIFEST.read_text())
    files = {key: args.data / item["path"] for key, item in manifest["files"].items()}
    result = compare(files["reference"], {name: path for name, path in files.items()
                                           if name.endswith(("_query", "_truth"))})
    print(json.dumps(result, indent=2))
    return int(any(result["ref_mismatches_by_chromosome"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
