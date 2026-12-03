"""Record the completed evaluation and bind it to a staged catalog growth round."""

import argparse
from hashlib import sha256
import json
from pathlib import Path


def record(eval_path, manifest_path, output_path):
    evaluation = eval_path.read_bytes()
    report = json.loads(evaluation)
    manifest_raw = manifest_path.read_bytes()
    manifest = json.loads(manifest_raw)
    payload = manifest_path.with_suffix(".jsonl").read_bytes()
    if sha256(payload).hexdigest() != manifest["catalog_sha256"]:
        raise ValueError("Catalog payload differs from the staged manifest")
    if "query_count" in report:
        count, queries, metrics, scope = (report[key] for key in ("query_count", "query_metrics", "scores", "scope"))
    else:
        count, queries, metrics, scope = (report[key] for key in ("evaluable_claims", "by_claim", "retrieval", "candidate_corpus"))
        if len({row["id"] for row in queries}) != count or any(set(row["methods"]) != set(metrics) for row in queries):
            raise ValueError("Open SciFact receipt must have distinct claims and complete per-method results")
    if count < 100 or len(queries) != count or not metrics:
        raise ValueError("Round requires at least 100 evaluated queries with complete per-query scores")
    output_path.write_text(json.dumps({
        "round": manifest["round"], "evaluation": eval_path.name,
        "evaluation_sha256": sha256(evaluation).hexdigest(), "evaluation_scope": scope,
        "held_evaluation_query_count": count, "growth_manifest": manifest_path.name,
        "growth_manifest_sha256": sha256(manifest_raw).hexdigest(),
        "previous_total": manifest["previous_total"], "total": manifest["total"],
        "release_note": "This binds the catalog promotion to a completed round. The evaluation corpus is recorded in the evaluation receipt.",
    }, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evaluation", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    record(args.evaluation, args.manifest, args.output)
