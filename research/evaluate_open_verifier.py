"""Compare text and graph retrieval and measure selective support on SciFact."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import random

import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report

from research.train_passage_verifier import extract_source, LABELS, LABEL_MAP, passage, source_ids, words


SEED = "biomed-open-20261202"
SEEDS = 100
CANDIDATES = 200
BUDGET = 100
CALIBRATION = 120
MIN_ACCEPTED = 30
NEGATIONS = re.compile(r"\b(no|not|never|without|neither|failed|lack\w*)\b", re.I)
NUMBERS = re.compile(r"\b\d+(?:\.\d+)?%?")


def order(identifier):
    return sha256(f"{SEED}:{identifier}".encode()).hexdigest()


def norm(claim):
    return " ".join(claim.casefold().split())


def samples(claims, corpus):
    for row in claims:
        sources = row["evidence"] or dict.fromkeys(map(str, row["cited_doc_ids"]), [])
        for doc, rationales in sources.items():
            labels = {LABEL_MAP[r["label"]] for r in rationales}
            if len(labels) <= 1:
                yield row["claim"], passage(row["claim"], corpus[int(doc)])[0], next(iter(labels), "insufficient")


def split_training(source, heldout):
    blocked_docs = set().union(*(source_ids(row) for row in heldout))
    blocked_texts = {norm(row["claim"]) for row in heldout}
    available = [row for row in source if not blocked_docs & source_ids(row) and norm(row["claim"]) not in blocked_texts]
    # Components link claims sharing a document or normalized claim text.
    parent = {}
    def root(key):
        parent.setdefault(key, key)
        while key != parent[key]:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key
    for row in available:
        claim = ("claim", norm(row["claim"]))
        for doc in source_ids(row):
            parent[root(("doc", doc))] = root(claim)
    groups = defaultdict(list)
    for row in available:
        groups[root(("claim", norm(row["claim"])))].append(row)
    ordered = sorted(groups.values(), key=lambda group: order(min(row["id"] for row in group)))
    train, calibration = [], []
    for group in ordered:
        (calibration if len(calibration) < CALIBRATION else train).extend(group)
    if len(calibration) < CALIBRATION or set().union(*(source_ids(r) for r in train)) & set().union(
        *(source_ids(r) for r in calibration)
    ):
        raise ValueError("Calibration split is too small or shares documents")
    return train, calibration


def features(vectorizer, pairs):
    q, p = (vectorizer.transform([row[i] for row in pairs]) for i in (0, 1))
    interaction = []
    for claim, text, *_ in pairs:
        a, b = words(claim), words(text)
        nc, nt = set(NUMBERS.findall(claim)), set(NUMBERS.findall(text))
        interaction.append((
            len(a & b) / max(len(a), 1), len(a & b) / max(len(a | b), 1),
            float(bool(NEGATIONS.search(claim)) != bool(NEGATIONS.search(text))),
            float(bool(nc and nt)), float(bool(nc & nt)), float(bool(nc - nt)),
        ))
    return hstack([q, p, q.multiply(p), abs(q - p), csr_matrix(interaction)], format="csr")


def support_at(scores, targets, classes, threshold):
    support_idx = list(classes).index("supported")
    accepted = (scores.argmax(axis=1) == support_idx) & (scores[:, support_idx] >= threshold)
    total = int(accepted.sum())
    correct = int((accepted & (np.asarray(targets) == "supported")).sum())
    return {
        "threshold": threshold, "accepted": total, "correct": correct, "false_support": total - correct,
        "precision": correct / total if total else None, "coverage": total / len(targets),
    }


def choose_cutoff(scores, targets, classes):
    checks = [support_at(scores, targets, classes, step / 100) for step in range(50, 100)]
    feasible = [row for row in checks if row["accepted"] >= MIN_ACCEPTED]
    valid = [row for row in feasible if row["precision"] >= 0.95]
    selected = max(valid, key=lambda r: (r["accepted"], r["threshold"]), default=None)
    best = max(feasible, key=lambda r: (r["precision"], r["accepted"]), default=None)
    return selected, best


def make_index(corpus, *, min_df=2):
    ids = sorted(corpus)
    cv = CountVectorizer(lowercase=True, stop_words="english", min_df=min_df)
    counts = cv.fit_transform([" ".join(corpus[i]) for i in ids]).tocsr()
    freq = np.asarray(counts.getnnz(axis=0))
    idf = np.log1p((len(ids) - freq + 0.5) / (freq + 0.5))
    lengths = np.asarray(counts.sum(axis=1)).ravel()
    bm = counts.astype(float)
    bm.data /= bm.data + np.repeat(1.2 * (0.25 + 0.75 * lengths / lengths.mean()), np.diff(counts.indptr))
    bm.data *= 2.2 * idf[bm.indices]
    graph = []
    for i in range(len(ids)):
        start, end = counts.indptr[i:i+2]
        selections = sorted(zip(counts.indices[start:end], counts.data[start:end]),
                            key=lambda a: (-idf[a[0]] * math.log1p(a[1]), a[0]))
        graph.append([term for term, _ in selections if 5 <= freq[term] <= len(ids) * .10][:20])
    postings = defaultdict(list)
    for i, terms in enumerate(graph):
        for link in terms:
            postings[link].append(i)
    return ids, cv, bm, graph, postings, idf


def shuffled_index(index):
    """Randomize bipartite edges while preserving every term and paper degree."""
    ids, cv, bm, graph, postings, idf = index
    sets = [set(row) for row in graph]
    edge_list = [(i, term) for i, row in enumerate(graph) for term in row]
    rng = random.Random(SEED + ":degree-control")
    successful = 0
    for _ in range(5 * len(edge_list)):
        a, b = rng.randrange(len(edge_list)), rng.randrange(len(edge_list))
        left, first = edge_list[a]
        right, second = edge_list[b]
        if left == right or first == second or first in sets[right] or second in sets[left]:
            continue
        sets[left].remove(first)
        sets[left].add(second)
        sets[right].remove(second)
        sets[right].add(first)
        edge_list[a], edge_list[b] = (left, second), (right, first)
        successful += 1
    new_graph = [sorted(row) for row in sets]
    new_postings = defaultdict(list)
    for i, terms in enumerate(new_graph):
        for term in terms:
            new_postings[term].append(i)
    if [len(r) for r in graph] != [len(r) for r in new_graph] or {
        term: len(rows) for term, rows in postings.items()
    } != {term: len(rows) for term, rows in new_postings.items()}:
        raise ValueError("Shuffle changed the degrees")
    return (ids, cv, bm, new_graph, new_postings, idf), successful


def candidates(question, index):
    ids, cv, bm, graph, postings, idf = index
    q = cv.transform([question])
    lexical = (bm @ q.T).toarray().ravel()
    top = np.argsort(-lexical, kind="stable")[:CANDIDATES].tolist()
    bridges = Counter(term for i in top[:SEEDS] for term in graph[i] if lexical[i] > 0)
    strength = Counter()
    for term, count in bridges.most_common(100):
        if count >= 2:
            for i in postings[term]:
                strength[i] += idf[term] * math.log1p(count) / math.sqrt(len(postings[term]))
    seed = set(top[:SEEDS])
    extension = sorted((i for i in strength if i not in seed), key=lambda i: (-strength[i], -lexical[i], ids[i]))
    joint = list(dict.fromkeys(top[:SEEDS] + extension[:SEEDS] + top))[:CANDIDATES]
    den = max(float(lexical[top[0]]), 1e-10)
    gmax = max(strength.values(), default=1.0)
    graph_score = {i: 0.7 * lexical[i] / den + 0.3 * strength[i] / gmax for i in joint}
    return top, joint, {i: lexical[i] / den for i in top}, graph_score


def hit_rates(items, ids, gold):
    seen = {ids[i] for i in items}
    return {
        "hit": int(bool(seen & gold)), "recall": len(seen & gold) / len(gold),
        "matched": len(seen & gold),
    }


def means(rows):
    return {arm: {key: float(np.mean([row[arm][key] for row in rows])) for key in next(iter(rows))[arm]}
            for arm in next(iter(rows))}


def run(archive, previous, output):
    anchor = json.loads(previous.read_bytes())
    raw_sha = sha256(archive.read_bytes()).hexdigest()
    if raw_sha != anchor["source_sha256"]:
        raise ValueError("Input differs from the previous released SciFact snapshot")
    corpus, source, heldout = extract_source(archive)
    train, calibration = split_training(source, heldout)
    fit, tune, judged = [list(samples(split, corpus)) for split in (train, calibration, heldout)]
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=2)
    vectorizer.fit([value for q,p,_ in fit for value in (q,p)])
    model = LogisticRegression(max_iter=600, class_weight="balanced").fit(
        features(vectorizer, fit), [r[2] for r in fit])
    tune_scores = model.predict_proba(features(vectorizer, tune))
    tune_targets = [r[2] for r in tune]
    chosen, best = choose_cutoff(tune_scores, tune_targets, model.classes_)
    test_scores = model.predict_proba(features(vectorizer, judged))
    test_targets = [r[2] for r in judged]
    test_predicted = model.classes_[test_scores.argmax(axis=1)]
    judged_result = {
        "macro_f1": classification_report(test_targets, test_predicted, labels=LABELS, output_dict=True,
                                         zero_division=0)["macro avg"]["f1-score"],
        "preset_0.85": support_at(test_scores, test_targets, model.classes_, .85),
        "calibration_operating_point": chosen,
        "best_calibration_precision_at_required_count": best,
        "test_at_calibrated_point": support_at(test_scores, test_targets, model.classes_,
                                             chosen["threshold"]) if chosen else None,
    }
    index = make_index(corpus)
    shuffled, swaps = shuffled_index(index)
    doc_ids = index[0]
    queries = [row for row in heldout if row["evidence"]]
    by_label = {lab: sorted((r for r in queries if any(LABEL_MAP[e["label"]] == lab
                                for es in r["evidence"].values() for e in es)), key=lambda r: order(r["id"]))
                for lab in ("supported", "contradicted")}
    primary = {row["id"] for lab in by_label for row in by_label[lab][:60]}
    if len(primary) != 120:
        raise ValueError("Primary set is not the expected 120 claims")
    per_case = {}
    insuff = list(model.classes_).index("insufficient")
    for row in queries:
        question = row["claim"]
        gold = set(map(int, row["evidence"]))
        lexical, expanded, lex_scores, graph_scores = candidates(question, index)
        _, shuffled_pool, _, shuffled_scores = candidates(question, shuffled)
        joined = sorted(set(lexical) | set(expanded))
        pairs = [(question, passage(question, corpus[doc_ids[i]])[0]) for i in joined]
        scores = model.predict_proba(features(vectorizer, pairs))
        relevant = dict(zip(joined, 1 - scores[:, insuff]))
        graph_ranked = sorted(expanded, key=lambda i: (-graph_scores[i], doc_ids[i]))
        reranked = {
            label: sorted(pool, key=lambda i: (-0.75 * priors[i] - 0.25 * relevant[i], doc_ids[i]))[:BUDGET]
            for label,pool,priors in (("bm25_verifier", lexical, lex_scores), ("graph_verifier", expanded, graph_scores))
        }
        shuffled_ranked = sorted(shuffled_pool, key=lambda i: (-shuffled_scores[i], doc_ids[i]))
        shortlist = {"bm25": lexical[:BUDGET], "graph": graph_ranked[:BUDGET],
                     "shuffled_graph": shuffled_ranked[:BUDGET], **reranked}
        if not all(len(set(items)) == BUDGET for items in shortlist.values()):
            raise ValueError("Evidence budget changed")
        per_case[str(row["id"])] = {arm: hit_rates(items, doc_ids, gold) for arm,items in shortlist.items()}
        per_case[str(row["id"])]["bm25_pool"] = hit_rates(lexical, doc_ids, gold)
        per_case[str(row["id"])]["graph_pool"] = hit_rates(expanded, doc_ids, gold)
    primary_rows = [per_case[str(i)] for i in sorted(primary)]
    pairs = {}
    for method, baseline in (("graph", "bm25"), ("graph", "shuffled_graph"), ("graph_verifier", "graph")):
        differences = np.array([row[method]["recall"] - row[baseline]["recall"] for row in primary_rows])
        draws = np.random.default_rng(20261202).choice(differences, (999, len(differences))).mean(axis=1)
        pairs[f"{method}_minus_{baseline}"] = {
            "mean_difference": float(differences.mean()), "bootstrap_95": np.quantile(draws, [.025,.975]).tolist(),
            "wins": int(np.sum(differences > 0)), "losses": int(np.sum(differences < 0)),
            "ties": int(np.sum(differences == 0)),
        }
    result = {
        "source_sha256": raw_sha, "candidate_index_documents": len(doc_ids),
        "budgets": {"graph_seeds": SEEDS, "candidate_pool": CANDIDATES, "final_shortlist": BUDGET},
        "verifier": {"training_pairs": len(fit), "calibration_pairs": len(tune), "heldout_pairs": len(judged),
                     "calibration_claims": len(calibration), **judged_result},
        "primary_120": means(primary_rows), "primary_paired_recall": pairs,
        "primary_by_label": {lab: means([per_case[str(row["id"])] for row in cases[:60]])
                             for lab, cases in by_label.items()},
        "degree_preserving_graph_swaps": swaps,
        "all_evidence_labelled": {"claims": len(queries), "result": means(list(per_case.values()))},
        "primary_ids": sorted(primary), "per_claim_retrieval": per_case,
        "scope": "Open retrieval within the released SciFact corpus. Only annotated evidence IDs receive recall credit. Other documents are unjudged. Exact document and claim isolation; research-family overlap unverified.",
    }
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("verifier","primary_120","all_evidence_labelled")}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "previous", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    run(args.archive, args.previous, args.output)
