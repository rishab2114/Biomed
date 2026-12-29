"""Check the archived challenge queries on the union of both releases without rerunning RTG.

python -m research.check_many_caller_refs --data DIR --common DIR --output NEW.json

Use the layout in run_many_callers plus common/grch38.fa.gz from replication_manifest.json.
The temporary reference needs about 3 GB of local scratch space. No original result is overwritten.
"""
import argparse
import gzip
import json
import mmap
import tempfile
from bisect import bisect_right
from contextlib import contextmanager
from pathlib import Path

from biomed.benchmark import AUTOSOMES, digest, merge, read_bed, vcf_header
from research.verify_phase2_reference import records, sequences


@contextmanager
def reference(common):
    spec = json.loads(Path(__file__).with_name("replication_manifest.json").read_text())["common_files"]["reference"]
    path = common / spec["path"]
    if digest(path) != spec["sha256"]:
        raise ValueError("unexpected FASTA digest")
    offsets = {}
    with tempfile.TemporaryFile(dir=common) as tmp:
        with gzip.open(path, "rb") as source:
            for chrom, bases in sequences(source):
                offsets[chrom] = (tmp.tell(), len(bases))
                tmp.write(bases.upper())
        if set(offsets) != {c.encode() for c in AUTOSOMES}:
            raise ValueError("incomplete reference")
        tmp.flush()
        with mmap.mmap(tmp.fileno(), 0, access=mmap.ACCESS_READ) as genome:
            yield genome, offsets, spec["sha256"]


def union_mask(old, new):
    mask = {}
    for chrom in AUTOSOMES:
        intervals = merge([*old.get(chrom, []), *new.get(chrom, [])])
        if intervals:
            mask[chrom.encode()] = (intervals, [end for _, end in intervals])
    if not mask or not old or not new:
        raise ValueError("empty assessment regions")
    return mask


def check_query(source, mask, ref):
    genome, offsets, ref_sha = ref
    labels, lengths = vcf_header(source)
    if len(labels) != 1:
        raise ValueError(f"expected one sample in {source.name}")
    for chrom, (_, length) in offsets.items():
        if lengths.get(chrom.decode(), length) != length:
            raise ValueError(f"unexpected contig length in {source.name}: {chrom!r}")
    count = mismatches = 0
    with gzip.open(source, "rb") as stream:
        for chrom, pos, allele in records(stream):
            if chrom not in mask:
                continue
            intervals, ends = mask[chrom]
            start = pos - 1
            stop = start + len(allele)
            i = bisect_right(ends, start)
            if i == len(ends) or intervals[i][0] >= stop:
                continue
            offset, length = offsets[chrom]
            if start < 0 or stop > length or not allele:
                raise ValueError("invalid REF span")
            count += 1
            mismatches += genome[offset + start:offset + stop] != allele.upper()
    if count == 0:
        raise ValueError(f"no assessed autosomal records in {source.name}")
    return {"scope": "union of release BEDs, REF span overlap", "sha256": digest(source),
            "reference_sha256": ref_sha, "header_sample": labels[0],
            "declared_autosome_lengths_checked": sum(c in lengths for c in AUTOSOMES),
            "records_assessed": count, "ref_mismatches_assessed": mismatches}


def verify_archive(data, common):
    from research.run_many_callers import MAX_REF_MISMATCH, RECEIPT, ROUNDS

    archive = json.loads(RECEIPT.read_text())
    result = {"receipt_sha256": digest(RECEIPT), "rounds": {}}
    with reference(common) as ref:
        for key, (sample, old, new, ids) in ROUNDS.items():
            beds = []
            for release in (old, new):
                path = data / "truth" / sample / release / "confident.bed"
                if digest(path) != archive["truth"][f"{sample} {release}"]["confident.bed"]:
                    raise ValueError(f"changed BED: {path}")
                beds.append(read_bed(path))
            mask = union_mask(*beds)
            rows = result["rounds"][key] = {}
            for name in ids:
                row = check_query(data / "vcf" / f"{name}_{sample}.vcf.gz", mask, ref)
                if row["sha256"] != archive["rounds"][key][name]["sha256"]:
                    raise ValueError(f"changed query: {key}/{name}")
                row["over_limit"] = row["ref_mismatches_assessed"] > MAX_REF_MISMATCH * row["records_assessed"]
                rows[name] = row
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("data", "common", "output"):
        parser.add_argument("--" + arg, type=Path, required=True)
    args = parser.parse_args()
    result = verify_archive(args.data, args.common)
    with args.output.open("x") as output:
        json.dump(result, output, indent=2, sort_keys=True)
        output.write("\n")
    if any(r["over_limit"] for group in result["rounds"].values() for r in group.values()):
        raise SystemExit("REF mismatch limit exceeded, see audit output")
