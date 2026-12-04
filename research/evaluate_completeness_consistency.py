"""Recompute two reliability views from committed receipts: complete evidence sets and consistency across variants.

Complete sets (motivated by MExAS, arXiv 2611.41869): retrieving one relevant document does not show that a
method retrieved all of them. For each query with known evidence, report the share where the method found
at least one judged document ("any") and the share where it found every judged document ("complete").

Consistency across variants (motivated by ThinkingBox, arXiv 2608.19741, which reports pass^k over repeated
runs): BioMed's ranking is deterministic, so repeated runs of the same question cannot differ. The useful
analogue is several differently worded questions about the same source paper. pass^all counts papers where
every question about the paper found its exact anchor in the top 10.

Uses only the standard library and the files listed in MANIFEST.sha256. No retrieval is rerun.
"""

import argparse
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECEIPTS = ROOT / "benchmarks" / "receipts"
OUTPUT = ROOT / "benchmarks" / "aggregate" / "completeness_consistency.json"


def load(name):
    with gzip.open(RECEIPTS / f"{name}.json.gz", "rt", encoding="utf-8") as handle:
        return json.load(handle)


def summarize(recalls, judged):
    """recalls and judged are dicts keyed by query ID. Recall must be matched / judged."""
    def block(ids):
        n = len(ids)
        return {
            "queries": n,
            "any_found": sum(recalls[i] > 0 for i in ids) / n,
            "complete_set": sum(recalls[i] >= 1 - 1e-9 for i in ids) / n,
            "macro_recall": sum(recalls[i] for i in ids) / n,
        }

    ids = sorted(recalls)
    multi = [i for i in ids if judged[i] >= 2]
    return {"all_queries": block(ids), "queries_with_2_or_more_judged": block(multi) if multi else None}


def sign_test(wins, losses):
    """Exact two-sided binomial sign test on discordant queries."""
    n, k = wins + losses, min(wins, losses)
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def paired_complete(first, second, judged, minimum_judged=2):
    """Discordant queries where only one method recovered every judged document."""
    ids = [i for i in first if judged[i] >= minimum_judged]
    wins = sum(first[i] >= 1 - 1e-9 > second[i] for i in ids)
    losses = sum(second[i] >= 1 - 1e-9 > first[i] for i in ids)
    return {"queries": len(ids), "first_only_complete": wins, "second_only_complete": losses,
            "sign_test_p": sign_test(wins, losses)}


def scifact_hybrid():
    receipt = load("scifact_hybrid_retrieval")
    judged = defaultdict(int)
    for row in receipt["evidence_ranks"]:
        judged[row["claim_id"]] += 1
    out = {}
    for arm in ("bm25", "dense", "hybrid", "hybrid_plus_hyde"):
        for k in (20, 100):
            recalls = {row["id"]: row["arms"][arm][f"recall@{k}"] for row in receipt["by_claim"]}
            out[f"{arm}@{k}"] = summarize(recalls, judged)
    return {"source": "benchmarks/receipts/scifact_hybrid_retrieval.json.gz", "judged_pairs": sum(judged.values()),
            "arms": out}


def scifact_open_graph():
    judged = defaultdict(int)
    for row in load("scifact_hybrid_retrieval")["evidence_ranks"]:
        judged[row["claim_id"]] += 1
    receipt = load("scifact_open_external_round")
    out, by_arm = {}, {}
    for arm in ("bm25", "graph", "shuffled_graph"):
        recalls = {}
        for row in receipt["by_claim"]:
            method = row["methods"][arm]
            if abs(method["recall"] * judged[row["id"]] - method["matched"]) > 1e-6:
                raise ValueError(f"SciFact-Open claim {row['id']} recall disagrees with the judged count")
            recalls[row["id"]] = method["recall"]
        by_arm[arm] = recalls
        out[f"{arm}@{receipt['budgets']['final']}"] = summarize(recalls, judged)
    paired = {f"graph_vs_{other}": paired_complete(by_arm["graph"], by_arm[other], judged)
              for other in ("bm25", "shuffled_graph")}
    return {"source": "benchmarks/receipts/scifact_open_external_round.json.gz",
            "judged_counts_from": "benchmarks/receipts/scifact_hybrid_retrieval.json.gz", "arms": out,
            "paired_complete_set_2_or_more_judged": paired}


