"""Validate two completed reviewer files and score the counterbalanced pilot."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
from statistics import median

from mvp.validation.build import build


def score(responses, key):
    if len(responses) != 2 or {row.get("seat") for row in responses} != {"A", "B"}:
        raise ValueError("Expected one response for seat A and one for seat B.")
    reviewer_ids = [row.get("reviewer", "") for row in responses]
    if not all(isinstance(code, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,24}", code)
               for code in reviewer_ids) or len(set(reviewer_ids)) != 2:
        raise ValueError("Provide different valid reviewer codes.")

    by_reviewer = {}
    by_task = defaultdict(dict)
    for response in responses:
        if response.get("fingerprint") != key["fingerprint"]:
            raise ValueError("Response does not match the frozen study.")
        answers = response.get("answers", [])
        schedule = key["assignments"][response["seat"]]
        if len(answers) != len(schedule):
            raise ValueError(f"Seat {response['seat']} has incomplete responses.")
        tally = defaultdict(Counter)
        for expected, answer in zip(schedule, answers):
            task, view = expected["id"], expected["view"]
            selected = answer.get("evidence", [])
            available = {row["id"] for row in key["tasks"][task]["facts"]}
            if (answer.get("id"), answer.get("view")) != (task, view):
                raise ValueError("Response does not match the assigned task order.")
            if len(selected) != 2 or len(set(selected)) != 2 or not set(selected) <= available:
                raise ValueError(f"Invalid evidence selection for {task}.")
            elapsed, decision = answer.get("elapsed_ms"), answer.get("decision")
            if type(elapsed) is not int or elapsed <= 0 or decision not in {"accept", "reject"}:
                raise ValueError(f"Invalid duration or decision for {task}.")
            gold = key["answer_key"][task]
            correct = decision == gold["decision"]
            sufficient = set(selected) == set(gold["evidence"])
            wrong_accept = gold["decision"] == "reject" and decision == "accept"
            result = {
                "correct_decision": correct, "evidence_match": sufficient,
                "verified": correct and sufficient, "unsafe_accept": wrong_accept, "elapsed_ms": elapsed,
            }
            by_task[task][view] = result
            tally[view].update({
                "tasks": 1, "correct_decisions": correct, "verified_decisions": correct and sufficient,
                "incorrect_accepts": wrong_accept,
            })
        by_reviewer[response["reviewer"]] = dict(tally)

    paired = Counter()
    matched_deltas = []
    totals = defaultdict(Counter)
    for arms in by_task.values():
        report, graph = arms["report"], arms["graph"]
        both_correct = report["verified"] and graph["verified"]
        if both_correct:
            paired["both_verified"] += 1
            matched_deltas.append(graph["elapsed_ms"] - report["elapsed_ms"])
        elif graph["verified"]:
            paired["graph_only"] += 1
        elif report["verified"]:
            paired["report_only"] += 1
        else:
            paired["neither_verified"] += 1
    for reviewer in by_reviewer.values():
        for view, outcomes in reviewer.items():
            totals[view].update(outcomes)
    return {
        "study_fingerprint": key["fingerprint"],
        "by_view": {view: dict(tally) for view, tally in totals.items()},
        "paired_verification": {k: paired[k] for k in
                                ("both_verified", "graph_only", "report_only", "neither_verified")},
        "median_graph_minus_report_seconds_on_both_verified_tasks": (
            median(matched_deltas) / 1000 if matched_deltas else None
        ),
        "by_reviewer": by_reviewer,
        "by_task": by_task,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("responses", nargs=2, type=Path)
    cli.add_argument("--key", type=Path)
    args = cli.parse_args()
    key = json.loads(args.key.read_text()) if args.key else build()[1]
    data = [json.loads(path.read_text()) for path in args.responses]
    print(json.dumps(score(data, key), indent=2))


if __name__ == "__main__":
    main()
