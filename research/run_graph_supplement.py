"""Compare two graph-selected additions with two further BM25 results."""

import argparse
import hashlib
import json
import random
from collections import Counter
from pathlib import Path

from biomed.automatic import _read_pubmed
from biomed.benchmark import digest
from biomed.engine import CORPUS, _tokens, load_papers
from research.run_phase2_retrieval import ABSTRACT_SHA256, CORPUS_SHA256, bm25, graph_index, shortlist

TASKS = Path(__file__).with_name("graph_supplement_tasks.json")
PROTECTED = 6
TOTAL = 8
ARMS = ("keyword_extra", "graph_extra")


def prepare(abstracts):
    if digest(CORPUS) != CORPUS_SHA256 or {digest(p) for p in abstracts} != ABSTRACT_SHA256:
        raise ValueError("use the same frozen corpus and five abstract files as the prior pilot")
    papers = load_papers(CORPUS, 200)
    by_id = {p["id"]: p for p in papers}
    documents = {}
    for path in sorted(abstracts):
        documents.update(_read_pubmed(path.read_bytes()))
    if len(by_id) != 200 or not by_id.keys() <= documents.keys():
        raise ValueError("expected all 200 frozen records and their abstracts")
    terms = {pmid: Counter(_tokens(documents[pmid])) for pmid in by_id}
    frequencies = Counter(term for row in terms.values() for term in row)
    average = sum(row.total() for row in terms.values()) / len(terms)
    graph, shared = graph_index(papers, documents)

    randomizer = random.Random(42902)
    packets, entries = [], []
    for task in json.loads(TASKS.read_text()):
        for pmids in task["roles"].values():
            if not pmids or not set(pmids) <= by_id.keys():
                raise ValueError(f"unavailable source target: {task['id']}")
        query = task["question"]
        scores = bm25(query, terms, frequencies, average)
        candidates, audit = shortlist(query, graph, shared, scores, protected_count=PROTECTED,
                                      evidence_budget=TOTAL)
        protected = candidates["keyword"][:PROTECTED]
        for arm, method in zip(ARMS, ("keyword", "graph")):
            pmids = candidates[method]
            if len(set(pmids)) != TOTAL or pmids[:PROTECTED] != protected:
                raise ValueError(f"packet does not preserve the six sources and equal budget: {task['id']}")
            packet_id = f"{randomizer.getrandbits(64):016x}"
            packets.append({
                "packet_id": packet_id, "question_id": task["id"], "question": query,
                "sources": [{
                    "pmid": p, "title": by_id[p]["title"], "url": by_id[p]["url"],
                    "abstract_sha256": hashlib.sha256(documents[p].encode()).hexdigest(),
                } for p in pmids],
            })
            entries.append({
                "packet_id": packet_id, "question_id": task["id"], "arm": arm,
                "ordered_pmids": pmids,
                "sources_selected_by_graph": audit["graph_expanded_sources"] if method == "graph" else [],
            })
    randomizer.shuffle(packets)
    return packets, {
        "tasks_sha256": digest(TASKS), "corpus_sha256": CORPUS_SHA256,
        "abstract_sha256": sorted(ABSTRACT_SHA256), "records": entries,
    }


def assess(packets, key):
    if key["tasks_sha256"] != digest(TASKS):
        raise ValueError("question or evidence roles changed after retrieval")
    tasks = {task["id"]: task for task in json.loads(TASKS.read_text())}
    indexed = {p["packet_id"]: p for p in packets}
    if len(indexed) != len(packets) or len(packets) != 2 * len(tasks):
        raise ValueError("expected two distinct packets per task")
    grouped = {task: {} for task in tasks}
    for record in key["records"]:
        packet = indexed.pop(record["packet_id"])
        task_id, arm = record["question_id"], record["arm"]
        pmids = [row["pmid"] for row in packet["sources"]]
        if packet["question_id"] != task_id or pmids != record["ordered_pmids"]:
            raise ValueError("packet/key mismatch")
        if arm not in ARMS or arm in grouped[task_id] or len(set(pmids)) != TOTAL:
            raise ValueError(f"invalid arm or paper count for {task_id}")
        grouped[task_id][arm] = pmids
    if indexed or any(set(arms) != set(ARMS) for arms in grouped.values()):
        raise ValueError("missing packet assignments")

    result, counts = {}, {label: Counter() for label in ("base", *ARMS)}
    for task_id, lists in grouped.items():
        task = tasks[task_id]
        base = lists["keyword_extra"][:PROTECTED]
        if lists["graph_extra"][:PROTECTED] != base:
            raise ValueError(f"shared base was changed for {task_id}")
        sources = {"base": base, **lists}
        roles = {
            label: {role: [p for p in pmids if p in targets] for role, targets in task["roles"].items()}
            for label, pmids in sources.items()
        }
        passed = {label: all(matches.values()) for label, matches in roles.items()}
        for label in counts:
            counts[label]["roles_covered"] += sum(bool(v) for v in roles[label].values())
            counts[label]["tasks_completed"] += passed[label]
            counts[label]["new_tasks_completed"] += passed[label] and not passed["base"]
        result[task_id] = {
            "kind": task["kind"], "covered_roles": roles, "complete": passed,
            "added_sources": {label: pmids[PROTECTED:] for label, pmids in lists.items()},
        }
    return {
        "task_count": len(tasks), "role_count": sum(len(task["roles"]) for task in tasks.values()),
        "protected_slots": PROTECTED, "addition_slots": TOTAL - PROTECTED,
        "summary": counts,
        "tasks_with_different_additions": sum(set(row["added_sources"]["keyword_extra"]) !=
                                              set(row["added_sources"]["graph_extra"]) for row in result.values()),
        "by_question": result,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "assess"))
    parser.add_argument("--packets", required=True, type=Path)
    parser.add_argument("--key", required=True, type=Path)
    parser.add_argument("--abstracts", nargs="+", default=[], type=Path)
    args = parser.parse_args()
    if args.action == "prepare":
        packets, key = prepare(args.abstracts)
        args.packets.write_text(json.dumps(packets, indent=2, ensure_ascii=False) + "\n")
        args.key.write_text(json.dumps(key, indent=2) + "\n")
    else:
        result = assess(json.loads(args.packets.read_text()), json.loads(args.key.read_text()))
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
