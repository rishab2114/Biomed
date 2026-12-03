"""Exercise both scoring adapters on simple synthetic genotype controls."""

import argparse
import json
from pathlib import Path
import shutil

from research.compare_hg002_scorers import run_tool, score_rtg, score_xcmp


HEADER = (
    '##fileformat=VCFv4.2\n##contig=<ID=chr20,length=800>\n'
    '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n'
    '#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tfixture\n'
)


def run(directory, rtg, hap, receipt):
    import pysam

    directory.mkdir(parents=True)
    ref = list("ACGT" * 200)
    ref[99:115] = list("C" + "A" * 14 + "C")
    fasta = directory / "pilot.fa"
    fasta.write_text(">chr20\n" + "".join(ref) + "\n")
    pysam.faidx(str(fasta))
    (directory / "difficult.bed").write_text("chr20\t0\t800\n")
    snp = "chr20\t21\t.\tA\tC\t60\tPASS\t.\tGT\t0/1\n"
    indel = "chr20\t100\t.\tCA\tC\t50\tPASS\t.\tGT\t0/1\n"
    cases = {
        "same": (indel, 1.0),
        "shifted": ("chr20\t106\t.\tAA\tA\t50\tPASS\t.\tGT\t0/1\n", 1.0),
        "mismatch": (indel.replace("0/1", "1/1"), 0.0),
    }
    for label, (variant, _) in cases.items():
        path = directory / f"{label}.difficult.vcf"
        path.write_text(HEADER + snp + variant)
        pysam.tabix_index(str(path), preset="vcf", force=True)
    template = directory / "reference.sdf"
    run_tool(["java", "-Xmx1g", "-jar", str(rtg), "format", "-o", str(template), str(fasta)],
             directory / "format.log")
    result = {}
    for case, (_, expected) in cases.items():
        target = directory / case
        target.mkdir()
        for suffix in ("vcf.gz", "vcf.gz.tbi"):
            shutil.copyfile(directory / f"{case}.difficult.{suffix}", directory / f"query.difficult.{suffix}")
        rtg_scores = score_rtg(directory, target, rtg, template, "same", "difficult")
        xcmp_scores = score_xcmp(directory, target, hap, "same", "difficult")
        result[case] = {"expected": expected, "rtg": rtg_scores, "xcmp": xcmp_scores}
        if any(scores["indel"]["recall"] != expected for scores in (rtg_scores, xcmp_scores)):
            raise ValueError(f"Unexpected recall in {case}")
    receipt.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("directory", "rtg", "hap", "receipt"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    run(*(getattr(args, name).resolve() for name in ("directory", "rtg", "hap", "receipt")))
