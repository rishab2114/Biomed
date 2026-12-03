"""Compare literature scopes on identical genomics replay targets."""

import argparse
import json
from statistics import mean

from biomed.engine import METHODS, EvidenceIndex, concept_graph, load_papers


def compare(cutoff, through, top, extension="discovery", edition=None, prior_extension_edition=None):
    papers = load_papers(edition=edition)
    genomics = [paper for paper in papers if paper.get("scope", "genomics") == "genomics"]
    core = EvidenceIndex([paper for paper in genomics if paper["year"] <= cutoff])
    expanded_papers = [
        paper for paper in papers if paper["year"] <= cutoff
        and (extension == "all" or paper.get("scope", "genomics") in {"genomics", extension})
    ]
    expanded = EvidenceIndex(expanded_papers)
    indexes = {"genomics": core, "all": expanded}
    if prior_extension_edition is not None:
        prior_ids = {paper["id"] for paper in load_papers(edition=prior_extension_edition)}
        indexes["earlier_extension"] = EvidenceIndex([
            paper for paper in expanded_papers
            if paper.get("scope", "genomics") == "genomics" or paper["id"] in prior_ids
        ])
    future = concept_graph([paper for paper in genomics if cutoff < paper["year"] <= through])
    reciprocal_ranks = {scope: {method: [] for method in METHODS} for scope in indexes}
    for anchor in sorted(core.graph.vocab):
        # A new scope can make a pre-cutoff pair already known. Score only pairs eligible in both.
        candidates = {
            concept for concept in core.graph.vocab - {anchor}
            if not core.graph.cooccur(anchor, concept) and not expanded.graph.cooccur(anchor, concept)
        }
        if len(candidates) < 4:
            continue
        positives = {concept for concept in candidates if future.cooccur(anchor, concept)}
        if not positives:
            continue
        for scope, index in indexes.items():
            for method in METHODS:
                ranking = [row["concept"] for row in index.rank(anchor, method) if row["concept"] in candidates]
                rank = next(position for position, concept in enumerate(ranking, 1) if concept in positives)
                reciprocal_ranks[scope][method].append(1 / rank)
    return {
        "cutoff": cutoff,
        "through": through,
        "k": top,
        "corpus_papers": len(papers),
        "added_scope": extension,
        "added_training_papers": expanded.graph.n_docs - core.graph.n_docs,
        "training_papers_by_scope": {scope: index.graph.n_docs for scope, index in indexes.items()},
        "genomics_anchors": len(reciprocal_ranks["genomics"]["graph"]),
        "scopes": {
            scope: {
                method: {
                    "hits_at_k": sum(value >= 1 / top for value in values),
                    "mrr": mean(values) if values else None,
                }
                for method, values in methods.items()
            }
            for scope, methods in reciprocal_ranks.items()
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cutoff", type=int, default=2022)
    parser.add_argument("--through", type=int, default=2024)
    parser.add_argument("--top", type=int, default=3)
    parser.add_argument("--extension", choices=("discovery", "chemistry", "all"), default="discovery")
    parser.add_argument("--edition", type=int, choices=(100, 120, 200))
    parser.add_argument("--prior-extension-edition", type=int, choices=(100, 120),
                        help="Also score the older extension with the same current genomics papers and targets.")
    args = parser.parse_args()
    if args.through <= args.cutoff or args.top < 1:
        parser.error("Use an end year after the cutoff and a positive top-k.")
    print(json.dumps(compare(args.cutoff, args.through, args.top, args.extension, args.edition,
                             args.prior_extension_edition), indent=2))
