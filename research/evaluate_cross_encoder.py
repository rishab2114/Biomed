"""Evaluate a pretrained NLI cross-encoder on the frozen cited SciFact pairs."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
from sklearn.metrics import classification_report, confusion_matrix
from tokenizers import Tokenizer

from research.compare_verifier_context import collect_pairs
from research.train_passage_verifier import LABELS, SUPPORT_THRESHOLD, extract_source, passage


MODEL_URL = "https://huggingface.co/Xenova/nli-deberta-v3-small"
MODEL_HASHES = {
    "config.json": "95300a238aaea78dfa0b100a3b53bf8bc233da8e7f3da54dc077135340d76b4f",
    "model.onnx": "4edae6adf6ef735d3983a052113e8a235da2e9ac6a6cadf33f3fc088117e6051",
    "tokenizer.json": "a86f883318afa11c8c10466f1bf4efaeb6ded28a52cbe57217a8fa0d0a2a87df",
}
VERDICTS = {"contradiction": "contradicted", "neutral": "insufficient", "entailment": "supported"}


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def model_results(model, pairs):
    for name, digest in MODEL_HASHES.items():
        if checksum(model / name) != digest:
            raise ValueError(f"Cross-encoder file differs from the pinned release: {name}")
    config = json.loads((model / "config.json").read_bytes())
    labels = np.array([VERDICTS[config["id2label"][str(i)]] for i in range(3)])
    tokenizer = Tokenizer.from_file(str(model / "tokenizer.json"))
    tokenizer.enable_truncation(384, strategy="only_first")
    tokenizer.enable_padding(pad_id=config["pad_token_id"])
    session_options = ort.SessionOptions()
    session_options.intra_op_num_threads = 3
    session = ort.InferenceSession(str(model / "model.onnx"), session_options,
                                   providers=["CPUExecutionProvider"])
    required = {item.name for item in session.get_inputs()}
    outputs, offsets = [], []
    for start in range(0, len(pairs), 12):
        tokens = tokenizer.encode_batch(pairs[start:start + 12])
        values = {"input_ids": [t.ids for t in tokens], "attention_mask": [t.attention_mask for t in tokens],
                  "token_type_ids": [t.type_ids for t in tokens]}
        inputs = {k: np.asarray(v, dtype=np.int64) for k, v in values.items() if k in required}
        logits = session.run(None, inputs)[0]
        probs = np.exp(logits - logits.max(axis=1, keepdims=True))
        outputs.append(probs / probs.sum(axis=1, keepdims=True))
        offsets.extend(max((end for (_, end), seq in zip(row.offsets, row.sequence_ids) if seq == 0), default=0)
                       for row in tokens)
    return labels, np.concatenate(outputs), offsets


def run(archive, expected, model, output):
    prior = json.loads(expected.read_bytes())
    if checksum(archive) != prior["source_sha256"]:
        raise ValueError("SciFact input differs from the previous verifier run")
    corpus, _, dev = extract_source(archive)
    rows = collect_pairs(dev)
    targets = [row[2] for row in rows]
    if dict(Counter(targets)) != prior["test_pairs"]:
        raise ValueError("Evaluation split changed")
    results = {}
    for arm in ("lexical_window", "abstract_context"):
        pairs, sentence_indexes = [], []
        for claim, doc, _, _ in rows:
            sentences = corpus[doc]
            if arm == "lexical_window":
                text, selected = passage(claim, sentences)
                sentence_indexes.append(sorted(selected))
            else:
                text = " ".join(sentences)
                sentence_indexes.append(list(range(len(sentences))))
            pairs.append((text, claim))
        labels, scores, limits = model_results(model, pairs)
        predicted = labels[scores.argmax(axis=1)]
        covered = 0
        for (_, doc, _, rationales), indexes, limit in zip(rows, sentence_indexes, limits):
            visible, end = set(), 0
            for index in indexes:
                sentence = corpus[doc][index]
                if end + len(sentence.rstrip()) <= limit:
                    visible.add(index)
                end += len(sentence) + 1
            covered += any(set(r["sentences"]) <= visible for r in rationales)
        accepted = (predicted == "supported") & (scores.max(axis=1) >= SUPPORT_THRESHOLD)
        hit = int(np.sum(accepted & (np.array(targets) == "supported")))
        count = int(np.sum(accepted))
        results[arm] = {
            "report": classification_report(targets, predicted, labels=LABELS, output_dict=True, zero_division=0),
            "confusion_matrix": confusion_matrix(targets, predicted, labels=LABELS).tolist(),
            "rationale_covered": covered,
            "high_confidence_support": {"threshold": SUPPORT_THRESHOLD, "accepted": count,
                                        "correct": hit, "precision": hit / count if count else None},
        }
        print(arm, results[arm]["report"]["macro avg"]["f1-score"], covered,
              results[arm]["high_confidence_support"], flush=True)
    output.write_text(json.dumps({
        "source_sha256": checksum(archive), "previous_receipt_sha256": checksum(expected),
        "model": MODEL_URL, "model_sha256": MODEL_HASHES, "evaluation_pairs": len(rows),
        "complete_rationale_denominator": sum(label != "insufficient" for label in targets),
        "scope": "Zero-shot NLI on reused cited SciFact development pairs; no specialist or open retrieval labels.",
        "results": results,
    }, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "expected", "model", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    run(args.archive, args.expected, args.model, args.output)
