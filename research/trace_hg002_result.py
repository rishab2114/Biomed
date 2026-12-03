"""Trace a measured release comparison back to its inputs and question."""

import argparse
import json
from pathlib import Path

from biomed.qualified_evidence import read_graph, verify_measurement


def trace(receipt):
    graph = read_graph(receipt)
    reports = {edge["to"]: edge["from"] for edge in graph["edges"] if edge["relation"] == "reports_measurement"}
    relations = ("uses_callset", "uses_reference", "evaluates_on", "compares_against",
                 "runs_scorer", "documented_by")
    observed = {item["id"]: item for item in graph["measurements"]}
    older, newer = (observed[f"Measurement:rtg/difficult/{release}/indel"] for release in ("old", "draft"))
    old_scope, new_scope = older["context"], newer["context"]
    changes = [key for key in old_scope if old_scope[key] != new_scope[key]]
    if changes != ["truth_release"]:
        raise ValueError(f"Comparison mixes contexts: {changes}")
    endpoints = []
    for obs in (older, newer):
        run = reports[obs["id"]]
        inputs = {edge["relation"]: edge["to"] for edge in graph["edges"] if edge["from"] == run
                  and edge["relation"] in relations}
        if set(inputs) != set(relations):
            raise ValueError(f"Incomplete run provenance: {run}")
        endpoints.append({"run": run, "recall": obs["recall"], "truth_matched": obs["truth_matched"],
                          "truth_total": obs["truth_total"], "context": obs["context"], "inputs": inputs})
    result = verify_measurement({"context": new_scope, "recall": newer["recall"]}, older)
    if result != {"decision": "wrong_context", "fields": ["truth_release"]}:
        raise ValueError("Older evidence was wrongly accepted for the newer release")
    return {
        "result_draft_minus_old_pp": 100 * (newer["recall"] - older["recall"]),
        "metric": "Truth-side indel recall from the genotype-only all-autosome sensitivity rerun.",
        "endpoint_provenance": endpoints,
        "controlled_factors": [key for key in old_scope if key != "truth_release"],
        "changed_factor": "truth_release",
        "negative_control_new_claim_old_evidence": result,
        "reconstructed_question": "For the fixed HG002 callset evaluated by the same scorer and on the exact same difficult-region mask, how does substituting the truth release change truth-side indel recall?",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(trace(args.receipt), indent=2) + "\n")
