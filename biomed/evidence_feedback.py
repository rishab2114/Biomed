"""Bind passage judgments to immutable proposal evidence and retry distinct sources."""

from collections import defaultdict
from hashlib import sha256
import json


JUDGMENTS = ("contradicted", "insufficient", "supported")
PARTITIONS = ("train", "calibration", "test")


def evidence_fingerprint(card):
    """Changing the question, required scope, or passage invalidates a prior review."""
    fields = {key: card[key] for key in ("proposal_id", "question", "family", "data", "metric", "fixed", "comparator",
                                         "candidate_limitation_passage")}
    raw = json.dumps(fields, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(raw).hexdigest()


def consensus(cards, feedback):
    by_id = {card["proposal_id"]: card for card in cards}
    if len(by_id) != len(cards):
        raise ValueError("Duplicate proposal IDs")
    votes = defaultdict(dict)
    for row in feedback:
        if not row["verdict"].strip():
            continue
        key, reviewer = row["proposal_id"], row["reviewer"].strip()
        if key not in by_id or not reviewer or row["verdict"] not in JUDGMENTS or not row["reason"].strip():
            raise ValueError("A completed review needs a valid proposal, reviewer, verdict, and rationale")
        if row["evidence_sha256"] != evidence_fingerprint(by_id[key]):
            raise ValueError(f"Review no longer matches the exact evidence for {key}")
        if reviewer.casefold() in votes[key]:
            raise ValueError(f"Duplicate review for {key} by {reviewer}")
        votes[key][reviewer.casefold()] = row["verdict"]
    result = {}
    for key in by_id:
        verdicts = set(votes[key].values())
        count = len(votes[key])
        if len(verdicts) > 1:
            state = "review_disagreement"
        elif count < 2:
            state = "awaiting_independent_reviews"
        else:
            state = next(iter(verdicts))
        result[key] = {"state": state, "reviews": count}
    return result


def select_with_retries(cards, decisions, budget=3):
    """Try a bounded number of distinct passage anchors, stopping at reviewed support."""
    if budget < 1:
        raise ValueError("Retry budget must be positive")
    trace, seen = [], set()
    for card in cards:
        key = card["proposal_id"]
        anchor = card["candidate_limitation_passage"]
        signature = (anchor["pmcid"], anchor["passage_sha256"])
        if signature in seen:
            continue
        if len(trace) >= budget:
            break
        seen.add(signature)
        state = decisions[key]["state"]
        trace.append({"proposal_id": key, "passage_sha256": signature[1], "state": state})
        if state == "supported":
            return {"state": "reviewed_source_support", "selected": key, "attempts": trace}
    return {"state": "abstained", "selected": None, "attempts": trace}


def check_split(examples, assignment):
    """Require disjoint families and reject exact paper, question, or passage leakage."""
    groups = {p: [] for p in PARTITIONS}
    ownership = {}
    for row in examples:
        partition = assignment.get(row["family"])
        if partition not in groups:
            raise ValueError(f"No frozen partition for {row['family']}")
        signatures = (("paper", row["paper_id"]), ("passage", row["passage_sha256"]),
                      ("question", " ".join(row["question"].casefold().split())))
        for signature in signatures:
            if ownership.setdefault(signature, partition) != partition:
                raise ValueError(f"{signature[0]} leakage between partitions")
        groups[partition].append(row)
    for name, rows in groups.items():
        labels = {row["label"] for row in rows}
        if "supported" not in labels or not (labels - {"supported"}):
            raise ValueError(f"{name} needs reviewed positive and negative examples")
    if {row["label"] for row in groups["train"]} != set(JUDGMENTS):
        raise ValueError("Training needs reviewed examples of all three judgments")
    return groups
