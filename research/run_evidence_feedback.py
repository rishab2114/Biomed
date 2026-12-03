"""Queue exact-passage reviews, replay evidence gates, and fit a verifier candidate."""

import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

from biomed.evidence_feedback import check_split, consensus, evidence_fingerprint, select_with_retries
from biomed.section_discovery import load_passages
from research.run_contextual_graph import Encoder, MODEL, MODEL_HASHES
from research.train_passage_verifier import LABELS, SUPPORT_THRESHOLD, pair_features


FEEDBACK_FIELDS = ("proposal_id", "evidence_sha256", "reviewer", "verdict", "reason")
MIN_TEST_PAIRS = 100
TARGET_PRECISION = 0.90


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load(path):
    return json.loads(path.read_bytes())


def read_feedback(path):
    if path is None:
        return []
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if not set(FEEDBACK_FIELDS).issubset(reader.fieldnames or []):
            raise ValueError("Feedback CSV is missing required review columns")
        rows = list(reader)
        if any(None in row or any(row[key] is None for key in FEEDBACK_FIELDS) for row in rows):
            raise ValueError("Feedback CSV has a row with the wrong number of columns")
        return rows


def queue(cards, output):
    with output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FEEDBACK_FIELDS, lineterminator="\n")
        writer.writeheader()
        for card in cards:
            for reviewer in ("reviewer_1", "reviewer_2"):
                writer.writerow({"proposal_id": card["proposal_id"], "evidence_sha256": evidence_fingerprint(card),
                                 "reviewer": reviewer})


def replay(cards, feedback, coordinator, shortlist, budget=3):
    decisions = consensus(cards, feedback)
    by_task_arm = defaultdict(list)
    for card in cards:
        for arm in coordinator[card["proposal_id"]]["arms"]:
            by_task_arm[card["id"], arm].append(card)
    checked = []
    for task, ranks in sorted(shortlist["ranks"].items()):
        for arm, ranking in sorted(ranks.items()):
            options = by_task_arm[task, arm]
            order = {row["paper"]: i for i, row in enumerate(ranking)}
            options.sort(key=lambda card: order[card["candidate_limitation_passage"]["pmcid"]])
            checked.append({"task": task, "arm": arm, **select_with_retries(options, decisions, budget=budget)})
    return {"candidate_cards": len(cards), "max_attempts_per_task_arm": budget,
            "consensus_states": dict(Counter(row["state"] for row in decisions.values())),
            "task_arm_states": dict(Counter(row["state"] for row in checked)),
            "attempts": sum(len(row["attempts"]) for row in checked), "rows": checked}


def evidence_text(cards, folder):
    """Load the exact archived XML and passage that the reviewer was asked to assess."""
    known, evidence = {}, {}
    for card in cards:
        anchor = card["candidate_limitation_passage"]
        paper = anchor["pmcid"]
        if paper not in known:
            path = folder / f"{paper}.xml"
            identifiers, passages = load_passages([path])
            if identifiers != [paper]:
                raise ValueError(f"Unexpected article identifier in {path.name}")
            known[paper] = {p.locator: p for p in passages}
        passage = known[paper][anchor["locator"]]
        if (passage.xml_sha256 != anchor["xml_sha256"] or
                sha256(passage.text.encode("utf-8")).hexdigest() != anchor["passage_sha256"]):
            raise ValueError(f"Evidence bytes changed for {card['proposal_id']}")
        evidence[card["proposal_id"]] = passage.text
    return evidence


def features(rows, encoder):
    texts = list(dict.fromkeys(row[key] for row in rows for key in ("claim", "passage")))
    vectors = dict(zip(texts, encoder.encode(texts), strict=True))
    return pair_features(np.stack([vectors[row["claim"]] for row in rows]),
                         np.stack([vectors[row["passage"]] for row in rows]))


def claim_text(card):
    return " ".join(card[key] for key in ("question", "metric", "data", "comparator", "fixed"))


def score_head(matrix, weights):
    with np.load(weights, allow_pickle=False) as head:
        if tuple(head["labels"].tolist()) != LABELS:
            raise ValueError("Unexpected existing verifier label order")
        logits = matrix @ head["weights"].T + head["bias"]
    raw = np.exp(logits - logits.max(axis=1, keepdims=True))
    return raw / raw.sum(axis=1, keepdims=True)


def measure(scores, labels, cutoff):
    support = LABELS.index("supported")
    accept = (scores.argmax(axis=1) == support) & (scores[:, support] >= cutoff)
    real = np.asarray(labels) == "supported"
    correct, wrong = int((accept & real).sum()), int((accept & ~real).sum())
    positives = int(real.sum())
    return {"cutoff": cutoff, "correct_support": correct, "false_support": wrong,
            "accepted": correct + wrong, "available_positive": positives,
            "precision": correct / (correct + wrong) if correct + wrong else None,
            "recall": correct / positives if positives else None}


