"""Isolate retrieval changes on NFCorpus, tuning only on the official development split."""

import argparse
import csv
import io
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from research.evaluate_graph_attention import averages, neighbors, paired, shuffled_neighbors
from research.evaluate_hybrid_retrieval import normalize, positions, rank, reciprocal
from research.evaluate_nfcorpus_holdout import index_dense, load, measured
from research.evaluate_open_verifier import make_index, norm
from research.evaluate_scifact_open_pool import digest
from research.run_contextual_graph import Encoder, MODEL_HASHES, QUERY_PREFIX


CONTRASTS = {
    "bm25_rare_terms": "bm25",
    "dense_title_only": "dense",
    "dense_abstract_only": "dense",
    "dense_no_prefix": "dense",
    "rrf_weight": "locked_hybrid",
    "rrf_constant": "locked_hybrid",
    "score_fusion": "locked_hybrid",
    "reserved_candidates": "locked_hybrid",
    "query_feedback": "dense",
    "graph_neighbors": "dense",
    "graph_shuffled": "dense",
}


def split_data(dataset, screen):
    docs, queries, test_labels, held = load(dataset, screen)
    with ZipFile(dataset) as archive:
        fields = {row["_id"]: row for raw in archive.read("nfcorpus/corpus.jsonl").splitlines()
                  if (row := json.loads(raw))}
        with archive.open("nfcorpus/qrels/dev.tsv") as file:
            rows = list(csv.DictReader(io.TextIOWrapper(file), delimiter="\t"))
    test_text = {norm(queries[key]) for key in test_labels}
    development = {}
    for row in rows:
        key, doc, score = row["query-id"], row["corpus-id"], int(row["score"])
        if score > 0 and key not in test_labels and norm(queries[key]) not in test_text:
            development.setdefault(key, {})[doc] = score
    if not development or any(not docs.keys() >= target.keys() for target in development.values()):
        raise ValueError("Missing development documents or queries")
    return docs, fields, queries, development, {key: test_labels[key] for key in held}


def reserved(dense, lexical, fused, lexical_slots):
    """Reserve lanes in a 100-paper pool and order it by the original fusion."""
    result = []
    for d, l, f in zip(dense, lexical, fused, strict=True):
        candidates = set(d[:100 - lexical_slots]) | set(l[:lexical_slots])
        for item in f:
            if len(candidates) == 100:
                break
            candidates.add(item)
        order = [item for item in f if item in candidates]
        if len(order) != 100:
            raise ValueError("Candidate allocation changed the budget")
        result.append(order)
    return np.asarray(result)


def score(orders, names, targets):
    return [{"arms": {name: measured([names[j] for j in matrix[i, :100]], gold)
                       for name, matrix in orders.items()}}
            for i, gold in enumerate(targets)]


def choose(grids, names, targets, primary):
    results = [(value, averages(score({"candidate": order}, names, targets))["candidate"])
               for value, order in grids.items()]
    selected = max(results, key=lambda item: (item[1][primary], item[1]["ndcg@20"]))[0]
    return selected, results


def build_rankings(doc_data, fields, query_splits, encoder, base_cache, cache_dir, source):
    texts = [text for split in query_splits for text in split]
    corpus = {key: [value] for key, value in doc_data.items()}
    names, cv, bm, *_ = make_index(corpus)
    _, rare_cv, rare_bm, *_ = make_index(corpus, min_df=1)
    lexical_scores = (cv.transform(texts) @ bm.T).toarray()
    # Keep the held-out query batches identical to the prior test. Int8 forward
    # passes can change slightly with the composition of a padded batch.
    dense_scores = np.concatenate([index_dense(doc_data, names, split, encoder, base_cache, source)
                                   for split in query_splits])
    lexical, dense = rank(lexical_scores), rank(dense_scores)
    lp, dp = positions(lexical), positions(dense)
    fused = reciprocal(dp, lp, .35, 60)
    orders = {"bm25": lexical, "dense": dense, "locked_hybrid": fused,
              "bm25_rare_terms": rank((rare_cv.transform(texts) @ rare_bm.T).toarray())}
    for field, label in (("title", "title_only"), ("text", "abstract_only")):
        docs = {key: item[field].strip() for key, item in fields.items()}
        scores = np.concatenate([index_dense(docs, names, split, encoder, cache_dir / f"ablation-{field}.npz",
                                             f"{source}:{field}") for split in query_splits])
        orders[f"dense_{label}"] = rank(scores)
    with np.load(base_cache) as cache:
        doc_vectors = cache["vectors"]
    orders["dense_no_prefix"] = rank(np.concatenate([encoder.encode(split) for split in query_splits]) @ doc_vectors.T)
    dense_scaled = normalize(dense_scores, dense)
    lexical_scaled = normalize(lexical_scores, lexical)
    graph = neighbors(doc_vectors)
    local = dense_scores[:, graph].mean(axis=2)
    feedback = doc_vectors[dense[:, :3]].mean(axis=1) @ doc_vectors.T
    grids = {
        "rrf_weight": {w: reciprocal(dp, lp, w, 60) for w in (.10, .20, .35, .50, .65)},
        "rrf_constant": {k: reciprocal(dp, lp, .35, k) for k in (10, 30, 60, 120)},
        "score_fusion": {w: rank((1 - w) * dense_scaled + w * lexical_scaled) for w in (.10, .20, .35, .50, .65)},
        "reserved_candidates": {n: reserved(dense, lexical, fused, n) for n in (10, 25, 50, 75)},
        "query_feedback": {w: rank((1 - w) * dense_scores + w * feedback) for w in (0., .10, .25, .50)},
        "graph_neighbors": {w: rank((1 - w) * dense_scores + w * local) for w in (0., .10, .25, .50)},
    }
    shuffled_scores = dense_scores[:, shuffled_neighbors(graph, 17)].mean(axis=2)
    return names, orders, grids, dense_scores, shuffled_scores


