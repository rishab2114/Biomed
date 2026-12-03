"""Run equal-budget retrieval on 100 frozen NFCorpus test queries."""

import argparse
from collections import Counter, defaultdict
import csv
from hashlib import md5, sha256
import io
import json
import math
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

from biomed.engine import _tokens
from research.run_contextual_graph import Encoder, MODEL, QUERY_PREFIX, rank
from research.run_phase2_retrieval import bm25


SOURCE = "https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/nfcorpus.zip"
PUBLISHED_MD5 = "a89dba18a62ef92f7d323ec890a0d38d"
SEED = "biomed-screen-20261202"
ROLES = {
    "reports_a_population": "A study describes the participant group and how its population was selected.",
    "compares_an_exposure": "A study compares a defined nutrition or lifestyle exposure against another group.",
    "evaluates_an_intervention": "A controlled study reports a defined intervention and a control or comparison group.",
    "reports_an_outcome": "A study measures a specified health outcome and gives the observed result.",
    "quantifies_uncertainty": "A study quantifies uncertainty, bias, or variability in its estimate.",
    "synthesizes_prior_results": "A systematic review or meta-analysis summarizes findings of prior primary studies.",
}


def ndcg_at(rankings, judgments, budget):
    def dcg(grades):
        return sum((2 ** grade - 1) / math.log2(index + 2) for index, grade in enumerate(grades))
    ideal = dcg(sorted(judgments.values(), reverse=True)[:budget])
    return dcg([judgments.get(doc, 0) for doc in rankings[:budget]]) / ideal


def metrics(picks, judgments):
    return {
        "ndcg_at_8": ndcg_at(picks, judgments, 8),
        "recall_at_8": len(set(picks) & set(judgments)) / len(judgments),
        "hit_at_8": float(bool(set(picks) & set(judgments))),
    }


def benchmark(dataset, checkpoint, output):
    raw = dataset.read_bytes()
    if md5(raw).hexdigest() != PUBLISHED_MD5:
        raise ValueError("NFCorpus bytes differ from the released BEIR archive")
    with ZipFile(dataset) as archive:
        docs = {
            row["_id"]: f"{row['title']} {row['text']}".strip()
            for line in archive.read("nfcorpus/corpus.jsonl").splitlines()
            if (row := json.loads(line))
        }
        queries = {row["_id"]: row["text"] for line in archive.read("nfcorpus/queries.jsonl").splitlines()
                   if (row := json.loads(line))}
        labels = defaultdict(dict)
        with archive.open("nfcorpus/qrels/test.tsv") as file:
            for qid, doc, grade in list(csv.reader(io.TextIOWrapper(file), delimiter="\t"))[1:]:
                if int(grade) > 0:
                    labels[qid][doc] = int(grade)
    ids = sorted(labels, key=lambda qid: sha256(f"{SEED}:{qid}".encode()).hexdigest())[:100]
    if any(not docs.keys() >= labels[qid].keys() for qid in ids):
        raise ValueError("The reference includes a missing document")
    print(f"Encoding {len(docs)} frozen abstract records and {len(ids)} test queries.", flush=True)
    model = Encoder(checkpoint)
    names = list(docs)
    document_vectors = model.encode(list(docs.values()))
    query_vectors = model.encode([QUERY_PREFIX + queries[qid] for qid in ids])
    description_vectors = model.encode(list(ROLES.values()))
    dense_scores = query_vectors @ document_vectors.T
    affinities = document_vectors @ description_vectors.T
    query_roles = query_vectors @ description_vectors.T

    # Automatic paper-to-role candidates are distinct from the graph's reviewed passage edges.
    # A hard cap stops common roles from connecting almost every paper.
    role_links = []
    for col in range(len(ROLES)):
        ranked = sorted(range(len(names)), key=lambda i: (-float(affinities[i, col]), names[i]))
        role_links.append(ranked[:80])
    doc_tokens = {doc: Counter(_tokens(text)) for doc, text in docs.items()}
    frequency = Counter(term for counts in doc_tokens.values() for term in counts)
    avg_len = mean(counts.total() for counts in doc_tokens.values())
    results = {}
    for row, qid in enumerate(ids):
        dense = dict(zip(names, dense_scores[row]))
        semantic = rank(dense, 8)
        chosen_roles = sorted(range(len(ROLES)), key=lambda r: (-float(query_roles[row, r]), r))[:2]
        # The graph can rerank the semantic shortlist by two complementary role paths.
        neighborhood = set(rank(dense, 100))
        additions = {}
        for role in chosen_roles:
            for idx in role_links[role]:
                name = names[idx]
                if name in neighborhood and name not in semantic[:6]:
                    score = 0.75 * dense[name] + 0.25 * affinities[idx, role]
                    additions[name] = max(score, additions.get(name, 0.0))
        picks = {
            "bm25": rank(bm25(queries[qid], doc_tokens, frequency, avg_len), 8),
            "semantic": semantic,
            "semantic_role_graph": list(dict.fromkeys(semantic[:6] + rank(additions, 2) + semantic))[:8],
        }
        results[qid] = {arm: metrics(ranked, labels[qid]) for arm, ranked in picks.items()}
    means = {arm: {key: mean(row[arm][key] for row in results.values()) for key in row_metrics}
             for arm, row_metrics in next(iter(results.values())).items()}
    output.write_text(json.dumps({
        "source": SOURCE, "source_sha256": sha256(raw).hexdigest(), "split": "BEIR NFCorpus test",
        "sampling": SEED, "model": MODEL, "query_count": len(ids), "document_count": len(docs),
        "budget": 8, "scores": means, "query_metrics": results,
        "scope": "External general-biomedical retrieval check using author-provided link-derived judgments.",
    }, indent=2) + "\n")
    print(json.dumps(means, indent=2), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dataset", type=Path)
    cli.add_argument("--model", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    benchmark(args.dataset, args.model, args.output)
