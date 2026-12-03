"""Test the locked SciFact hybrid and fixed rerankers on new NFCorpus queries."""

import argparse
from collections import defaultdict
import csv
from hashlib import md5
import io
import json
from pathlib import Path
from time import monotonic
from types import SimpleNamespace
from zipfile import ZipFile

import numpy as np

from research.evaluate_bge_m3 import CAP, FILES, M3, REVISION, WINDOW, blend, score_candidates
from research.evaluate_graph_attention import averages, paired
from research.evaluate_hybrid_retrieval import positions, rank, reciprocal
from research.evaluate_open_verifier import make_index, norm
from research.evaluate_scifact_open_pool import digest
from research.run_contextual_graph import Encoder, MODEL, MODEL_HASHES, QUERY_PREFIX
from research.run_external_100 import PUBLISHED_MD5, SOURCE, ndcg_at


RERANKER = "Xenova/ms-marco-MiniLM-L-6-v2@a091443"
RERANKER_HASHES = {
    "tokenizer.json": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
    "model_quantized.onnx": "e9d8ebf845c413e981c175bfe49a3bfa9b3dcce2a3ba54875ee5df5a58639fbe",
}
CUTOFFS = (8, 20, 100)


def load(dataset, screen):
    if md5(dataset.read_bytes()).hexdigest() != PUBLISHED_MD5:
        raise ValueError("NFCorpus bytes differ from the released BEIR archive")
    with ZipFile(dataset) as archive:
        def rows(name):
            return [json.loads(line) for line in archive.read(f"nfcorpus/{name}.jsonl").splitlines()]

        docs = {row["_id"]: f"{row['title']} {row['text']}".strip() for row in rows("corpus")}
        queries = {row["_id"]: row["text"] for row in rows("queries")}
        labels = defaultdict(dict)
        with archive.open("nfcorpus/qrels/test.tsv") as file:
            for row in csv.DictReader(io.TextIOWrapper(file), delimiter="\t"):
                grade = int(row["score"])
                if grade > 0:
                    labels[row["query-id"]][row["corpus-id"]] = grade
    screened = json.loads(screen.read_bytes())["query_metrics"]
    if len(labels) != 323 or len(screened) != 100 or not labels.keys() >= screened.keys():
        raise ValueError("Expected 323 released claims and 100 previously screened claims")
    screened_text = {norm(queries[key]) for key in screened}
    held_out = sorted(key for key in labels if key not in screened and norm(queries[key]) not in screened_text)
    if not all(docs.keys() >= judgments.keys() for judgments in labels.values()):
        raise ValueError("Judgments refer to unknown documents")
    return docs, queries, labels, held_out


def index_dense(docs, names, queries, model, cache_path, source_hash):
    if cache_path.exists():
        with np.load(cache_path) as cache:
            if cache["source"].item() != source_hash or cache["ids"].tolist() != names:
                raise ValueError("The dense embedding cache does not match these documents")
            if cache["model_hashes"].tolist() != list(MODEL_HASHES.values()):
                raise ValueError("The dense embedding cache came from a different model")
            vectors = cache["vectors"]
    else:
        order = sorted(range(len(names)), key=lambda i: len(docs[names[i]]))
        vectors = np.empty((len(names), 384), dtype=np.float32)
        for start in range(0, len(order), 384):
            block = order[start:start + 384]
            vectors[block] = model.encode([docs[names[i]] for i in block])
            print(f"BGE-small encoded {start + len(block)}/{len(order)} abstracts", flush=True)
        np.savez(cache_path, source=source_hash, ids=names, vectors=vectors,
                 model_hashes=list(MODEL_HASHES.values()))
    if vectors.shape != (len(names), 384) or not np.isfinite(vectors).all():
        raise ValueError("Invalid dense embedding cache")
    return model.encode([QUERY_PREFIX + text for text in queries]) @ vectors.T


