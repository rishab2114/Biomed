"""Exercise the current evidence head on archived passage misses and numeric controls."""

import argparse
from hashlib import sha256
from pathlib import Path

from biomed.qualified_comparison import SHARED_KEYS, verify_release_gap
from biomed.qualified_evidence import read_graph
from research.run_contextual_graph import Encoder, MODEL_HASHES
from research.run_evidence_feedback import claim_text, evidence_text, features, load, measure, save, score_head
from research.train_passage_verifier import LABELS, SUPPORT_THRESHOLD


def annotated_misses(directory, xml):
    audit = load(directory / "open_discovery_source_fit_audit.json")
    source_names = ("open_discovery_blind_cards.json", "open_discovery_expanded_blind_cards.json")
    selected = {row[f"{variant}_id"]: row[variant] for row in audit["rows"] for variant in ("original", "expanded")}
    cards = {c["proposal_id"]: c for filename in source_names for c in load(directory / filename)
             if c["proposal_id"] in selected}
    if len(cards) != len(selected) or "direct" in selected.values():
        raise ValueError("This negative-only diagnostic needs the archived non-support judgments")
    passages = evidence_text(list(cards.values()), xml)
    return [{"id": key, "label": "insufficient", "annotation": selected[key],
             "claim": claim_text(c), "passage": passages[key]}
            for key, c in cards.items()]


def measurement_controls(receipt):
    measured = {row["id"]: row for row in read_graph(receipt)["measurements"]}
    rows = []
    for scorer in ("rtg", "xcmp"):
        alternative_scorer = "xcmp" if scorer == "rtg" else "rtg"
        for variant in ("snp", "indel"):
            prefix = f"Measurement:{scorer}/difficult"
            old, new = [measured[f"{prefix}/{version}/{variant}"] for version in ("old", "draft")]
            other = measured[f"Measurement:{alternative_scorer}/difficult/draft/{variant}"]
            gap = 100 * (new["recall"] - old["recall"])
            context = {key: old["context"][key] for key in SHARED_KEYS}
            releases = [r["context"]["truth_release"] for r in (old, new)]
            qualifier = {"sample": "HG002", "scorer": scorer, "region": "shared difficult GRCh38 regions",
                         "metric": "truth-side recall", "variant": variant}

            def statement(fields, delta):
                return (f"For {fields['sample']} {fields['variant']} in {fields['region']}, {fields['scorer']} measured a "
                        f"{fields['metric']} change of {delta:.4f} percentage points from {releases[0]} to {releases[1]}.")

            passage = statement(qualifier, gap)
            mutations = {"sample": "HG003", "scorer": alternative_scorer, "region": "all benchmark regions",
                         "metric": "query-side precision", "variant": "indel" if variant == "snp" else "snp"}
            cases = [("exact", qualifier, gap, "supported"), ("wrong_sign", qualifier, -gap, "contradicted")]
            cases.extend((field, {**qualifier, field: value}, gap, "insufficient") for field, value in mutations.items())
            for label, fields, delta, expected in cases:
                rows.append({"id": f"{scorer}-{variant}-{label}", "claim": statement(fields, delta), "passage": passage,
                             "label": expected})
            structured = {"context": context, "releases": releases, "delta_pp": gap}
            first = verify_release_gap(structured, old, other)
            second = verify_release_gap(structured, old, new)
            if first["decision"] != "wrong_context" or second["decision"] != "supported":
                raise ValueError("Structured scorer control failed")
    return rows


def report(rows, encoder, weights):
    scores = score_head(features(rows, encoder), weights)
    results = [{"id": row["id"], "label": row["label"], "suggested_label": LABELS[int(score.argmax())],
                "scores": dict(zip(LABELS, map(float, score), strict=True))}
               for row, score in zip(rows, scores, strict=True)]
    return {"pairs": len(rows), "trained_head_acceptance": measure(scores, [r["label"] for r in rows], SUPPORT_THRESHOLD),
            "top_label_support": sum(row["suggested_label"] == "supported" for row in results), "rows": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model", "weights", "xml", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    research = Path(__file__).resolve().parent
    encoder = Encoder(args.model)
    misses = annotated_misses(research, args.xml)
    controls = measurement_controls(research / "hg002_scorer_sensitivity_autosomes.json")
    save(args.output, {"encoder_sha256": MODEL_HASHES, "weights_sha256": sha256(args.weights.read_bytes()).hexdigest(),
                      "archived_negatives": report(misses, encoder, args.weights),
                      "constructed_measurement_controls": report(controls, encoder, args.weights),
                      "qualifier_retry_checks": {"cases": 4, "wrong_scorer_rejected_then_correct_pair_verified": 4}})


if __name__ == "__main__":
    main()
