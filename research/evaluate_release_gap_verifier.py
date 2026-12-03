"""Exercise the derived-claim verifier with recorded HG002 inputs and targeted swaps."""

import argparse
from collections import Counter
from pathlib import Path
import json

from biomed.qualified_comparison import SHARED_KEYS, verify_release_gap
from biomed.qualified_evidence import read_graph


def evaluate(receipt):
    samples = {r["id"]: r for r in read_graph(receipt)["measurements"]}
    results = []
    for method in ("rtg", "xcmp"):
        for variant in ("indel", "snp"):
            old, new = (samples[f"Measurement:{method}/difficult/{release}/{variant}"]
                        for release in ("old", "draft"))
            other_scorer = samples[f"Measurement:{'xcmp' if method == 'rtg' else 'rtg'}/difficult/draft/{variant}"]
            other_variant = samples[f"Measurement:{method}/difficult/draft/{'snp' if variant == 'indel' else 'indel'}"]
            claim = {
                "context": {key: old["context"][key] for key in SHARED_KEYS},
                "releases": [old["context"]["truth_release"], new["context"]["truth_release"]],
                "delta_pp": 100 * (new["recall"] - old["recall"]),
            }
            altered_mask = {**new, "context": {**new["context"], "region_sha256": "synthetic-other-mask"}}
            guards = (
                ("reported_gap", "supported", claim, old, new),
                ("reversed_releases", "wrong_context", claim, new, old),
                ("substituted_scorer", "wrong_context", claim, old, other_scorer),
                ("substituted_variant", "wrong_context", claim, old, other_variant),
                ("substituted_region", "wrong_context", claim, old, altered_mask),
                ("missing_endpoint", "insufficient", claim, old, None),
                ("missing_provenance", "insufficient", claim, old, {**new, "output_sha256": None}),
                ("invented_number", "contradicted", {**claim, "delta_pp": claim["delta_pp"] + 1.0}, old, new),
            )
            for code, expected, proposal, first, second in guards:
                observed = verify_release_gap(proposal, first, second)
                if observed["decision"] != expected:
                    raise ValueError(f"{method}/{variant}/{code}: {observed}")
                results.append({"scorer": method, "variant": variant, "case": code,
                                "expected": expected, **observed})
    return {"scope": "Deterministic validation on receipt-derived controls, not a text-model accuracy measure.",
            "checks": len(results), "counts": Counter(row["decision"] for row in results), "results": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = evaluate(args.receipt)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["counts"])
