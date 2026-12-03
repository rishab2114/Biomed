"""Compare a bare RTG invocation and Biomed input verification on synthetic fixtures."""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from biomed.benchmark import digest
from research.run_phase2 import JAR_PATH, JAR_SHA256, run_tool, validate_hashes
from research.run_release_replication import verify_files

VCF = """##fileformat=VCFv4.2
##contig=<ID=chr1,length=40>
##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">
#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t{sample}
chr1\t3\t.\tC\tT\t60\tPASS\t.\tGT\t0/1
chr1\t10\t.\tC\t{alt}\t50\tPASS\t.\tGT\t0/1
"""

CASES = {
    "correct_v1": ("query-a", "truth-v1", "bed-v1", "reference-a", "v1"),
    "correct_v2": ("query-a", "truth-v2", "bed-v2", "reference-a", "v2"),
    "wrong_sample": ("query-b", "truth-v1", "bed-v1", "reference-a", "v1"),
    "wrong_build_same_lengths": ("query-a", "truth-v1", "bed-v1", "reference-b", "v1"),
    "wrong_mask_release": ("query-a", "truth-v1", "bed-v2", "reference-a", "v1"),
    "wrong_truth_release": ("query-a", "truth-v2", "bed-v1", "reference-a", "v1"),
    "missing_mask": ("query-a", "truth-v1", "missing", "reference-a", "v1"),
    "altered_mask": ("query-a", "truth-v1", "bed-altered", "reference-a", "v1"),
}


def build_fixtures(root, tool):
    for name, sample, alt in (("query-a", "A", "G"), ("query-b", "B", "A"),
                              ("truth-v1", "A", "G"), ("truth-v2", "A", "A")):
        path = root / f"{name}.vcf"
        path.write_text(VCF.format(sample=sample, alt=alt))
        run_tool([*tool, "bgzip", str(path)], root / "bgzip.log")
        run_tool([*tool, "index", str(path.with_suffix(".vcf.gz"))], root / "index.log")
    for name, sequence in (("reference-a", "ACCC" * 10),
                           ("reference-b", "ACGC" + "ACCC" * 9)):
        fasta = root / f"{name}.fa"
        fasta.write_text(f">chr1\n{sequence}\n")
        run_tool([*tool, "format", "-o", str(root / name), str(fasta)], root / "format.log")
    for name, bed in (("bed-v1", "chr1\t0\t40\n"), ("bed-v2", "chr1\t0\t15\n"),
                      ("bed-altered", "chr1\t0\t20\n")):
        (root / f"{name}.bed").write_text(bed)


def run_cases(root, tool):
    def score(directory, output="score"):
        args = ["--baseline", "truth.vcf.gz", "--calls", "query.vcf.gz",
                "--bed-regions", "scope.bed", "--evaluation-regions", "scope.bed",
                "--template", "reference.sdf", "--output", output,
                "--output-mode", "roc-only", "--vcf-score-field", "QUAL"]
        with (directory / "rtg.log").open("w") as log:
            result = subprocess.run([*tool, "vcfeval", *args], cwd=directory,
                                    stdout=log, stderr=subprocess.STDOUT)
        return result.returncode == 0 and (directory / output / "weighted_roc.tsv.gz").is_file()

    outputs = {}
    for name, (query, truth, bed, ref, expected_release) in CASES.items():
        case = root / name
        case.mkdir()
        for role, source in (("truth", truth), ("query", query)):
            for suffix in (".vcf.gz", ".vcf.gz.tbi"):
                (case / f"{role}{suffix}").symlink_to(root / f"{source}{suffix}")
        if (root / f"{bed}.bed").is_file():
            (case / "scope.bed").symlink_to(root / f"{bed}.bed")
        (case / "scoring.fa").symlink_to(root / f"{ref}.fa")
        (case / "reference.sdf").symlink_to(root / ref)
        expected = {
            "truth.vcf.gz": root / f"truth-{expected_release}.vcf.gz",
            "scope.bed": root / f"bed-{expected_release}.bed",
            "query.vcf.gz": root / "query-a.vcf.gz",
            "scoring.fa": root / "reference-a.fa",
        }
        baseline_emitted_score = score(case)
        guarded_rejected = None
        try:
            verify_files(case, [{"path": expected_path, "sha256": digest(source)}
                                for expected_path, source in expected.items()])
        except ValueError as error:
            guarded_rejected = str(error)
        outputs[name] = {
            "valid": name.startswith("correct_"),
            "baseline_emitted_score": baseline_emitted_score,
            "audit_rejection": guarded_rejected,
            "guarded_scoring_completed": guarded_rejected is None and score(case, "guarded-score"),
        }
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--common", required=True, type=Path)
    args = parser.parse_args()
    common = args.common.resolve()
    validate_hashes(common, {JAR_PATH: JAR_SHA256})
    tool = ["java", "-Xmx1g", "-jar", str(common / JAR_PATH)]
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        build_fixtures(root, tool)
        outputs = run_cases(root, tool)
    assert all(result["guarded_scoring_completed"] == result["valid"] for result in outputs.values())
    print(json.dumps(outputs, indent=2))


if __name__ == "__main__":
    main()
