"""Compare evidence windows and abstract context on the frozen SciFact replay."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

from research.run_contextual_graph import Encoder, MODEL_HASHES
from research.train_passage_verifier import (
    LABEL_MAP, extract_source, measure, pair_features, passage, source_ids, words,
)


def normalize(text):
    return " ".join(text.casefold().split())


def collect_pairs(rows):
    items = []
    for row in rows:
        sources = row["evidence"] or dict.fromkeys(map(str, row["cited_doc_ids"]), [])
        for source, rationales in sources.items():
            labels = {LABEL_MAP[r["label"]] for r in rationales}
            if len(labels) == 1 or not labels:
                items.append((row["claim"], int(source), next(iter(labels), "insufficient"), rationales))
    return items


def rank_window(claim, sentences, query_vec, sentence_vecs, idf):
    terms = words(claim)
    values = []
    for i in range(len(sentences)):
        window = " ".join(sentences[i:i + 3])
        window_terms = words(window)
        weighted_overlap = sum(idf.get(w, 1.0) for w in sorted(terms & window_terms))
        normalizer = sum(idf.get(w, 1.0) for w in sorted(terms)) or 1
        pooled = sentence_vecs[i:i + 3].mean(axis=0)
        cosine = float(query_vec @ pooled) / max(float(np.linalg.norm(pooled)), 1e-9)
        values.append((0.55 * cosine + 0.45 * weighted_overlap / normalizer, -i, window))
    _, neg_start, best = max(values)
    return best, set(range(-neg_start, min(-neg_start + 3, len(sentences))))


def experiment(archive, model_path, expected, output):
    corpus, original, heldout = extract_source(archive)
    reference = json.loads(expected.read_bytes())
    source_hash = sha256(archive.read_bytes()).hexdigest()
    if source_hash != reference["source_sha256"] or MODEL_HASHES != reference["encoder_sha256"]:
        raise ValueError("Source or encoder differs from the prior verifier replay")
    held_docs = set().union(*(source_ids(row) for row in heldout))
    held_claims = {normalize(row["claim"]) for row in heldout}
    training = [row for row in original if not source_ids(row) & held_docs
                and normalize(row["claim"]) not in held_claims]
    train, test = collect_pairs(training), collect_pairs(heldout)
    if dict(Counter(r[2] for r in test)) != reference["test_pairs"] or (
        dict(Counter(r[2] for r in train)) != reference["training_pairs"]
    ) or {r[1] for r in train} & {r[1] for r in test}:
        raise ValueError("Pair split differs from the prior replay")
    rows = train + test
    train_ids = sorted({row[1] for row in train})
    idf_counts = Counter(token for doc in train_ids for token in words(" ".join(corpus[doc])))
    idf = {w: math.log1p(len(train_ids) / frequency) for w, frequency in idf_counts.items()}
    encoder = Encoder(model_path)
    claim_texts = list(dict.fromkeys(row[0] for row in rows))
    claims = dict(zip(claim_texts, encoder.encode(claim_texts)))
    source_ids_used = sorted({row[1] for row in rows})
    sentences = list(dict.fromkeys(s for doc in source_ids_used for s in corpus[doc]))
    print(f"Encoding {len(sentences)} candidate sentences", flush=True)
    vectors = dict(zip(sentences, encoder.encode(sentences)))
    document_vectors = {doc: np.stack([vectors[s] for s in corpus[doc]]) for doc in source_ids_used}
    claims_features = np.stack([claims[r[0]] for r in rows])
    results = {}
    labels = [row[2] for row in rows]
    for name in ("lexical_window", "hybrid_window", "abstract_context"):
        selected = []
        coverage = 0
        for idx, (claim, doc, _, rationales) in enumerate(rows):
            sentences_in_doc = corpus[doc]
            if name == "lexical_window":
                text, indexes = passage(claim, sentences_in_doc)
            elif name == "hybrid_window":
                text, indexes = rank_window(claim, sentences_in_doc, claims[claim], document_vectors[doc], idf)
            else:
                text = " ".join(sentences_in_doc)
                indexes = set()
                if idx >= len(train) and rationales:
                    limit = max(end for _, end in encoder.tokenizer.encode(text).offsets)
                    end = 0
                    for i, sentence in enumerate(sentences_in_doc):
                        end += len(sentence)
                        if end <= limit:
                            indexes.add(i)
                        end += 1
            selected.append(text)
            if idx >= len(train):
                coverage += any(set(r["sentences"]) <= indexes for r in rationales)
        unique = list(dict.fromkeys(selected))
        embeddings = dict(zip(unique, encoder.encode(unique)))
        features = pair_features(claims_features, np.stack([embeddings[text] for text in selected]))
        clf = LogisticRegression(max_iter=500, class_weight="balanced").fit(features[:len(train)], labels[:len(train)])
        results[name] = {**measure(clf, features[len(train):], labels[len(train):]), "rationale_covered": coverage}
        print(name, "macro F1", results[name]["report"]["macro avg"]["f1-score"], "rationale", coverage, flush=True)
    output.write_text(json.dumps({
        "source_sha256": source_hash, "prior_receipt_sha256": sha256(expected.read_bytes()).hexdigest(),
        "train_pairs": len(train), "evaluation_pairs": len(test),
        "support_or_contradiction_pairs": sum(r[2] != "insufficient" for r in test),
        "scope": "Development replay on cited SciFact papers, exact document IDs disjoint; no independent specialist evaluation.",
        "results": results,
    }, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "model", "expected", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    experiment(args.archive, args.model, args.expected, args.output)
