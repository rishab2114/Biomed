"""Preregistered complete-set test of embedding-graph expansion on BEIR SciDocs (priority 4).

Plan: research/PREREG_SCIDOCS_COMPLETE_SET.md. Arms and settings copy the locked LitSearch comparison
(research/evaluate_litsearch_confirmation.py). The small numeric helpers below are copied verbatim from
research/evaluate_hybrid_retrieval.py, research/evaluate_graph_attention.py and
research/evaluate_litsearch_confirmation.py, because importing those modules requires torch.

Inputs (see the plan for checksums): --data-dir with corpus.parquet, queries.parquet, test.tsv; --model-dir
with model.onnx and tokenizer.json.
"""

import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
from time import monotonic

import numpy as np
import pyarrow.parquet as pq

from research.evaluate_completeness_consistency import paired_complete, rounded, summarize
from research.evaluate_open_verifier import make_index
from research.run_contextual_graph import MODEL, MODEL_HASHES, QUERY_PREFIX, Encoder

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "benchmarks" / "aggregate" / "scidocs_complete_set.json"
RECEIPT = ROOT / "benchmarks" / "receipts" / "scidocs_complete_set.json.gz"
INPUTS = {
    "corpus.parquet": "e1855cbf47a19e4ff1fc870674c3c441bc5a32a76ecc151851d4452a9aa43a28",
    "queries.parquet": "f9ad7adff7d396e652789de371f69b5a3adfa8f39e1f37fff728c231e7db3202",
    "test.tsv": "dcd3d7f77417294bb6f338537f3c28d8a5ea72b30fe6633f407fa85528767e35",
}
BUDGET = 100
NEIGHBORS = 8
ARMS = ("dense", "hybrid", "graph", "shuffled_graph")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# --- copied helpers -------------------------------------------------------------------------------
def rank(scores):
    return np.argsort(-scores, axis=-1, kind="stable")


def positions(order):
    ranks = np.empty_like(order)
    np.put_along_axis(ranks, order, np.broadcast_to(np.arange(1, order.shape[1] + 1), order.shape), axis=1)
    return ranks


def reciprocal(left, right, weight, k=60):
    return rank((1 - weight) / (k + left) + weight / (k + right))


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


def shuffled_neighbors(edges, seed):
    """Shuffle whole adjacency rows while preserving each node's in/out degree."""
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(edges))
    for i in range(len(edges)):
        if i not in edges[order[i]] and i != order[i]:
            continue
        for _ in range(2 * len(edges)):
            j = rng.integers(len(edges))
            if i != order[j] and j != order[i] and i not in edges[order[j]] and j not in edges[order[i]]:
                order[i], order[j] = order[j], order[i]
                break
        else:
            raise ValueError("Could not construct a degree-matched shuffle without self-edges")
    result = edges[order]
    if not np.array_equal(np.bincount(edges.ravel()), np.bincount(result.ravel())):
        raise ValueError("Graph degree control changed the node frequencies")
    if np.any(result == np.arange(len(edges))[:, None]) or np.any(order == np.arange(len(edges))):
        raise ValueError("Graph shuffle retained an invalid row or self-edge")
    return result


def graph_scores(dense, edges):
    return .5 * dense + (.5 / edges.shape[1]) * sum(dense[:, edges[:, i]] for i in range(edges.shape[1]))
# ---------------------------------------------------------------------------------------------------


def load(data_dir):
    for name, expected in INPUTS.items():
        if sha256(data_dir / name) != expected:
            raise ValueError(f"{name} does not match the preregistered checksum")
    corpus = {}
    for row in pq.read_table(data_dir / "corpus.parquet").to_pylist():
        corpus[row["_id"]] = " ".join(part for part in (row["title"], row["text"]) if part)
    queries = {row["_id"]: row["text"] for row in pq.read_table(data_dir / "queries.parquet").to_pylist()}
    judged = {}
    with open(data_dir / "test.tsv", encoding="utf-8") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            if int(row["score"]) > 0:
                judged.setdefault(row["query-id"], set()).add(row["corpus-id"])
    return corpus, queries, judged


