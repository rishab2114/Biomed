"""Build the receipt-backed graph and exercise four evidence decision paths."""

import argparse
from collections import Counter
import json
from pathlib import Path

from biomed.qualified_evidence import CONTEXT_KEYS, read_graph, verify_measurement


def build(receipt, graph_out, report_out):
    graph = read_graph(receipt)
    outcomes = []
    frames = graph["measurements"]
    for source in frames:
        correct = {"context": source["context"], "recall": source["recall"]}
        probes = (
            ("supported", correct, source),
            ("contradicted", {**correct, "recall": source["recall"] - 0.01}, source),
            ("insufficient", {**correct, "context": {**source["context"], "truth_release": None}}, source),
        ) + tuple(
            ("wrong_context", {**correct, "context": {**source["context"], key: "mismatched_fixture"}}, source)
            for key in CONTEXT_KEYS
        )
        for label, claim, evidence in probes:
            result = verify_measurement(claim, evidence)
            if result["decision"] != label:
                raise ValueError(f"Unexpected {label} decision for {source['id']}: {result}")
            outcomes.append({"measurement": source["id"], "evidence": evidence["id"], "expected": label, **result})
    graph_out.write_text(json.dumps(graph, indent=2) + "\n")
    report_out.write_text(json.dumps({
        "scope": "Receipt-derived controls, not expert assessment of new abstract links.",
        "nodes": dict(Counter(row["type"] for row in graph["nodes"].values())),
        "relations": dict(Counter(row["relation"] for row in graph["edges"])), "controls": outcomes,
    }, indent=2) + "\n")
    print(f"{len(graph['nodes'])} nodes, {len(graph['edges'])} edges, {len(outcomes)} controls passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("receipt", "graph", "report"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    build(args.receipt, args.graph, args.report)