def run(args):
    docs, fields, queries, dev, held = split_data(args.dataset, args.screen)
    args.cache_dir.mkdir(parents=True, exist_ok=True)
    locked = list(held)
    source = digest(args.dataset)
    names, orders, grids, dense_scores, shuffled_scores = build_rankings(
        docs, fields, ([queries[key] for key in dev], [queries[key] for key in locked]),
        Encoder(args.model), args.cache_dir / "small-cache.npz",
        args.cache_dir, source,
    )
    cut = len(dev)
    selections, dev_results = {}, {}
    for name, options in grids.items():
        primary = "recall@100" if name in {"reserved_candidates", "query_feedback", "graph_neighbors"} else "ndcg@20"
        selected, outcomes = choose({v: order[:cut] for v, order in options.items()}, names, list(dev.values()), primary)
        selections[name] = selected
        dev_results[name] = {"criterion": primary, "grid": outcomes}
        orders[name] = options[selected]
    graph_weight = selections["graph_neighbors"]
    orders["graph_shuffled"] = rank((1 - graph_weight) * dense_scores + graph_weight * shuffled_scores)
    orders["graph_neighbors_fixed"] = grids["graph_neighbors"][.25]
    orders["graph_shuffled_fixed"] = rank(.75 * dense_scores + .25 * shuffled_scores)
    print(f"Locked on {cut} development queries: {selections}", flush=True)
    output_ranks = {name: order[cut:, :100] for name, order in orders.items()}
    rows = score(output_ranks, names, list(held.values()))
    for i, (key, row) in enumerate(zip(locked, rows, strict=True)):
        row["id"] = key
        row["top20"] = {name: [names[j] for j in order[i, :20]] for name, order in output_ranks.items()}
    summary = averages(rows)
    earlier = json.loads(args.baseline.read_bytes())
    if set(locked) != {row["id"] for row in earlier["by_claim"]}:
        raise ValueError("The holdout differs from the previous run")
    for arm, prior in (("bm25", "bm25"), ("dense", "dense"), ("locked_hybrid", "hybrid")):
        for label, value in summary[arm].items():
            if not np.isclose(value, earlier["scores"][prior][label], atol=1e-7):
                raise ValueError(f"{arm} {label} does not replay the baseline")
    pool_recall = {
        arm: {str(k): float(np.mean([len({names[j] for j in order[cut + i, :k]} & gold.keys()) / len(gold)
                                    for i, gold in enumerate(held.values())])) for k in (100, 200, 500)}
        for arm, order in orders.items() if order.shape[1] >= 500
    }
    comparisons = {arm: {"baseline": base, "metrics": paired(rows, arm, base)} for arm, base in CONTRASTS.items()}
    comparisons["graph_vs_shuffled"] = {"baseline": "graph_shuffled", "metrics": paired(rows, "graph_neighbors", "graph_shuffled")}
    comparisons["graph_fixed_vs_shuffled"] = {"baseline": "graph_shuffled_fixed",
                                               "metrics": paired(rows, "graph_neighbors_fixed", "graph_shuffled_fixed")}
    receipt = {
        "source_sha256": source, "baseline_receipt_sha256": digest(args.baseline),
        "earlier_screen_sha256": digest(args.screen), "model_sha256": MODEL_HASHES,
        "development_queries": list(dev), "test_queries": locked, "test_judgments": sum(map(len, held.values())),
        "papers": len(docs), "settings": selections, "development_grid": dev_results,
        "metrics": summary, "paired": comparisons, "candidate_recall_by_depth": pool_recall, "by_claim": rows,
    }
    args.output.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("dataset", "screen", "baseline", "model", "cache-dir", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    run(parser.parse_args())
