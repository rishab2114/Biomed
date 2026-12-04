"""Cross-field link proposals from a PubMed-wide concept graph, checked against later PubMed co-mention.

Preregistered in research/PREREG_CROSS_FIELD_BRIDGE.md before any pair count was retrieved.

The local corpus is three sub-corpora with few shared papers, so its graph reaches almost no cross-field
pairs. Here the graph is built from PubMed itself: for the 71 fixed concepts, every pair's shared record
count up to the cutoff year gives an edge weight (Ochiai: shared / sqrt(n_a * n_b)). The score of an
unexplored pair (a, c) is the sum over bridge concepts b of w(a, b) * w(b, c).

For each anchor, every arm proposes 3 concepts from other fields that share no PubMed record with the anchor
up to the cutoff. Outcome: at least one shared record in the following years.
"""

import argparse
import json
import math
import random
from pathlib import Path

from biomed.novelty import EARLIEST_YEAR, PubMedCounts, date_filter, phrase

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "research" / "pubmed_novelty_cache.json"
FIELDS = ROOT / "research" / "cross_field_concepts.json"
OUTPUT = ROOT / "benchmarks" / "aggregate" / "pubmed_bridge_{cutoff}.json"
ARMS = ("graph", "popularity", "random")
MINIMUM_RECORDS = 5


def pair_query(a, b, start, end):
    a, b = sorted((a, b))
    return f"{phrase(a)} AND {phrase(b)} AND {date_filter(start, end)}"


def concept_query(a, start, end):
    return f"{phrase(a)} AND {date_filter(start, end)}"


def build_graph(counts, concepts, cutoff):
    n = {c: counts.count(concept_query(c, EARLIEST_YEAR, cutoff)) for c in concepts}
    mapped = sorted(c for c in concepts if n[c] >= MINIMUM_RECORDS)
    shared = {}
    for i, a in enumerate(mapped):
        for b in mapped[i + 1:]:
            shared[(a, b)] = counts.count(pair_query(a, b, EARLIEST_YEAR, cutoff))
    weight = {}
    for (a, b), together in shared.items():
        if together:
            w = together / math.sqrt(n[a] * n[b])
            weight.setdefault(a, {})[b] = w
            weight.setdefault(b, {})[a] = w
    return n, mapped, shared, weight


def path_score(weight, a, c):
    left, right = weight.get(a, {}), weight.get(c, {})
    return sum(left[b] * right[b] for b in sorted(left.keys() & right.keys()))


def proposals(n, mapped, shared, weight, fields, top, seed):
    out = {arm: {} for arm in ARMS}
    for anchor in mapped:
        eligible = sorted(c for c in mapped if fields[c] != fields[anchor]
                          and shared[tuple(sorted((anchor, c)))] == 0)
        if len(eligible) < top:
            continue
        graph = sorted(eligible, key=lambda c: (-path_score(weight, anchor, c), c))
        popular = sorted(eligible, key=lambda c: (-n[c], c))
        out["graph"][anchor] = graph[:top]
        out["popularity"][anchor] = popular[:top]
        out["random"][anchor] = random.Random(f"{seed}:{anchor}").sample(eligible, top)
    return out


def bootstrap(per_anchor, first, second, seed, resamples):
    anchors = sorted(per_anchor[first])

    def rate(arm, sample):
        hits = [hit for a in sample for hit in per_anchor[arm][a]]
        return sum(hits) / len(hits)

    rng = random.Random(f"{seed}:bootstrap:{first}:{second}")
    samples = sorted(rate(first, d) - rate(second, d)
                     for d in ([rng.choice(anchors) for _ in anchors] for _ in range(resamples)))
    return {"difference": round(rate(first, anchors) - rate(second, anchors), 6),
            "anchor_bootstrap_95": [round(samples[int(0.025 * resamples)], 6),
                                    round(samples[int(0.975 * resamples)], 6)]}


