"""Evaluate frozen candidate selection and ranking arms on LitSearch."""

import argparse
import json
from pathlib import Path
from time import monotonic

import numpy as np
import pyarrow.parquet as pq

from research.encode_litsearch import COUNT, REVISION, paper_text, source_path
from research.evaluate_graph_attention import NEIGHBORS, averages, paired, shuffled_neighbors
from research.evaluate_hybrid_retrieval import positions, rank, reciprocal
from research.evaluate_open_verifier import make_index
from research.evaluate_scifact_open_pool import digest
from research.run_contextual_graph import Encoder, MODEL_HASHES, QUERY_PREFIX
from research.run_external_100 import ndcg_at


BUDGET = 100


def load_index(data_dir, cache_dir):
    corpus = {}
    blocks = []
    source_hashes = {}
    for index in range(COUNT):
        source = source_path(data_dir, index)
        fingerprint = digest(source)
        source_hashes[source.name] = fingerprint
        rows = pq.read_table(source, columns=["corpusid", "title", "abstract"]).to_pylist()
        ids = [row["corpusid"] for row in rows]
        with np.load(cache_dir / f"{source.stem}.npz") as cached:
            if cached["source"].item() != fingerprint or cached["ids"].tolist() != ids:
                raise ValueError(f"The embeddings differ from the source {source.name}")
            if cached["model_hashes"].tolist() != list(MODEL_HASHES.values()):
                raise ValueError(f"The embeddings differ from the pinned model for {source.name}")
            blocks.append(cached["vectors"])
        for row in rows:
            key = row["corpusid"]
            if key in corpus:
                raise ValueError(f"Duplicate LitSearch ID {key}")
            corpus[key] = [paper_text(row)]
    order = np.argsort(list(corpus), kind="stable")
    vectors = np.concatenate(blocks)[order]
    if len(corpus) < 60000 or vectors.shape != (len(corpus), 384) or not np.isfinite(vectors).all():
        raise ValueError("Unexpected frozen corpus size or invalid vector index")
    return corpus, vectors, source_hashes


def reorder(pool, scores):
    return np.take_along_axis(pool, rank(np.take_along_axis(scores, pool, axis=1)), axis=1)


def exact_neighbors(vectors):
    result = np.empty((len(vectors), NEIGHBORS), dtype=np.int64)
    for start in range(0, len(vectors), 192):
        scores = vectors[start:start + 192] @ vectors.T
        rows = np.arange(len(scores))
        scores[rows, rows + start] = -np.inf
        top = np.argpartition(scores, -NEIGHBORS, axis=1)[:, -NEIGHBORS:]
        for offset, candidates in enumerate(top):
            values = scores[offset]
            boundary = values[candidates].min()
            better = np.flatnonzero(values > boundary)
            tied = np.flatnonzero(values == boundary)[:NEIGHBORS - len(better)]
            picked = np.concatenate((better, tied))
            result[start + offset] = picked[np.lexsort((picked, -values[picked]))]
    return result


def graph_scores(dense, edges):
    # Sum one neighbor column at a time to limit temporary memory.
    return .5 * dense + (.5 / edges.shape[1]) * sum(dense[:, edges[:, i]] for i in range(edges.shape[1]))


def retrieve(queries, encoder, corpus, vectors, edges, shuffled):
    names, cv, bm, *_ = make_index(corpus)
    q_vecs = encoder.encode([QUERY_PREFIX + query for query in queries])
    ranks = {}
    seconds = []
    for start in range(0, len(queries), 32):
        batch = queries[start:start + 32]
        before = monotonic()
        dense = q_vecs[start:start + len(batch)] @ vectors.T
        direct = rank(dense)
        feedback = .5 * (dense + vectors[direct[:, :3]].mean(axis=1) @ vectors.T)
        graph = rank(graph_scores(dense, edges))[:, :BUDGET]
        shuffled_pool = rank(graph_scores(dense, shuffled))[:, :BUDGET]
        lexical = rank((cv.transform(batch) @ bm.T).toarray())
        hybrid = reciprocal(positions(direct), positions(lexical), .35, 60)[:, :BUDGET]
        dense_pool = direct[:, :BUDGET]
        arms = {
            "dense": dense_pool, "graph": graph, "feedback": reorder(dense_pool, feedback),
            "combined": reorder(graph, feedback), "shuffled": reorder(shuffled_pool, feedback),
            "hybrid": hybrid, "graph_ranked_by_dense": reorder(graph, dense),
        }
        for base, variant in (("dense", "feedback"), ("graph", "combined"), ("graph", "graph_ranked_by_dense")):
            if not np.array_equal(np.sort(arms[base], axis=1), np.sort(arms[variant], axis=1)):
                raise ValueError("Reranking changed candidate membership")
        for name, array in arms.items():
            ranks.setdefault(name, []).append(np.asarray(names, dtype=np.int64)[array])
        seconds.append((monotonic() - before) / len(batch))
    return {name: np.concatenate(rows) for name, rows in ranks.items()}, seconds


