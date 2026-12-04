"""PubMed-wide novelty replay: were the links each method proposed new to PubMed, and were they studied later?

For every concept in the corpus frozen at the cutoff year, each method proposes its top-k concepts that never
co-occur with it in that corpus. A seeded random choice among the same eligible concepts is the control.
Each proposed pair is checked against all of PubMed (exact title/abstract phrases, publication years up to the
cutoff), then for shared records in the years after the cutoff.

Live counts are cached in research/pubmed_novelty_cache.json. With --offline the replay reruns from that cache
alone, so the committed aggregate can be checked without network access.
"""

import argparse
import json
import math
import random
from collections import Counter
from pathlib import Path

from biomed.engine import METHODS, EvidenceIndex, load_papers
from biomed.novelty import LABELS, PubMedCounts, assess

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "research" / "pubmed_novelty_cache.json"
OUTPUT = ROOT / "benchmarks" / "aggregate" / "pubmed_novelty_replay.json"
ARMS = (*METHODS, "random")
NOVEL = ("unexplored", "rare")


def wilson(successes, n, z=1.959963984540054):
    if n == 0:
        return None
    p = successes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(centre - half, 6), round(centre + half, 6)]


def realised_rate(rows):
    return sum(row["after"]["studied_later"] for row in rows) / len(rows) if rows else None


