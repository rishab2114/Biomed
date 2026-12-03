"""Test query-conditioned semantic graph attention on disjoint SciFact collections."""

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
from sklearn.decomposition import PCA
import torch
from torch import nn

from research.encode_scifact_graph import prepare
from research.evaluate_open_verifier import candidates, make_index
from research.evaluate_scifact_open_pool import digest, rank_metrics
from research.run_contextual_graph import MODEL, MODEL_HASHES


NEIGHBORS = 8
CANDIDATES = 200
CUTOFFS = (20, 100)
SEEDS = (17, 31, 59)
EPOCHS = 6
PCA_DIMENSION = 64


def neighbors(vectors):
    result = []
    for offset in range(0, len(vectors), 192):
        similarities = vectors[offset:offset + 192] @ vectors.T
        rows = np.arange(len(similarities))
        similarities[rows, rows + offset] = -np.inf
        best = np.argpartition(-similarities, NEIGHBORS - 1, axis=1)[:, :NEIGHBORS]
        order = np.argsort(-np.take_along_axis(similarities, best, axis=1), axis=1, kind="stable")
        result.extend(np.take_along_axis(best, order, axis=1))
    return np.stack(result)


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


def training_rows(scores, claims, ids):
    rng = np.random.default_rng(20261202)
    positions = {int(doc): idx for idx, doc in enumerate(ids)}
    positives, pools = [], []
    full_order = np.argsort(-scores, axis=1, kind="stable")[:, :160]
    for row, order in zip(claims, full_order, strict=True):
        targets = sorted(positions[int(doc)] for doc in row["evidence"])
        negatives = [doc for doc in order if doc not in targets]
        if len(targets) >= 32:
            raise ValueError("Too many positives for the fixed training slate")
        sampled = rng.choice(negatives[32:], 32 - len(targets), replace=False).tolist()
        indices = rng.permutation(targets + negatives[:32] + sampled)
        positives.append(np.isin(indices, targets))
        pools.append(indices)
    return torch.tensor(np.stack(pools)), torch.tensor(np.stack(positives))


class Ranker(nn.Module):
    def __init__(self, graph):
        super().__init__()
        self.graph = graph
        self.direct = nn.Sequential(nn.Linear(4 * PCA_DIMENSION, 32), nn.GELU(), nn.Dropout(.1), nn.Linear(32, 1))
        if graph:
            self.query = nn.Linear(PCA_DIMENSION, 32)
            self.center = nn.Linear(PCA_DIMENSION, 32)
            self.key = nn.Linear(PCA_DIMENSION, 32)
            self.value = nn.Linear(PCA_DIMENSION, 32)
            self.context = nn.Sequential(nn.Linear(PCA_DIMENSION + 32, 24), nn.GELU(), nn.Linear(24, 1))

    def forward(self, queries, docs, prior, around=None):
        q = queries[:, None].expand_as(docs)
        direct = self.direct(torch.cat([q, docs, q * docs, (q - docs).abs()], dim=-1)).squeeze(-1)
        scores = 12 * prior + direct
        if self.graph:
            # Two query-conditioned attention heads over a paper's semantic neighbors.
            anchor = (self.query(q) + self.center(docs)).unflatten(-1, (2, 16))
            key = self.key(around).unflatten(-1, (2, 16))
            logits = (anchor.unsqueeze(-3) * key).sum(-1) / 4
            attention = logits.softmax(dim=-2)
            values = self.value(around).unflatten(-1, (2, 16))
            context = (attention.unsqueeze(-1) * values).sum(-3).flatten(-2)
            scores = scores + self.context(torch.cat([q, context], dim=-1)).squeeze(-1)
        return scores


def fit(mode, seed, queries, vectors, prior, pool, labels, edges):
    torch.manual_seed(seed)
    generator = torch.Generator().manual_seed(seed)
    model = Ranker(mode != "text")
    optimizer = torch.optim.AdamW(model.parameters(), lr=.002, weight_decay=.01)
    last = None
    for _ in range(EPOCHS):
        losses = []
        for batch in torch.randperm(len(queries), generator=generator).split(16):
            subset = pool[batch]
            around = vectors[edges[subset]] if model.graph else None
            predictions = model(queries[batch], vectors[subset], prior[batch[:, None], subset], around)
            mask = labels[batch]
            loss = -((predictions.log_softmax(dim=-1) * mask).sum(-1) / mask.sum(-1)).mean()
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
            losses.append(float(loss.detach()))
        last = float(np.mean(losses))
    return model.eval(), last


