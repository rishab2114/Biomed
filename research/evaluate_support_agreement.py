"""Check whether agreement across evidence views reduces false support labels."""

import argparse
from collections import Counter
from pathlib import Path
import json

from research.compare_verifier_context import collect_pairs
from research.evaluate_cross_encoder import checksum, model_results, MODEL_HASHES
from research.train_passage_verifier import extract_source, passage, SUPPORT_THRESHOLD


def evaluate(archive, previous, model, output):
    prior = json.loads(previous.read_bytes())
    if checksum(archive) != prior["source_sha256"]:
        raise ValueError("Different source archive")
    corpus, _, dev = extract_source(archive)
    rows = collect_pairs(dev)
    accepted = {}
    for arm in ("lexical_window", "abstract_context"):
        pairs = [(passage(claim, corpus[doc])[0] if arm == "lexical_window"
                  else " ".join(corpus[doc]), claim) for claim, doc, _, _ in rows]
        labels, probs, _ = model_results(model, pairs)
        accepted[arm] = {i for i, p in enumerate(probs)
                         if labels[p.argmax()] == "supported" and max(p) >= SUPPORT_THRESHOLD}
        if len(accepted[arm]) != prior["results"][arm]["high_confidence_support"]["accepted"]:
            raise ValueError("Acceptance count changed from the pinned replay")
    accepted["both_views"] = accepted["lexical_window"] & accepted["abstract_context"]
    summary = {}
    for arm, ids in accepted.items():
        counts = Counter(rows[i][2] for i in ids)
        support = counts["supported"]
        summary[arm] = {"accepted": len(ids), "supported": support,
                        "false_support": len(ids) - support,
                        "precision": support / len(ids) if ids else None,
                        "coverage": len(ids) / len(rows), "reference_labels": counts}
        print(arm, summary[arm], flush=True)
    output.write_text(json.dumps({
        "model_sha256": MODEL_HASHES, "previous_receipt_sha256": checksum(previous), "pairs": len(rows),
        "threshold": SUPPORT_THRESHOLD, "results": summary,
        "scope": "Same cited SciFact development pairs; descriptive triage comparison only.",
    }, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "previous", "model", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    evaluate(args.archive, args.previous, args.model, args.output)
