"""Exercise full-text passage retrieval and outer paper routing on a fixed prompt matrix."""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from biomed.section_discovery import DIMENSIONS, compare_in_corpus, prepare_sections
from research.run_contextual_graph import Encoder, MODEL


SCENARIOS = {
    "scorer": (
        ("How sensitive is recall to counting equivalent representations as a match?", "Different scorers may count equivalent descriptions differently."),
        ("When can partial credit explain a difference between two benchmark scores?", "A partly matched call can contribute different credit under different rules."),
        ("Can phasing disagreement alter which calls the evaluator counts as matches?", "A scoring policy can treat a phase mismatch differently from an allele mismatch."),
        ("Does changing the matching rule alter the ordering of callers?", "A ranking can shift when the same submitted calls are counted under two matching rules."),
        ("Which comparison rules matter when nearby changes are represented as separate records?", "A scorer may compare nearby records individually or evaluate their combined representation."),
        ("What should be held fixed when isolating the effect of different scorers?", "Use the same input callsets, truth set, and eligible regions when comparing scoring policies."),
    ),
    "region": (
        ("What changes when both benchmark releases use the same shared regions?", "Restrict both releases to common eligible regions to isolate changes within those regions."),
        ("How can reference-region coverage explain changes in published recall?", "A new benchmark can include regions with a different distribution of errors."),
        ("How do authors report performance in loci that are difficult to map?", "A separate stratum can expose errors hidden by a genome-wide aggregate."),
        ("What context is lost when multiple difficult-region categories are pooled?", "Overlapping region categories can have distinct performance and counts."),
        ("How do region boundary policies affect which variants enter the evaluation?", "Rules for imperfect overlap with interval boundaries can change measured counts."),
        ("What comparisons remain meaningful when region definitions use different reference builds?", "Cross-build comparisons need regions defined on a compatible reference or a documented mapping."),
    ),
    "metric": (
        ("Which counts explain a change in recall across two benchmark reports?", "Recall can change when the number of detected truth variants or total eligible truth variants changes."),
        ("How do precision and recall distinguish false positives from missed truth variants?", "Precision and recall answer different questions about the sets of submitted and truth calls."),
        ("How should sparse strata be reported when a few errors dominate the percentage?", "Report counts and show whether the estimated difference is stable in small strata."),
        ("What happens when metrics are averaged across strata instead of pooling variant counts?", "An unweighted average and a pooled ratio give different weights to strata."),
        ("What can summary scores hide about error types?", "A combined score can hide differences between missed truth calls and extra query calls."),
        ("What denominator should a paper report next to recall?", "A reproducible recall estimate reports the eligible truth count and its matched subset."),
    ),
}
CONTEXTS = ("small insertions and deletions", "single-nucleotide variants", "tandem repeats",
            "homopolymers", "low-mappability regions", "segmental duplications")


class CachedEncoder:
    def __init__(self, encoder):
        self.encoder = encoder
        self.cache = {}

    def encode(self, texts):
        missing = list(dict.fromkeys(text for text in texts if text not in self.cache))
        if missing:
            self.cache.update(zip(missing, self.encoder.encode(missing), strict=True))
        return [self.cache[text] for text in texts]


def identity(passage):
    return [passage["paper_id"], passage["locator"]]


def summarize(result, *, routed):
    pairs, paths = [], []
    for candidate in result["candidates"]:
        method, limitation = candidate["method"], candidate["possible_limitation"]
        if method["paper_id"] == limitation["paper_id"]:
            raise ValueError("Found a within-paper seed pair")
        pairs.append([identity(method), identity(limitation)])
        for path in candidate["expansion"]:
            previous = limitation["paper_node_id"]
            used = {method["paper_id"], limitation["paper_id"]}
            trail = []
            for hop in path["hops"]:
                passage, route = hop["target"], hop["via_paper"]
                if passage["paper_id"] in used or passage["paper_id"] not in result["expansion_papers"]:
                    raise ValueError("Expansion revisits a paper or leaves its declared pool")
                if routed and (route["from"], route["to"]) != (previous, passage["paper_node_id"]):
                    raise ValueError("The paper route and the passage path disagree")
                used.add(passage["paper_id"])
                previous = passage["paper_node_id"]
                trail.append(identity(passage))
            paths.append(trail)
    return {"pairs": pairs, "paths": paths}


