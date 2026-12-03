"""Evaluate 120 trust and context checks over the two frozen HG002 receipts."""

import argparse
from collections import Counter
import json
from pathlib import Path

from biomed.qualified_comparison import SHARED_KEYS, verify_receipt_gap
from biomed.qualified_evidence import read_graph


PINS = {
    "hg002_scorer_sensitivity_autosomes.json": "6631554174e09872ae61a11602f406340fad499ff1efba2ee55ffaf33e01bb16",
    "hg002_scorer_sensitivity_pilot.json": "5d85c24685261a55ccc7c39e07ad28b4e7146efe952e2e7d1ed0895cb7d2afe4",
}


def run(directory, output):
    rows = []
    for filename, digest in PINS.items():
        path = directory / filename
        observations = {row["id"]: row for row in read_graph(path)["measurements"]}
        for key, older in observations.items():
            run_key, variant = key.rsplit("/", 1)
            if not run_key.endswith("/old"):
                continue
            newer_id = run_key.removesuffix("/old") + f"/draft/{variant}"
            newer = observations[newer_id]
            claim = {
                "context": {k: older["context"][k] for k in SHARED_KEYS},
                "releases": [older["context"]["truth_release"], newer["context"]["truth_release"]],
                "delta_pp": 100 * (newer["recall"] - older["recall"]),
            }
            altered = lambda k, value: {**claim, "context": {**claim["context"], k: value}}
            fixtures = (
                ("canonical", "supported", claim, digest, key, newer_id),
                ("wrong_signed_number", "contradicted", {**claim, "delta_pp": claim["delta_pp"] + 1}, digest, key, newer_id),
                ("wrong_receipt_digest", "insufficient", claim, "0" * 64, key, newer_id),
                ("missing_older_endpoint", "insufficient", claim, digest, "missing", newer_id),
                ("missing_newer_endpoint", "insufficient", claim, digest, key, "missing"),
                ("reversed_release_endpoints", "wrong_context", claim, digest, newer_id, key),
                ("wrong_region", "wrong_context", altered("region_sha256", "other-region"), digest, key, newer_id),
                ("wrong_reference", "wrong_context", altered("reference_sha256", "other-reference"), digest, key, newer_id),
                ("wrong_metric", "wrong_context", altered("metric", "precision"), digest, key, newer_id),
                ("missing_scorer", "insufficient", altered("scorer", None), digest, key, newer_id),
            )
            for case, expected, draft, pin, left, right in fixtures:
                decision = verify_receipt_gap(draft, path, pin, left, right)
                if decision["decision"] != expected:
                    raise ValueError(f"{filename}/{key}/{case}: {decision}")
                rows.append({"receipt": filename, "older_endpoint": key, "case": case,
                             "expected": expected, **decision})
    if len(rows) != 120:
        raise ValueError("Expected exactly 120 receipt controls")
    output.write_text(json.dumps({
        "scope": "Receipt-backed generated controls, with no independent text evidence judgments.",
        "cases": len(rows), "passed": len(rows), "decisions": Counter(r["decision"] for r in rows), "results": rows,
    }, indent=2) + "\n")
    print("120 receipt controls passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.directory, args.output)
