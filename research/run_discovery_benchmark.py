"""Rank dated research-design transfers and export a blinded proposal review."""

import argparse
from collections import defaultdict
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from biomed.section_discovery import _outer_routes
from research.evaluate_open_verifier import make_index
from research.run_contextual_graph import Encoder, MODEL, QUERY_PREFIX


ARMS = ("bm25", "dense", "hybrid", "nested", "shuffled_nested")
REVIEW_ARMS = ("hybrid", "nested", "shuffled_nested")
DIMENSIONS = ("source_support", "transfer_fit", "feasibility", "falsifiability")
PRIOR_ART = ("already_demonstrated", "related_only", "no_exact_match_found", "uncertain")


def save(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def validate(panel):
    for source in panel["sources"].values():
        date.fromisoformat(source["date"])
        if not source["url"].startswith("https://") or not source["evidence"].strip():
            raise ValueError("Each source needs a public locator and an evidence card")
    methods = panel["methods"]
    if len(methods) != len({method["id"] for method in methods}):
        raise ValueError("Duplicate method ID")
    for method in methods:
        if method["source"] not in panel["sources"]:
            raise ValueError("Missing method source")
    tasks = panel["historical"] + panel["prospective"]
    if len(tasks) != len({row["id"] for row in tasks}):
        raise ValueError("Duplicate task ID")
    for task in tasks:
        cutoff = date.fromisoformat(task["cutoff"])
        source = panel["sources"][task["limitation"]]
        if date.fromisoformat(source["date"]) > cutoff:
            raise ValueError(f"Limitation appeared after cutoff for {task['id']}")
        for key in ("question", "data", "comparator", "fixed", "metric"):
            if not task[key].strip():
                raise ValueError(f"Missing {key} for {task['id']}")


def eligible(task, methods, sources):
    cutoff = date.fromisoformat(task["cutoff"])
    return [m for m in methods if m["source"] != task["limitation"]
            and date.fromisoformat(sources[m["source"]]["date"]) <= cutoff]


def ordered(scores):
    return sorted(scores, key=lambda key: (-float(scores[key]), key))


def fuse(*ranks):
    values = defaultdict(float)
    for weight, ranking in ranks:
        for rank, key in enumerate(ranking, 1):
            values[key] += weight / (60 + rank)
    return ordered(values)


def rank_panel(panel, encoder):
    validate(panel)
    sources = panel["sources"]
    rng = np.random.default_rng(18219)
    rows = []
    for task in panel["historical"] + panel["prospective"]:
        anchor = task["limitation"]
        candidates = eligible(task, panel["methods"], sources)
        ids = sorted({anchor, *(m["source"] for m in candidates)})
        paper = dict(zip(ids, encoder.encode([f"{sources[i]['title']}. {sources[i]['evidence']}" for i in ids]), strict=True))
        passage = dict(zip(ids, encoder.encode([sources[i]["evidence"] for i in ids]), strict=True))
        question = f"{task['question']} {task['data']}. Measure {task['metric']}. {sources[anchor]['evidence']}"
        query = encoder.encode([QUERY_PREFIX + question])[0]
        documents = {m["id"]: [sources[m["source"]]["title"], sources[m["source"]]["evidence"]] for m in candidates}
        names, cv, bm, *_ = make_index(documents, min_df=1)
        lexical = ordered(dict(zip(names, (cv.transform([question]) @ bm.T).toarray()[0], strict=True)))
        dense = ordered({m["id"]: query @ paper[m["source"]] for m in candidates})
        hybrid = fuse((.35, lexical), (.65, dense))

        candidate_sources = {m["source"] for m in candidates}
        routes = _outer_routes(passage[anchor], anchor, candidate_sources, paper, query, len(candidate_sources),
                               from_passage=True)
        bridges = {}
        for m in candidates:
            source = m["source"]
            inner_score = float(passage[anchor] @ passage[source])
            bridges[m["id"]] = {"outer": routes[source], "inner_cosine": inner_score,
                                "score": .5 * routes[source]["score"] + .5 * inner_score}
        graph = ordered({key: value["score"] for key, value in bridges.items()})
        shuffled = rng.permutation(graph).tolist()
        rankings = {"bm25": lexical, "dense": dense, "hybrid": hybrid, "nested": fuse((.5, hybrid), (.5, graph)),
                    "shuffled_nested": fuse((.5, hybrid), (.5, shuffled))}
        expected = set(documents)
        if any(len(order) != len(expected) or set(order) != expected for order in rankings.values()):
            raise ValueError("Ranking arms differed in their candidate set")
        rows.append({"id": task["id"], "cutoff": task["cutoff"], "eligible": sorted(expected), "rankings": rankings,
                     "bridges": bridges})
    return rows


def review_packet(panel, rows):
    methods = {method["id"]: method for method in panel["methods"]}
    rankings = {row["id"]: row["rankings"] for row in rows}
    rng = np.random.default_rng(629801)
    cards, key = [], {}
    for task in panel["prospective"]:
        order = rankings[task["id"]]
        arms_by_method = defaultdict(list)
        for arm in REVIEW_ARMS:
            arms_by_method[order[arm][0]].append(arm)
        for method_id in rng.permutation(sorted(arms_by_method)).tolist():
            method = methods[method_id]
            source = panel["sources"][method["source"]]
            limitation = panel["sources"][task["limitation"]]
            identifier = f"{task['id']}-{rng.integers(10000, 100000)}"
            missing = sorted(set(method["requirements"]) - set(task["fields"]))
            cards.append({"proposal_id": identifier, "task_id": task["id"], "question": task["question"],
                          "data": task["data"], "comparator": task["comparator"], "hold_fixed": task["fixed"],
                          "change": method["intervention"], "metric": task["metric"],
                          "falsifier": "The claimed improvement is absent if the preregistered comparison shows no practical gain on the stated outcome, or the result reverses on the held-out regions or groups where available.",
                          "missing_declared_inputs": missing, "method_source": source, "limitation_source": limitation})
            key[identifier] = {"method": method_id, "arms": arms_by_method[method_id]}
    return cards, key


def write_review(output, cards, key):
    save(output / "discovery_blind_cards.json", cards)
    save(output / "discovery_review_key.json", key)
    with (output / "discovery_review_scores.csv").open("w", newline="", encoding="utf-8") as stream:
        columns = ("proposal_id", "reviewer", *DIMENSIONS, "prior_art", "prior_art_urls", "prior_art_search", "reason")
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for proposal in cards:
            for reviewer in ("reviewer_1", "reviewer_2"):
                writer.writerow({"proposal_id": proposal["proposal_id"], "reviewer": reviewer})


def score_history(panel, rows, outcomes):
    tasks = {task["id"]: task for task in panel["historical"]}
    predicted = {row["id"]: row for row in rows}
    if tasks.keys() != outcomes.keys():
        raise ValueError("Historical outcome keys do not match the historical panel")
    result = []
    for name, task in tasks.items():
        outcome = outcomes[name]
        if date.fromisoformat(outcome["date"]) <= date.fromisoformat(task["cutoff"]):
            raise ValueError(f"Outcome was public at the cutoff for {name}")
        ranks = {}
        for arm in ARMS:
            order = predicted[name]["rankings"][arm]
            if outcome["method"] not in order:
                raise ValueError(f"Historical method missing from the dated candidate panel for {name}")
            ranks[arm] = order.index(outcome["method"]) + 1
        result.append({"id": name, "family": outcome["family"], "eligible": len(predicted[name]["eligible"]),
                       "outcome_url": outcome["url"], "ranks": ranks})
    total = len(result)
    stats = {arm: {"hit_at_1": sum(row["ranks"][arm] == 1 for row in result),
                   "hit_at_3": sum(row["ranks"][arm] <= 3 for row in result),
                   "mrr": sum(1 / row["ranks"][arm] for row in result) / total} for arm in ARMS}
    random_expected = {f"hit_at_{k}": sum(min(k, row["eligible"]) / row["eligible"] for row in result) for k in (1, 3)}
    return {"cases": total, "metrics": stats, "uniform_random_expected_hits": random_expected, "rows": result}


def check_review(cards, key, judgments):
    expected = {card["proposal_id"] for card in cards}
    if expected != key.keys():
        raise ValueError("Blind cards and arm key disagree")
    reviews = defaultdict(dict)
    for row in judgments:
        if row["proposal_id"] not in expected or not row["reviewer"].strip():
            raise ValueError("Invalid proposal or reviewer ID")
        if row["reviewer"] in reviews[row["proposal_id"]]:
            raise ValueError("Duplicate review")
        scores = [int(row[name]) for name in DIMENSIONS]
        if any(score not in (0, 1, 2) for score in scores) or row["prior_art"] not in PRIOR_ART or not row["reason"].strip():
            raise ValueError("Review missing a valid score, prior-art verdict or rationale")
        if row["prior_art"] in ("already_demonstrated", "related_only") and not row["prior_art_urls"].strip():
            raise ValueError("Prior-art verdict needs a source locator")
        if row["prior_art"] == "no_exact_match_found" and not row["prior_art_search"].strip():
            raise ValueError("A no-match verdict needs a dated search record")
        reviews[row["proposal_id"]][row["reviewer"]] = (scores, row["prior_art"])
    if any(len(reviews[i]) != 2 for i in expected):
        raise ValueError("Each proposal needs two completed independent reviews")
    outcomes = {}
    for identifier in expected:
        scored = list(reviews[identifier].values())
        outcomes[identifier] = {"passes_quality": all(min(ratings) == 2 for ratings, _ in scored),
                                "prior_art_agrees": scored[0][1] == scored[1][1],
                                "prior_art": sorted({verdict for _, verdict in scored})}
    by_arm = {}
    for arm in REVIEW_ARMS:
        subset = [value for identifier, value in outcomes.items() if arm in key[identifier]["arms"]]
        by_arm[arm] = {"proposals": len(subset), "passes_quality": sum(p["passes_quality"] for p in subset),
                       "passes_quality_without_exact_match_found": sum(p["passes_quality"] and p["prior_art"] == ["no_exact_match_found"] for p in subset)}
    return {"reviewed_unique_proposals": len(outcomes), "by_arm": by_arm, "proposals": outcomes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="step", required=True)
    rank = cmd.add_parser("rank")
    rank.add_argument("--panel", type=Path, required=True)
    rank.add_argument("--model", type=Path, required=True)
    rank.add_argument("--output", type=Path, required=True)
    historical = cmd.add_parser("historical")
    for flag in ("panel", "predictions", "outcomes", "output"):
        historical.add_argument(f"--{flag}", type=Path, required=True)
    review = cmd.add_parser("review")
    for flag in ("cards", "key", "judgments", "output"):
        review.add_argument(f"--{flag}", type=Path, required=True)
    args = parser.parse_args()
    if args.step == "rank":
        raw = args.panel.read_bytes()
        panel = json.loads(raw)
        args.output.mkdir(parents=True, exist_ok=True)
        rows = rank_panel(panel, Encoder(args.model))
        save(args.output / "discovery_predictions.json", {"model": MODEL, "panel_sha256": sha256(raw).hexdigest(), "rows": rows})
        write_review(args.output, *review_packet(panel, rows))
    elif args.step == "historical":
        raw = args.panel.read_bytes()
        predictions = json.loads(args.predictions.read_bytes())
        if predictions["panel_sha256"] != sha256(raw).hexdigest():
            raise ValueError("Panel differs from the frozen predictions")
        report = score_history(json.loads(raw), predictions["rows"], json.loads(args.outcomes.read_bytes()))
        report["predictions_sha256"] = sha256(args.predictions.read_bytes()).hexdigest()
        save(args.output, report)
        print(json.dumps(report, indent=2))
    else:
        with args.judgments.open(newline="", encoding="utf-8") as stream:
            report = check_review(json.loads(args.cards.read_bytes()), json.loads(args.key.read_bytes()), csv.DictReader(stream))
        save(args.output, report)


if __name__ == "__main__":
    main()