def distinct_coverage(rows, arm, expansion_passages):
    paths = {tuple(tuple(hop) for hop in path) for row in rows for path in row["arms"][arm]["paths"]}
    destinations = {hop for path in paths for hop in path}
    return {
        "unique_expansion_passage_sequences": len(paths),
        "unique_destination_papers": len({paper for paper, _ in destinations}),
        "unique_destination_passages": len(destinations),
        "unique_destination_passages_without_dimension_keywords": sum(
            not any(pattern.search(expansion_passages[hop]) for pattern in DIMENSIONS.values()) for hop in destinations),
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--xml-dir", type=Path, required=True)
    cli.add_argument("--manifest", type=Path, required=True)
    cli.add_argument("--model", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    manifest = json.loads(args.manifest.read_text())
    sources = manifest["sources"]
    for pmc, digest in sources.items():
        if sha256((args.xml_dir / f"{pmc}.xml").read_bytes()).hexdigest() != digest:
            raise ValueError(f"File differs from recorded snapshot: {pmc}")
    seed_ids = manifest["seeds"]
    inputs = [args.xml_dir / f"{pmc}.xml" for pmc in seed_ids]
    expansion = [args.xml_dir / f"{pmc}.xml" for pmc in sorted(set(sources) - set(seed_ids))]
    corpus = prepare_sections(inputs, expansion)
    encoder = CachedEncoder(Encoder(args.model))
    rows = []
    arms = {"global": (0, False), "outer_inner": (5, False), "outer_inner_hypothetical": (5, True)}
    totals = {arm: Counter() for arm in arms}
    for dimension, prompts in SCENARIOS.items():
        for (prompt, hypothetical), context in product(prompts, CONTEXTS):
            question = f"{prompt} Consider {context} in public human benchmarks."
            row = {"dimension": dimension, "question": question, "context": context, "arms": {}}
            for arm, (width, use_hypothetical) in arms.items():
                result = compare_in_corpus(corpus, question, dimension, encoder, top=2, hops=2, route_width=width,
                                           hypothetical=hypothetical if use_hypothetical else "")
                record = summarize(result, routed=bool(width))
                row["arms"][arm] = record
                totals[arm].update(pairs=len(record["pairs"]), paths=len(record["paths"]),
                                   two_hop_paths=sum(len(path) == 2 for path in record["paths"]),
                                   prompts_with_paths=int(bool(record["paths"])))
            rows.append(row)

    expansion_text = {(passage.paper_id, passage.locator): passage.text for passage in corpus.expansion_passages}
    output = {
        "scope": "Behavioral exercise on 18 authored prompt families crossed with six contexts. No relevance labels.",
        "model": MODEL, "source_papers": len(sources), "seed_papers": len(inputs),
        "section_passages": result["section_passages"], "prompts": len(rows), "totals": totals,
        "different_routed_path_lists": sum(row["arms"]["global"]["paths"] != row["arms"]["outer_inner"]["paths"]
                                           for row in rows),
        "different_hypothetical_path_lists": sum(
            row["arms"]["outer_inner"]["paths"] != row["arms"]["outer_inner_hypothetical"]["paths"] for row in rows),
        "distinct_coverage": {arm: distinct_coverage(rows, arm, expansion_text) for arm in arms},
        "runs": rows,
    }
    args.output.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps({key: value for key, value in output.items() if key != "runs"}, indent=2))


if __name__ == "__main__":
    main()