@torch.inference_mode()
def score(model, queries, vectors, prior, pool, edges):
    predictions = []
    for batch in torch.arange(len(queries)).split(16):
        subset = pool[batch]
        around = vectors[edges[subset]] if model.graph else None
        predictions.append(model(queries[batch], vectors[subset], prior[batch[:, None], subset], around))
    return torch.cat(predictions).numpy()


def metrics(rank, ids, targets):
    summary = {}
    for k in CUTOFFS:
        values = rank_metrics(rank[:k], ids, targets)
        summary.update({f"{name}@{k}": values[name] for name in ("recall", "ndcg")})
    return summary


def paired(records, method, baseline):
    generator = np.random.default_rng(20261202)
    result = {}
    for key in ("recall@20", "ndcg@20", "recall@100"):
        delta = np.array([row["arms"][method][key] - row["arms"][baseline][key] for row in records])
        draws = generator.choice(delta, (999, len(delta))).mean(axis=1)
        result[key] = {"average": float(delta.mean()), "ci95": np.quantile(draws, [.025, .975]).tolist(),
                       "wins": int((delta > 0).sum()), "losses": int((delta < 0).sum()), "ties": int((delta == 0).sum())}
    return result


def averages(records):
    return {arm: {key: float(np.mean([row["arms"][arm][key] for row in records])) for key in values}
            for arm, values in records[0]["arms"].items()}


