"""Score a proposed scientific claim and a supplied passage for human review."""

import argparse
import json
from pathlib import Path

import numpy as np

from research.run_contextual_graph import Encoder
from research.train_passage_verifier import LABELS, pair_features


def score(claim, passage, model_dir, weights):
    if not claim.strip() or not passage.strip():
        raise ValueError("Supply both the claim and its evidence passage")
    vectors = Encoder(model_dir).encode([claim, passage])
    features = pair_features(vectors[:1], vectors[1:])
    with np.load(weights, allow_pickle=False) as head:
        labels = head["labels"].tolist()
        if tuple(labels) != LABELS:
            raise ValueError("Unexpected verifier labels")
        logits = (features @ head["weights"].T + head["bias"])[0]
    raw = np.exp(logits - logits.max())
    scores = raw / raw.sum()
    return {
        "suggested_label": labels[int(np.argmax(scores))],
        "model_scores": dict(zip(labels, map(float, scores))),
        "disposition": "human_review_required",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--claim", required=True)
    parser.add_argument("--passage-file", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--weights", type=Path, required=True)
    args = parser.parse_args()
    result = score(args.claim, args.passage_file.read_text(), args.model, args.weights)
    print(json.dumps(result, indent=2))
