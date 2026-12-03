"""Rank literature connections and show the papers behind each edge."""

import importlib.util
import json
import math
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "research" / "papers.json"
METHODS = ("graph", "lexical", "popularity")
TOKEN = re.compile(r"[a-z0-9]+")
STOP_WORDS = set("a an and as at by for from in is it of on or the to using with".split())


def load_papers(path=CORPUS, edition=None):
    papers = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(papers, list) or not papers:
        raise ValueError("The corpus must be a nonempty list of papers.")
    seen = set()
    for paper in papers:
        identifier = paper["id"]
        if identifier in seen:
            raise ValueError(f"Duplicate paper ID: {identifier}")
        seen.add(identifier)
        if not isinstance(paper["year"], int) or not paper["concepts"]:
            raise ValueError(f"Paper {identifier} needs a publication year and concepts.")
    if edition is None:
        return papers
    return [paper for paper in papers if paper.get(
        "added_in_edition", 120 if paper.get("scope") == "chemistry" else 100
    ) <= edition]


def concept_graph(papers):
    if not papers:
        raise ValueError("No papers are available at this cutoff.")
    # Load the stdlib-only graph module directly from the pinned Cross Engine import.
    source = ROOT / "upstream" / "cross-engine" / "src" / "discovery" / "graph.py"
    spec = importlib.util.spec_from_file_location("cross_engine_concept_graph", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.ConceptGraph(papers, max_doc_share=1.0, min_doc_freq=1)


def _tokens(text):
    return (token for token in TOKEN.findall(text.casefold()) if token not in STOP_WORDS)


class EvidenceIndex:
    def __init__(self, papers):
        self.graph = concept_graph(papers)
        self.terms = {
            paper["id"]: Counter(_tokens(f"{paper['title']} {paper['summary']}"))
            for paper in papers
        }
        counts = Counter(term for terms in self.terms.values() for term in terms)
        self.idf = {
            term: 1 + math.log((1 + len(papers)) / (1 + count))
            for term, count in counts.items()
        }

    def _lexical_score(self, anchor, candidate):
        query = set(_tokens(anchor))
        scores = []
        for paper_id in self.graph.concept_papers[candidate]:
            terms = self.terms[paper_id]
            weights = {term: count * self.idf[term] for term, count in terms.items()}
            norm = math.sqrt(sum(weight ** 2 for weight in weights.values()))
            scores.append(sum(weights.get(token, 0) for token in sorted(query)) / norm if norm else 0)
        return max(scores)

    def _source(self, paper_id):
        paper = self.graph.papers[paper_id]
        return {key: paper[key] for key in ("id", "title", "year", "url", "summary")}

    def _paths(self, anchor, candidate):
        common = self.graph.adj[anchor].keys() & self.graph.adj[candidate].keys()
        return sorted(
            ((self.graph.edge_weight(anchor, bridge) * self.graph.edge_weight(bridge, candidate), bridge)
             for bridge in common),
            key=lambda path: (-path[0], path[1]),
        )

    def rank(self, anchor, method):
        if anchor not in self.graph.vocab:
            raise ValueError(f"Unknown concept at this cutoff: {anchor!r}. Run `concepts` to list options.")
        if method not in METHODS:
            raise ValueError(f"Unknown ranking method: {method}")
        results = []
        for candidate in sorted(self.graph.vocab - {anchor}):
            if self.graph.cooccur(anchor, candidate):
                continue
            paths = self._paths(anchor, candidate)
            if method == "graph":
                score = sum(weight for weight, _ in paths)
            elif method == "lexical":
                score = self._lexical_score(anchor, candidate)
            else:
                # GRAPH's endpoint-frequency baseline. One endpoint is fixed per query.
                score = self.graph.df[anchor] * self.graph.df[candidate]
            results.append({
                "concept": candidate,
                "score": score,
                "paths": [self._explain(anchor, bridge, candidate) for _, bridge in paths[:3]],
                "candidate_sources": [
                    self._source(paper_id) for paper_id in sorted(self.graph.concept_papers[candidate])
                ],
            })
        return sorted(results, key=lambda result: (-result["score"], result["concept"]))

    def _explain(self, anchor, bridge, candidate):
        path = (anchor, bridge, candidate)
        return [
            {
                "concepts": [left, right],
                "sources": [
                    self._source(paper_id)
                    for paper_id in sorted(self.graph.edge_papers[self.graph.key(left, right)])
                ],
            }
            for left, right in zip(path, path[1:])
        ]


def evaluate(papers, cutoff, through, top, minimum_candidates=4):
    """Report later co-mentions for the same training vocabulary under every method."""
    if through <= cutoff:
        raise ValueError("The evaluation end year must follow the training cutoff.")
    earlier = [paper for paper in papers if paper["year"] <= cutoff]
    later = [paper for paper in papers if cutoff < paper["year"] <= through]
    if not later:
        raise ValueError("No papers fall within the evaluation window.")
    index = EvidenceIndex(earlier)
    future_graph = concept_graph(later)
    anchors = []
    for anchor in sorted(index.graph.vocab):
        ranks = {method: index.rank(anchor, method) for method in METHODS}
        candidates = {entry["concept"] for entry in ranks["graph"]}
        if len(candidates) < minimum_candidates:
            continue
        positives = {candidate for candidate in candidates if future_graph.cooccur(anchor, candidate)}
        if not positives:
            continue
        positions = {
            method: [rank for rank, entry in enumerate(entries, 1) if entry["concept"] in positives]
            for method, entries in ranks.items()
        }
        anchors.append({
            "anchor": anchor,
            "candidates": len(candidates),
            "later_pairs": {
                concept: sorted(future_graph.edge_papers[future_graph.key(anchor, concept)])
                for concept in sorted(positives)
            },
            "ranks": positions,
        })
    scores = {}
    for method in METHODS:
        scores[method] = {
            "hits_at_k": sum(min(item["ranks"][method]) <= top for item in anchors),
            "mean_reciprocal_rank": (
                sum(1 / min(item["ranks"][method]) for item in anchors) / len(anchors)
                if anchors else None
            ),
        }
    return {
        "training_through": cutoff,
        "evaluation_through": through,
        "training_papers": len(earlier),
        "evaluation_papers": len(later),
        "k": top,
        "minimum_candidates": minimum_candidates,
        "scored_anchors_with_later_comentions": len(anchors),
        "methods": scores,
        "anchors": anchors,
    }