def run(counts, fields, cutoff, through, top=3, seed=20261204, resamples=5000):
    concepts = sorted(fields)
    n, mapped, shared, weight = build_graph(counts, concepts, cutoff)
    total = counts.count(date_filter(EARLIEST_YEAR, cutoff))
    chosen = proposals(n, mapped, shared, weight, fields, top, seed)
    pairs, per_anchor = {}, {arm: {} for arm in ARMS}
    for arm in ARMS:
        for anchor, candidates in chosen[arm].items():
            per_anchor[arm][anchor] = []
            for c in candidates:
                a, b = sorted((anchor, c))
                if (a, b) not in pairs:
                    later = counts.count(pair_query(a, b, cutoff + 1, through))
                    pairs[(a, b)] = {
                        "pair": [a, b], "fields": [fields[a], fields[b]],
                        "records_before": [n[a], n[b]],
                        "expected_together_if_independent": n[a] * n[b] / total,
                        "path_score": path_score(weight, a, b),
                        "together_after": later, "studied_later": later > 0,
                    }
                per_anchor[arm][anchor].append(pairs[(a, b)]["studied_later"])
    summary = {}
    for arm in ARMS:
        hits = [h for values in per_anchor[arm].values() for h in values]
        rows = [pairs[tuple(sorted((a, c)))] for a, cs in chosen[arm].items() for c in cs]
        summary[arm] = {
            "proposals": len(hits),
            "studied_later": sum(hits),
            "studied_later_rate": sum(hits) / len(hits),
            "median_expected_together": sorted(r["expected_together_if_independent"] for r in rows)[len(rows) // 2],
        }
    graph_hit = per_anchor["graph"]
    return {
        "description": __doc__.strip().splitlines()[0],
        "preregistration": "research/PREREG_CROSS_FIELD_BRIDGE.md",
        "cutoff_year": cutoff,
        "studied_later_window": [cutoff + 1, through],
        "top_k_per_anchor": top,
        "random_seed": seed,
        "minimum_concept_records": MINIMUM_RECORDS,
        "concepts_mapped": len(mapped),
        "pairs_with_shared_records_before": sum(v > 0 for v in shared.values()),
        "pairs_checked": len(shared),
        "anchors": len(graph_hit),
        "arms": summary,
        "primary_graph_minus_random": bootstrap(per_anchor, "graph", "random", seed, resamples),
        "secondary_graph_minus_popularity": bootstrap(per_anchor, "graph", "popularity", seed, resamples),
        "proposals": chosen,
        "proposed_pairs": [pairs[p] for p in sorted(pairs)],
    }


def rounded(value):
    if isinstance(value, float):
        return round(value, 10)
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    if isinstance(value, list):
        return [rounded(v) for v in value]
    return value


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--cutoff", type=int, default=2022)
    cli.add_argument("--through", type=int, default=2025)
    cli.add_argument("--cache", type=Path, default=CACHE)
    cli.add_argument("--offline", action="store_true")
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    fields = json.loads(FIELDS.read_text(encoding="utf-8"))["fields"]
    counts = PubMedCounts(args.cache, offline=args.offline or args.check)
    output = Path(str(OUTPUT).format(cutoff=args.cutoff))
    try:
        result = rounded(run(counts, fields, args.cutoff, args.through))
    finally:
        if not (args.offline or args.check):
            counts.save()
    text = json.dumps(result, indent=1, sort_keys=True) + "\n"
    if args.check:
        if output.read_text(encoding="utf-8") != text:
            raise SystemExit(f"{output} differs from an offline rerun")
        print(f"{output.relative_to(ROOT)} matches an offline rerun from the cache")
        return
    output.write_text(text, encoding="utf-8")
    for arm, row in result["arms"].items():
        print(f"{arm:11} {row['studied_later']:3}/{row['proposals']:3}  rate {row['studied_later_rate']:.3f}")
    print("graph - random", result["primary_graph_minus_random"])


if __name__ == "__main__":
    main()
