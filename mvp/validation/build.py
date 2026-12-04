"""Generate the reviewer app and its separate coordinator key."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mvp.build import load_cases  # noqa: E402

HERE = Path(__file__).resolve().parent

TRIALS = (
    ("T01", "HG002", "query", "Both reports used the same query callset.", True),
    ("T02", "HG002", "regions", "Both scores use identical assessed coordinates.", False),
    ("T03", "HG003", "release", "Each truth file belongs to its stated benchmark release.", False),
    ("T04", "HG003", "regions", "Both scores use identical assessed coordinates.", True),
    ("T05", "HG005", "release", "Each truth file belongs to its stated benchmark release.", True),
    ("T06", "HG005", "reference", "Both runs use the same reference build and FASTA.", False),
    ("T07", "HG007", "reference", "Both runs use the same reference build and FASTA.", True),
    ("T08", "HG007", "query", "Both reports used the same query callset.", False),
)

# Each interface sees two valid and two invalid claims per reviewer. Every task
# is seen in both interfaces across the pair, with no same-task repetition.
GRAPH_A = {"T01", "T02", "T07", "T08"}
ORDERS = {
    "A": ("T01", "T03", "T02", "T04", "T07", "T05", "T08", "T06"),
    "B": ("T07", "T05", "T08", "T06", "T01", "T03", "T02", "T04"),
}


def fact_rows(case, scope, trial_id, fixtures):
    rows = []
    for i, release in enumerate(case["releases"]):
        side = "A" if i == 0 else "B"
        run_scope = "all" if trial_id == "T02" and i == 1 else scope
        run = release["scopes"][run_scope]
        result = run["metrics"]["indel"]
        query = fixtures["HG005"]["query"] if trial_id == "T08" and i == 1 else case["query"]
        incorrect_build = trial_id == "T06" and i == 1
        truth_version = case["releases"][0]["label"] if trial_id == "T03" and i == 1 else release["label"]
        facts = {
            "sample": ("Sample", case["id"]),
            "query": ("Fixed query callset", f"Query SHA-256 {query['sha256']}"),
            "reference": ("Scoring reference", (
                "GRCh37 · FASTA checksum unavailable"
                if incorrect_build else f"GRCh38 autosomes · FASTA SHA-256 {case['reference']['sha256']}"
            )),
            "release": ("Benchmark release", f"Report label {release['label']} · Truth file release {truth_version}"),
            "regions": ("Assessed regions", f"{run['bp']:,} bases · BED SHA-256 {run['mask_sha256']}"),
            "score": ("Measured score", f"Indel recall {result['recall']:.3%} · {result['truth_total']:,.0f} truth variants"),
        }
        rows.extend({"id": f"{side}-{key}", "side": side, "title": label, "text": value}
                    for key, (label, value) in facts.items())
    return rows


def build():
    cases = {case["id"]: case for case in load_cases()}
    tasks = {}
    answer_key = {}
    for trial, sample, field, statement, answer in TRIALS:
        tasks[trial] = {"sample": sample, "claim": statement, "facts": fact_rows(cases[sample], "shared", trial, cases)}
        answer_key[trial] = {"decision": "accept" if answer else "reject",
                             "evidence": [f"A-{field}", f"B-{field}"]}
    assignments = {
        seat: [{"id": trial, "view": "graph" if ((trial in GRAPH_A) == (seat == "A")) else "report"}
               for trial in order]
        for seat, order in ORDERS.items()
    }
    packet = {"version": 1, "tasks": tasks, "assignments": assignments}
    fingerprint = hashlib.sha256(json.dumps(packet, sort_keys=True).encode()).hexdigest()
    return {**packet, "fingerprint": fingerprint}, {**packet, "fingerprint": fingerprint, "answer_key": answer_key}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, default=HERE / "biomed-graph-review.html")
    cli.add_argument("--key", type=Path)
    args = cli.parse_args()
    packet, key = build()
    html = (HERE / "index.html").read_text()
    html = html.replace("<!-- CSS -->", (HERE.parent / "app.css").read_text() +
                        (HERE / "study.css").read_text(), 1)
    html = html.replace("<!-- DATA -->", json.dumps(packet, ensure_ascii=False).replace("<", "\\u003c"), 1)
    html = html.replace("<!-- JS -->", (HERE / "study.js").read_text(), 1)
    args.output.write_text(html)
    if args.key:
        args.key.write_text(json.dumps(key, indent=2) + "\n")


if __name__ == "__main__":
    main()
