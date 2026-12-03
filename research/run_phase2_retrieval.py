"""Build equal-budget retrieval packets for the locked Phase 2 questions."""

import argparse
import hashlib
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

from biomed.automatic import _read_pubmed, _terms
from biomed.benchmark import digest
from biomed.engine import CORPUS, ROOT, _tokens, load_papers
from biomed.traversal import BEAM_WIDTH, BRANCH_LIMIT, HOP_DISCOUNT, MAX_HOPS, explore_paths


QUESTION_FILE = Path(__file__).with_name("phase2_pilot_questions.json")
CORPUS_SHA256 = "265bd6ce02d40f9c27f6cea644a95c2540f13c2847bb1dfedcfcc6e84202672b"
ABSTRACT_SHA256 = {
    "4cb3f11dfde1fdd67b46fe925e95f5dbe61107261bdd04005aa0fdb282b2b6bf",
    "ea2cb5b31fd7a3c47e007740da9dc5f4cebe43f0175c3ba37bfda6a2ad63f2b7",
    "0bcb098d04bade85b0959773930a81c82beded0c1159271771a03b732b05179e",
    "c7c945fdda4fd0a0be7cb2c83b09c1221a79ed13da6a8b487b3b5bf700c8d89b",
    "86f54d932cb6b5e62a3e01c0168727ddd3389bf7c0efab18a704147a9ed56f58",
}
BUDGET = 6
SEEDS = 2
K1, B = 1.2, 0.75


def bm25(question, terms, frequencies, mean_length):
    query = sorted(set(_tokens(question)))
    n = len(terms)
    weights = {term: math.log1p((n - frequencies[term] + 0.5) / (frequencies[term] + 0.5))
               for term in query}
    scores = {}
    for pmid, counts in terms.items():
        normalizer = K1 * (1 - B + B * counts.total() / mean_length)
        scores[pmid] = sum(weights[term] * (K1 + 1) * counts[term] / (counts[term] + normalizer)
                           for term in query)
    return scores


def graph_index(papers, documents, minimum_edge_papers=2):
    sys.path[:0] = [str(ROOT / "upstream" / name / "src") for name in ("cross-engine", "graph")]
    from discovery.graph import ConceptGraph
    from gffs.graph import build_graph

    rows = _terms(papers, [documents[paper["id"]] for paper in papers])
    graph = ConceptGraph(rows, max_doc_share=0.65, min_doc_freq=2)
    shared = build_graph({r["id"]: frozenset(r["concepts"]) & graph.vocab for r in rows})
    for left, right, weight in list(shared.edges.data("weight")):
        if weight < minimum_edge_papers:
            shared.remove_edge(left, right)
            del graph.adj[left][right]
            del graph.adj[right][left]
    return graph, shared


def describe_path(graph, path, include_edges=False):
    description = {"terms": path, "pmids": graph.support_papers(path, per_edge=2)}
    if include_edges:
        description["edges"] = [
            {"terms": [left, right], "pmids": sorted(graph.edge_papers[graph.key(left, right)])}
            for left, right in zip(path, path[1:])
        ]
    return description


