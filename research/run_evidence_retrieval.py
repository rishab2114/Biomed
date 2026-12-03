"""Measure exact evidence recovery with matched paper and passage budgets."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

import numpy as np

from biomed.section_discovery import load_passages
from research.evaluate_open_verifier import make_index
from research.run_contextual_graph import Encoder, MODEL, MODEL_HASHES, QUERY_PREFIX
from research.run_open_discovery import eligible_bridge_routes, fetch_selected, jsonl, ordered, reciprocal_scores


HERE = Path(__file__).resolve().parent
PAPER_BUDGET, PROTECTED_PAPERS, PASSAGE_BUDGET = 12, 8, 20
QUANTITATIVE = re.compile(
    r"(?<![\w.,])(?:\d+(?:[,.]\d+)*)(?=\s?%|\s+(?:bp|kb|Mb|Gb|SNVs|SNPs|indels|genes|variants|samples|calls|regions)\b)",
    re.I,
)
CITATION = re.compile(r"\[\s*\d+(?:\s*[,–-]\s*\d+)*\s*\]|\s*\((?:Fig\.|Table|Supplementary|Additional file)[^)]*\)", re.I)
OUTSIDE_SCOPE = re.compile(
    r"\b(?:virus|viral|sars|covid|hiv|influenza|hepatitis|bacteria|pathogen|tuberculosis|crispr|yeast|"
    r"mouse|mice|plant|wheat|sheep|cattle|canine|elegans|cb4856)\b", re.I
)
ARMS = ("hybrid", "nested", "rewired", "all_passage_search")


def load(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def digest(text):
    return sha256(text.encode()).hexdigest()


def snapshot(manifest, xml):
    paper_ids = manifest["paper_ids"]
    paths = [xml / f"{paper}.xml" for paper in paper_ids]
    context = {}
    found, rows = load_passages(paths, context)
    if found != sorted(paper_ids):
        raise ValueError("XML papers differ from the frozen pool")
    checksums = {path.stem: sha256(path.read_bytes()).hexdigest() for path in paths}
    rows = [p for p in rows if p.section in {"results", "discussion"} and not OUTSIDE_SCOPE.search(p.text)]
    return context, rows, checksums


def anchor_key(passage):
    return passage.paper_id, passage.locator


def freeze(manifest, paras, passages, checksums, output):
    output.mkdir(parents=True, exist_ok=True)
    anchors = {anchor_key(p): p for p in passages}
    paraphrases = {(row["paper"], row["locator"]): row["query"] for row in paras}
    if len(anchors) != len(passages) or len(paraphrases) != len(paras):
        raise ValueError("Duplicate passage key")
    questions, outcomes = [], {}
    reserved = {anchors[key].text for key in paraphrases}
    sampled = defaultdict(list)
    for p in passages:
        if p.paper_id not in manifest["source_papers"] or p.section != "results" or p.text in reserved:
            continue
        clean = " ".join(CITATION.sub("", p.text).split())
        if not 16 <= len(clean.split()) <= 75 or not QUANTITATIVE.search(clean):
            continue
        query = QUANTITATIVE.sub("[value]", clean)
        if len(query.split()) < 16:
            continue
        sampled[p.paper_id].append((digest(str(anchor_key(p))), p, query))

    def record(kind, p, query):
        key = f"E{len(questions)+1:03}"
        questions.append({"id": key, "type": kind, "query": query})
        outcomes[key] = {"paper": p.paper_id, "locator": p.locator, "passage_sha256": digest(p.text),
                         "xml_sha256": p.xml_sha256, "url": p.source_url}

    for key, query in sorted(paraphrases.items()):
        record("paraphrase", anchors[key], query)
    seen = {row["query"].casefold() for row in questions}
    for _, paper in sorted(sampled.items()):
        count = 0
        for _, p, query in sorted(paper):
            if query.casefold() in seen:
                continue
            record("masked_result", p, query)
            seen.add(query.casefold())
            count += 1
            if count == 8:
                break
    save(output / "questions.json", questions)
    save(output / "keys.json", outcomes)
    save(output / "passage_snapshot.json", {
        "papers": len(manifest["paper_ids"]), "passages": len(passages),
        "xml_sha256": checksums,
        "eligible_by_role": dict(Counter(p.section for p in passages)),
        "query_sha256": sha256((output / "questions.json").read_bytes()).hexdigest(),
        "key_sha256": sha256((output / "keys.json").read_bytes()).hexdigest(),
    })
    print(dict(Counter(row["type"] for row in questions)), flush=True)


def restricted_routes(papers):
    nodes = jsonl(HERE / "fulltext_graph_nodes.jsonl")
    idx = {nid["id"]: i for i, nid in enumerate(nodes)}
    local = {idx[p]: i for i, p in enumerate(papers)}
    with np.load(HERE / "fulltext_graph_edges.npz") as edges:
        full = eligible_bridge_routes(nodes, edges)
    return {local[a]: {local[b]: w for b, w in bs.items() if b in local}
            for a, bs in full.items() if a in local}


def rewired(routes, seed):
    """Swap directed endpoints while keeping in-degree and out-degree fixed."""
    edges = [(a, b, w) for a, dest in sorted(routes.items()) for b, w in sorted(dest.items())]
    endpoint_set = {(a, b) for a, b, _ in edges}
    rng = np.random.default_rng(seed)
    swaps = 0
    for i, j in rng.integers(len(edges), size=(12 * len(edges), 2)):
        a, b, w = edges[i]
        c, d, v = edges[j]
        if len({a, b, c, d}) != 4 or (a, d) in endpoint_set or (c, b) in endpoint_set:
            continue
        endpoint_set.difference_update(((a, b), (c, d)))
        endpoint_set.update(((a, d), (c, b)))
        edges[i], edges[j] = (a, d, w), (c, b, v)
        swaps += 1
    result = defaultdict(dict)
    for a, b, w in edges:
        result[a][b] = w
    return result, {"swaps": swaps, "edges_preserved": len(endpoint_set & {
        (a, b) for a, dest in routes.items() for b in dest})}


def shortlist(score, plain, routes):
    kept = [int(i) for i in plain[:PROTECTED_PAPERS]]
    expansion = {}
    for rank, seed in enumerate(kept[:5]):
        for target, weight in routes.get(seed, {}).items():
            if target in kept:
                continue
            expansion[target] = max(expansion.get(target, 0.0), .004 * weight / (1 + rank / 4))
    routed = sorted(expansion, key=lambda i: (-(expansion[i] + score[i]), i))[:PAPER_BUDGET - len(kept)]
    used = set(kept) | set(routed)
    choices = kept + routed + [int(i) for i in plain if i not in used]
    return choices[:PAPER_BUDGET], len(routed)


def index_scores(text, prompts, encoder, query_vectors):
    keys, vectorizer, bm25, *_ = make_index({i: [t] for i, t in enumerate(text)}, min_df=1)
    if keys != list(range(len(text))):
        raise ValueError("The lexical index changed text order")
    lexical = (vectorizer.transform(prompts) @ bm25.T).toarray()
    semantic = query_vectors @ encoder.encode(text).T
    return [reciprocal_scores(a, b) for a, b in zip(lexical, semantic, strict=True)]


def rank(questions, context, passages, model, output):
    encoder = Encoder(model)
    encoder.tokenizer.enable_truncation(max_length=160)
    prompts = [q["query"].replace("[value]", "") for q in questions]
    vectors = encoder.encode([QUERY_PREFIX + query for query in prompts])
    names = sorted(context)
    index = {paper: i for i, paper in enumerate(names)}
    routes = restricted_routes(names)
    if not any(routes.values()):
        raise ValueError("Frozen graph has no usable edges in this corpus")
    control, rewire_log = rewired(routes, 20261204)
    source_scores = index_scores([context[p] for p in names], prompts, encoder, vectors)
    print(f"Paper scores ready. Encoding {len(passages):,} passages.", flush=True)
    pass_scores = index_scores([p.text for p in passages], prompts, encoder, vectors)
    paper_idx = np.array([index[p.paper_id] for p in passages])
    rows = []
    for q, source, sentences in zip(questions, source_scores, pass_scores, strict=True):
        plain = ordered(source)
        supported, n_routes = shortlist(source, plain, routes)
        shuffled, n_shuffled = shortlist(source, plain, control)
        order = ordered(sentences)
        shortlists = {"hybrid": plain[:PAPER_BUDGET], "nested": supported, "rewired": shuffled}
        row = {"id": q["id"], "type": q["type"], "graph_slots": n_routes, "rewired_slots": n_shuffled, "arms": {}}
        for arm in ARMS:
            candidate = shortlists.get(arm)
            if candidate is None:
                chosen = order[:PASSAGE_BUDGET]
                papers = None
            else:
                chosen = order[np.isin(paper_idx[order], candidate)][:PASSAGE_BUDGET]
                papers = [names[i] for i in candidate]
            row["arms"][arm] = {"papers": papers, "passages": [
                {"paper": passages[i].paper_id, "locator": passages[i].locator,
                 "passage_sha256": digest(passages[i].text), "xml_sha256": passages[i].xml_sha256}
                for i in chosen]}
        rows.append(row)
    save(output, {"model": MODEL, "encoder_sha256": MODEL_HASHES, "paper_budget": PAPER_BUDGET,
                  "returned_passage_budget": PASSAGE_BUDGET, "pool_papers": len(names),
                  "pool_passages": len(passages), "real_edges": sum(map(len, routes.values())),
                  "rewiring": rewire_log, "rows": rows})


def paper_bootstrap(rows, arm, reference, seed=1042):
    groups = defaultdict(list)
    for row in rows:
        first, second = [row["arms"][x]["hit10"] for x in (arm, reference)]
        groups[row["gold_paper"]].append(int(first) - int(second))
    totals = np.array([sum(values) for values in groups.values()])
    counts = np.array([len(values) for values in groups.values()])
    rng = np.random.default_rng(seed)
    draws = rng.integers(len(groups), size=(4000, len(groups)))
    estimates = totals[draws].sum(axis=1) / counts[draws].sum(axis=1)
    differences = [value for values in groups.values() for value in values]
    return {"difference": float(totals.sum() / counts.sum()),
            "wins": differences.count(1), "losses": differences.count(-1),
            "paper_cluster_interval_95": np.quantile(estimates, [.025, .975]).tolist()}


def score(keys, receipt, output):
    signatures = ("paper", "locator", "xml_sha256", "passage_sha256")
    if (receipt["paper_budget"], receipt["returned_passage_budget"]) != (PAPER_BUDGET, PASSAGE_BUDGET):
        raise ValueError("Ranked receipt declares unexpected retrieval budgets")
    rows = []
    ids = [q["id"] for q in receipt["rows"]]
    if len(ids) != len(set(ids)) or set(ids) != set(keys):
        raise ValueError("Ranked query IDs differ from the frozen answer key")
    for q in receipt["rows"]:
        gold = keys[q["id"]]
        row = {k: v for k, v in q.items() if k != "arms"}
        row["gold_paper"] = gold["paper"]
        row["arms"] = {}
        if set(q["arms"]) != set(ARMS):
            raise ValueError(f"{q['id']} does not include the four expected retrieval methods")
        for arm, picked in q["arms"].items():
            papers, passages = picked["papers"], picked["passages"]
            if len(passages) > PASSAGE_BUDGET:
                raise ValueError(f"{q['id']} {arm} exceeds the passage budget")
            if arm != "all_passage_search":
                if papers is None or len(papers) > PAPER_BUDGET or len(set(papers)) != len(papers):
                    raise ValueError(f"{q['id']} {arm} has an invalid paper shortlist")
                if {p["paper"] for p in passages} - set(papers):
                    raise ValueError(f"{q['id']} {arm} contains a passage outside its paper shortlist")
            elif papers is not None:
                raise ValueError(f"{q['id']} {arm} must search the full passage pool")
            rank = next((r for r, p in enumerate(passages, 1)
                         if all(p[k] == gold[k] for k in signatures)), None)
            row["arms"][arm] = {"rank": rank, "hit10": rank is not None and rank <= 10,
                                "paper_recalled": gold["paper"] in papers if papers is not None else None}
        rows.append(row)

    summary = {}
    for kind in ("paraphrase", "masked_result"):
        group = [r for r in rows if r["type"] == kind]
        summary[kind] = {"questions": len(group), "papers": len({r["gold_paper"] for r in group}),
                         "real_slots": sum(r["graph_slots"] for r in group),
                         "rewired_slots": sum(r["rewired_slots"] for r in group), "arms": {}}
        for arm in ARMS:
            observations = [r["arms"][arm] for r in group]
            paper_hits = [o["paper_recalled"] for o in observations if o["paper_recalled"] is not None]
            hits = sum(o["hit10"] for o in observations)
            summary[kind]["arms"][arm] = {"hit_at_10": hits, "hit_at_20": sum(o["rank"] is not None for o in observations),
                                           "paper_hits_at_12": sum(paper_hits) if paper_hits else None,
                                           "shortlist_misses": paper_hits.count(False) if paper_hits else None,
                                           "passage_misses_with_gold_paper": sum(o["paper_recalled"] and not o["hit10"]
                                                                                 for o in observations if o["paper_recalled"] is not None)
                                           if paper_hits else None,
                                           "mrr_at_20": sum(1 / o["rank"] for o in observations if o["rank"]) / len(group)}
        summary[kind]["paired_hit10"] = {
            f"nested_minus_{arm}": paper_bootstrap(group, "nested", arm) for arm in ("hybrid", "rewired")}
    save(output, {**{k: v for k, v in receipt.items() if k != "rows"}, "summary": summary, "rows": rows})
    print(json.dumps(summary, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["fetch", "freeze", "rank", "score"])
    parser.add_argument("--xml", type=Path)
    parser.add_argument("--model", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest = load(HERE / "evidence_retrieval_corpus.json")
    if args.stage == "score":
        key_path = args.output / "keys.json"
        frozen = load(args.output / "passage_snapshot.json")
        if sha256(key_path.read_bytes()).hexdigest() != frozen["key_sha256"]:
            raise ValueError("The evidence answer key changed after freezing")
        score(load(key_path), load(args.output / "ranked.json"), args.output / "results.json")
    elif args.stage == "fetch":
        print(f"Fetched {len(fetch_selected(manifest['paper_ids'], args.xml))} papers.")
    else:
        context, passages, checksums = snapshot(manifest, args.xml)
        if args.stage == "freeze":
            freeze(manifest, load(HERE / "evidence_retrieval_paraphrases.json"), passages, checksums, args.output)
        else:
            frozen = load(args.output / "passage_snapshot.json")
            questions = args.output / "questions.json"
            if checksums != frozen["xml_sha256"] or sha256(questions.read_bytes()).hexdigest() != frozen["query_sha256"]:
                raise ValueError("Ranking inputs changed after the evidence snapshot was frozen")
            rank(load(questions), context, passages, args.model, args.output / "ranked.json")


if __name__ == "__main__":
    main()
