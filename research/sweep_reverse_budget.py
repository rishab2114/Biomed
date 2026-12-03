"""Measure reverse-replay breadth and count title-graph candidates separately."""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

from biomed.automatic import _read_pubmed
from biomed.benchmark import digest
from biomed.engine import CORPUS, _tokens, load_papers
from mvp.build import load_catalog
from research.run_historical_reconstruction import KEY, QUESTIONS
from research.run_phase2_retrieval import ABSTRACT_SHA256, CORPUS_SHA256, bm25, graph_index, shortlist


CUTOFFS = (8, 16, 32, 64, 100, 250, 1000)
STOP = set("human humans study studies analysis data using use how could method methods results based can both changes change test across".split())


def lex_rank(scores, k):
    return sorted(scores, key=lambda pmid: (-scores[pmid], pmid))[:k]


def replay(task, gold, papers, docs):
    eligible = [p for p in papers if p["year"] <= task["year_cap"] and p["id"] not in task["excluded_pmids"]]
    tokens = {p["id"]: Counter(_tokens(docs[p["id"]])) for p in eligible}
    frequencies = Counter(word for row in tokens.values() for word in row)
    mean_length = sum(row.total() for row in tokens.values()) / len(tokens)
    scores = bm25(task["question"], tokens, frequencies, mean_length)
    graph, shared = graph_index(eligible, docs)
    rows = []
    for requested in [8, 16, 32, 64, len(eligible)]:
        budget = min(requested, len(eligible))
        if rows and budget == rows[-1]["returned_per_arm"]:
            continue
        count = math.ceil(0.75 * budget)
        _, info = shortlist(task["question"], graph, shared, scores, protected_count=count,
                                   evidence_budget=budget)
        base = lex_rank(scores, budget)
        # Keep the shared prefix even when BM25 has zero-score ties at full depth.
        expanded = list(dict.fromkeys(base[:count] + info["graph_expanded_sources"] + base))[:budget]
        if len(expanded) != budget or expanded[:count] != base[:count]:
            raise ValueError("Comparison must preserve equal budget and the shared BM25 seeds")
        methods = {"bm25": base, "graph": expanded}
        matches = {arm: {role: [item for item in ranks if item in allowed] for role, allowed in gold["roles"].items()}
                   for arm, ranks in methods.items()}
        keyed = set().union(*(set(value) for value in gold["roles"].values()))
        extra_keyed = sorted((set(expanded) & keyed) - set(base))
        rows.append({
            "returned_per_arm": budget, "shared_bm25_slots": count,
            "roles_hit": {arm: sum(map(bool, mapped.values())) for arm, mapped in matches.items()},
            "matched_keyed_papers": {arm: len({p for matched in mapped.values() for p in matched})
                                     for arm, mapped in matches.items()},
            "graph_added_keyed_papers": len(extra_keyed), "graph_added_keyed_pmids": extra_keyed,
            "graph_term_additions": info["graph_expanded_sources"],
        })
    return rows


def title_graph(task, records, gold):
    # Use title labels only. A match is an exploration lead and carries no evidence verdict.
    eligible = [p for p in records if p["year"] <= task["year_cap"] and p["id"] not in task["excluded_pmids"]]
    postings = defaultdict(set)
    titles = {}
    for paper in eligible:
        words = set(_tokens(paper["title"])) - STOP
        titles[paper["id"]] = words
        for word in words:
            postings[word].add(paper["id"])
    n = len(titles)
    idf = {term: math.log1p(n / len(ids)) for term, ids in postings.items()}
    anchors = sorted((set(_tokens(task["question"])) - STOP) & postings.keys(),
                     key=lambda word: (-len(postings[word]), word))
    anchors = [word for word in anchors if len(postings[word]) <= n * 0.15]
    seed_scores = Counter()
    for word in anchors:
        for pmid in postings[word]:
            seed_scores[pmid] += idf[word]
    direct = lex_rank(seed_scores, len(seed_scores))
    bridges = Counter()
    for identifier in direct[:250]:
        for term in titles[identifier]:
            if term not in anchors and 8 <= len(postings[term]) <= n * 0.10:
                bridges[term] += idf[term]
    ordered = sorted(bridges, key=lambda term: (-bridges[term], term))
    levels = {}
    scores = Counter(seed_scores)
    previous = 0
    for budget in (20, 40, 80, 160):
        for term in ordered[previous:budget]:
            for pmid in sorted(postings[term]):
                scores[pmid] += 0.25 * bridges[term] / math.sqrt(len(postings[term]))
        ranked = lex_rank(scores, len(scores))
        levels[str(budget)] = {
            "with_bridge_candidates": len(ranked), "extra_from_bridges": len(ranked) - len(direct),
            "selected_bridge_terms": ordered[:budget],
            "metadata_role_hits": {str(k): sum(bool(set(ranked[:k]) & set(value)) for value in gold["roles"].values())
                                   for k in CUTOFFS if k <= len(ranked)},
        }
        previous = budget
    return {"eligible_title_records": n, "direct_title_candidates": len(direct),
            "anchor_terms": anchors, "bridge_sweep": levels}


def run(abstracts, output):
    if digest(CORPUS) != CORPUS_SHA256 or {digest(path) for path in abstracts} != ABSTRACT_SHA256:
        raise ValueError("Original evidence snapshot differs")
    papers = load_papers(CORPUS, 200)
    docs = {}
    for path in sorted(abstracts):
        docs.update(_read_pubmed(path.read_bytes()))
    records = papers + load_catalog()
    cases = {}
    key = json.loads(KEY.read_bytes())
    for task in json.loads(QUESTIONS.read_bytes()):
        name = task["id"]
        gold = key[name]
        cases[name] = {"abstract_replay": replay(task, gold, papers, docs), "catalog_exploration": title_graph(task, records, gold)}
        print(name, cases[name], flush=True)
    output.write_text(json.dumps({
        "cases": cases, "catalog_records": len(records), "abstract_snapshot_sha256": CORPUS_SHA256,
        "question_sha256": digest(QUESTIONS), "role_key_sha256": digest(KEY),
        "scope": "Exploratory historic replay with authored roles. Title graph reach is candidate volume only.",
    }, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("abstracts", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.abstracts, args.output)