def retrieve(encoder, corpus, queries, query_ids, cache):
    ids = sorted(corpus)
    # Bind the cache to the exact document texts and model files, not only to the document ids (audit, 9 Dec).
    texts_sha = hashlib.sha256(json.dumps([corpus[i] for i in ids]).encode()).hexdigest()
    models = list(MODEL_HASHES.values())
    if cache and cache.exists():
        with np.load(cache) as saved:
            if saved["ids"].tolist() != ids:
                raise ValueError("Cached document vectors are for a different corpus")
            if "texts_sha256" not in saved or saved["texts_sha256"].item() != texts_sha \
                    or saved["model_hashes"].tolist() != models:
                raise ValueError("Cached document vectors are for different texts or a different model; delete the cache")
            vectors = saved["vectors"]
    else:
        vectors = encoder.encode([corpus[i] for i in ids])
        if cache:
            np.savez(cache, ids=np.asarray(ids), vectors=vectors, texts_sha256=np.asarray(texts_sha),
                     model_hashes=np.asarray(models))
    edges = exact_neighbors(vectors)
    shuffled = shuffled_neighbors(edges, 17)
    _, cv, bm, *_ = make_index({i: [corpus[i]] for i in ids})
    texts = [queries[q] for q in query_ids]
    q_vecs = encoder.encode([QUERY_PREFIX + text for text in texts])
    names = np.asarray(ids)
    out = {arm: [] for arm in ARMS}
    for start in range(0, len(texts), 64):
        dense = q_vecs[start:start + 64] @ vectors.T
        direct = rank(dense)
        lexical = rank((cv.transform(texts[start:start + 64]) @ bm.T).toarray())
        arms = {
            "dense": direct[:, :BUDGET],
            "hybrid": reciprocal(positions(direct), positions(lexical), .35, 60)[:, :BUDGET],
            "graph": rank(graph_scores(dense, edges))[:, :BUDGET],
            "shuffled_graph": rank(graph_scores(dense, shuffled))[:, :BUDGET],
        }
        for arm, order in arms.items():
            out[arm].extend(names[order].tolist())
    return out


def evaluate(rankings, query_ids, judged):
    per_query, recalls = [], {f"{arm}@{k}": {} for arm in ARMS for k in (20, 100)}
    for index, q in enumerate(query_ids):
        gold = judged[q]
        row = {"id": q, "judged": len(gold), "gold_ranks": {}}
        for arm in ARMS:
            picks = rankings[arm][index]
            if len(set(picks)) != BUDGET:
                raise ValueError("Duplicate or incomplete ranking")
            row["gold_ranks"][arm] = sorted(picks.index(d) + 1 for d in gold if d in picks)
            for k in (20, 100):
                recalls[f"{arm}@{k}"][q] = len(set(picks[:k]) & gold) / len(gold)
        per_query.append(row)
    counts = {q: len(judged[q]) for q in query_ids}
    summary = {key: summarize(values, counts)["all_queries"] for key, values in recalls.items()}
    paired = {
        f"graph_vs_{other}@{k}": paired_complete(recalls[f"graph@{k}"], recalls[f"{other}@{k}"], counts,
                                                 minimum_judged=1)
        for other in ("hybrid", "dense", "shuffled_graph") for k in (100, 20)
    }
    return summary, paired, per_query


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--data-dir", type=Path, required=True)
    cli.add_argument("--model-dir", type=Path, required=True)
    cli.add_argument("--vector-cache", type=Path)
    args = cli.parse_args()
    started = monotonic()
    corpus, queries, judged = load(args.data_dir)
    query_ids = sorted(judged)
    rankings = retrieve(Encoder(args.model_dir), corpus, queries, query_ids, args.vector_cache)
    summary, paired, per_query = evaluate(rankings, query_ids, judged)
    primary = paired["graph_vs_hybrid@100"]
    passed = primary["first_only_complete"] > primary["second_only_complete"] and primary["sign_test_p"] < 0.05
    result = rounded({
        "description": __doc__.strip().splitlines()[0],
        "preregistration": "research/PREREG_SCIDOCS_COMPLETE_SET.md",
        "inputs_sha256": INPUTS, "model": MODEL, "model_sha256": MODEL_HASHES,
        "corpus_papers": len(corpus), "queries": len(query_ids), "budget": BUDGET,
        "primary": {"comparison": "graph_vs_hybrid@100 complete set", **primary, "passed": passed},
        "arms": summary, "paired_complete_set": paired,
        "receipt": "benchmarks/receipts/scidocs_complete_set.json.gz",
        "seconds": round(monotonic() - started),
    })
    OUTPUT.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    receipt = json.dumps({"preregistration": result["preregistration"], "inputs_sha256": INPUTS,
                          "budget": BUDGET, "by_query": per_query}, sort_keys=True)
    RECEIPT.write_bytes(gzip.compress(receipt.encode("utf-8"), mtime=0))
    print(json.dumps({"primary": result["primary"], "complete@100": {a: summary[f"{a}@100"]["complete_set"]
                                                                       for a in ARMS}}, indent=1))


if __name__ == "__main__":
    main()
