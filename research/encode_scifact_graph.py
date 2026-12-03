"""Encode separate SciFact training and SciFact-Open retrieval collections."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from research.evaluate_open_verifier import norm
from research.evaluate_scifact_open_pool import digest, read_open
from research.run_contextual_graph import Encoder, MODEL_HASHES, QUERY_PREFIX
from research.train_passage_verifier import extract_source


def prepare(original, external, receipt):
    reference = json.loads(receipt.read_bytes())
    archives = (digest(original), digest(external))
    if archives != (reference["original_archive_sha256"], reference["archive_sha256"]):
        raise ValueError("Input archives differ from the earlier external benchmark")
    claims, external_docs = read_open(external)
    original_docs, training, dev = extract_source(original)
    old_ids = {r["id"] for r in training + dev}
    test_ids = {r["id"] for r in claims}
    if old_ids & test_ids:
        raise ValueError("Claim IDs overlap")
    external_text = {norm(row["claim"]) for row in claims}

    def key(sentences):
        return sha256(norm(" ".join(sentences)).encode()).digest()

    if len(external_docs) != reference["corpus_documents"]:
        raise ValueError("Open pool differs from the previous run")
    held_evidence = {int(doc) for row in claims for doc in row["evidence"]}
    test_doc_keys = {key(external_docs[doc]) for doc in held_evidence}
    original_docs = {doc: text for doc, text in original_docs.items()
                     if doc not in held_evidence and key(text) not in test_doc_keys}
    train_doc_keys = {key(text) for text in original_docs.values()}
    external_docs = {doc: text for doc, text in external_docs.items()
                     if doc not in original_docs and key(text) not in train_doc_keys}
    training = [r for r in training if r["evidence"] and norm(r["claim"]) not in external_text
                and set(map(int, r["evidence"])) <= original_docs.keys()]
    if len(training) < 100 or not held_evidence <= external_docs.keys():
        raise ValueError("Expected triple-digit disjoint training and all original held-out evidence")
    return (training, original_docs), (claims, external_docs), archives


def encode_texts(encoder, texts):
    # Group similar lengths within batches to reduce unnecessary padding.
    order = sorted(range(len(texts)), key=lambda index: len(texts[index]))
    result = None
    for start in range(0, len(order), 640):
        batch = order[start:start + 640]
        vectors = encoder.encode([texts[i] for i in batch])
        if result is None:
            result = np.empty((len(texts), vectors.shape[1]), dtype=vectors.dtype)
        result[batch] = vectors
        print(f"Encoded {start + len(batch)}/{len(texts)} texts", flush=True)
    return result


def run(args):
    training, testing, archives = prepare(args.original, args.external, args.reference)
    encoder = Encoder(args.model)
    vectors = {"archives": np.array(archives), "model_hashes": np.array(list(MODEL_HASHES.values()))}
    for name, (claims, documents) in (("train", training), ("test", testing)):
        ids = sorted(documents)
        vectors[f"{name}_ids"] = np.array(ids)
        vectors[f"{name}_claims"] = np.array([row["id"] for row in claims])
        vectors[f"{name}_queries"] = encode_texts(encoder, [QUERY_PREFIX + row["claim"] for row in claims])
        vectors[f"{name}_vectors"] = encode_texts(encoder, [" ".join(documents[doc]) for doc in ids])
    np.savez_compressed(args.output, **vectors)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "external", "reference", "model", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    run(parser.parse_args())