def choose_cutoff(scores, labels):
    choices = [measure(scores, labels, step / 100) for step in range(50, 100)]
    feasible = [r for r in choices if r["accepted"] and r["precision"] >= TARGET_PRECISION]
    return max(feasible, key=lambda r: (r["correct_support"], -r["false_support"], r["cutoff"]), default=None)


def supervised_candidate(cards, feedback, xml, split, encoder, incumbent, weights):
    decisions = consensus(cards, feedback)
    held_apart = set(split["exclude_paper_ids"])
    reviewed = [c for c in cards if decisions[c["proposal_id"]]["state"] in LABELS
                and c["candidate_limitation_passage"]["pmcid"] not in held_apart]
    if not reviewed:
        return {"state": "awaiting_reviewed_training_examples", "reviewed_eligible": 0,
                "consensus_states": dict(Counter(row["state"] for row in decisions.values()))}
    rows = [{"id": c["proposal_id"], "label": decisions[c["proposal_id"]]["state"], "family": c["family"],
             "paper_id": c["candidate_limitation_passage"]["pmcid"],
             "passage_sha256": c["candidate_limitation_passage"]["passage_sha256"],
             "question": c["question"], "claim": claim_text(c)} for c in reviewed]
    split_rows = check_split(rows, split["partitions"])
    passages = evidence_text(reviewed, xml)
    for row in rows:
        row["passage"] = passages[row["id"]]
    tr, dev, te = (split_rows[k] for k in ("train", "calibration", "test"))
    trf, devf, tef = (features(partition, encoder) for partition in (tr, dev, te))
    labels = [[r["label"] for r in partition] for partition in (tr, dev, te)]
    fitted = LogisticRegression(class_weight="balanced", max_iter=500).fit(trf, labels[0])
    if tuple(fitted.classes_) != LABELS:
        raise ValueError("Unexpected candidate label order")
    calibrated = choose_cutoff(fitted.predict_proba(devf), labels[1])
    baseline = measure(score_head(tef, incumbent), labels[2], SUPPORT_THRESHOLD)
    result = {"model": MODEL, "encoder_sha256": MODEL_HASHES,
              "split_counts": {group: len(examples) for group, examples in split_rows.items()},
              "family_assignment": split["partitions"], "papers_quarantined_for_split": len(held_apart),
              "minimum_heldout_pairs": MIN_TEST_PAIRS, "target_precision": TARGET_PRECISION,
              "calibration": calibrated, "incumbent_test": baseline}
    if calibrated is None:
        return {**result, "state": "calibration_failed"}
    candidate = measure(fitted.predict_proba(tef), labels[2], calibrated["cutoff"])
    passes = (len(te) >= MIN_TEST_PAIRS and candidate["accepted"] > 0
              and candidate["precision"] >= TARGET_PRECISION
              and candidate["correct_support"] >= baseline["correct_support"]
              and candidate["false_support"] <= baseline["false_support"]
              and (candidate["correct_support"], candidate["false_support"]) !=
                  (baseline["correct_support"], baseline["false_support"]))
    if passes:
        np.savez_compressed(weights, weights=fitted.coef_, bias=fitted.intercept_, labels=fitted.classes_,
                            threshold=calibrated["cutoff"])
    return {**result, "candidate_test": candidate, "state": "eligible_for_review" if passes else "heldout_gate_failed"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="step", required=True)
    for mode, options in (("queue", ()), ("replay", ("coordinator", "shortlist")),
                          ("fit", ("feedback", "xml", "split", "model", "incumbent", "weights"))):
        cli = modes.add_parser(mode)
        for option in ("cards", "output", *options):
            cli.add_argument(f"--{option}", type=Path, required=True)
        if mode == "replay":
            cli.add_argument("--feedback", type=Path)
            cli.add_argument("--budget", type=int, default=3)
    args = parser.parse_args()
    cards = load(args.cards)
    if args.step == "queue":
        queue(cards, args.output)
    elif args.step == "replay":
        save(args.output, replay(cards, read_feedback(args.feedback), load(args.coordinator), load(args.shortlist), args.budget))
    else:
        if args.weights.exists() or args.weights.resolve() == args.incumbent.resolve():
            raise ValueError("Use a new filename for candidate weights")
        result = supervised_candidate(cards, read_feedback(args.feedback), args.xml, load(args.split), Encoder(args.model),
                                      args.incumbent, args.weights)
        result["inputs_sha256"] = {p.name: sha256(p.read_bytes()).hexdigest()
                                   for p in (args.cards, args.feedback, args.split, args.incumbent)}
        save(args.output, result)


if __name__ == "__main__":
    main()
