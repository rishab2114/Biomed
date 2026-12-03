"""Validate completed blinded ballots and summarize paired review outcomes."""

import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from research.run_graph_source_audit import compare, cards, read


ROOT = Path(__file__).parent
ASSIGNMENT_FIELDS = ("reviewer", "round", "task_id", "packet_id")


def assignments(path):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    indexed = {tuple(row[field] for field in ASSIGNMENT_FIELDS): row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError(f"duplicate assignments: {path}")
    return indexed


def outcomes(ballot, key_by_id):
    paired = defaultdict(dict)
    for identity, row in ballot.items():
        reviewer, _, task_id, packet_id = identity
        entry = key_by_id[packet_id]
        if entry["question_id"] != task_id:
            raise ValueError(f"packet/question mismatch: {packet_id}")
        elapsed = float(row["elapsed_seconds"])
        valid = row["valid_decision"].strip().lower()
        critical = row["critical_error"].strip().lower()
        citations = row["citations_correct"].strip().lower()
        if not math.isfinite(elapsed) or elapsed <= 0 or not critical or not all(
            field in {"yes", "no"} for field in (valid, citations)
        ):
            raise ValueError(f"incomplete or invalid review: {identity}")
        arm = entry["arm"]
        pair = paired[reviewer, task_id]
        if arm in pair:
            raise ValueError(f"duplicate arm: {identity}")
        pair[arm] = {
            "elapsed": elapsed, "critical": critical != "none",
            "approved": valid == "yes" and citations == "yes" and critical == "none",
        }
    if len(paired) != 48 or any(set(pair) != {"graph", "keyword"} for pair in paired.values()):
        raise ValueError("expected two complete method reviews per task per reviewer")
    return paired


def summarize(ballots, template, key):
    if ballots.keys() != template.keys():
        raise ValueError("ballots must cover the frozen assignment exactly")
    compare(cards(), key)
    pairs = outcomes(ballots, {row["packet_id"]: row for row in key["records"]})
    approved = Counter()
    critical = Counter()
    paired = Counter()
    time_differences = []
    decisions_by_task = defaultdict(dict)
    for (reviewer, task), arms in pairs.items():
        decisions_by_task[task][reviewer] = {arm: row["approved"] for arm, row in arms.items()}
        for arm, row in arms.items():
            approved[arm] += row["approved"]
            critical[arm] += row["critical"]
        graph, keyword = arms["graph"], arms["keyword"]
        if graph["approved"] and keyword["approved"]:
            paired["both_approved"] += 1
            time_differences.append(graph["elapsed"] - keyword["elapsed"])
        elif graph["approved"]:
            paired["graph_only"] += 1
        elif keyword["approved"]:
            paired["keyword_only"] += 1
        else:
            paired["neither_approved"] += 1
    disagreements = {arm: sum(len({row[arm] for row in reviewers.values()}) > 1
                              for reviewers in decisions_by_task.values())
                     for arm in ("graph", "keyword")}
    return {
        "reviewer_task_pairs": len(pairs),
        "reviewers": len({reviewer for reviewer, _ in pairs}),
        "tasks": len(decisions_by_task),
        "approved_decisions": dict(approved),
        "critical_errors": dict(critical),
        "paired_approvals": {k: paired[k] for k in ("both_approved", "graph_only", "keyword_only", "neither_approved")},
        "median_graph_minus_keyword_seconds_when_both_approved": median(time_differences) if time_differences else None,
        "reviewer_disagreements_by_arm": disagreements,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ballots", required=True, type=Path)
    args = parser.parse_args()
    result = summarize(assignments(args.ballots), assignments(ROOT / "review_ballots.csv"),
                       read(ROOT / "hg002_review_key.json"))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