def run(args):
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    train, test, archives = prepare(args.original, args.external, args.reference)
    train_claims, train_docs = train
    test_claims, test_docs = test
    data = np.load(args.embeddings)
    if tuple(data["archives"]) != archives or list(data["model_hashes"]) != list(MODEL_HASHES.values()):
        raise ValueError("Embedding receipt differs from the configured inputs")
    for name, claims, docs in (("train", train_claims, train_docs), ("test", test_claims, test_docs)):
        if data[f"{name}_ids"].tolist() != sorted(docs) or data[f"{name}_claims"].tolist() != [r["id"] for r in claims]:
            raise ValueError(f"Cached {name} embeddings do not match the benchmark split")
    train_ids, test_ids = data["train_ids"].tolist(), data["test_ids"].tolist()
    train_dense, test_dense = data["train_vectors"], data["test_vectors"]
    q_train, q_test = data["train_queries"], data["test_queries"]
    train_prior, test_prior = q_train @ train_dense.T, q_test @ test_dense.T
    print(f"Building graphs with {len(train_ids):,} training papers and {len(test_ids):,} evaluation papers", flush=True)
    train_edges, test_edges = neighbors(train_dense), neighbors(test_dense)
    sh_train, sh_test = shuffled_neighbors(train_edges, 100), shuffled_neighbors(test_edges, 101)
    pca = PCA(n_components=PCA_DIMENSION, whiten=True, svd_solver="randomized", random_state=17).fit(train_dense)
    train_q, test_q, train_v, test_v = [torch.from_numpy(pca.transform(values)) for values in
                                       (q_train, q_test, train_dense, test_dense)]
    train_pool, labels = training_rows(train_prior, train_claims, train_ids)
    dense_order = np.argsort(-test_prior, axis=1, kind="stable")[:, :CANDIDATES].copy()
    test_pool = torch.from_numpy(dense_order)
    prior_train, prior_test = torch.from_numpy(train_prior), torch.from_numpy(test_prior)
    learned = {"text": [], "gat": [], "shuffled_gat": [], "gat_shuffled_inference": []}
    weights = {"pca_components": pca.components_, "pca_mean": pca.mean_, "pca_variance": pca.explained_variance_}
    training_receipts = []
    for seed in SEEDS:
        for mode, left, right in (("text", train_edges, test_edges), ("gat", train_edges, test_edges),
                                  ("shuffled_gat", sh_train, sh_test)):
            model, loss = fit(mode, seed, train_q, train_v, prior_train, train_pool, labels, left)
            learned[mode].append(score(model, test_q, test_v, prior_test, test_pool, right))
            if mode == "gat":
                learned["gat_shuffled_inference"].append(score(model, test_q, test_v, prior_test, test_pool, sh_test))
            weights.update({f"{mode}.{seed}.{key}": value.numpy() for key, value in model.state_dict().items()})
            print(f"Fitted {mode} seed {seed}, final epoch loss {loss:.4f}", flush=True)
            training_receipts.append({"mode": mode, "seed": seed, "last_loss": loss})
    index = make_index(test_docs)
    if index[0] != test_ids:
        raise ValueError("Lexical and semantic indices order different documents")
    analyze = index[1].build_analyzer()
    records, seeds = [], {mode: [Counter() for _ in SEEDS] for mode in learned}
    for i, row in enumerate(test_claims):
        gold = set(map(int, row["evidence"]))
        if not gold:
            continue
        bm, lexical_graph, _, graph_scores = candidates(row["claim"], index)
        fixed = .9 * test_prior[i] + .1 * test_prior[i, test_edges].mean(axis=1)
        ranks = {"bm25": bm, "lexical_graph": sorted(lexical_graph, key=lambda j: (-graph_scores[j], test_ids[j])),
                 "dense": dense_order[i], "fixed_semantic_graph": np.argsort(-fixed, kind="stable")[:CANDIDATES]}
        for mode, predictions in learned.items():
            arrangements = [dense_order[i, np.argsort(-s[i], kind="stable")] for s in predictions]
            for seed_totals, rank in zip(seeds[mode], arrangements, strict=True):
                seed_totals.update(metrics(rank, test_ids, gold))
            ranks[mode] = dense_order[i, np.argsort(-np.mean([s[i] for s in predictions], axis=0), kind="stable")]
        tokens = set(analyze(row["claim"]))
        overlap = np.mean([len(tokens.intersection(analyze(" ".join(test_docs[doc])))) / max(1, len(tokens))
                           for doc in sorted(gold)])
        records.append({"id": row["id"], "gold_mean_query_term_overlap": float(overlap),
                        "dense_pool_recall": sum(test_ids[doc] in gold for doc in dense_order[i]) / len(gold),
                        "arms": {name: metrics(rank, test_ids, gold) for name, rank in ranks.items()},
                        "top20": {name: [test_ids[j] for j in rank[:20]] for name, rank in ranks.items()}})
    count = len(records)
    totals = averages(records)
    lower_overlap = sorted(records, key=lambda row: (row["gold_mean_query_term_overlap"], row["id"]))[:count // 2]
    contrasts = [("dense", "bm25"), ("gat", "dense"), ("gat", "text"), ("gat", "shuffled_gat"),
                 ("gat", "gat_shuffled_inference"), ("fixed_semantic_graph", "dense")]
    receipt = {
        "model": MODEL, "model_sha256": MODEL_HASHES, "archive_sha256": archives,
        "embedding_sha256": digest(args.embeddings), "training_claims": len(train_claims),
        "training_documents": len(train_docs), "evaluation_documents": len(test_docs),
        "release_claims": len(test_claims), "evaluable_claims": count,
        "judged_claim_document_pairs": sum(len(r["evidence"]) for r in test_claims),
        "exact_id_overlap": len(train_docs.keys() & test_docs.keys()), "neighbors": NEIGHBORS,
        "dense_candidate_budget": CANDIDATES, "primary_metric": "recall@20", "seeds": SEEDS,
        "dense_pool_recall": float(np.mean([row["dense_pool_recall"] for row in records])),
        "epochs": EPOCHS, "training_receipts": training_receipts, "metrics": totals,
        "lower_gold_term_overlap_half": {"count": len(lower_overlap), "metrics": averages(lower_overlap)},
        "paired": {f"{method}_vs_{base}": paired(records, method, base) for method, base in contrasts},
        "by_seed": {mode: [{k: v / count for k, v in values.items()} for values in row] for mode, row in seeds.items()},
        "by_claim": records,
    }
    np.savez_compressed(args.weights, **weights)
    receipt["weights_sha256"] = digest(args.weights)
    args.output.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(totals, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "external", "reference", "embeddings", "weights", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    run(parser.parse_args())
