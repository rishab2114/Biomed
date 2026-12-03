"""Verify and summarize the corpus-by-depth retrieval grid."""

import argparse
import json
from pathlib import Path
from statistics import mean

from biomed.engine import load_papers
from research.summarize_phase2_proposals import KNOWN


SIZES = (300, 600, 1200)
DEPTHS = (30, 60, 90, 130)
ARMS = ("graph", "keyword", "popularity")


def endpoints(records):
    return {(row["question_id"], row["arm"]): set(row["pmids"]) for row in records}


def summarize(directory, size, depths):
    eligible = {row["id"] for row in load_papers(directory / f"papers_{size}.json")}
    baseline = None
    runs = {}
    examples = {}
    for depth in depths:
        audit = json.loads((directory / "results" / f"{size}-{depth}-audit.json").read_text())
        cards = json.loads((directory / "results" / f"{size}-{depth}-cards.json").read_text())["cards"]
        by_card = {card["packet_id"]: card for card in cards}
        rows = audit["records"]
        if len(eligible) != size or len(rows) != 30 or len(by_card) != 30:
            raise ValueError(f"unexpected corpus, retrieval, or proposal count for {size}/{depth}")
        source_lists = endpoints(rows)
        for row in rows:
            if (len(row["pmids"]) != 6 or len(set(row["pmids"])) != 6
                    or not set(row["pmids"]) <= eligible
                    or by_card[row["packet_id"]]["source_pmids"] != row["pmids"]):
                raise ValueError(f"wrong evidence packet for {size}/{depth}")
        if baseline is None:
            baseline = source_lists
        graph = [row for row in rows if row["arm"] == "graph"]
        routes = [a for row in graph for a in row["diagnostic"]["exploration"].values()]
        longest = max(routes, key=lambda route: route["deepest_hop"])
        if longest["deepest_hop"] > depth:
            raise ValueError("traversal exceeded its depth limit")
        for route in routes:
            path = route["deepest_path"]
            if path and (len(path["edges"]) != route["deepest_hop"]
                         or len(set(path["terms"])) != len(path["terms"])
                         or any(len(set(edge["pmids"])) < 2 or not set(edge["pmids"]) <= eligible
                                for edge in path["edges"])):
                raise ValueError("deepest route violates path or support checks")
        if any(pmids != baseline[question, arm] for (question, arm), pmids in source_lists.items()
               if arm != "graph"):
            raise ValueError("non-graph retrieval changed with depth")
        hits = {arm: sum(by_card[row["packet_id"]].get("roles_with_matches") == 2
                         for row in rows if row["arm"] == arm)
                for arm in ARMS}
        controls = {arm: sum(bool(set(row["pmids"]) & KNOWN.get(row["question_id"], set()))
                             for row in rows if row["arm"] == arm)
                    for arm in ARMS}
        changes = [{"question": question, "added": sorted(pmids - baseline[question, arm]),
                    "removed": sorted(baseline[question, arm] - pmids)}
                   for (question, arm), pmids in source_lists.items()
                   if arm == "graph" and pmids != baseline[question, arm]]
        runs[str(depth)] = {
            "deepest_hop": longest["deepest_hop"], "question_anchors": len(routes),
            "reached_anchor_candidate_pairs": sum(a["candidate_terms_reached"] for a in routes),
            "examined_extensions": sum(a["examined_extensions"] for a in routes),
            "mean_graph_papers_outside_keyword": mean(
                len(source_lists[row["question_id"], "graph"] - source_lists[row["question_id"], "keyword"])
                for row in graph
            ),
            "both_roles_out_of_eight": hits, "known_controls_out_of_two": controls,
            "changed_graph_packets_vs_30": changes,
            "retrieval": [{"question": row["question_id"], "method": row["arm"], "pmids": row["pmids"]}
                          for row in rows],
        }
        examples[str(depth)] = longest["deepest_path"]
    return {"runs": runs, "deepest_examples": examples}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--sizes", nargs="+", choices=SIZES, type=int, default=SIZES)
    args = cli.parse_args()
    print(json.dumps({str(size): summarize(args.directory, size, DEPTHS) for size in args.sizes},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