def nfcorpus():
    receipt = load("nfcorpus_holdout_results")
    judged = {row["id"]: row["judgment_count"] for row in receipt["by_claim"]}
    out = {}
    for arm in ("bm25", "dense", "hybrid"):
        for k in (20, 100):
            recalls = {row["id"]: row["arms"][arm][f"recall@{k}"] for row in receipt["by_claim"]}
            out[f"{arm}@{k}"] = summarize(recalls, judged)
    return {"source": "benchmarks/receipts/nfcorpus_holdout_results.json.gz", "arms": out}


def litsearch():
    receipt = load("litsearch_confirmation")
    judged = {row["id"]: row["judged"] for row in receipt["by_query"]}
    out, by_arm = {}, {}
    for arm in ("dense", "hybrid", "graph", "shuffled"):
        for k in (20, 100):
            recalls = {row["id"]: row["arms"][arm][f"recall@{k}"] for row in receipt["by_query"]}
            by_arm[f"{arm}@{k}"] = recalls
            out[f"{arm}@{k}"] = summarize(recalls, judged)
    paired = {f"graph_vs_{other}@{k}": paired_complete(by_arm[f"graph@{k}"], by_arm[f"{other}@{k}"], judged)
              for other in ("dense", "hybrid", "shuffled") for k in (20, 100)}
    return {"source": "benchmarks/receipts/litsearch_confirmation.json.gz", "arms": out,
            "paired_complete_set_2_or_more_judged": paired}


def variant_consistency():
    receipt = json.loads((ROOT / "benchmarks" / "results.json").read_text(encoding="utf-8"))
    papers = defaultdict(list)
    for row in receipt["rows"]:
        papers[row["gold_paper"]].append(row)
    out = {}
    for arm in ("hybrid", "nested", "rewired", "all_passage_search"):
        per_paper = []
        for rows in papers.values():
            hits = [row["arms"][arm]["rank"] is not None and row["arms"][arm]["rank"] <= 10 for row in rows]
            per_paper.append((all(hits), any(hits), sum(hits) / len(hits)))
        question_hits = sum(
            row["arms"][arm]["rank"] is not None and row["arms"][arm]["rank"] <= 10
            for rows in papers.values() for row in rows
        )
        out[arm] = {
            "papers": len(per_paper),
            "questions": sum(len(rows) for rows in papers.values()),
            "question_hit_at_10": question_hits / sum(len(rows) for rows in papers.values()),
            "papers_any_question_hit": sum(p[1] for p in per_paper) / len(per_paper),
            "papers_all_questions_hit_pass_all": sum(p[0] for p in per_paper) / len(per_paper),
            "mean_within_paper_hit_rate": sum(p[2] for p in per_paper) / len(per_paper),
        }
    sizes = sorted(len(rows) for rows in papers.values())
    return {"source": "benchmarks/results.json", "questions_per_paper": sizes,
            "note": "Variants mix one paraphrase with masked-result questions about other sentences of the same paper.",
            "arms": out}


def rounded(value):
    """Round floats so the output is identical across Python versions (3.12 changed float sum())."""
    if isinstance(value, float):
        return round(value, 10)
    if isinstance(value, dict):
        return {key: rounded(item) for key, item in value.items()}
    if isinstance(value, list):
        return [rounded(item) for item in value]
    return value


def build():
    return rounded({
        "description": __doc__.strip().splitlines()[0],
        "complete_evidence_sets": {
            "scifact_open_hybrid_retrieval": scifact_hybrid(),
            "scifact_open_graph_round": scifact_open_graph(),
            "nfcorpus_holdout": nfcorpus(),
            "litsearch": litsearch(),
        },
        "consistency_across_question_variants": variant_consistency(),
    })


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--output", type=Path, default=OUTPUT)
    cli.add_argument("--check", action="store_true", help="Fail if the committed output differs from a fresh computation")
    args = cli.parse_args()
    text = json.dumps(build(), indent=2, sort_keys=True) + "\n"
    if args.check:
        if args.output.read_text(encoding="utf-8") != text:
            raise SystemExit(f"{args.output} differs from the receipts; rerun without --check")
        print(f"{args.output.relative_to(ROOT)} matches the receipts")
        return
    args.output.write_text(text, encoding="utf-8")
    print(f"Wrote {args.output.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
