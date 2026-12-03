"""Compare pretrained semantic retrieval and passage-backed graph expansion."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from biomed.automatic import _read_pubmed
from biomed.benchmark import digest
from biomed.engine import CORPUS, _tokens, load_papers
from research.run_graph_supplement import TASKS
from research.run_phase2_retrieval import ABSTRACT_SHA256, CORPUS_SHA256, bm25


MODEL = "Xenova/bge-small-en-v1.5, quantized ONNX"
MODEL_HASHES = {
    "model.onnx": "6c9c6101a956d62dfb5e7190c538226c0c5bb9cb27b651234b6df063ee7dbfe4",
    "tokenizer.json": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
}
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
ROLES = {
    "shares_assessment_scope": ("Evaluation design", "Compare results over the same explicitly delimited assessment intervals or common benchmark territory."),
    "uses_a_benchmark": ("Benchmark", "Evaluate a fixed variant callset against an independently characterized benchmark truth set."),
    "defines_a_reference": ("Reference", "Identify the reference sequence, assembly, or coordinate framework used for analysis."),
    "reports_a_metric": ("Metric", "Report variant calling recall, precision, sensitivity, false positives or false negatives with counts or denominators."),
    "stratifies_a_result": ("Stratum", "Report separate accuracy results for hard-to-map, repetitive or otherwise difficult genomic contexts."),
    "compares_measurement_conditions": ("Measurement design", "Assess whether a reference material or measured result behaves comparably across different analytical methods or conditions."),
    "quantifies_uncertainty": ("Uncertainty", "Estimate uncertainty, sampling variation, agreement or reproducibility from paired results or repeated measurements."),
    "documents_an_exclusion": ("Exclusion", "Record excluded regions, unresolved records, or limits on which cases were assessed."),
}


class Encoder:
    def __init__(self, path):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        for filename, sha in MODEL_HASHES.items():
            if digest(path / filename) != sha:
                raise ValueError(f"Unrecognized model artifact: {filename}")
        self.tokenizer = Tokenizer.from_file(str(path / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=384)
        self.tokenizer.enable_padding()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 3
        self.session = ort.InferenceSession(str(path / "model.onnx"), options,
                                           providers=["CPUExecutionProvider"])

    def encode(self, texts):
        import numpy as np

        batches = []
        for start in range(0, len(texts), 32):
            rows = self.tokenizer.encode_batch(texts[start:start + 32])
            inputs = {
                "input_ids": np.asarray([r.ids for r in rows], dtype=np.int64),
                "attention_mask": np.asarray([r.attention_mask for r in rows], dtype=np.int64),
                "token_type_ids": np.asarray([r.type_ids for r in rows], dtype=np.int64),
            }
            required = {value.name for value in self.session.get_inputs()}
            tokens = self.session.run(None, {key: val for key, val in inputs.items() if key in required})[0]
            vectors = tokens[:, 0]
            batches.append(vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-9))
        return np.concatenate(batches)


def passage_rows(papers, documents):
    passages = []
    for paper in papers:
        pmid = paper["id"]
        sentences = [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", documents[pmid]) if len(s.split()) >= 7]
        for index, sentence in enumerate(sentences, start=1):
            passages.append((pmid, index, sentence))
    return passages


def build_graph(papers, passages, similarities):
    import numpy as np

    nodes = {
        f"paper:{p['id']}": {"type": "Paper", "title": p["title"], "source_url": p["url"]}
        for p in papers
    }
    typed = list(ROLES)
    for role, (kind, definition) in ROLES.items():
        nodes[f"role:{role}"] = {"type": kind, "definition": definition}
    edges = []
    links = {role: {} for role in typed}
    for col, role in enumerate(typed):
        # Match against all relation descriptions. Require a narrow but explicit margin.
        best = np.argsort(-similarities[:, col], kind="stable")
        for offset in best:
            pmid, index, quote = passages[offset]
            confidence = float(similarities[offset, col])
            nearest_other = float(np.max(np.delete(similarities[offset], col)))
            if confidence < 0.52 or confidence - nearest_other < 0.015 or pmid in links[role]:
                continue
            key = f"passage:{pmid}:{index}"
            if key not in nodes:
                nodes[key] = {
                    "type": "Abstract passage", "pmid": pmid, "index": index,
                    "sha256": hashlib.sha256(quote.encode()).hexdigest(),
                }
                edges.append({"from": f"paper:{pmid}", "relation": "contains_passage", "to": key})
            edges.append({"from": key, "relation": role, "to": f"role:{role}",
                          "status": "model_suggested", "similarity": round(confidence, 6)})
            links[role][pmid] = confidence
            if len(links[role]) == 18:
                break
    return {"nodes": nodes, "edges": edges}, links


def rank(values, budget):
    return sorted(values, key=lambda pmid: (-round(float(values[pmid]), 8), pmid))[:budget]


def run(abstracts, model, output, graph_output):
    import numpy as np  # noqa: F401  fail early when the optional dependency is absent

    if digest(CORPUS) != CORPUS_SHA256 or {digest(p) for p in abstracts} != ABSTRACT_SHA256:
        raise ValueError("Use the frozen 200-paper benchmark snapshot")
    papers = sorted(load_papers(CORPUS, 200), key=lambda row: row["id"])
    documents, abstract_texts = {}, {}
    for path in sorted(abstracts):
        data = path.read_bytes()
        documents.update(_read_pubmed(data))
        abstract_texts.update(_read_pubmed(data, abstract_only=True))
    documents = {paper["id"]: documents[paper["id"]] for paper in papers}
    terms = {pmid: Counter(_tokens(doc)) for pmid, doc in documents.items()}
    frequencies = Counter(term for counts in terms.values() for term in counts)
    average = sum(x.total() for x in terms.values()) / len(terms)
    tasks = json.loads(TASKS.read_text())
    passages = passage_rows(papers, abstract_texts)
    encoder = Encoder(model)
    document_vectors = encoder.encode(list(documents.values()))
    passage_vectors = encoder.encode([sentence for _, _, sentence in passages])
    role_vectors = encoder.encode([description for _, description in ROLES.values()])
    question_vectors = encoder.encode([QUERY_PREFIX + case["question"] for case in tasks])
    graph, links = build_graph(papers, passages, passage_vectors @ role_vectors.T)
    role_scores = question_vectors @ role_vectors.T
    doc_scores = question_vectors @ document_vectors.T

    arms = ("bm25", "semantic", "semantic_typed_graph")
    summary = {method: Counter({"roles_covered": 0, "tasks_completed": 0}) for method in arms}
    old = json.loads(TASKS.with_name("graph_supplement_key.json").read_text())
    old_graph = {row["question_id"]: row["ordered_pmids"] for row in old["records"] if row["arm"] == "graph_extra"}
    summary["previous_keyword_graph"] = Counter({"roles_covered": 0, "tasks_completed": 0})
    selection = {}
    for idx, case in enumerate(tasks):
        dense = dict(zip(documents, doc_scores[idx]))
        semantic = rank(dense, 8)
        protected = semantic[:6]
        chosen_roles = sorted(zip(ROLES, role_scores[idx]), key=lambda item: -item[1])[:2]
        connected = {}
        for role, related in chosen_roles:
            for pmid, confidence in links[role].items():
                if pmid not in protected:
                    combined = .60 * dense[pmid] + .25 * confidence + .15 * related
                    if pmid not in connected or combined > connected[pmid][0]:
                        connected[pmid] = (combined, role)
        added = rank({k: v[0] for k, v in connected.items()}, 2)
        graph_picks = list(dict.fromkeys(protected + added + semantic))[:8]
        methods = {
            "bm25": rank(bm25(case["question"], terms, frequencies, average), 8),
            "semantic": semantic, "semantic_typed_graph": graph_picks,
            "previous_keyword_graph": old_graph[case["id"]],
        }
        report = {}
        for method, pmids in methods.items():
            if len(set(pmids)) != 8:
                raise ValueError("Every arm must return eight distinct papers")
            matched = {role: sorted(set(pmids) & set(targets)) for role, targets in case["roles"].items()}
            covered = sum(bool(matches) for matches in matched.values())
            summary[method]["roles_covered"] += covered
            summary[method]["tasks_completed"] += covered == len(matched)
            report[method] = {"papers": pmids, "matched_roles": matched}
        selection[case["id"]] = {
            "methods": report,
            "graph_additions": [{"pmid": pmid, "role": connected[pmid][1]} for pmid in added],
        }
    graph_output.write_text(json.dumps(graph, separators=(",", ":")) + "\n")
    output.write_text(json.dumps({
        "model": MODEL, "model_sha256": MODEL_HASHES, "tasks_sha256": digest(TASKS),
        "task_count": len(tasks), "role_count": sum(len(case["roles"]) for case in tasks),
        "paper_count": len(papers), "source_passages": len(passages),
        "typed_link_counts": {key: len(value) for key, value in links.items()},
        "result": summary, "questions": selection,
        "evaluation_status": "Development replay on previously used questions and labels.",
    }, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("abstracts", nargs="+", type=Path)
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--graph", required=True, type=Path)
    opts = parser.parse_args()
    run(opts.abstracts, opts.model, opts.output, opts.graph)
