"""Score source controls on masked packets, then separately compare retrieval arms."""

import argparse
import json
from collections import Counter
from pathlib import Path

from biomed.benchmark import digest


ROOT = Path(__file__).parent
PACKETS = ROOT / "hg002_review_packets.json"
QUESTIONS = ROOT / "hg002_review_questions.json"
CONTROLS = ROOT / "graph_source_controls.json"
CORPUS = ROOT / "papers.json"
DOCUMENTS = {"packets": PACKETS, "questions": QUESTIONS, "controls": CONTROLS, "corpus": CORPUS}


def read(path):
    return json.loads(path.read_text())


def fingerprint():
    return {name: digest(path) for name, path in DOCUMENTS.items()}


def cards():
    corpus = read(CORPUS)
    sources = {paper["id"]: paper for paper in corpus}
    if len(sources) != 200:
        raise ValueError("expected the frozen 200-paper corpus")
    questions = {row["question"]: row["id"] for row in read(QUESTIONS)}
    controls = read(CONTROLS)["controls"]
    index = {f"pmid:{pmid}": pmid for pmid in sources}
    index.update({f"doi:{paper['doi'].casefold()}": pmid
                  for pmid, paper in sources.items() if paper.get("doi")})
    resolved = {
        question: {role: sorted({index[target] for target in targets if target in index})
                   for role, targets in control["roles"].items()}
        for question, control in controls.items()
    }
    packets = read(PACKETS)
    scored = {}
    task_counts = Counter()
    for packet in packets:
        alias = packet["packet_id"]
        question = questions[packet["question"]]
        pmids = [row["pmid"] for row in packet["sources"]]
        if alias in scored or len(set(pmids)) != 6 or not set(pmids) <= sources.keys():
            raise ValueError(f"unexpected alias or paper selection: {alias}")
        task_counts[question] += 1
        scored[alias] = {
            "question_id": question,
            "pmids": pmids,
            "roles": {role: [pmid for pmid in pmids if pmid in matches]
                      for role, matches in resolved.get(question, {}).items()},
        }
    if task_counts != {question: 2 for question in questions.values()}:
        raise ValueError("expected exactly two packets for every frozen question")
    return {"inputs_sha256": fingerprint(), "in_corpus_control_pmids": resolved, "packets": scored}


def compare(masked, key):
    if masked["inputs_sha256"] != fingerprint():
        raise ValueError("masked scores do not match the locked inputs")
    if key["corpus_sha256"] != masked["inputs_sha256"]["corpus"] or key["questions_sha256"] != masked["inputs_sha256"]["questions"]:
        raise ValueError("method key was generated from a different corpus or question set")
    source_cards = masked["packets"]
    paired = {row["id"]: {} for row in read(QUESTIONS)}
    seen = set()
    for entry in key["records"]:
        alias, arm = entry["packet_id"], entry["arm"]
        row = source_cards[alias]
        if alias in seen or arm not in {"graph", "keyword"}:
            raise ValueError(f"unexpected alias or retrieval arm: {alias}")
        seen.add(alias)
        if row["question_id"] != entry["question_id"] or row["pmids"] != entry["pmids"]:
            raise ValueError(f"key does not match the ordered packet citations: {alias}")
        task = paired[row["question_id"]]
        if arm in task:
            raise ValueError(f"duplicate arm assignment: {alias}")
        task[arm] = row
    if seen != source_cards.keys() or any(set(task) != {"graph", "keyword"} for task in paired.values()):
        raise ValueError("method key does not fully cover the marked packet pairs")
    exact = {}
    availability = masked["in_corpus_control_pmids"]
    overlaps = {}
    for question, task in paired.items():
        arms = {arm: set(packet["pmids"]) for arm, packet in task.items()}
        overlaps[question] = {
            "shared": len(arms["graph"] & arms["keyword"]),
            "graph_only": sorted(arms["graph"] - arms["keyword"]),
            "keyword_only": sorted(arms["keyword"] - arms["graph"]),
        }
        if question in availability:
            exact[question] = {
                "answerable_by_specified_sources": all(availability[question].values()),
                "arms": {arm: {"roles": row["roles"], "all_roles_covered": all(row["roles"].values())}
                         for arm, row in task.items()},
            }
    eligible = {q: row for q, row in exact.items() if row["answerable_by_specified_sources"]}
    return {
        "controls_available": len(eligible),
        "controls_total": len(exact),
        "controls_passed": {arm: sum(row["arms"][arm]["all_roles_covered"] for row in eligible.values())
                            for arm in ("graph", "keyword")},
        "by_control": exact,
        "different_source_sets": sum(row["shared"] != 6 for row in overlaps.values()),
        "mean_shared_sources": sum(row["shared"] for row in overlaps.values()) / len(overlaps),
        "by_question_source_overlap": overlaps,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("mark", "unblind"))
    parser.add_argument("--marked", required=True, type=Path)
    parser.add_argument("--key", type=Path)
    args = parser.parse_args()
    if args.action == "mark":
        args.marked.write_text(json.dumps(cards(), indent=2) + "\n")
    elif args.key is not None:
        print(json.dumps(compare(read(args.marked), read(args.key)), indent=2))
    else:
        parser.error("unblind requires --key")


if __name__ == "__main__":
    main()
