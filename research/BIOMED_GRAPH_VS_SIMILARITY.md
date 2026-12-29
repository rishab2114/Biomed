# Graph, similarity or learning: which finds links that science later makes?

29 December 2026. [Plan, committed first](PREREG_GRAPH_VS_SIMILARITY.md) · [Results](../benchmarks/aggregate/graph_vs_similarity.json) · [Code](run_graph_vs_similarity.py)

**Verdicts under the preregistered rules: the graph wins against similarity, and learning helps.** One preregistered number was bad: the learner's 100 most confident proposals were mostly wrong (see below).

## Setup

Six cutoffs, all 18,387–23,329 eligible concepts per cutoff, three proposals each. A proposal pairs two concepts from different fields that had never shared a PubMed article. It counts as a hit if at least one article in the next three years is indexed with both.

## Hit rates (%)

| Cutoff | Learned | Graph | Graph + similarity | Similarity (modern) | Similarity (time-safe) | Random |
|---|---|---|---|---|---|---|
| 2007 | – | 21.8 | 16.3 | 6.9 | 4.1 | 1.3 |
| 2010 | 31.9 | 20.2 | 15.8 | 6.7 | 4.2 | 1.1 |
| 2013 | 29.6 | 17.3 | 13.6 | 5.6 | 3.5 | 1.0 |
| 2016 | 24.9 | 14.4 | 11.0 | 4.3 | 2.7 | 0.8 |
| 2019 | 18.6 | 9.5 | 7.6 | 3.1 | 1.9 | 0.5 |
| 2022 | 11.9 | 5.5 | 4.3 | 1.7 | 1.0 | 0.3 |

## Preregistered contrasts (percentage points, 95% concept bootstrap)

| Contrast | Difference | Windows positive |
|---|---|---|
| Graph − similarity | +10.05 (9.62 to 10.47) | 6 of 6 |
| The same after equally-common controls | +8.72 (8.31 to 9.15) | 6 of 6 |
| Graph + similarity − similarity | +6.69 (6.38 to 7.01) | 6 of 6 |
| Graph + similarity − graph | −3.35 (−3.73 to −2.99) | 0 of 6 |
| Learned − combined | +12.93 (12.30 to 13.64) | 5 of 5 |
| The same after equally-common controls | +12.14 (11.48 to 12.85) | 5 of 5 |
| Learned − graph | +10.01 (9.27 to 10.80) | 5 of 5 |

With the stricter outcome (three or more articles) every contrast keeps its sign, but rates are small: in 2022, 1.05% learned, 0.37% graph, 0.08% similarity. Mixing similarity into the graph made it worse.

## The failure: false certainty

The plan also asked for the hit rate of the most confident proposals. For the learned ranker:

| Cutoff | Top 100 | Top 1,000 |
|---|---|---|
| 2010 | 0% | 60% |
| 2013 | 18% | 70% |
| 2016 | 30% | 64% |
| 2019 | 0% | 47% |
| 2022 | 0% | 26% |

A few hundred proposals got a probability near 1 and almost none came true. The default model over-reacts to rare combinations of values. Below that group the probabilities are roughly right up to 2016 and too high in 2019 and 2022.

**Exploratory, after seeing the results:** one standard regularization, chosen once and not tuned, removed the problem. The top 100 then hit 90%, 88%, 87%, 66% and 27%, and overall rates barely moved ([results](../benchmarks/aggregate/learned_ranker_exploration.json)). This needs confirmation on new data.

## What the learner uses

Also exploratory. Leaving out one group of features, the 2022 hit rate changed from 12.0% to:

- 5.7% without **recent growth** (the share of each concept's articles from the last three years),
- 11.1% without the graph score and bridge count,
- 11.7% without popularity, and 12.0% without similarity.

So most of the gain comes from knowing which topics are **growing**. The learner largely predicts where attention is moving.

## What this does not show

- **Not that the proposals are good experiments.** Being indexed together is not a tested or useful link. In the earlier review, 0 of 12 sampled graph proposals had direct source support. Many hits are generic, such as a disease paired with a fashionable method.
- **The graph has a home advantage:** it and the outcome both come from co-indexing. Similarity uses only text, and only one small general embedding model was tested.
- MeSH terms on old articles were re-mapped, and NLM automated much of its indexing in 2022. Rates fall over time for every method; we did not establish why.
- The last window covers 2023–2025, so late-indexed articles may be missing.

## Evidence type

A preregistered comparison on existing public data, run and checked by the same team. Not an independent evaluation.

## Next

Dated forecasts from data up to 2025, then a blinded expert review of a random sample of learned, graph and random proposals. Expert judgement of usefulness is the missing evidence.
