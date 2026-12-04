"""Run with `python3 -m biomed` from the repository root."""

import argparse
import json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .challenge import ranking_stability, summarize
from .engine import CORPUS, METHODS, ROOT, EvidenceIndex, evaluate, load_papers


def positive_integer(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def main():
    parser = argparse.ArgumentParser(description="Explore evidence on human small-variant benchmarking.")
    parser.add_argument("--corpus", type=Path, default=CORPUS)
    parser.add_argument("--edition", type=int, choices=(100, 120, 200),
                        help="Select a recorded corpus edition. The default uses all papers in the file.")
    parser.add_argument(
        "--scope", choices=("all", "genomics", "discovery", "chemistry", "genomics-discovery"), default="all",
        help="Filter the literature pool. 'genomics-discovery' defaults to the original 100-paper edition.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("sources", help="List the curated literature sources.")
    commands.add_parser("datasets", help="Show the external data manifest.")
    challenge = commands.add_parser("challenge", help="Summarize the published precisionFDA V2 table.")
    challenge.add_argument("results_tsv", type=Path)
    stability = commands.add_parser("challenge-stability", help="Compare F1 ranks across precisionFDA strata.")
    stability.add_argument("results_tsv", type=Path)
    stability.add_argument("--minimum-f1-gap", default="0", help="Exclude smaller gaps in either stratum.")
    automatic = commands.add_parser("auto-discover", help="Extract terms from PubMed text and rank cross-field pairs.")
    automatic.add_argument("--as-of", type=int, default=9999)
    automatic.add_argument("--abstracts", nargs="+", type=Path, help="Use saved PubMed XML instead of fetching it.")
    automatic.add_argument("--top", type=positive_integer, default=10)
    automatic.add_argument("--minimum-edge-papers", type=positive_integer, default=1,
                           help="Require this many papers for each hop in a reported path.")
    automatic.add_argument("--all-field-pairs", action="store_true",
                           help="Rank chemistry, genomics, and discovery as endpoints in all three pairings.")
    sections = commands.add_parser("compare-sections", help="Compare full-text evidence for a human benchmark question.")
    sections.add_argument("question")
    sections.add_argument("articles", nargs="+", type=Path, help="Local JATS XML files from a paper shortlist.")
    sections.add_argument("--dimension", required=True, choices=("scorer", "region", "metric"))
    sections.add_argument("--model", required=True, type=Path, help="Directory containing the pinned BGE artifacts.")
    sections.add_argument("--top", type=positive_integer, default=5)
    sections.add_argument("--expand-with", nargs="+", type=Path, default=[], help="Additional JATS articles to traverse.")
    sections.add_argument("--hops", type=int, choices=range(1, 5), default=2)
    sections.add_argument("--route-papers", type=positive_integer, default=0,
                          help="Use outer semantic paper routing and inspect this many expansion papers per hop.")
    sections.add_argument("--graph", action="store_true", help="Include paper, section, and passage nodes and edges in the JSON.")
    sections.add_argument("--hypothetical", type=Path, help="Optional HyDE-style search text, never a source passage.")
    concepts = commands.add_parser("concepts", help="List available concepts.")
    concepts.add_argument("--as-of", type=int, default=9999)
    explore = commands.add_parser("explore", help="Rank absent concept pairs and show supporting citations.")
    explore.add_argument("concept", help="An exact concept from the `concepts` command.")
    explore.add_argument("--as-of", type=int, default=9999)
    explore.add_argument("--method", choices=METHODS, default="graph")
    explore.add_argument("--top", type=positive_integer, default=3)
    explore.add_argument("--novelty", action="store_true",
                         help="Label each candidate link by its PubMed-wide co-occurrence up to --as-of.")
    novelty = commands.add_parser("novelty", help="Check whether two concepts already appear together in PubMed.")
    novelty.add_argument("concept_a")
    novelty.add_argument("concept_b")
    novelty.add_argument("--as-of", type=int, help="Count records published up to this year (default: this year).")
    novelty.add_argument("--through", type=int, help="Also count records together in (as-of, through].")
    for command in (explore, novelty):
        command.add_argument("--novelty-cache", type=Path, help="Read and update this JSON cache of PubMed counts.")
        command.add_argument("--offline", action="store_true", help="Use only the cache; never call PubMed.")
        command.add_argument("--rare-max", type=int, default=5, help="Most shared records still labelled rare.")
    replay = commands.add_parser("evaluate", help="Replay the chronological literature comparison.")
    replay.add_argument("--cutoff", type=int, default=2022)
    replay.add_argument("--through", type=int, default=2024)
    replay.add_argument("--top", type=positive_integer, default=3)
    args = parser.parse_args()
    counts = None
    try:
        if args.command in ("explore", "novelty") and (args.command == "novelty" or args.novelty):
            from .novelty import PubMedCounts

            counts = PubMedCounts(args.novelty_cache, offline=args.offline)
        if args.command == "datasets":
            result = json.loads((ROOT / "research" / "datasets.json").read_text(encoding="utf-8"))
        elif args.command == "novelty":
            from .novelty import assess

            as_of = args.as_of or date.today().year
            result = assess(counts, args.concept_a, args.concept_b, as_of, args.through, rare_max=args.rare_max)
        elif args.command == "challenge":
            result = summarize(args.results_tsv)
        elif args.command == "challenge-stability":
            result = ranking_stability(args.results_tsv, Decimal(args.minimum_f1_gap))
        elif args.command == "compare-sections":
            from research.run_contextual_graph import Encoder, MODEL

            from .section_discovery import compare_sections, graph_from_comparison

            hypothetical = args.hypothetical.read_text(encoding="utf-8") if args.hypothetical else ""
            result = compare_sections(args.articles, args.question, args.dimension, Encoder(args.model), top=args.top,
                                      expansion_paths=args.expand_with, hops=args.hops, hypothetical=hypothetical,
                                      route_width=args.route_papers)
            result["model"] = MODEL
            if args.graph:
                result["graph"] = graph_from_comparison(result)
        elif args.command == "auto-discover":
            from .automatic import discover

            if args.scope != "all":
                raise ValueError("Auto-discover requires all scopes to connect chemistry and genomics.")
            papers = [paper for paper in load_papers(args.corpus, args.edition) if paper["year"] <= args.as_of]
            result = discover(papers, args.abstracts, args.top, args.minimum_edge_papers, args.all_field_pairs)
        else:
            edition = 100 if args.edition is None and args.scope == "genomics-discovery" else args.edition
            papers = load_papers(args.corpus, edition)
            if args.scope == "genomics-discovery":
                papers = [paper for paper in papers if paper.get("scope", "genomics") in {"genomics", "discovery"}]
            elif args.scope != "all":
                papers = [paper for paper in papers if paper.get("scope", "genomics") == args.scope]
            if not papers:
                raise ValueError(f"No papers have scope {args.scope!r} in this corpus.")
            if args.command == "sources":
                result = papers
            elif args.command == "evaluate":
                result = evaluate(papers, args.cutoff, args.through, args.top)
            else:
                index = EvidenceIndex([paper for paper in papers if paper["year"] <= args.as_of])
                if args.command == "concepts":
                    result = sorted(index.graph.vocab)
                else:
                    result = {"anchor": args.concept, "as_of": args.as_of, "method": args.method,
                              "candidates": index.rank(args.concept, args.method)[:args.top]}
                    if args.novelty:
                        from .novelty import assess

                        as_of = min(args.as_of, date.today().year)
                        for candidate in result["candidates"]:
                            candidate["pubmed_novelty"] = assess(
                                counts, args.concept, candidate["concept"], as_of, rare_max=args.rare_max)
    except (OSError, ValueError, KeyError, TypeError, InvalidOperation, ImportError) as error:
        parser.exit(2, f"biomed: {error}\n")
    finally:
        if counts is not None:
            counts.save()
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
