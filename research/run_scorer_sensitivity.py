"""Preflight public HG002 inputs and stage a paired comparator sensitivity pilot."""

import argparse
from bisect import bisect_right
from collections import Counter
import gzip
import json
from pathlib import Path

from biomed.benchmark import AUTOSOMES, digest, intersect, read_bed, subtract
from research.run_hg002_release import MANIFEST


PILOT_CHROMS = ("chr20", "chr22")
FILE_LABELS = {"query": ("query.vcf.gz", "PrecisionFDA_v2_HG002_hg38"),
               "old": ("old.vcf.gz", "HG002"), "draft": ("draft.vcf.gz", "HG002")}


def write_mask(path, regions):
    with path.open("w") as stream:
        for chrom, intervals in regions.items():
            for start, end in intervals:
                stream.write(f"{chrom}\t{start}\t{end}\n")
    return sum(end - start for intervals in regions.values() for start, end in intervals)


def select_span(intervals, starts, record):
    idx = bisect_right(starts, record.start) - 1
    return idx >= 0 and record.stop <= intervals[idx][1]


def stage(data, reference_dir, output, chroms=PILOT_CHROMS, difficult_only=False):
    import pysam

    manifest = json.loads(MANIFEST.read_bytes())
    for name, item in manifest["files"].items():
        if digest(data / name) != item["sha256"]:
            raise ValueError(f"Original input checksum differs: {name}")
    difficult = reference_dir / manifest["phase2_files"]["difficult"]["path"]
    reference = reference_dir / manifest["phase2_files"]["reference"]["path"]
    for path, kind in ((difficult, "difficult"), (reference, "reference")):
        if digest(path) != manifest["phase2_files"][kind]["sha256"]:
            raise ValueError(f"Common source checksum differs: {path.name}")
    output.mkdir(parents=True, exist_ok=True)
    old, draft, hard = (read_bed(path) for path in (data / "4.2.1.bed", data / "5.0q.bed", difficult))
    shared = {c: intersect(old[c], draft[c]) for c in chroms}
    masks = {
        "difficult": {c: intersect(shared[c], hard[c]) for c in chroms},
        "complement": {c: subtract(shared[c], hard[c]) for c in chroms},
    }
    bases = {name: write_mask(output / f"{name}.bed", regions) for name, regions in masks.items()}
    if sum(bases.values()) != sum(end - start for intervals in shared.values() for start, end in intervals):
        raise ValueError("Strata do not partition the shared mask")

    if difficult_only:
        masks.pop("complement")
        bases.pop("complement")
        (output / "complement.bed").unlink()
    fasta = output / "pilot.fa"
    enabled = False
    with gzip.open(reference, "rt") as src, fasta.open("w") as dest:
        for line in src:
            if line.startswith(">"):
                enabled = line[1:].split()[0] in chroms
            if enabled:
                dest.write(line)
    pysam.faidx(str(fasta))
    with pysam.FastaFile(str(fasta)) as ref:
        if set(ref.references) != set(chroms):
            raise ValueError("FASTA is missing the pilot contigs")
        index = {kind: {c: [start for start, _ in regions[c]] for c in chroms}
                 for kind, regions in masks.items()}
        by_input = {}
        for label, (name, sample) in FILE_LABELS.items():
            raw = data / name
            if not raw.with_name(raw.name + ".tbi").exists():
                pysam.tabix_index(str(raw), preset="vcf")
            with pysam.VariantFile(str(raw)) as source:
                if tuple(source.header.samples) != (sample,):
                    raise ValueError(f"Unexpected sample in {label}")
                by_input[label] = {}
                for kind, regions in masks.items():
                    local = output / f"{label}.{kind}.vcf.gz"
                    counts = Counter()
                    with pysam.VariantFile(str(local), "wz", header=source.header) as dest:
                        for chrom in chroms:
                            for record in source.fetch(chrom):
                                if not select_span(regions[chrom], index[kind][chrom], record):
                                    continue
                                if set(record.filter) not in (set(), {"PASS"}):
                                    continue
                                if ref.fetch(chrom, record.start, record.start + len(record.ref)).upper() != record.ref.upper():
                                    raise ValueError(f"REF mismatch in common mask: {label}:{chrom}:{record.pos}")
                                values = record.samples[sample]
                                gt = values.get("GT")
                                if not gt or len(gt) != 2 or None in gt:
                                    counts["excluded_missing_or_nondiploid"] += 1
                                    continue
                                counts["eligible"] += 1
                                if gt[0] != gt[1]:
                                    counts["heterozygous"] += 1
                                    if values.phased:
                                        counts["phased_heterozygous"] += 1
                                # The pilot compares genotype-aware scoring. Local phase sets
                                # are not interpreted consistently by the two comparators.
                                values.phased = False
                                if "PS" in values:
                                    values["PS"] = None
                                dest.write(record)
                    pysam.tabix_index(str(local), preset="vcf", force=True)
                    by_input[label][kind] = dict(counts)
    keys = sorted(output.glob("*.vcf.gz")) + sorted(output.glob("*.bed")) + [fasta]
    (output / "preflight.json").write_text(json.dumps({
        "sample": "HG002", "chromosomes": list(chroms), "scopes_bp": bases,
        "calls": by_input, "selection": "PASS diploid complete genotypes, REF span wholly in a shared stratum, phase removed consistently after tallying",
        "sha256": {path.name: digest(path) for path in keys},
    }, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--all-difficult", action="store_true")
    args = parser.parse_args()
    stage(args.data, args.reference, args.output,
          chroms=AUTOSOMES if args.all_difficult else PILOT_CHROMS, difficult_only=args.all_difficult)
