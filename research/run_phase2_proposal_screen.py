"""Draft fixed public-human benchmark recipes with masked retrieval evidence."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from biomed.automatic import _read_pubmed
from biomed.benchmark import digest
from research.run_phase2_retrieval import QUESTION_FILE


TEMPLATES = Path(__file__).with_name("phase2_proposal_templates.json")
PRIOR_WORK_TASKS = {"Q09", "Q10"}


def draft(items, documents, templates):
    task_ids = {task["question"]: task["id"] for task in json.loads(QUESTION_FILE.read_text())}
    out = []
    for packet in items:
        identifier = task_ids[packet["question"]]
        candidates = []
        for source in packet["sources"]:
            pmid = source["pmid"]
            text = documents[pmid]
            if hashlib.sha256(text.encode()).hexdigest() != source["text_sha256"]:
                raise ValueError(f"source text changed for PMID {pmid}")
            candidates.append((pmid, text))
        card = {"packet_id": packet["packet_id"], "task": identifier, "question": packet["question"],
                "source_pmids": [pmid for pmid, _ in candidates]}
        if identifier in PRIOR_WORK_TASKS:
            out.append({**card,
                        "status": "pending prior-work control check"})
            continue
        recipe = templates[identifier]
        evidence = {}
        for role, patterns in recipe["roles"].items():
            evidence[role] = []
            for pmid, text in candidates:
                matches = [re.search(pattern, text, re.IGNORECASE) for pattern in patterns]
                if all(matches):
                    evidence[role].append({"pmid": pmid, "matched_text": [m.group() for m in matches]})
        supplied = sum(bool(records) for records in evidence.values())
        unique = {source["pmid"] for rows in evidence.values() for source in rows}
        out.append({**card, **{field: value for field, value in recipe.items() if field != "roles"},
                    "evidence": evidence, "roles_with_matches": supplied,
                    "roles_required": len(evidence), "distinct_source_records": len(unique),
                    "status": "needs independent review"})
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packets", type=Path)
    parser.add_argument("abstracts", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    documents = {}
    for path in sorted(args.abstracts):
        documents.update(_read_pubmed(path.read_bytes()))
    packets = json.loads(args.packets.read_text())
    cards = draft(packets, documents, json.loads(TEMPLATES.read_text()))
    args.out.write_text(json.dumps({
        "input_packets_sha256": digest(args.packets), "templates_sha256": digest(TEMPLATES),
        "cards": cards,
    }, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
