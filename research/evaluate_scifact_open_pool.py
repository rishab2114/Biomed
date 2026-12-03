"""Compare frozen retrieval and verifier methods on the released SciFact-Open candidate corpus."""

import argparse
from hashlib import file_digest
import json
import math
from pathlib import Path
import tarfile

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from research.evaluate_open_verifier import (
    BUDGET, CANDIDATES, candidates, features, hit_rates, make_index, means, norm,
    samples, shuffled_index, split_training,
)
from research.train_passage_verifier import extract_source, passage, source_ids


def read_open(path):
    with tarfile.open(path, "r|gz") as archive:
        found = {}
        wanted = {"data/claims.jsonl", "data/corpus_candidates.jsonl"}
        for member in archive:
            if member.name in wanted:
                found[member.name] = [json.loads(line) for line in archive.extractfile(member)]
            if wanted <= found.keys():
                break
    documents = {int(row["doc_id"]): row["abstract"] for row in found["data/corpus_candidates.jsonl"]}
    return found["data/claims.jsonl"], documents


def rank_metrics(items, ids, targets):
    ans = hit_rates(items, ids, targets)
    weighted = sum(1 / math.log2(i + 2) for i, pos in enumerate(items) if ids[pos] in targets)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(len(targets), len(items))))
    return {**ans, "ndcg": weighted / ideal}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def run(original, archive, previous, output):
    if digest(original) != json.loads(previous.read_bytes())["source_sha256"]:
        raise ValueError("Training archive differs from its receipt")
    claims, corpus = read_open(archive)
    old_corpus, training, dev = extract_source(original)
    old_dev = {norm(row["claim"]) for row in dev}
    open_texts = {norm(row["claim"]) for row in claims}
    open_ids = {row["id"] for row in claims}
    if old_dev & open_texts or open_ids & {row["id"] for row in training + dev}:
        raise ValueError("The new benchmark overlaps prior claim IDs or development claim text")
    open_gold = {int(pmid) for row in claims for pmid in row["evidence"]}
    source, _ = split_training(training, dev)
    source = [row for row in source if norm(row["claim"]) not in open_texts and not (source_ids(row) & open_gold)]
    fit = list(samples(source, old_corpus))
    if len(fit) < 100:
        raise ValueError("Too few uncontaminated verifier training pairs")
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=2)
    vectorizer.fit([x for q, p, _ in fit for x in (q, p)])
    verifier = LogisticRegression(max_iter=600, class_weight="balanced").fit(
        features(vectorizer, fit), [row[2] for row in fit])
    index = make_index(corpus)
    shuffled, swaps = shuffled_index(index)
    ids = index[0]
    reviewed = []
    scores_by_claim = []
    provenance_scores = {"citation": [], "pooling": []}
    missing = 0
    none = 0
    for row in claims:
        claim = row["claim"]
        judged_all = {int(doc): annotation for doc, annotation in row["evidence"].items()}
        judged = {doc: annotation for doc, annotation in judged_all.items() if doc in corpus}
        missing += len(judged_all) - len(judged)
        if not judged:
            none += 1
            continue
        target = set(judged_all)
        bm, graph, lexical_scores, graph_scores = candidates(claim, index)
        _, sh, _, sh_scores = candidates(claim, shuffled)
        all_indexes = sorted(set(bm) | set(graph))
        passage_rows = [(claim, passage(claim, corpus[ids[i]])[0]) for i in all_indexes]
        probs = verifier.predict_proba(features(vectorizer, passage_rows))
        relevance = dict(zip(all_indexes, 1 - probs[:, list(verifier.classes_).index("insufficient")]))
        short = {
            "bm25": bm[:BUDGET],
            "graph": sorted(graph, key=lambda i: (-graph_scores[i], ids[i]))[:BUDGET],
            "shuffled_graph": sorted(sh, key=lambda i: (-sh_scores[i], ids[i]))[:BUDGET],
        }
        for name, pool, prior in (("bm25_verifier", bm, lexical_scores), ("graph_verifier", graph, graph_scores)):
            short[name] = sorted(pool, key=lambda i: (-0.75 * prior[i] - 0.25 * relevance[i], ids[i]))[:BUDGET]
        if not all(len(set(rank)) == BUDGET for rank in short.values()):
            raise ValueError("Unequal comparison budget")
        retrieval = {arm: rank_metrics(items, ids, target) for arm, items in short.items()}
        retrieval.update({arm: rank_metrics(items, ids, target) for arm, items in (
            ("bm25_pool", bm), ("graph_pool", graph)
        )})
        scores_by_claim.append({"id": row["id"], "methods": retrieval})
        for kind, records in provenance_scores.items():
            relevant = {doc for doc, items in judged_all.items() if items["provenance"] == kind}
            if relevant:
                records.append({arm: rank_metrics(items, ids, relevant) for arm, items in short.items()})
        judge_rows = [(claim, passage(claim, corpus[doc])[0]) for doc in judged]
        probabilities = verifier.predict_proba(features(vectorizer, judge_rows))
        for (doc, gold), dist in zip(judged.items(), probabilities):
            idx = int(dist.argmax())
            reviewed.append({"id": row["id"], "doc_id": doc, "gold": gold["label"],
                             "predicted": str(verifier.classes_[idx]), "score": float(dist[idx])})
    pairs = {}
    restrictions = (("graph", "bm25"), ("graph", "shuffled_graph"), ("graph_verifier", "graph"))
    for method, baseline in restrictions:
        differences = np.array([r["methods"][method]["recall"] - r["methods"][baseline]["recall"]
                                for r in scores_by_claim])
        draws = np.random.default_rng(20261202).choice(differences, (999, len(differences))).mean(axis=1)
        pairs[f"{method}_minus_{baseline}"] = {
            "mean_difference": float(differences.mean()), "bootstrap_95": np.quantile(draws, [.025, .975]).tolist(),
            "wins": int((differences > 0).sum()), "losses": int((differences < 0).sum()),
            "ties": int((differences == 0).sum()),
        }
    accepted = [x for x in reviewed if x["predicted"] == "supported" and x["score"] >= .85]
    receipt = {
        "archive_sha256": digest(archive), "original_archive_sha256": digest(original),
        "candidate_corpus": "SciFact-Open's released pooled candidate subset",
        "corpus_documents": len(corpus), "release_claims": len(claims), "evaluable_claims": len(scores_by_claim),
        "claims_without_in_pool_judgments": none, "missing_gold_documents": missing,
        "judged_pairs": len(reviewed), "training_pairs": len(fit),
        "budgets": {"candidate_pool": CANDIDATES, "final": BUDGET}, "shuffled_swaps": swaps,
        "retrieval": means([r["methods"] for r in scores_by_claim]), "paired": pairs,
        "provenance_slices": {
            name: {"claims": len(rows), "retrieval": means(rows)}
            for name, rows in provenance_scores.items() if rows
        },
        "verifier": {"predicted_supported": sum(r["predicted"] == "supported" for r in reviewed),
                     "contradictions_predicted_supported": sum(r["predicted"] == "supported" and r["gold"] == "CONTRADICT" for r in reviewed),
                     "at_0.85": {"accepted": len(accepted),
                                 "false_support_within_annotated_pairs": sum(r["gold"] == "CONTRADICT" for r in accepted)}},
        "by_claim": scores_by_claim, "judged_verdicts": reviewed,
    }
    output.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({k:v for k,v in receipt.items() if k not in {"by_claim", "judged_verdicts"}}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("original", "archive", "previous", "output"):
        parser.add_argument(f"--{arg}", type=Path, required=True)
    args = parser.parse_args()
    run(args.original, args.archive, args.previous, args.output)
