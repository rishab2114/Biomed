"""Retrieve precursor evidence for known studies without showing their results."""

import argparse
from collections import Counter
import json
from pathlib import Path

from biomed.automatic import _read_pubmed
from biomed.benchmark import digest
from biomed.engine import CORPUS, _tokens, load_papers
from research.run_contextual_graph import Encoder, MODEL_HASHES, QUERY_PREFIX, rank
from research.run_phase2_retrieval import ABSTRACT_SHA256, CORPUS_SHA256, bm25, graph_index, shortlist


ROOT = Path(__file__).resolve().parent
QUESTIONS = ROOT / "historical_reconstruction_questions.json"
KEY = ROOT / "historical_reconstruction_key.json"
BUDGET = 8


def retrieval(abstracts, model):
    if digest(CORPUS) != CORPUS_SHA256 or {digest(p) for p in abstracts} != ABSTRACT_SHA256:
        raise ValueError("Historical replay requires the pinned development corpus")
    papers = sorted(load_papers(CORPUS, 200), key=lambda row: row["id"])
    docs = {}
    for path in sorted(abstracts):
        docs.update(_read_pubmed(path.read_bytes()))
    ids = [row["id"] for row in papers]
    tasks = json.loads(QUESTIONS.read_bytes())
    encoder = Encoder(model)
    doc_vectors = dict(zip(ids, encoder.encode([docs[pmid] for pmid in ids])))
    q_vectors = encoder.encode([QUERY_PREFIX + row["question"] for row in tasks])
    result = {}
    for task, query_vector in zip(tasks, q_vectors):
        excluded = set(task["excluded_pmids"])
        eligible = [row for row in papers if row["year"] <= task["year_cap"] and row["id"] not in excluded]
        index_ids = [row["id"] for row in eligible]
        year_by_id = {row["id"]: row["year"] for row in eligible}
        tokens = {pmid: Counter(_tokens(docs[pmid])) for pmid in index_ids}
        counts = Counter(token for row in tokens.values() for token in row)
        average = sum(row.total() for row in tokens.values()) / len(tokens)
        lexical = bm25(task["question"], tokens, counts, average)
        graph, shared = graph_index(eligible, docs)
        packets, diagnostics = shortlist(task["question"], graph, shared, lexical,
                                        protected_count=6, evidence_budget=BUDGET)
        dense = {pmid: float(doc_vectors[pmid] @ query_vector) for pmid in index_ids}
        expanded = packets["graph"]
        rankings = {"bm25": rank(lexical, BUDGET), "semantic": rank(dense, BUDGET),
                    "bm25_plus_graph": list(dict.fromkeys(expanded + rank(lexical, BUDGET)))[:BUDGET]}
        for ranked in rankings.values():
            if len(set(ranked)) != BUDGET or not set(ranked) <= year_by_id.keys():
                raise ValueError("A method violated the shared budget or historical snapshot")
        full_tokens = {pmid: Counter(_tokens(docs[pmid])) for pmid in ids}
        freq = Counter(token for row in full_tokens.values() for token in row)
        full_lexical = bm25(task["question"], full_tokens, freq,
                            sum(row.total() for row in full_tokens.values()) / len(full_tokens))
        result[task["id"]] = {
            "question": task["question"], "year_cap": task["year_cap"],
            "eligible_papers": len(eligible), "eligible_pmids": index_ids, "rankings": rankings,
            "graph_additions": diagnostics["graph_expanded_sources"],
            "unmasked_diagnostic": {
                "bm25_ranking": rank(full_lexical, len(ids)),
                "semantic_ranking": rank({pmid: float(doc_vectors[pmid] @ query_vector) for pmid in ids}, len(ids)),
            },
        }
    return result


def assess(results):
    key = json.loads(KEY.read_bytes())
    for name, case in results.items():
        truth = key[name]
        allowed = set(case.pop("eligible_pmids"))
        target = truth["target_pmid"]
        if target in allowed or not all(set(ids) <= allowed for ids in truth["roles"].values()):
            raise ValueError(f"Bad target or precursor key for {name}")
        full = case.pop("unmasked_diagnostic")
        case["unmasked_landmark_rank"] = {method: ranking.index(target) + 1 for method, ranking in full.items()}
        case["matched_precursors"] = {
            arm: {role: [pmid for pmid in ranking if pmid in gold] for role, gold in truth["roles"].items()}
            for arm, ranking in case["rankings"].items()
        }
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("abstracts", nargs="+", type=Path)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = assess(retrieval(args.abstracts, args.model))
    args.output.write_text(json.dumps({
        "corpus_sha256": CORPUS_SHA256, "model_sha256": MODEL_HASHES, "questions_sha256": digest(QUESTIONS),
        "key_sha256": digest(KEY), "budget": BUDGET, "cases": result,
        "status": "Exploratory historical precursor retrieval with analyst-written queries and role keys.",
    }, indent=2) + "\n")
    for name, case in result.items():
        print(name, case["eligible_papers"], case["unmasked_landmark_rank"],
              {arm: sum(map(bool, hits.values())) for arm, hits in case["matched_precursors"].items()}, flush=True)
