"""Measure BGE-M3 dense and token reranking around the top-20 boundary."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from time import monotonic

import numpy as np

from research.evaluate_graph_attention import averages, metrics, paired
from research.evaluate_hybrid_retrieval import Rankings, data_splits, positions, rank, reciprocal
from research.evaluate_scifact_open_pool import digest
from research.run_contextual_graph import Encoder, MODEL_HASHES, QUERY_PREFIX


FILES = {"tokenizer.json": "249df0778f236f6ece390de0de746838ef25b9d6954b68c2ee71249e0a9d8fd4",
         "model_quantized.onnx": "16de7ea1146ca427e14938ec3e9abfdcaff0e6ac76434cd693ac35d761250bcb"}
REVISION = "gpahal/bge-m3-onnx-int8@2b34e84df040034d4b9eabb62383a87c18955822"
WINDOW = slice(12, 28)
CAP = 384
LONG_CAP = 768
WEIGHTS = (0, .10, .25, .50, .75, 1.)


def normalize(values):
    return values / np.maximum(np.linalg.norm(values, axis=-1, keepdims=True), 1e-8)


class M3:
    def __init__(self, path, threads):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        for name, expected in FILES.items():
            if digest(path / name) != expected:
                raise ValueError(f"Unrecognized BGE-M3 artifact {name}")
        self.tokenizer = Tokenizer.from_file(str(path / "tokenizer.json"))
        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(str(path / "model_quantized.onnx"), options,
                                            providers=["CPUExecutionProvider"])

    def tokenize(self, texts):
        self.tokenizer.no_padding()
        self.tokenizer.no_truncation()
        return [row.ids for row in self.tokenizer.encode_batch(texts)]

    def inputs(self, tokens, cap):
        # Preserve the terminal separator when applying a shorter input budget.
        trimmed = [row if len(row) <= cap else row[:cap - 1] + row[-1:] for row in tokens]
        width = max(map(len, trimmed))
        ids = np.full((len(trimmed), width), self.tokenizer.token_to_id("<pad>"), dtype=np.int64)
        mask = np.zeros_like(ids)
        for i, row in enumerate(trimmed):
            ids[i, :len(row)] = row
            mask[i, :len(row)] = 1
        return trimmed, {"input_ids": ids, "attention_mask": mask}

    def vectors(self, tokens, cap):
        trimmed, inputs = self.inputs(tokens, cap)
        dense, token = self.session.run(["dense_vecs", "colbert_vecs"], inputs)
        return [(normalize(dense[i]), normalize(token[i, :len(row) - 1])) for i, row in enumerate(trimmed)]

    def dense(self, tokens):
        from onnxruntime import RunOptions

        _, inputs = self.inputs(tokens, CAP)
        options = RunOptions()
        options.only_execute_path_to_fetches = True
        return normalize(self.session.run(["dense_vecs"], inputs, options)[0])


def score_candidates(model, ranker, base, name, caps=(CAP, LONG_CAP)):
    window = base[:, WINDOW]
    positions_by_doc = defaultdict(list)
    for q, row in enumerate(window):
        for j, doc in enumerate(row):
            positions_by_doc[int(doc)].append((q, j))
    documents = list(positions_by_doc)
    tokens = model.tokenize([" ".join(ranker.documents[ranker.ids[i]]) for i in documents])
    queries = model.tokenize([row["claim"] for row in ranker.claims])
    q_vectors = [v for i in range(0, len(queries), 16) for v in model.vectors(queries[i:i + 16], CAP)]
    arrays = {f"{lane}_{cap}": np.full(window.shape, np.nan, dtype=np.float32)
              for cap in caps for lane in ("dense", "token")}
    long_documents = sum(len(row) > CAP for row in tokens)
    print(f"{name}: {len(documents)} candidate abstracts, {long_documents} with more than {CAP} tokens", flush=True)
    times = {}
    for cap in caps:
        if cap == LONG_CAP:
            for lane in ("dense", "token"):
                arrays[f"{lane}_{cap}"][:] = arrays[f"{lane}_{CAP}"]
        batch_order = sorted((i for i, row in enumerate(tokens) if cap == CAP or len(row) > CAP),
                             key=lambda i: min(len(tokens[i]), cap))
        start = monotonic()
        for left in range(0, len(batch_order), 8):
            batch = batch_order[left:left + 8]
            for d, (vector, embeds) in zip(batch, model.vectors([tokens[i] for i in batch], cap), strict=True):
                for q, j in positions_by_doc[documents[d]]:
                    direct, terms = q_vectors[q]
                    arrays[f"dense_{cap}"][q, j] = direct @ vector
                    arrays[f"token_{cap}"][q, j] = (terms @ embeds.T).max(axis=1).mean()
            if left % 480 == 0:
                print(f"{name} cap {cap}: {min(left + 8, len(batch_order))}/{len(batch_order)}", flush=True)
        times[str(cap)] = monotonic() - start
    if not all(np.isfinite(values).all() for values in arrays.values()):
        raise ValueError("Incomplete scores for the fixed candidate window")
    return arrays, {"unique_abstracts": len(documents), "over_384_tokens": long_documents, "seconds": times}


def create_ranker(split, ids, vectors, queries, small):
    claims, docs = split
    if ids.tolist() != sorted(docs):
        raise ValueError("Cached abstract ID order changed")
    return Rankings(claims, docs, vectors, queries, small, {})


def blend(base, learned, weight):
    reranked = base.copy()
    original = np.broadcast_to(np.arange(1, learned.shape[1] + 1), learned.shape)
    choice = reciprocal(original, positions(rank(learned)), weight, k=20)
    reranked[:, WINDOW] = np.take_along_axis(base[:, WINDOW], choice, axis=1)
    return reranked


def small_dense_control(ranker, base):
    dense_ranks = np.take_along_axis(ranker.dense_positions, base[:, WINDOW], axis=1)
    return blend(base, -dense_ranks, 1.)


def records(ranker, arms):
    return [{"id": row["id"], "arms": {key: metrics(order[i], ranker.ids, ranker.targets[i])
                                        for key, order in arms.items()}}
            for i, row in enumerate(ranker.claims)]


def run_full_dense(args):
    _, evaluation, archives = data_splits(args)
    prior = json.loads(args.prior.read_bytes())
    family, lexical_weight = prior["calibration"]["hybrid"]
    if not family.startswith("rrf"):
        raise ValueError("Full dense test requires the pinned reciprocal-rank hybrid baseline")
    cache = np.load(args.embeddings)
    if tuple(cache["archives"]) != archives or cache["model_hashes"].tolist() != list(MODEL_HASHES.values()):
        raise ValueError("Embedding cache does not match source and encoder hashes")
    query_map = dict(zip(cache["test_claims"], cache["test_queries"], strict=True))
    baseline_q = np.stack([query_map[row["id"]] for row in evaluation[0]])
    baseline = create_ranker(evaluation, cache["test_ids"], cache["test_vectors"], baseline_q, None)
    hybrid = baseline.hybrid(family, lexical_weight)[:, :100]
    slots_by_doc = defaultdict(list)
    for q, row in enumerate(hybrid):
        for slot, doc in enumerate(row):
            slots_by_doc[int(doc)].append((q, slot))
    model = M3(args.m3, args.threads)
    text = [" ".join(baseline.documents[doc]) for doc in baseline.ids]
    tokens = model.tokenize(text)
    query_tokens = model.tokenize([row["claim"] for row in baseline.claims])
    query_vectors = [vec for i in range(0, len(query_tokens), 8) for vec in model.vectors(query_tokens[i:i + 8], CAP)]
    queries = np.stack([direct for direct, _ in query_vectors])
    order = sorted(range(len(tokens)), key=lambda j: min(CAP, len(tokens[j])))
    vectors = np.empty((len(tokens), 1024), dtype=np.float32)
    passage_scores = np.full(hybrid.shape, np.nan, dtype=np.float32)
    args.cache_dir.mkdir(parents=True, exist_ok=True)
    index_hash = sha256(np.asarray(baseline.ids, dtype="<i8").tobytes()).hexdigest()
    candidate_hash = sha256(hybrid.astype("<i8").tobytes()).hexdigest()
    cache_key = f"{archives[1][:12]}-{index_hash[:12]}-{candidate_hash[:12]}-{FILES['model_quantized.onnx'][:12]}-{CAP}"
    start = monotonic()
    for i in range(0, len(order), 512):
        group = order[i:i + 512]
        checkpoint = args.cache_dir / f"{cache_key}-{i:05}.npz"
        if checkpoint.exists():
            with np.load(checkpoint) as block:
                if block["positions"].tolist() != group:
                    raise ValueError(f"Positions differ in {checkpoint.name}")
                values = block["vectors"]
                pairs = block["pairs"]
                scores = block["scores"]
        else:
            values = np.empty((len(group), 1024), dtype=np.float32)
            pairs, scores = [], []
            for s in range(0, len(group), 8):
                batch = group[s:s + 8]
                text_batch = [tokens[j] for j in batch]
                if any(j in slots_by_doc for j in batch):
                    for offset, (j, (direct, embeds)) in enumerate(zip(batch, model.vectors(text_batch, CAP), strict=True)):
                        values[s + offset] = direct
                        for q, slot in slots_by_doc.get(j, ()):
                            pairs.append((q, slot))
                            scores.append((query_vectors[q][1] @ embeds.T).max(axis=1).mean())
                else:
                    values[s:s + len(batch)] = model.dense(text_batch)
            pairs = np.asarray(pairs, dtype=np.int64).reshape(-1, 2)
            scores = np.asarray(scores, dtype=np.float32)
            transient = checkpoint.with_suffix(".partial.npz")
            np.savez(transient, positions=group, vectors=values, pairs=pairs, scores=scores)
            transient.replace(checkpoint)
        if values.shape != (len(group), 1024) or not np.isfinite(values).all():
            raise ValueError(f"Invalid dense embeddings for positions beginning at {i}")
        vectors[group] = values
        passage_scores[pairs[:, 0], pairs[:, 1]] = scores
        print(f"Full scan: {i + len(group)}/{len(order)} articles", flush=True)
    if not np.isfinite(passage_scores).all():
        raise ValueError("Missing scores in the fixed 100-candidate token reranking stage")
    dense_scores = queries @ vectors.T
    m3 = rank(dense_scores)
    arms = {"bm25": baseline.bm, "small_dense": baseline.dense, "m3_dense": m3,
            "small_hybrid": hybrid,
            "m3_hybrid_fixed_rrf": reciprocal(positions(m3), baseline.bm_positions, lexical_weight,
                                               int(family.removeprefix("rrf"))),
            "m3_dense_on_hybrid100": np.take_along_axis(hybrid, rank(np.take_along_axis(dense_scores, hybrid, axis=1)), axis=1),
            "m3_token_on_hybrid100": np.take_along_axis(hybrid, rank(passage_scores), axis=1)}
    scored = records(baseline, arms)
    for i, row in enumerate(scored):
        row["top20"] = {key: [baseline.ids[j] for j in order[i, :20]] for key, order in arms.items()}
    totals = averages(scored)
    if not np.isclose(totals["small_dense"]["recall@20"], prior["metrics"]["dense"]["recall@20"]):
        raise ValueError("Dense comparison baseline fails to replay")
    output = {"model": REVISION, "model_sha256": FILES, "archive_sha256": archives, "index_id_sha256": index_hash,
              "candidate_sha256": candidate_hash, "token_rerank_budget": 100,
              "input_cap": CAP,
              "documents": len(text), "claims": len(scored), "runtime_seconds": monotonic() - start,
              "scores": totals, "dense_comparison": paired(scored, "m3_dense", "small_dense"),
              "hybrid_comparison": paired(scored, "m3_hybrid_fixed_rrf", "small_hybrid"),
              "fixed_top100_token_comparison": paired(scored, "m3_token_on_hybrid100", "small_hybrid"),
              "fixed_top100_dense_comparison": paired(scored, "m3_dense_on_hybrid100", "small_hybrid"),
              "by_claim": scored}
    args.output.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(totals, indent=2), flush=True)


def run(args):
    development, evaluation, archives = data_splits(args)
    original = json.loads(args.prior.read_bytes())
    family, weight = original["calibration"]["hybrid"]
    cache = np.load(args.embeddings)
    if tuple(cache["archives"]) != archives or cache["model_hashes"].tolist() != list(MODEL_HASHES.values()):
        raise ValueError("Embedding cache does not match source and encoder hashes")
    small = Encoder(args.small)
    m3 = M3(args.m3, args.threads)
    dev_vectors = small.encode([QUERY_PREFIX + row["claim"] for row in development[0]])
    dev = create_ranker(development, cache["train_ids"], cache["train_vectors"], dev_vectors, small)
    dev_base = dev.hybrid(family, weight)[:, :100].copy()
    dev_m3, dev_cost = score_candidates(m3, dev, dev_base, "development")
    trials = {name: [(w, dev.score(blend(dev_base, values, w))) for w in WEIGHTS] for name, values in dev_m3.items()}
    selected = {name: max(values, key=lambda item: (item[1]["recall@20"], item[1]["ndcg@20"], -item[0]))[0]
                for name, values in trials.items()}
    print(f"Weights locked on development claims: {selected}", flush=True)
    test_query_map = dict(zip(cache["test_claims"], cache["test_queries"], strict=True))
    test_q = np.stack([test_query_map[row["id"]] for row in evaluation[0]])
    test = create_ranker(evaluation, cache["test_ids"], cache["test_vectors"], test_q, small)
    test_base = test.hybrid(family, weight)[:, :100].copy()
    test_m3, test_cost = score_candidates(m3, test, test_base, "held out")
    arms = {"hybrid": test_base, "small_dense_384": small_dense_control(test, test_base)}
    for name, values in test_m3.items():
        arms[f"m3_{name}"] = blend(test_base, values, 1.)
        arms[f"blend_{name}"] = blend(test_base, values, selected[name])
    by_claim = records(test, arms)
    totals = averages(by_claim)
    if not np.isclose(totals["hybrid"]["recall@20"], original["metrics"]["hybrid"]["recall@20"]):
        raise ValueError("Hybrid baseline does not replay the prior result")
    if any(not np.array_equal(np.sort(arm, axis=1), np.sort(test_base, axis=1)) for arm in arms.values()):
        raise ValueError("An arm changed the top-100 membership")
    receipt = {"model": REVISION, "model_sha256": FILES, "archive_sha256": archives,
               "previous_sha256": digest(args.prior), "prior_cache_sha256": digest(args.embeddings),
               "development_claims": len(dev.claims), "test_claims": len(test.claims), "test_corpus": len(test.ids),
               "result_budget": 20, "candidate_budget": 100, "reranked_slots": [WINDOW.start + 1, WINDOW.stop],
               "primary_arm": "blend_token_384",
               "caps": [CAP, LONG_CAP], "development_cost": dev_cost, "test_cost": test_cost,
               "calibration": trials, "selected_weights": selected, "metrics": totals,
               "paired_vs_hybrid": {key: paired(by_claim, key, "hybrid") for key in arms if key != "hybrid"},
               "m3_dense_vs_small_dense": paired(by_claim, "m3_dense_384", "small_dense_384"),
               "by_claim": by_claim}
    args.output.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(totals, indent=2), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "external", "reference", "prior", "embeddings", "m3", "output"):
        cli.add_argument(f"--{name}", type=Path, required=True)
    cli.add_argument("--small", type=Path)
    cli.add_argument("--full-dense", action="store_true")
    cli.add_argument("--cache-dir", type=Path)
    cli.add_argument("--threads", type=int, default=8)
    args = cli.parse_args()
    if args.full_dense:
        if not args.cache_dir:
            cli.error("--full-dense requires --cache-dir for resumable indexing")
        run_full_dense(args)
    else:
        if not args.small:
            cli.error("window evaluation requires --small")
        run(args)
