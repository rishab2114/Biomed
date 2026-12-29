# Preregistration: does the graph find overlooked links better than a similar-meaning search?

Committed on 29 December 2026, **before any similarity score or any new pair count was computed**.

## Why

The graph beat equally common concepts in the [frequency-matched test](BIOMED_FREQUENCY_MATCHED_BRIDGE.md), but that report left the key comparison open. The upgraded Cross Engine (`e7ac5fc`) found that its path score did not beat plain concept similarity, and its 40-question main run found no detectable difference between graph paths and retrieval (3.75% against 2.75%, p = 0.43). This is a much larger test of the same question.

## Data

- The whole PubMed 2026 baseline: publication year and MeSH descriptors for each article, as scanned before.
- **Six cutoffs with separate three-year outcome windows:** 2007, 2010, 2013, 2016, 2019 and 2022. The last window is 2023–2025.
- The MeSH vocabulary **of each cutoff year**, so later concepts cannot enter.
- **Every proposable concept is an anchor**, instead of a sample of 1,000.

Concept rules are unchanged: 100–50,000 articles up to the cutoff, bridges with at least 100. Candidates are from a different top-level MeSH category and share **zero** articles with the anchor.

## Arms (3 proposals per anchor, from the same candidates)

1. **Graph:** the two-hop path score, unchanged.
2. **Meaning (modern):** cosine similarity of `bge-small-en-v1.5` embeddings of the concept name and its scope note from that year's MeSH. The model was trained on later text, so it may know later links. That bias **favours similarity**.
3. **Meaning (time-safe):** TF-IDF and a 200-dimension SVD on the same text, fitted on that year's MeSH only.
4. **Combined:** reciprocal-rank fusion (k = 60) of arms 1 and 2.
5. **Controls:** for arms 1 and 2, an equally common candidate drawn from the 20 nearest by article count (25% caliper). Also uniform random.

## Outcomes

- **Primary:** at least one article indexed with both concepts in the window.
- **Stricter:** at least three.

## Decision rule

Pairs count once per arm and window. The estimate is the mean of the six window differences. Intervals come from a bootstrap over concepts (1,000 resamples), keeping each concept's weight the same in every window.

- **The graph wins** if graph − meaning (modern) is above zero with the interval excluding zero, it is positive in at least 5 of 6 windows, **and** the same holds after subtracting each arm's own equally-common control. The last condition stops an arm winning by picking common concepts.
- **Similarity wins** if the interval for graph − meaning (modern) is below zero. Then BioMed should use similarity, and stop claiming that the graph is special for finding links.
- **Otherwise** no clear winner, and the simpler method is preferred.
- **Does the graph add anything?** Combined − meaning (modern) above zero, interval excluding zero.
- If the graph beats only the time-safe arm, the comparison is reported as unresolved because of model leakage.

## Limits known in advance

- The graph's own results at 2020 and 2022 are known for 1,000 anchors each. The similarity results are not known at any cutoff.
- The graph and the outcome are both co-indexing, which may favour the graph. Similarity uses only text.
- Co-indexing is not proof that a link was tested or useful. MeSH terms on old articles were re-mapped, and NLM automated much of its indexing in 2022.
- A small general embedding model is used. A larger or biomedical one could do better.

## Deviations

None so far.
