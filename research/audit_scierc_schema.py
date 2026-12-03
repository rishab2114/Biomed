"""Inventory public SciERC annotations without redistributing source text."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import tarfile


SOURCE = "https://nlp.cs.washington.edu/sciIE/data/sciERC_processed.tar.gz"
MEMBERS = {f"processed_data/json/{part}.json": part for part in ("train", "dev", "test")}
MAPPING = {
    "USED-FOR": "Candidate method-to-use or resource-to-task relation. Review direction and intended use.",
    "EVALUATE-FOR": "Candidate evaluation relation. Require a run, comparator, scope and outcome for a measured claim.",
    "COMPARE": "Candidate comparison. Separate design, outcome and evidence polarity.",
    "HYPONYM-OF": "Broader/narrower concept navigation, not interchangeability.",
    "PART-OF": "Structural containment. Distinguish a document part from an experimental input.",
    "FEATURE-OF": "Attribute attribution. Keep qualifiers and source passages.",
    "CONJUNCTION": "Linked mention without a specific scientific claim.",
}


def audit(archive_path):
    results = {}
    with tarfile.open(archive_path, mode="r|gz") as archive:
        for member in archive:
            if member.name not in MEMBERS or not member.isfile():
                continue
            raw = archive.extractfile(member).read()
            rows = [json.loads(line) for line in raw.splitlines()]
            entities = Counter(e[-1] for doc in rows for sent in doc["ner"] for e in sent)
            relations = Counter(e[-1] for doc in rows for sent in doc["relations"] for e in sent)
            results[MEMBERS[member.name]] = {
                "source_member": member.name, "sha256": sha256(raw).hexdigest(), "documents": len(rows),
                "entity_mentions": dict(entities), "relation_annotations": dict(relations),
                "coreference_clusters": sum(len(doc["clusters"]) for doc in rows),
            }
            if len(results) == len(MEMBERS):
                break
    if len(results) != len(MEMBERS):
        raise ValueError("Expected all three public annotated splits")
    return {"source": SOURCE, "splits": results, "predicate_review_mapping": MAPPING,
            "scope": "Schema inventory and mapping candidates. No entity or relation model evaluation was run."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = audit(args.archive)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print({k:v["documents"] for k,v in result["splits"].items()})
