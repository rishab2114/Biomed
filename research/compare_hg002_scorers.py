"""Run pinned RTG vcfeval and hap.py xcmp on identical preflighted HG002 inputs."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import os
from pathlib import Path
import subprocess

from biomed.benchmark import digest, read_roc


def run_tool(command, log, env=None):
    with log.open("wb") as stream:
        subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=True, env=env)


def score_rtg(directory, output, tool, template, version, stratum):
    bed = directory / f"{stratum}.bed"
    name = f"rtg-{version}-{stratum}"
    job = output / name
    run_tool([
        "java", "-Xmx3g", "-jar", str(tool), "vcfeval",
        "--output-mode", "split", "--ref-overlap", "--vcf-score-field", "QUAL",
        "--roc-subset", "snp,indel", "--threads", "2",
        "--baseline", str(directory / f"{version}.{stratum}.vcf.gz"),
        "--calls", str(directory / f"query.{stratum}.vcf.gz"),
        "--template", str(template), "--bed-regions", str(bed), "--evaluation-regions", str(bed),
        "--output", str(job),
    ], output / f"{name}.log")
    result = {}
    for label in ("snp", "indel"):
        path = job / f"{label}_roc.tsv.gz"
        result[label] = {**read_roc(path), "output_sha256": digest(path)}
    return result


def score_xcmp(directory, output, happy, version, stratum):
    name = f"xcmp-{version}-{stratum}"
    job = output / name
    env = {**os.environ, "PATH": f"{happy.parent}{os.pathsep}{os.environ['PATH']}"}
    env.pop("PYTHONPATH", None)
    run_tool([
        str(happy), str(directory / f"{version}.{stratum}.vcf.gz"),
        str(directory / f"query.{stratum}.vcf.gz"),
        "-r", str(directory / "pilot.fa"), "-f", str(directory / f"{stratum}.bed"),
        "-o", str(job), "--engine", "xcmp", "--threads", "2", "--no-roc",
    ], output / f"{name}.log", env)
    path = job.with_suffix(".summary.csv")
    with path.open(newline="") as source:
        rows = {(row["Type"], row["Filter"]): row for row in csv.DictReader(source)}
    result = {}
    for label in ("snp", "indel"):
        row = rows[(label.upper(), "PASS")]
        query_total = int(row["QUERY.TOTAL"])
        query_unknown = int(row["QUERY.UNK"])
        query_fp = int(row["QUERY.FP"])
        truth_tp, truth_fn = int(row["TRUTH.TP"]), int(row["TRUTH.FN"])
        if truth_tp + truth_fn != int(row["TRUTH.TOTAL"]):
            raise ValueError(f"xcmp truth denominator does not reconcile: {path.name}")
        result[label] = {
            "truth_total": int(row["TRUTH.TOTAL"]), "true_positives_baseline": int(row["TRUTH.TP"]),
            "false_negatives": int(row["TRUTH.FN"]), "query_total": query_total,
            "true_positives_call": query_total - query_fp - query_unknown, "false_positives": query_fp,
            "query_unknown": query_unknown,
            "recall": float(row["METRIC.Recall"]), "precision": float(row["METRIC.Precision"]),
            "output_sha256": digest(path),
        }
    return result


def run(directory, output, tool, template, happy, receipt):
    preflight = json.loads((directory / "preflight.json").read_bytes())
    for name, expected in preflight["sha256"].items():
        if digest(directory / name) != expected:
            raise ValueError(f"Staged input changed: {name}")
    output.mkdir(parents=True, exist_ok=True)
    jobs = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        for scope in preflight["scopes_bp"]:
            for release in ("old", "draft"):
                jobs["rtg", scope, release] = pool.submit(score_rtg, directory, output, tool, template, release, scope)
                jobs["xcmp", scope, release] = pool.submit(score_xcmp, directory, output, happy, release, scope)
        scores = {"/".join(key): job.result() for key, job in jobs.items()}
    deltas = {
        scope: {
            method: 100 * (scores[f"{method}/{scope}/draft"]["indel"]["recall"]
                           - scores[f"{method}/{scope}/old"]["indel"]["recall"])
            for method in ("rtg", "xcmp")
        }
        for scope in preflight["scopes_bp"]
    }
    receipt.write_text(json.dumps({
        "status": "comparison_complete", "source": preflight, "scores": scores,
        "old_release": "v4.2.1", "draft_release": "v5.0q draft",
        "rtg_jar_sha256": digest(tool), "happy_entrypoint_sha256": digest(happy),
        "draft_minus_old_indel_recall_pp": deltas,
        "xcmp_minus_rtg_gap_pp": {scope: row["xcmp"] - row["rtg"] for scope, row in deltas.items()},
    }, indent=2) + "\n")
    print(json.dumps(deltas, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("directory", "output", "tool", "template", "happy", "receipt"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    run(*(getattr(args, name).resolve() for name in ("directory", "output", "tool", "template", "happy", "receipt")))