def evaluate(results, answers, query_sets, all_ids):
    data = []
    misses = []
    for index, paper_ids in enumerate(answers):
        gold = dict.fromkeys(paper_ids, 1)
        if not gold:
            raise ValueError(f"Missing judgments for query row {index}")
        absent = sorted(gold.keys() - all_ids)
        if absent:
            misses.append({"row": index, "missing_gold_ids": absent})
        row = {"id": index, "query_set": query_sets[index], "judged": len(gold), "arms": {}, "rankings": {}}
        for method, order in results.items():
            picks = order[index].tolist()
            if len(set(picks)) != BUDGET:
                raise ValueError("Duplicate or incomplete retrieval rankings")
            row["rankings"][method] = picks
            row["arms"][method] = {}
            for k in (20, 100):
                row["arms"][method][f"recall@{k}"] = len(set(picks[:k]) & gold.keys()) / len(gold)
                row["arms"][method][f"ndcg@{k}"] = ndcg_at(picks, gold, k)
        data.append(row)
    return data, misses


def run(args):
    corpus, vectors, files = load_index(args.data_dir, args.cache_dir)
    query_path = args.data_dir / "queries.parquet"
    query_table = pq.ParquetFile(query_path)
    queries = query_table.read(columns=["query"])["query"].to_pylist()
    if len(queries) != 597 or not all(queries):
        raise ValueError("The published query snapshot was expected to contain 597 nonempty queries")
    start = monotonic()
    edges = exact_neighbors(vectors)
    shuffled = shuffled_neighbors(edges, 17)
    graph_seconds = monotonic() - start
    print(f"Built exact graph for {len(corpus):,} documents in {graph_seconds:.1f}s", flush=True)
    encoder = Encoder(args.model)
    start = monotonic()
    retrieval, query_seconds = retrieve(queries, encoder, corpus, vectors, edges, shuffled)
    search_seconds = monotonic() - start
    # Open the judgments only after computing all rankings.
    key = query_table.read(columns=["corpusids", "query_set"])
    labels = key["corpusids"].to_pylist()
    rows, missing = evaluate(retrieval, labels, key["query_set"].to_pylist(), corpus.keys())
    contrasts = [
        ("graph", "dense"), ("feedback", "dense"), ("combined", "feedback"), ("combined", "shuffled"),
        ("combined", "hybrid"), ("combined", "graph_ranked_by_dense"), ("graph_ranked_by_dense", "dense"),
    ]
    comparisons = {f"{arm}_vs_{baseline}": paired(rows, arm, baseline) for arm, baseline in contrasts}
    output = {
        "dataset_revision": REVISION, "corpus_sha256": files, "queries_sha256": digest(query_path),
        "model_sha256": MODEL_HASHES, "papers": len(corpus), "query_count": len(queries),
        "blank_title_and_abstract": sum(not fields[0] for fields in corpus.values()),
        "judged_pairs": sum(len(set(row)) for row in labels), "missing_gold": missing, "candidate_budget": BUDGET,
        "settings": {"neighbors": 8, "graph_weight": .5, "feedback_seeds": 3, "feedback_weight": .5,
                     "rrf_constant": 60, "bm25_weight": .35, "shuffle_seed": 17},
        "timing": {"graph_seconds": graph_seconds, "retrieval_elapsed_including_index_and_queries": search_seconds,
                   "median_seconds_per_query_in_batch_all_arms": float(np.median(query_seconds))},
        "arrays_bytes": {"embeddings": vectors.nbytes, "neighbors": edges.nbytes},
        "metrics": averages(rows), "paired": comparisons, "by_query": rows,
    }
    args.output.write_text(json.dumps(output, separators=(",", ":")) + "\n")
    print(json.dumps({name: output[name] for name in ("papers", "query_count", "judged_pairs", "metrics")}, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data-dir", "cache-dir", "model", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    run(parser.parse_args())