def robustness(chosen, assessed, fields, seed, resamples=5000):
    """Checks against three confounders: concept frequency, field, and clustering of proposals within an anchor."""
    def novel_rows(arm):
        return [(anchor, assessed[tuple(sorted((anchor, c)))]) for anchor, cs in chosen[arm].items() for c in cs
                if assessed[tuple(sorted((anchor, c)))]["label"] in NOVEL]

    pooled = sorted({id(row): row["expected_together_if_independent"]
                     for arm in ARMS for _, row in novel_rows(arm)}.values())
    cuts = [pooled[len(pooled) // 3], pooled[2 * len(pooled) // 3]]
    tertiles = {}
    for arm in ARMS:
        bins = [[0, 0], [0, 0], [0, 0]]
        for _, row in novel_rows(arm):
            expected = row["expected_together_if_independent"]
            index = 0 if expected < cuts[0] else 1 if expected < cuts[1] else 2
            bins[index][0] += row["after"]["studied_later"]
            bins[index][1] += 1
        tertiles[arm] = [{"studied_later": s, "novel": n} for s, n in bins]
    anchors = sorted(chosen["graph"])
    grouped = {arm: {anchor: [] for anchor in anchors} for arm in ARMS}
    for arm in ARMS:
        for anchor, row in novel_rows(arm):
            grouped[arm][anchor].append(row)
    rng = random.Random(f"{seed}:bootstrap")
    draws = [[rng.choice(anchors) for _ in anchors] for _ in range(resamples)]
    def same_field(row):
        return fields[row["pair"][0]] == fields[row["pair"][1]]

    def compare(keep):
        differences = {}
        for other in ("random", "lexical", "popularity"):
            def gap(sample):
                mine = [r for a in sample for r in grouped["graph"][a] if keep(r)]
                theirs = [r for a in sample for r in grouped[other][a] if keep(r)]
                if not mine or not theirs:
                    return None
                return realised_rate(mine) - realised_rate(theirs)

            observed = gap(anchors)
            samples = sorted(value for value in (gap(draw) for draw in draws) if value is not None)
            differences[f"graph_minus_{other}"] = {
                "difference": None if observed is None else round(observed, 6),
                "anchor_bootstrap_95": [round(samples[int(0.025 * len(samples))], 6),
                                        round(samples[int(0.975 * len(samples))], 6)] if samples else None,
            }
        return differences

    by_field = {}
    for arm in ARMS:
        rows = [row for _, row in novel_rows(arm)]
        by_field[arm] = {
            stratum: {"novel": len(kept), "studied_later": sum(row["after"]["studied_later"] for row in kept)}
            for stratum, kept in (("same_field", [r for r in rows if same_field(r)]),
                                  ("cross_field", [r for r in rows if not same_field(r)]))
        }
    return {"expected_together_tertile_cuts": cuts, "novel_by_expected_tertile": tertiles,
            "novel_by_field": by_field,
            "anchor_clustered_differences": compare(lambda row: True),
            "anchor_clustered_differences_same_field_only": compare(same_field),
            "bootstrap_resamples": resamples}


def concept_fields(papers):
    """Assign each concept the corpus scope (genomics, chemistry, discovery) of most of its papers."""
    tallies = {}
    for paper in papers:
        for concept in paper["concepts"]:
            # The 14 original seed papers carry no scope; all are GIAB genomics benchmarking papers.
            tallies.setdefault(concept, Counter())[paper.get("scope", "genomics")] += 1
    return {concept: min(tally, key=lambda scope: (-tally[scope], scope)) for concept, tally in tallies.items()}


def proposals(cutoff, top, seed):
    papers = [paper for paper in load_papers() if paper["year"] <= cutoff]
    index = EvidenceIndex(papers)
    out = {arm: {} for arm in ARMS}
    for anchor in sorted(index.graph.vocab):
        ranked = {method: index.rank(anchor, method) for method in METHODS}
        eligible = [entry["concept"] for entry in ranked["graph"]]
        if len(eligible) < top:
            continue
        for method in METHODS:
            out[method][anchor] = [entry["concept"] for entry in ranked[method][:top]]
        out["random"][anchor] = random.Random(f"{seed}:{anchor}").sample(sorted(eligible), top)
    return out, concept_fields(papers)


def run(cutoff, through, top, seed, counts, rare_max):
    chosen, fields = proposals(cutoff, top, seed)
    assessed = {}
    for arm in ARMS:
        for anchor, candidates in chosen[arm].items():
            for candidate in candidates:
                pair = tuple(sorted((anchor, candidate)))
                if pair not in assessed:
                    assessed[pair] = assess(counts, *pair, as_of=cutoff, through=through, rare_max=rare_max)
    summary = {}
    for arm in ARMS:
        rows = [assessed[tuple(sorted((anchor, c)))] for anchor, cs in chosen[arm].items() for c in cs]
        labels = Counter(row["label"] for row in rows)
        novel = [row for row in rows if row["label"] in NOVEL]
        realised = sum(row["after"]["studied_later"] for row in novel)
        cross = [row for row in novel if fields[row["pair"][0]] != fields[row["pair"][1]]]
        unexplored = [row for row in rows if row["label"] == "unexplored"]
        unexplored_realised = sum(row["after"]["studied_later"] for row in unexplored)
        summary[arm] = {
            "proposals": len(rows),
            "labels_at_cutoff": {label: labels.get(label, 0) for label in LABELS},
            "novel_at_cutoff": len(novel),
            "novel_studied_later": realised,
            "novel_studied_later_rate": realised / len(novel) if novel else None,
            "novel_studied_later_wilson_95": wilson(realised, len(novel)),
            "novel_cross_field": len(cross),
            "novel_cross_field_studied_later": sum(row["after"]["studied_later"] for row in cross),
            "unexplored_studied_later": unexplored_realised,
            "unexplored_studied_later_rate": unexplored_realised / len(unexplored) if unexplored else None,
            "unexplored_studied_later_wilson_95": wilson(unexplored_realised, len(unexplored)),
        }
    return {
        "description": __doc__.strip().splitlines()[0],
        "corpus": "research/papers.json (curated concept tags)",
        "cutoff_year": cutoff,
        "studied_later_window": [cutoff + 1, through],
        "top_k_per_anchor": top,
        "random_seed": seed,
        "rare_max": rare_max,
        "minimum_concept_records": 5,
        "anchors": len(chosen["graph"]),
        "unique_pairs_checked": len(assessed),
        "concept_fields": dict(sorted(fields.items())),
        "arms": summary,
        "robustness": robustness(chosen, assessed, fields, seed),
        "proposals": {arm: chosen[arm] for arm in ARMS},
        "pairs": [assessed[pair] for pair in sorted(assessed)],
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--cutoff", type=int, default=2022)
    cli.add_argument("--through", type=int, default=2025)
    cli.add_argument("--top", type=int, default=3)
    cli.add_argument("--seed", type=int, default=20261204)
    cli.add_argument("--rare-max", type=int, default=5)
    cli.add_argument("--cache", type=Path, default=CACHE)
    cli.add_argument("--output", type=Path, default=OUTPUT)
    cli.add_argument("--offline", action="store_true", help="Use only cached PubMed counts")
    cli.add_argument("--check", action="store_true", help="Rerun offline and compare with the committed output")
    args = cli.parse_args()
    counts = PubMedCounts(args.cache, offline=args.offline or args.check)
    try:
        result = run(args.cutoff, args.through, args.top, args.seed, counts, args.rare_max)
    finally:
        if not (args.offline or args.check):
            counts.save()
    text = json.dumps(result, indent=1, sort_keys=True) + "\n"
    if args.check:
        if args.output.read_text(encoding="utf-8") != text:
            raise SystemExit(f"{args.output} differs from an offline rerun")
        print(f"{args.output.relative_to(ROOT)} matches an offline rerun from the cache")
        return
    args.output.write_text(text, encoding="utf-8")
    for arm, row in result["arms"].items():
        print(f"{arm:11} proposals {row['proposals']:3}  novel {row['novel_at_cutoff']:3}  "
              f"studied later {row['novel_studied_later']:3}  rate {row['novel_studied_later_rate']}")


if __name__ == "__main__":
    main()
