"""Audit the complete containment graph and benchmark isolated semantic routing layers."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path

import numpy as np

from research.evaluate_open_verifier import make_index
from research.index_fulltext_graph import CHUNK, PAPER_TOKENS, PASSAGE_TOKENS, ROLES, manifest_rows
from research.run_contextual_graph import Encoder, MODEL, MODEL_HASHES, QUERY_PREFIX
from research.run_section_citation_benchmark import BUDGET, ROUTES, SEEDS, scores_from_rank


NEIGHBORS = 5
THRESHOLDS = (.55, .65, .75)


def load_index(cache, manifest):
    entries = manifest_rows(manifest)
    digest = sha256(manifest.read_bytes()).hexdigest()
    records, outer, inner = [], [], []
    for number in range((len(entries) + CHUNK - 1) // CHUNK):
        with np.load(cache / f"block-{number:03d}.npz") as block:
            if block["manifest"].item() != digest or block["model_hashes"].tolist() != list(MODEL_HASHES.values()):
                raise ValueError(f"Stale index block {number}")
            records.extend(json.loads(block["records"].item()))
            outer.append(block["outer"])
            inner.append(block["inner"])
    if [row["id"] for row in records] != [entry["pmcid"] for entry in entries]:
        raise ValueError("Index and manifest identities differ")
    outer, inner = np.concatenate(outer), np.concatenate(inner)
    counts = [len(row["representatives"]) for row in records]
    if outer.shape != (len(records), 384) or inner.shape != (sum(counts), 384):
        raise ValueError("Invalid embedding array shape")
    for array in (outer, inner):
        if not np.allclose(np.linalg.norm(array, axis=1), 1, atol=1e-4):
            raise ValueError("Embeddings are non-finite or non-unit")
    begins = np.cumsum([0, *counts])
    by_paper = [np.arange(begins[i], begins[i + 1]) for i in range(len(counts))]
    return entries, records, outer, inner, by_paper


def neighbor_graph(vectors, width=NEIGHBORS):
    if not 1 <= width < len(vectors):
        raise ValueError("Invalid neighbor width")
    neighbors = np.empty((len(vectors), width), dtype=np.int32)
    scores = np.empty_like(neighbors, dtype=np.float32)
    for start in range(0, len(vectors), 160):
        matrix = vectors[start:start + 160] @ vectors.T
        rows = np.arange(len(matrix))
        matrix[rows, rows + start] = -np.inf
        top = np.argpartition(matrix, -width, axis=1)[:, -width:]
        for i, values in enumerate(matrix):
            boundary = values[top[i]].min()
            higher = np.flatnonzero(values > boundary)
            ties = np.flatnonzero(values == boundary)[:width - len(higher)]
            candidates = np.concatenate((higher, ties))
            order = candidates[np.lexsort((candidates, -values[candidates]))]
            neighbors[start + i], scores[start + i] = order, values[order]
    return neighbors, scores


def largest_component(count, pairs):
    parent = list(range(count))
    size = [1] * count

    def root(item):
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    for a, b in pairs:
        a, b = root(a), root(b)
        if a != b:
            if size[a] < size[b]:
                a, b = b, a
            parent[b] = a
            size[a] += size[b]
    components = [size[i] for i in range(count) if parent[i] == i]
    return {"components": len(components), "largest_component_papers": max(components), "isolates": components.count(1)}


def compare_representatives(paper_pairs, by_paper, inner):
    pairs = np.asarray([(min(a, b), max(a, b)) for left, right in paper_pairs
                        for a, b in product(by_paper[left], by_paper[right]) if a != b], dtype=np.int32).reshape(-1, 2)
    similarity = np.empty(len(pairs), dtype=np.float32)
    for i in range(0, len(pairs), 8192):
        left, right = pairs[i:i + 8192].T
        similarity[i:i + len(left)] = np.einsum("ij,ij->i", inner[left], inner[right])
    return pairs, similarity


def graph_inventory(entries, records, neighbors, scores, inner, by_paper, out):
    count = len(records)
    directed = {(i, int(j)) for i, row in enumerate(neighbors) for j in row}
    union = sorted({(min(i, j), max(i, j)) for i, j in directed})
    mutual = [(i, j) for i, j in union if (i, j) in directed and (j, i) in directed]
    if len(directed) != count * NEIGHBORS or any(i == j for i, j in directed):
        raise ValueError("Invalid outer graph degrees or self-loop")
    sections, passages = Counter(), Counter()
    for row in records:
        sections.update(row["sections"])
        passages.update(row["passages"])
    groups = [row["acquisition_group"] for row in entries]
    roles = [slot["role"] for row in records for slot in row["representatives"]]
    inner_pairs = np.asarray([p for indices in by_paper for p in combinations(indices, 2)], dtype=np.int32).reshape(-1, 2)
    inner_scores = np.einsum("ij,ij->i", inner[inner_pairs[:, 0]], inner[inner_pairs[:, 1]])
    bridge_pairs, bridge_scores = compare_representatives(union, by_paper, inner)
    shuffled = np.random.default_rng(117).permutation(count)
    _, random_scores = compare_representatives(((shuffled[i], shuffled[j]) for i, j in union), by_paper, inner)

    def sensitivity(values):
        return {str(cutoff): int(np.count_nonzero(values >= cutoff)) for cutoff in THRESHOLDS}

    def counts_by_role(pairs, values):
        return dict(Counter("–".join(sorted((roles[i], roles[j])))
                            for i, j in pairs[values >= THRESHOLDS[0]]))

    intra, inter = inner_scores >= THRESHOLDS[0], bridge_scores >= THRESHOLDS[0]
    owners = np.repeat(np.arange(count), [len(indices) for indices in by_paper])
    backed = owners[bridge_pairs[inter]]
    bridged_papers = len(np.unique(backed[:, 0] * count + backed[:, 1]))
    np.savez_compressed(out / "fulltext_graph_edges.npz", outer_neighbors=neighbors, outer_cosine=scores,
                        within_pairs=inner_pairs[intra], within_cosine=inner_scores[intra],
                        cross_pairs=bridge_pairs[inter], cross_cosine=bridge_scores[inter])
    return {
        "nodes": {"papers": count, "sections": sum(sections.values()), "passages": sum(passages.values()),
                  "total": count + sum(sections.values()) + sum(passages.values()), "semantic_passage_sample": len(inner)},
        "containment": {"paper_to_section": dict(sections), "section_to_passage": dict(passages),
                        "total": sum(sections.values()) + sum(passages.values())},
        "outer": {"directed_arcs": len(directed), "undirected_unique_pairs": len(union), "mutual_pairs": len(mutual),
                  "cross_acquisition_group_pairs": sum(groups[i] != groups[j] for i, j in union),
                  "by_acquisition_group_pair": dict(Counter(" / ".join(sorted((groups[i], groups[j]))) for i, j in union)),
                  "union_connectivity": largest_component(count, union), "mutual_connectivity": largest_component(count, mutual)},
        "inner": {"compared": len(inner_pairs), "by_threshold": sensitivity(inner_scores),
                  "by_section_pair": counts_by_role(inner_pairs, inner_scores)},
        "bridges": {"compared": len(bridge_pairs), "by_threshold": sensitivity(bridge_scores),
                    "by_section_pair": counts_by_role(bridge_pairs, bridge_scores),
                    "paper_pairs_with_at_least_one_bridge": bridged_papers,
                    "permuted_compared": len(random_scores), "permuted_by_threshold": sensitivity(random_scores)},
        "total_undirected_semantic_and_containment": len(union) + int(intra.sum()) + int(inter.sum())
                                                      + sum(sections.values()) + sum(passages.values()),
    }


def rerank(values, allowed):
    indices = np.asarray(allowed, dtype=np.int32)
    return indices[np.lexsort((indices, -values[indices]))]


def query_routes(outer, inner, by_paper, text_scores, relevance, dense, allowed, rng, *, shuffle=False,
                 passage=True, depth=1):
    anchors = dense[:SEEDS].tolist()
    chosen = list(anchors)

    def add(start, width):
        available = allowed[~np.isin(allowed, chosen)]
        if shuffle:
            picked = rng.choice(available, size=width, replace=False)
        else:
            start_slots = by_paper[start]
            passage_id = start_slots[np.argmax(text_scores[start_slots])]
            source = inner[passage_id] if passage else outer[start]
            values = outer @ (.4 * outer[start] + .4 * source) + .2 * relevance
            picked = rerank(values, available)[:width]
        chosen.extend(picked.tolist())
        return int(picked[0])

    if depth == 1:
        for anchor in anchors:
            add(anchor, ROUTES)
    else:
        routes = [add(anchor, ROUTES // 2) for anchor in anchors]
        for route in routes:
            add(route, ROUTES // 2)
    return chosen


def retrieval(records, outer, inner, by_paper, neighbors, queries, encoder):
    papers = [row["id"] for row in records]
    positions = {paper: i for i, paper in enumerate(papers)}
    names, cv, lexical, *_ = make_index({row["id"]: [row["document"]] for row in records}, min_df=1)
    lexical_matrix = (cv.transform([q["query"] for q in queries]) @ lexical.T).toarray()
    lexical_map = {paper: i for i, paper in enumerate(names)}
    lexical_matrix = lexical_matrix[:, [lexical_map[i] for i in papers]]
    query_vectors = encoder.encode([QUERY_PREFIX + q["query"] for q in queries])
    dense_scores = query_vectors @ outer.T
    rep_scores = query_vectors @ inner.T
    rng = np.random.default_rng(1941)
    report = []
    starts = np.array([indices[0] for indices in by_paper])
    role_slots = {role: np.full(len(records), -1, dtype=np.int32) for role in ROLES}
    overlaps = defaultdict(list)
    for i, (record, slots) in enumerate(zip(records, by_paper, strict=True)):
        for slot, item in zip(slots, record["representatives"], strict=True):
            role_slots[item["role"]][i] = slot
        for index in record["exact_query_matches"]:
            if record["id"] != queries[index]["source"]:
                overlaps[index].append(record["id"])

    for i, (row, relevance, sentence) in enumerate(zip(queries, dense_scores, rep_scores, strict=True)):
        citing = positions[row["source"]]
        allowed = np.delete(np.arange(len(papers)), citing)
        dense = rerank(relevance, allowed)
        keyword = rerank(lexical_matrix[i], allowed)
        hybrid = np.zeros(len(papers))
        hybrid[dense] += .65 / (61 + np.arange(len(dense)))
        hybrid[keyword] += .35 / (61 + np.arange(len(keyword)))
        passage_score = np.maximum.reduceat(sentence, starts)
        blended = .35 * relevance + .65 * passage_score
        values = np.where(neighbors != citing, relevance[neighbors], 0)
        valid = np.maximum(1, np.sum(neighbors != citing, axis=1))
        paper_route = .5 * relevance + .5 * values.sum(axis=1) / valid
        paper_pool = rerank(paper_route, allowed)[:BUDGET]
        stage = {"bm25": keyword, "dense_abstract": dense, "hybrid": rerank(hybrid, allowed),
                 "outer_only": paper_pool, "global_passages": rerank(passage_score, allowed),
                 "dense_plus_passages": rerank(blended, dense[:BUDGET]),
                 "outer_plus_passages": rerank(blended, paper_pool)}
        settings = {"portal_no_inner": {"passage": False}, "nested_one_hop": {},
                    "nested_two_hops": {"depth": 2}, "random_portal": {"shuffle": True}}
        for arm, kwargs in settings.items():
            pool = query_routes(outer, inner, by_paper, sentence, relevance, dense, allowed, rng, **kwargs)
            stage[arm] = rerank(blended, pool)
        for role, offsets in role_slots.items():
            score = np.where(offsets >= 0, .35 * relevance + .65 * sentence[np.maximum(0, offsets)], relevance)
            stage[role + "_only"] = rerank(score, dense[:BUDGET])
        result = {k: v for k, v in row.items() if k != "query"}
        result["query_sha256"] = sha256(row["query"].encode()).hexdigest()
        result["other_exact_matches"] = overlaps[i]
        result["ranks"], result["top20"] = {}, {}
        for arm, order in stage.items():
            top = [papers[j] for j in order[:BUDGET]]
            if len(set(top)) != BUDGET or row["source"] in top:
                raise ValueError(f"Invalid citation shortlist for {arm}")
            result["ranks"][arm] = top.index(row["gold"]) + 1 if row["gold"] in top else 0
            result["top20"][arm] = top
        report.append(result)
    return report


def compare_metrics(rows):
    by_arm = {arm: [scores_from_rank(row["ranks"][arm]) for row in rows] for arm in rows[0]["ranks"]}
    metrics = {arm: {key: float(np.mean([row[key] for row in values])) for key in values[0]}
               for arm, values in by_arm.items()}
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        groups[row["source"]].append(i)
    clusters = list(groups.values())
    rng = np.random.default_rng(2154)
    draws = [np.concatenate([clusters[i] for i in rng.integers(len(clusters), size=len(clusters))]) for _ in range(1000)]
    comparisons = (("outer_only", "dense_abstract"), ("outer_plus_passages", "outer_only"),
                   ("dense_plus_passages", "dense_abstract"), ("nested_one_hop", "portal_no_inner"),
                   ("nested_two_hops", "nested_one_hop"), ("nested_two_hops", "hybrid"),
                   ("nested_one_hop", "random_portal"))
    deltas = {}
    for arm, baseline in comparisons:
        deltas[f"{arm} minus {baseline}"] = {}
        for cutoff in ("hit@10", "hit@20"):
            delta = np.array([a[cutoff] - b[cutoff] for a, b in zip(by_arm[arm], by_arm[baseline], strict=True)])
            deltas[f"{arm} minus {baseline}"][cutoff] = {
                "difference": float(delta.mean()),
                "source_cluster_95": np.quantile([delta[idx].mean() for idx in draws], [.025, .975]).tolist(),
                "wins": int((delta > 0).sum()), "losses": int((delta < 0).sum()),
            }
    return metrics, deltas


def cohort_control(entries, records, outer, inner, by_paper, queries, encoder, enlarged):
    subset = [i for i, entry in enumerate(entries) if entry["acquisition_group"] == "citation_benchmark"]
    sample = np.concatenate([by_paper[i] for i in subset])
    boundaries = np.cumsum([0, *[len(by_paper[i]) for i in subset]])
    sample_by_paper = [np.arange(a, b) for a, b in zip(boundaries[:-1], boundaries[1:], strict=True)]
    vectors = outer[subset]
    neighbors, _ = neighbor_graph(vectors)
    rows = retrieval([records[i] for i in subset], vectors, inner[sample], sample_by_paper, neighbors, queries, encoder)
    included = {row["query_sha256"] for row in enlarged}
    comparable = [row for row in rows if row["query_sha256"] in included]
    if [r["query_sha256"] for r in comparable] != [r["query_sha256"] for r in enlarged]:
        raise ValueError("Mismatched questions in the size control")
    metrics, _ = compare_metrics(comparable)
    changes = {}
    for arm in metrics:
        effects = {}
        for cutoff in (10, 20):
            gained = sum(0 < a["ranks"][arm] <= cutoff and not 0 < b["ranks"][arm] <= cutoff
                         for a, b in zip(enlarged, comparable, strict=True))
            lost = sum(0 < b["ranks"][arm] <= cutoff and not 0 < a["ranks"][arm] <= cutoff
                       for a, b in zip(enlarged, comparable, strict=True))
            effects[f"hit@{cutoff}"] = {"gained": gained, "lost": lost,
                                        "difference_large_minus_small": (gained - lost) / len(comparable)}
        changes[arm] = effects
    return {"papers": len(subset), "metrics": metrics, "size_effects": changes, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--overlap-shards", type=int, default=1)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    entries, records, outer, inner, by_paper = load_index(args.cache, args.manifest)
    neighbors, scores = neighbor_graph(outer)
    inventory = graph_inventory(entries, records, neighbors, scores, inner, by_paper, args.output)
    print(json.dumps(inventory, indent=2), flush=True)
    (args.output / "fulltext_graph_inventory.json").write_text(json.dumps(inventory, indent=2) + "\n")
    node_records = [{k: v for k, v in row.items() if k not in {"document", "exact_query_matches"}} for row in records]
    with (args.output / "fulltext_graph_nodes.jsonl").open("w", encoding="utf-8") as stream:
        for row in node_records:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    encoder = Encoder(args.model)
    encoder.tokenizer.enable_truncation(max_length=PAPER_TOKENS)
    queries = json.loads((args.cache / "queries.json").read_text(encoding="utf-8"))
    overlap = {}
    for shard in range(args.overlap_shards):
        rows = json.loads((args.cache / f"overlap-{shard:03d}.json").read_text(encoding="utf-8"))
        if overlap.keys() & rows.keys():
            raise ValueError("Duplicate overlap-audit paper")
        overlap.update(rows)
    for record in records:
        record["exact_query_matches"] = overlap.get(record["id"], [])
    rows = retrieval(records, outer, inner, by_paper, neighbors, queries, encoder)
    clean = [row for row in rows if not row["other_exact_matches"]]
    metrics, effects = compare_metrics(clean)
    control = cohort_control(entries, records, outer, inner, by_paper, queries, encoder, clean)
    by_section = {}
    for section in sorted({row["section"] for row in clean}):
        subset = [row for row in clean if row["section"] == section]
        values = {}
        for arm in metrics:
            ranks = [row["ranks"][arm] for row in subset]
            values[arm] = sum(0 < rank <= 10 for rank in ranks) / len(ranks)
        by_section[section] = {"queries": len(subset), "hit@10": values}
    result = {"model": MODEL, "paper_and_query_tokens": PAPER_TOKENS, "passage_tokens": PASSAGE_TOKENS,
              "papers": len(records), "queries": len(rows), "exact_overlap_exclusions": len(rows) - len(clean),
              "primary_clean_queries": len(clean), "sections": dict(Counter(row["section"] for row in clean)),
              "metrics": metrics, "paired_effects": effects, "by_query_section": by_section, "fixed_settings_145": control,
              "all_query_sensitivity": compare_metrics(rows)[0], "rows": rows}
    (args.output / "fulltext_graph_benchmark.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k not in {"rows", "all_query_sensitivity", "fixed_settings_145"}}, indent=2))


if __name__ == "__main__":
    main()
