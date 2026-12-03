"""Calibrate hybrid retrieval on SciFact-Orig and audit misses on SciFact-Open."""

import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import re

import numpy as np

from research.encode_scifact_graph import prepare
from research.evaluate_graph_attention import CUTOFFS, averages, metrics, paired
from research.evaluate_open_verifier import make_index, norm
from research.evaluate_scifact_open_pool import digest
from research.run_contextual_graph import Encoder, MODEL, MODEL_HASHES, QUERY_PREFIX
from research.train_passage_verifier import extract_source


WEIGHTS = (.05, .10, .20, .35, .50, .70, .85)
# Use direct retrieval for sensitive biomedical queries when testing generated query expansion.
GENERATION_EXCLUSIONS = re.compile(
    r"\b(?:virus|viral|viruses|virion|virolog\w*|bacter\w*|pathogen\w*|infect\w*|toxin\w*|"
    r"antimicrobial\w*|antibiotic\w*|hiv|influenza|coronavirus\w*|ebola|malaria|prion\w*|"
    r"plasmid\w*|crispr|bioengineer\w*|recombinant|mutagen\w*|transfect\w*|transduc\w*|"
    r"gene edit\w*|genetic engineer\w*|synthesis|synthesize\w*)\b", re.I,
)


def data_splits(args):
    (training, development_docs), (held, held_docs), archives = prepare(args.original, args.external, args.reference)
    _, _, dev = extract_source(args.original)
    used = {norm(row["claim"]) for row in held + training}
    development = [row for row in dev if row["evidence"] and norm(row["claim"]) not in used
                   and set(map(int, row["evidence"])) <= development_docs.keys()]
    test = [row for row in held if row["evidence"]]
    if len(development) < 100 or len(test) < 100:
        raise ValueError("Separate triple-digit tuning and evaluation sets are required")
    return (development, development_docs), (test, held_docs), archives


def prompts(splits):
    return {str(row["id"]): row["claim"] for claims, _ in splits for row in claims
            if not GENERATION_EXCLUSIONS.search(row["claim"])}


def rank(scores):
    return np.argsort(-scores, axis=-1, kind="stable")


def positions(order):
    ranks = np.empty_like(order)
    np.put_along_axis(ranks, order, np.broadcast_to(np.arange(1, order.shape[1] + 1), order.shape), axis=1)
    return ranks


def normalize(scores, order):
    high = np.take_along_axis(scores, order[:, :1], axis=1)
    low = np.take_along_axis(scores, order[:, 199:200], axis=1)
    return np.clip((scores - low) / np.maximum(high - low, 1e-9), 0, 1)


def reciprocal(left, right, weight, k=60):
    return rank((1 - weight) / (k + left) + weight / (k + right))


class Rankings:
    def __init__(self, claims, documents, doc_vectors, query_vectors, encoder, generated):
        self.ids, self.lexical, bm, *_ = make_index(documents)
        self.claims = claims
        self.documents = documents
        self.targets = [set(map(int, row["evidence"])) for row in claims]
        lexical_scores = (self.lexical.transform(row["claim"] for row in claims) @ bm.T).toarray()
        dense_scores = query_vectors @ doc_vectors.T
        self.bm = rank(lexical_scores)
        self.dense = rank(dense_scores)
        self.bm_positions = positions(self.bm)
        self.dense_positions = positions(self.dense)
        self.normal_bm = normalize(lexical_scores, self.bm)
        self.normal_dense = normalize(dense_scores, self.dense)
        indexes = [idx for idx, row in enumerate(claims) if str(row["id"]) in generated]
        self.hyde = self.dense.copy()
        if indexes:
            hypothetical = encoder.encode([generated[str(claims[idx]["id"])] for idx in indexes])
            self.hyde[indexes] = rank(hypothetical @ doc_vectors.T)
        self.hyde_positions = positions(self.hyde)
        self.generated = len(indexes)
        self.hyde_mask = np.zeros(len(claims), dtype=bool)
        self.hyde_mask[indexes] = True

    def score(self, order):
        return averages([{"arms": {"score": metrics(r, self.ids, target)}}
                         for r, target in zip(order, self.targets, strict=True)])["score"]

    def hybrid(self, family, weight):
        if family == "relative":
            return rank((1 - weight) * self.normal_dense + weight * self.normal_bm)
        k = int(family.removeprefix("rrf"))
        return reciprocal(self.dense_positions, self.bm_positions, weight, k)

    def with_hyde(self, base, weight):
        result = base.copy()
        active = self.hyde_mask
        if active.any():
            result[active] = reciprocal(positions(base)[active], self.hyde_positions[active], weight)
        return result


