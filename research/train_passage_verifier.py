"""Train a small verifier head on public SciFact claim and evidence pairs."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import tarfile

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix

from research.run_contextual_graph import Encoder, MODEL, MODEL_HASHES


SOURCE = "https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz"
LABELS = ("contradicted", "insufficient", "supported")
LABEL_MAP = {"SUPPORT": "supported", "CONTRADICT": "contradicted"}
SUPPORT_THRESHOLD = 0.85
STOP = set("a an the to in of for and or by on as at is are with was were that be this these from".split())


def words(text):
    return set(re.findall(r"[a-z0-9]+", text.casefold())) - STOP


def extract_source(path):
    def load(archive, name):
        with archive.extractfile(f"data/{name}.jsonl") as stream:
            return [json.loads(line) for line in stream]
    with tarfile.open(path, "r:gz") as archive:
        corpus = {int(row["doc_id"]): row["abstract"] for row in load(archive, "corpus")}
        return corpus, load(archive, "claims_train"), load(archive, "claims_dev")


def source_ids(row):
    return set(map(int, row["evidence"])) | set(row["cited_doc_ids"])


def passage(claim, sentences):
    terms = words(claim)
    windows = [(i, " ".join(sentences[i:i + 3])) for i in range(len(sentences))]
    idx, best = max(windows, key=lambda x: (len(terms & words(x[1])), -x[0]))
    return best, set(range(idx, min(idx + 3, len(sentences))))


def pairs(rows, corpus):
    for row in rows:
        claim = row["claim"]
        sources = row["evidence"] or dict.fromkeys(map(str, row["cited_doc_ids"]), [])
        for doc, rationales in sources.items():
            labels = {LABEL_MAP[r["label"]] for r in rationales}
            if len(labels) > 1:
                continue
            text, selected = passage(claim, corpus[int(doc)])
            yield {
                "claim_id": row["id"], "doc_id": int(doc), "claim": claim, "passage": text,
                "label": next(iter(labels), "insufficient"),
                "has_gold_rationale": any(set(r["sentences"]) <= selected for r in rationales),
            }


def pair_features(claims, passages):
    return np.concatenate([claims, passages, abs(claims - passages), claims * passages], axis=1)


def measure(model, features, labels):
    pred = model.predict(features)
    probs = model.predict_proba(features)
    positive = [(model.classes_[np.argmax(p)] == "supported") and max(p) >= SUPPORT_THRESHOLD for p in probs]
    accepted = sum(map(bool, positive))
    right = sum(y == "supported" and bool(keep) for y, keep in zip(labels, positive))
    return {
        "report": classification_report(labels, pred, labels=LABELS, output_dict=True, zero_division=0),
        "confusion_matrix": confusion_matrix(labels, pred, labels=LABELS).tolist(),
        "high_confidence_support": {"threshold": SUPPORT_THRESHOLD, "accepted": accepted, "correct": right,
                                    "precision": right / accepted if accepted else None},
    }


def train(source, model_path, output, weights):
    corpus, available, heldout = extract_source(source)
    held_docs = set().union(*(source_ids(row) for row in heldout))
    held_claims = {" ".join(row["claim"].casefold().split()) for row in heldout}
    training = [row for row in available if not (source_ids(row) & held_docs)
                and " ".join(row["claim"].casefold().split()) not in held_claims]
    tr, te = list(pairs(training, corpus)), list(pairs(heldout, corpus))
    if {r["doc_id"] for r in tr} & {r["doc_id"] for r in te}:
        raise ValueError("Exact document leakage")
    labels = [r["label"] for r in tr]
    test = [r["label"] for r in te]
    print(f"Fitting {len(tr)} pairs and evaluating {len(te)} pairs", flush=True)
    lexical = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    lexical_train = lexical.fit_transform([r["claim"] + " [EVIDENCE] " + r["passage"] for r in tr])
    lexical_test = lexical.transform([r["claim"] + " [EVIDENCE] " + r["passage"] for r in te])
    results = {
        "tfidf_pair": measure(LogisticRegression(max_iter=500, class_weight="balanced")
                              .fit(lexical_train, labels), lexical_test, test),
    }
    encoder = Encoder(model_path)
    def encode(field):
        texts = list(dict.fromkeys(r[field] for r in tr + te))
        vectors = dict(zip(texts, encoder.encode(texts)))
        return np.stack([vectors[r[field]] for r in tr]), np.stack([vectors[r[field]] for r in te])
    cr, ct = encode("claim")
    pr, pt = encode("passage")
    claim_only = LogisticRegression(max_iter=500, class_weight="balanced").fit(cr, labels)
    results["frozen_claim_only"] = measure(claim_only, ct, test)
    verifier = LogisticRegression(max_iter=500, class_weight="balanced").fit(pair_features(cr, pr), labels)
    results["frozen_claim_passage"] = measure(verifier, pair_features(ct, pt), test)
    np.savez_compressed(weights, weights=verifier.coef_, bias=verifier.intercept_, labels=verifier.classes_)
    output.write_text(json.dumps({
        "source": SOURCE, "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "encoder": MODEL, "encoder_sha256": MODEL_HASHES, "labels": LABELS,
        "evaluation_scope": "Cited-pair classification using SciFact public development labels. Up to three lexical-selected sentences per abstract. Gold evidence labels are document-level.",
        "training_claims_before_filter": len(available), "training_claims_after_filter": len(training),
        "training_pairs": dict(Counter(labels)), "test_pairs": dict(Counter(test)),
        "test_claims": len({r["claim_id"] for r in te}),
        "gold_rationale_covered": sum(r["has_gold_rationale"] for r in te),
        "gold_rationale_pairs": sum(r["label"] != "insufficient" for r in te),
        "exact_shared_documents": 0,
        "split_limits": "Exact doc/claim disjointness, with near-duplicate and research-family disjointness unverified.",
        "results": results,
    }, indent=2) + "\n")
    for label, row in results.items():
        print(label, row["report"]["macro avg"]["f1-score"], row["high_confidence_support"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "model", "output", "weights"):
        parser.add_argument(f"--{field}", type=Path, required=True)
    args = parser.parse_args()
    train(args.source, args.model, args.output, args.weights)
