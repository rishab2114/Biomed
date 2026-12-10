"""Cross-field bridge results counted once per unique concept pair, with dependence-aware intervals.

Added 9 December 2026 after an external audit. The preregistered analysis (run_pubmed_bridge.py) scores
proposals per anchor. Two anchors can propose the same unordered pair (A -> B and B -> A), which then counts
twice, and an anchor bootstrap does not treat the two copies as one observation. This reanalysis reads only the
committed outputs, benchmarks/aggregate/pubmed_bridge_{2020,2022}.json, and reports:

- unique-pair rates per arm;
- a bootstrap over unique pairs (arms resampled separately);
- a concept-cluster bootstrap: concepts are resampled, and each pair is weighted by the product of its two
  endpoints' multiplicities, so dependence through any shared concept is kept;
- a frequency-stratified comparison: unique pairs are cut into tertiles of expected co-mention under
  independence (pooled over arms), and random and popularity are reweighted to the graph arm's tertile mix.

None of this is preregistered. It does not replace the preregistered result; it qualifies it.

  python3 -m research.evaluate_bridge_dependence [--check]
"""

import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "benchmarks" / "aggregate" / "pubmed_bridge_{cutoff}.json"
OUTPUT = ROOT / "benchmarks" / "aggregate" / "pubmed_bridge_dependence.json"
ARMS = ("graph", "popularity", "random")
RESAMPLES = 5000


def interval(values):
    values = sorted(values)
    return [round(values[int(0.025 * len(values))], 6), round(values[int(0.975 * len(values))], 6)]


def analyse(result, seed):
    hit = {tuple(p["pair"]): p["studied_later"] for p in result["proposed_pairs"]}
    expected = {tuple(p["pair"]): p["expected_together_if_independent"] for p in result["proposed_pairs"]}
    unique = {arm: sorted({tuple(sorted((a, c))) for a, cs in result["proposals"][arm].items() for c in cs})
              for arm in ARMS}

    def rate(pairs):
        return sum(hit[p] for p in pairs) / len(pairs)

    out = {"arms": {arm: {"proposals": result["arms"][arm]["proposals"], "unique_pairs": len(unique[arm]),
                          "unique_studied_later": sum(hit[p] for p in unique[arm]),
                          "unique_rate": round(rate(unique[arm]), 6)} for arm in ARMS}}

    pooled = sorted({p for arm in ARMS for p in unique[arm]}, key=lambda p: (expected[p], p))
    cuts = [expected[pooled[len(pooled) // 3]], expected[pooled[2 * len(pooled) // 3]]]

    def tertile(p):
        return 0 if expected[p] <= cuts[0] else 1 if expected[p] <= cuts[1] else 2

    by_tertile = {arm: [[p for p in unique[arm] if tertile(p) == t] for t in range(3)] for arm in ARMS}
    graph_mix = [len(t) / len(unique["graph"]) for t in by_tertile["graph"]]
    out["frequency_tertiles"] = {
        "expected_co_mention_cuts": [round(c, 6) for c in cuts],
        "studied_later_by_tertile": {arm: [f"{sum(hit[p] for p in t)}/{len(t)}" for t in by_tertile[arm]]
                                     for arm in ARMS}}
    concepts = sorted({c for p in pooled for c in p})
    for other in ("random", "popularity"):
        rng = random.Random(f"{seed}:pairs:{other}")
        pair_boot = [rate([rng.choice(unique["graph"]) for _ in unique["graph"]])
                     - rate([rng.choice(unique[other]) for _ in unique[other]]) for _ in range(RESAMPLES)]
        rng = random.Random(f"{seed}:concepts:{other}")
        cluster = []
        for _ in range(RESAMPLES):
            m = {}
            for c in (rng.choice(concepts) for _ in concepts):
                m[c] = m.get(c, 0) + 1
            rates = []
            for arm in ("graph", other):
                w = [m.get(a, 0) * m.get(b, 0) for a, b in unique[arm]]
                if sum(w):
                    rates.append(sum(wi * hit[p] for wi, p in zip(w, unique[arm])) / sum(w))
            if len(rates) == 2:
                cluster.append(rates[0] - rates[1])
        cells = by_tertile[other]
        if all(cells):
            standardised = sum(graph_mix[t] * rate(cells[t]) for t in range(3))
            stratified = round(rate(unique["graph"]) - standardised, 6)
        else:
            stratified = None  # an empty tertile cannot be reweighted
        out[f"graph_minus_{other}"] = {
            "anchor_level_preregistered": result["primary_graph_minus_random" if other == "random"
                                                 else "secondary_graph_minus_popularity"],
            "unique_pair_difference": round(rate(unique["graph"]) - rate(unique[other]), 6),
            "unique_pair_bootstrap_95": interval(pair_boot),
            "concept_cluster_bootstrap_95": interval(cluster),
            "frequency_standardised_difference": stratified}
    return out


def build():
    out = {"description": __doc__.strip().splitlines()[0], "resamples": RESAMPLES, "cutoffs": {}}
    for cutoff in (2022, 2020):
        result = json.loads(SOURCE.with_name(f"pubmed_bridge_{cutoff}.json").read_text(encoding="utf-8"))
        out["cutoffs"][str(cutoff)] = analyse(result, f"20261209:{cutoff}")
    return out


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    text = json.dumps(build(), indent=1, sort_keys=True) + "\n"
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != text:
            raise SystemExit(f"{OUTPUT} differs from the committed bridge outputs")
        print(f"{OUTPUT.relative_to(ROOT)} matches")
        return
    OUTPUT.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