def calibrate(development, hyde):
    grid = [(family, weight, development.score(development.hybrid(family, weight)))
            for family, weight in product(("rrf20", "rrf60", "relative"), WEIGHTS)]
    family, weight, _ = max(grid, key=lambda r: (r[2]["recall@20"], r[2]["ndcg@20"], -r[1]))
    result = {"hybrid": [family, weight], "hybrid_trials": grid,
              "bm25": development.score(development.bm), "dense": development.score(development.dense)}
    if hyde:
        result["hyde"] = development.score(development.hyde)
        for name, base in (("dense_plus_hyde", development.dense), ("hybrid_plus_hyde", development.hybrid(family, weight))):
            trials = [(w, development.score(development.with_hyde(base, w))) for w in (.10, .25, .50)]
            best = max(trials, key=lambda r: (r[1]["recall@20"], r[1]["ndcg@20"], -r[0]))
            result[name] = {"weight": best[0], "trials": trials}
    return result


def miss_audit(test, encoder):
    analyze = test.lexical.build_analyzer()
    indexes = {doc: i for i, doc in enumerate(test.ids)}
    evidence = []
    for i, row in enumerate(test.claims):
        query = set(analyze(row["claim"]))
        for doc in sorted(test.targets[i]):
            text = " ".join(test.documents[doc])
            offset = max(end for _, end in encoder.tokenizer.encode(text).offsets)
            shared = query & set(analyze(text))
            own = row["evidence"][str(doc)]
            evidence.append({"claim_id": row["id"], "doc_id": doc, "provenance": own["provenance"],
                             "judgment": own["label"], "bm25_rank": int(test.bm_positions[i, indexes[doc]]),
                             "dense_rank": int(test.dense_positions[i, indexes[doc]]),
                             "query_term_coverage": len(shared) / max(1, len(query)),
                             "shared_terms_only_after_dense_cutoff": len(shared - set(analyze(text[:offset]))),
                             "abstract_truncated": offset < len(text.rstrip())})
    summary = {}
    for k in CUTOFFS:
        groups = {"both": [], "keyword_only": [], "semantic_only": [], "neither": []}
        for row in evidence:
            key = {(True, True): "both", (True, False): "keyword_only", (False, True): "semantic_only",
                   (False, False): "neither"}[(row["bm25_rank"] <= k, row["dense_rank"] <= k)]
            groups[key].append(row)
        summary[k] = {name: {
            "pairs": len(rows), "mean_query_term_coverage": float(np.mean([r["query_term_coverage"] for r in rows])) if rows else None,
            "truncated_abstracts": sum(r["abstract_truncated"] for r in rows),
            "terms_only_after_cutoff": sum(r["shared_terms_only_after_dense_cutoff"] > 0 for r in rows),
            "provenance": dict(Counter(r["provenance"] for r in rows)),
        } for name, rows in groups.items()}
    return evidence, summary