def cross_encoder(model_path, pairs, threads):
    import onnxruntime as ort
    from tokenizers import Tokenizer

    for name, expected in RERANKER_HASHES.items():
        if digest(model_path / name) != expected:
            raise ValueError(f"Unrecognized cross-encoder artifact {name}")
    tokenizer = Tokenizer.from_file(str(model_path / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=CAP, strategy="only_second")
    tokenizer.enable_padding(pad_id=tokenizer.token_to_id("[PAD]"), pad_token="[PAD]")
    options = ort.SessionOptions()
    options.intra_op_num_threads = threads
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(str(model_path / "model_quantized.onnx"), options, providers=["CPUExecutionProvider"])
    required = {field.name for field in session.get_inputs()}
    order = sorted(range(len(pairs)), key=lambda i: sum(map(len, pairs[i])))
    scores = np.empty(len(pairs), dtype=np.float32)
    for start in range(0, len(order), 16):
        block = order[start:start + 16]
        tokens = tokenizer.encode_batch([pairs[i] for i in block])
        inputs = {
            "input_ids": np.asarray([row.ids for row in tokens], dtype=np.int64),
            "attention_mask": np.asarray([row.attention_mask for row in tokens], dtype=np.int64),
            "token_type_ids": np.asarray([row.type_ids for row in tokens], dtype=np.int64),
        }
        values = session.run(["logits"], {k: v for k, v in inputs.items() if k in required})[0]
        scores[block] = values.reshape(-1)
        if start % 1600 == 0:
            print(f"Cross-encoder scored {start + len(block)}/{len(order)} pairs", flush=True)
    return scores


def measured(items, targets):
    results = {}
    for k in CUTOFFS:
        results[f"recall@{k}"] = len(set(items[:k]) & targets.keys()) / len(targets)
        results[f"ndcg@{k}"] = ndcg_at(items, targets, k)
    return results


def candidate_recall(orders, names, judgments):
    return {arm: {str(k): float(np.mean([
        len({names[j] for j in row[:k]} & targets.keys()) / len(targets)
        for row, targets in zip(rankings, judgments, strict=True)
    ])) for k in (100, 200, 500)} for arm, rankings in orders.items()}


def run(args):
    docs, queries, labels, held = load(args.dataset, args.screen)
    source_hash = digest(args.dataset)
    names, vectorizer, sparse, *_ = make_index({key: [text] for key, text in docs.items()})
    query_text = [queries[key] for key in held]
    reference = json.loads(args.reference.read_bytes())
    family, weight = reference["calibration"]["hybrid"]
    if (family, weight) != ("rrf60", .35):
        raise ValueError("Expected the original SciFact-locked fusion")
    print(f"Evaluating {len(held)} remaining test queries across {len(names)} abstracts", flush=True)
    lexical = rank((vectorizer.transform(query_text) @ sparse.T).toarray())
    dense = rank(index_dense(docs, names, query_text, Encoder(args.small), args.cache, source_hash))
    fused = reciprocal(positions(dense), positions(lexical), weight, 60)
    hybrid = fused[:, :100]
    arms = {"bm25": lexical[:, :100], "dense": dense[:, :100], "hybrid": hybrid}
    initial = [dict(id=key, arms={name: measured([names[j] for j in positions_[i]], labels[key])
                                 for name, positions_ in arms.items()}) for i, key in enumerate(held)]
    print(json.dumps(averages(initial), indent=2), flush=True)

    start = monotonic()
    pairs = [(text, docs[names[j]]) for text, row in zip(query_text, hybrid, strict=True) for j in row[:WINDOW.stop]]
    cross = cross_encoder(args.cross, pairs, args.threads).reshape(len(held), WINDOW.stop)
    cross_seconds = monotonic() - start
    arms["cross_window"] = blend(hybrid, cross[:, WINDOW], 1.)
    arms["cross_top28"] = hybrid.copy()
    arms["cross_top28"][:, :WINDOW.stop] = np.take_along_axis(hybrid[:, :WINDOW.stop], rank(cross), axis=1)

    m3_input = SimpleNamespace(ids=names, documents={key: [text] for key, text in docs.items()},
                               claims=[{"claim": text} for text in query_text])
    m3_scores, m3_cost = score_candidates(M3(args.m3, args.threads), m3_input, hybrid, "external holdout", caps=(CAP,))
    arms["m3_dense_window"] = blend(hybrid, m3_scores["dense_384"], 1.)
    arms["m3_token_window"] = blend(hybrid, m3_scores["token_384"], 1.)
    if any(not np.array_equal(np.sort(items, axis=1), np.sort(hybrid, axis=1))
           for name, items in arms.items() if name.endswith("window") or name == "cross_top28"):
        raise ValueError("Reranking arms must share the same candidate set")
    recorded = []
    for i, key in enumerate(held):
        orders = {name: [names[j] for j in values[i]] for name, values in arms.items()}
        recorded.append({"id": key, "judgment_count": len(labels[key]),
                         "arms": {name: measured(picks, labels[key]) for name, picks in orders.items()},
                         "top20": {name: picks[:20] for name, picks in orders.items()}})
    scores = averages(recorded)
    output = {
        "source": SOURCE, "source_sha256": source_hash, "screen_receipt_sha256": digest(args.screen),
        "fusion_reference_sha256": digest(args.reference), "query_count": len(held), "documents": len(names),
        "judged_pairs": sum(len(labels[key]) for key in held), "screened_queries_removed": 100,
        "additional_normalized_duplicates_removed": 223 - len(held), "candidate_budget": 100,
        "fusion": {"constant": 60, "lexical_weight": weight}, "m3_model": REVISION, "m3_sha256": FILES,
        "small_model": MODEL, "small_sha256": MODEL_HASHES, "cross_model": RERANKER, "cross_sha256": RERANKER_HASHES,
        "token_cap": CAP, "rerank_window": [WINDOW.start + 1, WINDOW.stop], "scores": scores,
        "candidate_recall_by_budget": candidate_recall({"bm25": lexical, "dense": dense, "hybrid": fused},
                                                       names, [labels[key] for key in held]),
        "hybrid_vs_dense": paired(recorded, "hybrid", "dense"),
        "rerank_vs_hybrid": {name: paired(recorded, name, "hybrid") for name in arms
                            if name.endswith("window") or name == "cross_top28"},
        "inference": {"cross_seconds": cross_seconds, "m3": m3_cost}, "by_claim": recorded,
    }
    args.output.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(scores, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("dataset", "screen", "reference", "small", "m3", "cross", "cache", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--threads", type=int, default=8)
    run(parser.parse_args())
