"""Independently reconcile the corpus, graph exports, and citation rankings."""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
import json
import math
from pathlib import Path

import numpy as np

from research.build_fulltext_corpus import paper_key
from research.run_fulltext_graph_audit import load_index


def audit(args):
    entries, records, outer, inner, by_paper = load_index(args.cache, args.manifest)
    graph = json.loads((args.output / "fulltext_graph_inventory.json").read_text())
    evaluation = json.loads((args.output / "fulltext_graph_benchmark.json").read_text())
    prior = json.loads(args.prior_receipt.read_text())
    paper_ids = {entry["pmcid"] for entry in entries}
    assert len(entries) == len(paper_ids) == 10_000
    assert {path.stem for path in args.xml_dir.glob("PMC*.xml")} == paper_ids
    for field in ("pmcid", "pmid", "doi", "title"):
        keys = [paper_key(row[field]) if field == "title" else row[field] for row in entries if row[field]]
        assert len(set(keys)) == len(keys), field
    for paper in entries:
        path = args.xml_dir / f"{paper['pmcid']}.xml"
        assert sha256(path.read_bytes()).hexdigest() == paper["xml_sha256"], path.name
    corpus_by_id = {row["pmcid"]: row["xml_sha256"] for row in entries}
    assert {key: corpus_by_id[key] for key in prior["xml_sha256"]} == prior["xml_sha256"]

    export = [json.loads(line) for line in (args.output / "fulltext_graph_nodes.jsonl").read_text().splitlines()]
    assert export == [{k: v for k, v in row.items() if k not in {"document", "exact_query_matches"}} for row in records]
    for row in export:
        assert row["sections"].keys() == row["passages"].keys() == {node["role"] for node in row["representatives"]}
        assert len({node["locator"] for node in row["representatives"]}) == len(row["representatives"])
        assert all(row["passages"][role] >= count >= 1 for role, count in row["sections"].items())
    section_counts, passage_counts = Counter(), Counter()
    for row in export:
        section_counts.update(row["sections"])
        passage_counts.update(row["passages"])
    assert dict(section_counts) == graph["containment"]["paper_to_section"]
    assert dict(passage_counts) == graph["containment"]["section_to_passage"]
    containment = sum(section_counts.values()) + sum(passage_counts.values())
    assert containment == graph["containment"]["total"]
    assert containment + len(entries) == graph["nodes"]["total"]

    with np.load(args.output / "fulltext_graph_edges.npz") as edges:
        outer_edges = edges["outer_neighbors"]
        directed = {(i, int(j)) for i, row in enumerate(outer_edges) for j in row}
        assert len(directed) == graph["outer"]["directed_arcs"] == 50_000
        assert not any(i == j or not 0 <= j < len(entries) for i, j in directed)
        union = {tuple(sorted(pair)) for pair in directed}
        assert len(union) == graph["outer"]["undirected_unique_pairs"]
        group_counts = Counter(" / ".join(sorted((entries[a]["acquisition_group"], entries[b]["acquisition_group"])))
                               for a, b in union)
        assert dict(group_counts) == graph["outer"]["by_acquisition_group_pair"]
        mutual = sum((b, a) in directed for a, b in directed) // 2
        assert mutual == graph["outer"]["mutual_pairs"]
        assert np.allclose(np.sum(outer[:, None, :] * outer[outer_edges], axis=2), edges["outer_cosine"], atol=1e-5)
        sample = np.random.default_rng(106).choice(len(entries), size=128, replace=False)
        for i in sample:
            similarities = outer @ outer[i]
            similarities[i] = -np.inf
            chosen = outer_edges[i]
            expected = np.sort(similarities)[-len(chosen):]
            assert np.allclose(np.sort(similarities[chosen]), expected, atol=1e-5)

        checked_candidates = {}
        retained_links = {}
        inventories = (("within", "inner", (edge for indices in by_paper for edge in combinations(indices, 2))),
                       ("cross", "bridges", (edge for a, b in union for edge in product(by_paper[a], by_paper[b]))))
        for name, inventory, possible in inventories:
            retained = [tuple(row) for row in edges[f"{name}_pairs"].tolist()]
            assert len(retained) == len(set(retained))
            scores = edges[f"{name}_cosine"]
            retained_scores = dict(zip(retained, scores, strict=True))
            candidate_count, above, boundary_cases = 0, Counter(), Counter()
            for a, b in possible:
                a, b = sorted((int(a), int(b)))
                score = float(inner[a] @ inner[b])
                for boundary in (.55, .65, .75):
                    if score >= boundary + 1e-6:
                        above[str(boundary)] += 1
                    elif score >= boundary - 1e-6:
                        boundary_cases[str(boundary)] += 1
                if score >= .55 + 1e-6:
                    assert (a, b) in retained_scores
                if (a, b) in retained_scores:
                    assert score >= .55 - 1e-6 and abs(score - retained_scores.pop((a, b))) < 1e-5
                candidate_count += 1
            assert not retained_scores
            assert candidate_count == graph[inventory]["compared"]
            for boundary in (.55, .65, .75):
                recorded = graph[inventory]["by_threshold"][str(boundary)]
                assert recorded == np.count_nonzero(scores >= boundary)
                assert above[str(boundary)] <= recorded <= above[str(boundary)] + boundary_cases[str(boundary)]
            checked_candidates[name] = candidate_count
            retained_links[name] = len(retained)
        assert containment + len(union) + sum(retained_links.values()) == graph["total_undirected_semantic_and_containment"]
        owners = np.repeat(np.arange(len(entries)), [len(indices) for indices in by_paper])
        assert len({tuple(pair) for pair in owners[edges["cross_pairs"]]}) == graph["bridges"]["paper_pairs_with_at_least_one_bridge"]
        permuted = np.random.default_rng(117).permutation(len(entries))
        possible = (edge for a, b in union for edge in product(by_paper[permuted[a]], by_paper[permuted[b]]))
        null_count, null_hits, null_boundary = 0, Counter(), Counter()
        for a, b in possible:
            score = float(inner[a] @ inner[b])
            null_count += 1
            for boundary in (.55, .65, .75):
                if score >= boundary + 1e-6:
                    null_hits[str(boundary)] += 1
                elif score >= boundary - 1e-6:
                    null_boundary[str(boundary)] += 1
        assert null_count == graph["bridges"]["permuted_compared"]
        for boundary, hits in graph["bridges"]["permuted_by_threshold"].items():
            assert null_hits[boundary] <= hits <= null_hits[boundary] + null_boundary[boundary]
        checked_candidates["permuted_cross"] = null_count

    primary = [row for row in evaluation["rows"] if not row["other_exact_matches"]]
    assert len(primary) == evaluation["primary_clean_queries"]
    assert len(evaluation["rows"]) == len(prior["rows"]) == 137
    assert [row["query_sha256"] for row in evaluation["rows"]] == [row["query_sha256"] for row in prior["rows"]]
    checked_rankings = 0
    for row, baseline in zip(evaluation["rows"], prior["rows"], strict=True):
        assert all(row[key] == baseline[key] for key in ("source", "gold", "locator"))
        for arm, top in row["top20"].items():
            assert len(top) == len(set(top)) == 20 and set(top) <= paper_ids and row["source"] not in top
            assert row["source"] not in row["other_exact_matches"]
            assert row["ranks"][arm] == (top.index(row["gold"]) + 1 if row["gold"] in top else 0)
            checked_rankings += 1
        assert set(row["top20"]["outer_only"]) == set(row["top20"]["outer_plus_passages"])
        for arm in ("dense_plus_passages", "methods_only", "results_only", "discussion_only"):
            assert set(row["top20"]["dense_abstract"]) == set(row["top20"][arm])
    for arm, aggregate in evaluation["metrics"].items():
        ranks = [row["ranks"][arm] for row in primary]
        for cutoff in (5, 10, 20):
            assert math.isclose(sum(0 < rank <= cutoff for rank in ranks) / len(primary), aggregate[f"hit@{cutoff}"])
        assert math.isclose(sum(1 / rank for rank in ranks if rank) / len(primary), aggregate["mrr@20"])
    control = evaluation["fixed_settings_145"]
    original = set(prior["xml_sha256"])
    assert control["papers"] == len(original)
    assert [row["query_sha256"] for row in control["rows"]] == [row["query_sha256"] for row in evaluation["rows"]]
    primary_ids = {row["query_sha256"] for row in primary}
    valid_control = [row for row in control["rows"] if row["query_sha256"] in primary_ids]
    for row in control["rows"]:
        for arm, top in row["top20"].items():
            assert len(top) == len(set(top)) == 20 and set(top) <= original and row["source"] not in top
            assert row["ranks"][arm] == (top.index(row["gold"]) + 1 if row["gold"] in top else 0)
            checked_rankings += 1
    for arm, values in control["size_effects"].items():
        for cutoff in (10, 20):
            key = f"hit@{cutoff}"
            ranks = [row["ranks"][arm] for row in valid_control]
            rate = sum(0 < rank <= cutoff for rank in ranks) / len(ranks)
            assert math.isclose(rate, control["metrics"][arm][key])
            assert math.isclose(evaluation["metrics"][arm][key] - rate, values[key]["difference_large_minus_small"], abs_tol=1e-12)
    return {"xml_checksums": len(entries), "paper_identity_fields": 4, "prior_sources_preserved": len(prior["xml_sha256"]),
            "structural_edges_reconciled": containment, "outer_arc_scores_reconciled": len(directed),
            "exact_top_five_papers_spot_checked": len(sample), "semantic_candidate_scores_recomputed": checked_candidates,
            "shortlists_and_target_ranks_recomputed": checked_rankings, "benchmark_clean_queries": len(primary)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--xml-dir", type=Path, required=True)
    parser.add_argument("--prior-receipt", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = json.dumps(audit(args), indent=2) + "\n"
    (args.output / "fulltext_graph_verification.json").write_text(result)
    print(result)


if __name__ == "__main__":
    main()