def evaluate(args, development, evaluation, archives):
    encoder = Encoder(args.model)
    cache = np.load(args.embeddings)
    if tuple(cache["archives"]) != archives or list(cache["model_hashes"]) != list(MODEL_HASHES.values()):
        raise ValueError("Cached embeddings use different source archives or model artifacts")
    generated = {}
    metadata = None
    if args.generated:
        data = json.loads(args.generated.read_bytes())
        generated = data["passages"]
        eligible = prompts((development, evaluation))
        if set(generated) != set(eligible) or not all(isinstance(t, str) and t.strip() for t in generated.values()):
            raise ValueError("Generated passages must exactly cover eligible claim IDs")
        metadata = {"model": data["model"], "passages_sha256": digest(args.generated), "prompt": data["prompt"]}
    dev_claims, dev_docs = development
    test_claims, test_docs = evaluation
    if cache["train_ids"].tolist() != sorted(dev_docs) or cache["test_ids"].tolist() != sorted(test_docs):
        raise ValueError("Cached document indices differ from these collections")
    dev_queries = encoder.encode([QUERY_PREFIX + row["claim"] for row in dev_claims])
    dev = Rankings(dev_claims, dev_docs, cache["train_vectors"], dev_queries, encoder, generated)
    fitted = calibrate(dev, bool(generated))
    print(f"Locked calibration on {len(dev_claims)} development claims: {fitted['hybrid']}", flush=True)
    queries = {i: v for i, v in zip(cache["test_claims"], cache["test_queries"], strict=True)}
    test_queries = np.stack([queries[row["id"]] for row in test_claims])
    test = Rankings(test_claims, test_docs, cache["test_vectors"], test_queries, encoder, generated)
    orders = {"bm25": test.bm, "dense": test.dense, "hybrid": test.hybrid(*fitted["hybrid"])}
    if generated:
        orders.update({"hyde": test.hyde,
                       "dense_plus_hyde": test.with_hyde(test.dense, fitted["dense_plus_hyde"]["weight"]),
                       "hybrid_plus_hyde": test.with_hyde(orders["hybrid"], fitted["hybrid_plus_hyde"]["weight"])})
    records = []
    union = []
    for i, row in enumerate(test_claims):
        gold = test.targets[i]
        records.append({"id": row["id"], "arms": {name: metrics(order[i], test.ids, gold) for name, order in orders.items()}})
        pair_union = {test.ids[j] for j in np.concatenate((test.bm[i, :20], test.dense[i, :20]))}
        union.append(len(pair_union & gold) / len(gold))
    audit, summary = miss_audit(test, encoder)
    ids_to_position = {doc: offset for offset, doc in enumerate(test.ids)}
    claims_to_position = {row["id"]: offset for offset, row in enumerate(test_claims)}
    ranks = {name: positions(order) for name, order in orders.items() if name not in {"bm25", "dense"}}
    for row in audit:
        i, j = claims_to_position[row["claim_id"]], ids_to_position[row["doc_id"]]
        row.update({f"{name}_rank": int(order[i, j]) for name, order in ranks.items()})
    substitutions = {}
    for name in ranks:
        recovered = [row for row in audit if row["dense_rank"] > 20 >= row[f"{name}_rank"]]
        lost = [row for row in audit if row[f"{name}_rank"] > 20 >= row["dense_rank"]]
        substitutions[name] = {"recovered_from_bm25_top20": sum(row["bm25_rank"] <= 20 for row in recovered),
                               "recovered_from_neither_top20": sum(row["bm25_rank"] > 20 for row in recovered),
                               "displaced_dense_top20": len(lost)}
    prior = json.loads(args.previous.read_bytes())
    if not all(np.isclose(averages(records)[arm]["recall@20"], prior["metrics"][arm]["recall@20"]) for arm in ("bm25", "dense")):
        raise ValueError("Baseline replay differs from previous held-out results")
    report = {"archives": archives, "embedding_sha256": digest(args.embeddings), "model": MODEL,
              "development_claims": len(dev_claims), "development_docs": len(dev_docs),
              "test_claims": len(test_claims), "test_docs": len(test_docs), "claims_with_hyde_development": dev.generated,
              "claims_with_hyde_test": test.generated, "hyde_generation": metadata, "calibration": fitted,
              "metrics": averages(records), "upper_envelope_top20_union_recall": float(np.mean(union)),
              "paired": {name: paired(records, name, "dense") for name in orders if name != "dense"},
              "by_claim": records, "miss_summary": summary, "top20_substitutions_vs_dense": substitutions,
              "evidence_ranks": audit}
    if generated:
        report["hyde_increment_over_hybrid"] = paired(records, "hybrid_plus_hyde", "hybrid")
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in ("metrics", "paired", "miss_summary")}, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "external", "reference", "previous", "model", "embeddings", "output", "export", "generated"):
        parser.add_argument(f"--{name}", type=Path, required=name in {"original", "external", "reference"})
    args = parser.parse_args()
    development, evaluation, archives = data_splits(args)
    if args.export:
        args.export.write_text(json.dumps(prompts((development, evaluation)), indent=2) + "\n")
    else:
        if any(getattr(args, name) is None for name in ("previous", "model", "embeddings", "output")):
            parser.error("evaluation requires --previous, --model, --embeddings and --output")
        evaluate(args, development, evaluation, archives)
