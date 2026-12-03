"""Measure the change in autosomal GRCh38 benchmark coverage for GIAB HG002."""

import argparse
import hashlib
import json
from pathlib import Path

from biomed.benchmark import AUTOSOMES, digest, intersect, read_bed, subtract


FILES = {
    "4.2.1.bed": {
        "url": "https://giab.s3.amazonaws.com/release/AshkenazimTrio/HG002_NA24385_son/NISTv4.2.1/GRCh38/HG002_GRCh38_1_22_v4.2.1_benchmark_noinconsistent.bed",
    },
    "5.0q.bed": {
        "url": "https://ftp-trace.ncbi.nlm.nih.gov/giab/ftp/release/AshkenazimTrio/HG002_NA24385_son/v5.0q/HG002_GRCh38_v5.0q_smvar.benchmark.bed",
        "md5": "3366858af85875cbb3c579412ffa4c56",
    },
}


def base_count(intervals):
    return sum(end - start for start, end in intervals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--difficult", required=True, type=Path)
    args = parser.parse_args()

    inputs = {}
    masks = {}
    for name, source in FILES.items():
        path = args.data / name
        if "md5" in source:
            with path.open("rb") as stream:
                if hashlib.file_digest(stream, "md5").hexdigest() != source["md5"]:
                    raise ValueError(f"published MD5 mismatch for {name}")
        inputs[name] = {**source, "sha256": digest(path)}
        masks[name] = read_bed(path)
        if tuple(masks[name]) != AUTOSOMES:
            raise ValueError(f"{name} must cover all 22 autosomes")

    manifest = Path(__file__).with_name("phase2_benchmark_manifest.json")
    stratum = json.loads(manifest.read_text())["files"]["difficult"]
    if digest(args.difficult) != stratum["sha256"]:
        raise ValueError("difficulty stratum does not match the Phase 2 manifest")
    inputs["difficult"] = stratum
    difficult = read_bed(args.difficult)
    rows = {}
    for chrom in AUTOSOMES:
        older, draft = masks["4.2.1.bed"][chrom], masks["5.0q.bed"][chrom]
        groups = {
            "shared": intersect(older, draft),
            "v4_2_1_only": subtract(older, draft),
            "v5_0q_only": subtract(draft, older),
        }
        rows[chrom] = {
            label: {
                "bp": base_count(intervals),
                "difficult_bp": base_count(intersect(intervals, difficult.get(chrom, []))),
            }
            for label, intervals in groups.items()
        }
        row = rows[chrom]
        if (
            row["shared"]["bp"] + row["v4_2_1_only"]["bp"] != base_count(older)
            or row["shared"]["bp"] + row["v5_0q_only"]["bp"] != base_count(draft)
        ):
            raise ValueError(f"region sizes do not reconcile on {chrom}")

    totals = {
        label: {field: sum(row[label][field] for row in rows.values()) for field in ("bp", "difficult_bp")}
        for label in ("shared", "v4_2_1_only", "v5_0q_only")
    }
    print(json.dumps({
        "sample": "HG002",
        "reference": "GRCh38 autosomes",
        "inputs": inputs,
        "totals": totals,
        "per_chromosome": rows,
    }, indent=2))


if __name__ == "__main__":
    main()