def shortlist(question, graph, shared, lexical, anchor_limit=4, max_hops=None, *,
              protected_count=SEEDS, evidence_budget=BUDGET):
    from gffs.features import pair_features

    tokens = list(_tokens(question))
    phrases = set(tokens) | {" ".join(pair) for pair in zip(tokens, tokens[1:])}
    anchors = sorted(phrases & graph.vocab, key=lambda term: (graph.df[term], term))[:anchor_limit]
    candidates = {a: sorted(t for t in graph.vocab if graph.is_novel_pair(a, t)) for a in anchors}
    graph_ranks = defaultdict(float)
    popularity_ranks = defaultdict(float)
    paths_by_anchor = {}
    graph_by_anchor = {}
    exploration = {}
    for anchor in anchors:
        options = candidates[anchor]
        pairs = [graph.key(anchor, t) for t in options]
        if max_hops is None:
            cross = {t: graph.path_score(anchor, t) for t in options}
        else:
            traversal = explore_paths(graph, anchor, max_hops)
            cross = {}
            for term in options:
                weight, path = traversal.best_by_target.get(term, (0.0, ()))
                cross[term] = (weight, [path] if path else [])
            exploration[anchor] = {
                "deepest_hop": traversal.deepest_hop,
                "deepest_path": describe_path(graph, traversal.deepest_path, include_edges=True)
                if traversal.deepest_path else {},
                "examined_extensions": traversal.examined_extensions,
                "candidate_terms_reached": sum(weight > 0 for weight, _ in cross.values()),
                "candidate_best_path_hops": dict(sorted(Counter(
                    len(paths[0]) - 1 for _, paths in cross.values() if paths
                ).items())),
            }
        score = pair_features(shared, pairs)["resource_allocation"].to_list() if pairs else []
        graph_scores = dict(zip(options, (round(value, 12) for value in score)))
        for order in (
            sorted((t for t in options if cross[t][0] > 0), key=lambda t: (-round(cross[t][0], 12), t)),
            sorted((t for t in options if graph_scores[t] > 0), key=lambda t: (-graph_scores[t], t)),
        ):
            for rank, term in enumerate(order, 1):
                graph_ranks[term] += 1 / rank
        if anchor in anchors[:4]:
            popular = sorted(options, key=lambda term: (-graph.df[term], term))
            for rank, term in enumerate(popular, 1):
                popularity_ranks[term] += 1 / rank
        paths_by_anchor[anchor] = cross
        graph_by_anchor[anchor] = graph_scores

    keyword = sorted((p for p in lexical if lexical[p] > 0), key=lambda p: (-lexical[p], p))
    packets = {"keyword": keyword[:evidence_budget]}
    diagnostic = {"anchors": anchors}
    if exploration:
        diagnostic["exploration"] = exploration
    for mode, ranks in (("graph", graph_ranks), ("popularity", popularity_ranks)):
        picks = list(keyword[:protected_count])
        selections = {}
        for term in sorted(ranks, key=lambda t: (-round(ranks[t], 12), t)):
            available = set(graph.concept_papers[term]) - set(picks)
            if available:
                pmid = min(available, key=lambda p: (-lexical[p], p))
                picks.append(pmid)
                selections[pmid] = term
            if len(picks) == evidence_budget:
                break
        diagnostic[f"{mode}_expanded_sources"] = picks[len(keyword[:protected_count]):]
        diagnostic[f"{mode}_paper_terms"] = selections
        diagnostic[f"{mode}_terms"] = sorted(ranks, key=lambda t: (-round(ranks[t], 12), t))[:10]
        packets[mode] = list(dict.fromkeys(picks + keyword))[:evidence_budget]
    selected = set(diagnostic["graph_paper_terms"].values())
    diagnostic["cross_engine_paths"] = {
        anchor: {
            term: {
                "cross_engine_score": scores[term][0],
                "graph_resource_allocation": graph_by_anchor[anchor][term],
                "paths": [describe_path(graph, path, include_edges=max_hops is not None)
                          for path in scores[term][1]],
            }
            for term in sorted(selected & scores.keys()) if scores[term][0]
        }
        for anchor, scores in paths_by_anchor.items()
    }
    return packets, diagnostic


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("abstracts", nargs="+", type=Path)
    cli.add_argument("--packets", required=True, type=Path)
    cli.add_argument("--audit", required=True, type=Path)
    cli.add_argument("--questions", type=Path, default=QUESTION_FILE)
    cli.add_argument("--arms", nargs="+", choices=("keyword", "graph", "popularity"))
    cli.add_argument("--minimum-edge-papers", type=int, default=2, choices=(1, 2, 3))
    cli.add_argument("--anchor-limit", type=int, default=4, choices=(4, 8))
    cli.add_argument("--snapshot", type=Path, help="A registered alternate corpus and XML checksums")
    cli.add_argument("--max-hops", type=int, metavar=f"2–{MAX_HOPS}",
                     help="Use experimental bounded traversal with this depth limit")
    args = cli.parse_args()
    if args.max_hops is not None and not 2 <= args.max_hops <= MAX_HOPS:
        cli.error(f"--max-hops must be between 2 and {MAX_HOPS}")
    corpus_path, corpus_hash, abstract_hashes = CORPUS, CORPUS_SHA256, ABSTRACT_SHA256
    paper_count = 200
    if args.snapshot:
        snapshot = json.loads(args.snapshot.read_text())
        corpus_path = args.snapshot.parent / snapshot["corpus"]
        corpus_hash = snapshot["corpus_sha256"]
        abstract_hashes = set(snapshot["abstract_sha256"])
        paper_count = snapshot.get("paper_count", 200)
    if digest(corpus_path) != corpus_hash or {digest(path) for path in args.abstracts} != abstract_hashes:
        cli.error("corpus or abstract files disagree with the frozen snapshot")
    papers = load_papers(corpus_path, 200)
    by_id = {paper["id"]: paper for paper in papers}
    documents = {}
    for path in sorted(args.abstracts):
        documents.update(_read_pubmed(path.read_bytes()))
    if len(by_id) != paper_count or not by_id.keys() <= documents.keys():
        cli.error(f"expected exactly {paper_count} eligible paper IDs with all source abstracts")
    terms = {pmid: Counter(_tokens(documents[pmid])) for pmid in by_id}
    frequencies = Counter(term for counts in terms.values() for term in counts)
    average = sum(counts.total() for counts in terms.values()) / len(terms)
    graph, shared = graph_index(papers, documents, args.minimum_edge_papers)
    questions = json.loads(args.questions.read_text())
    config = f"{corpus_hash}:{args.minimum_edge_papers}:{args.anchor_limit}"
    if args.questions != QUESTION_FILE:
        config += f":questions:{digest(args.questions)}"
    if args.arms:
        config += f":arms:{','.join(args.arms)}"
    if args.max_hops is not None:
        config += f":bounded:{args.max_hops}"
    seed = 17003 if config == f"{CORPUS_SHA256}:2:4" else int(hashlib.sha256(config.encode()).hexdigest()[:16], 16)
    randomizer = random.Random(seed)
    packets, audit = [], []
    for task in questions:
        question = task["question"]
        scores = bm25(question, terms, frequencies, average)
        choices, details = shortlist(question, graph, shared, scores, args.anchor_limit, args.max_hops)
        for method, pmids in choices.items():
            if args.arms and method not in args.arms:
                continue
            alias = f"{randomizer.getrandbits(64):016x}"
            citations = [{"pmid": pmid, "title": by_id[pmid]["title"], "url": by_id[pmid]["url"],
                          "text_sha256": hashlib.sha256(documents[pmid].encode()).hexdigest()}
                         for pmid in pmids]
            packets.append({"packet_id": alias, "question": question, "sources": citations})
            audit.append({"packet_id": alias, "question_id": task["id"], "arm": method, "pmids": pmids,
                          "diagnostic": details if method != "keyword" else {}})
    randomizer.shuffle(packets)
    args.packets.write_text(json.dumps(packets, indent=2, ensure_ascii=False) + "\n")
    args.audit.write_text(json.dumps({
        "corpus_sha256": corpus_hash, "abstract_sha256": sorted(abstract_hashes),
        "questions_sha256": digest(args.questions),
        "anchor_count_limit": args.anchor_limit, "evidence_budget": BUDGET, "seed": seed, "records": audit,
        **({"bounded_traversal": {"max_hops": args.max_hops, "beam_width": BEAM_WIDTH,
                                   "branch_limit": BRANCH_LIMIT, "hop_discount": HOP_DISCOUNT}}
           if args.max_hops is not None else {}),
        **({"minimum_edge_papers": args.minimum_edge_papers} if args.minimum_edge_papers != 2 else {}),
    }, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
