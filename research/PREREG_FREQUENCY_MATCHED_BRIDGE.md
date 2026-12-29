# Preregistration: does the graph beat a frequency-matched control on cross-field links?

Fixed and committed on 29 December 2026, **before any MeSH pair count was computed**. Later changes go under "Deviations" with the reason.

## Question

The [first cross-field test](PREREG_CROSS_FIELD_BRIDGE.md) passed against uniform random pairs, but the random pairs were rarer concepts, and frequent concepts are co-studied more often. [Its report](BIOMED_CROSS_FIELD_BRIDGE.md) left two problems open: no frequency-matched control, and a 71-concept vocabulary chosen in 2026. This test addresses both.

## Data

- **Articles:** the whole PubMed 2026 baseline (1,334 files). For each article: publication year and MeSH descriptors.
- **Vocabulary:** the MeSH descriptor file *of the cutoff year* (desc2020, desc2022), so later terms cannot enter. Topical descriptors only (class 1).
- **Field:** the set of top-level MeSH tree categories of a descriptor. Allowed: A, B, C, D, E, F, G, H, J, L. A pair is **cross-field** if the two sets do not overlap.
- **Proposable concepts:** 100 to 50,000 articles up to the cutoff. **Bridge concepts:** any vocabulary descriptor with at least 100 articles.

## Design

- **Cutoffs:** 2022 (outcome window 2023–2025, primary) and 2020 (window 2021–2023, replication).
- **Anchors:** 1,000 proposable concepts, drawn with seed `20261229:<cutoff>`.
- **Eligible candidates:** cross-field, proposable, and **zero** shared articles with the anchor up to the cutoff.
- **Graph arm:** the 3 eligible candidates with the highest two-hop score, Σ_b w(a,b)·w(b,c), w = shared / √(n_a·n_b). Same formula as before.
- **Controls:** for each graph proposal (a, c), one other candidate for the same anchor. Never one of the anchor's graph picks, and never used twice for one anchor.
  1. **Frequency-matched (primary):** a random draw from the 20 eligible candidates whose article count is closest to c's on a log scale. The anchor is the same, so this matches expected co-occurrence, more tightly than the decile first planned.
  2. **Frequency- and trend-matched:** the same, with distance over log total count *and* log count in the last 3 years before the cutoff. It guards against the graph merely choosing growing topics.
  3. **Popularity:** the 3 eligible candidates with the most articles.
  4. **Uniform random:** 3 eligible candidates.
- **Caliper:** a matched control whose count differs from c's by more than 25% is dropped together with its graph proposal.
- **Outcome:** at least one article indexed with both descriptors in the later window.

## Analysis and decision rule

- Each unordered pair counts once per arm. The 95% interval is a concept-cluster bootstrap (5,000 resamples; a pair's weight is the product of its two endpoints' multiplicities).
- **Pass:** graph minus frequency-matched is above zero, with the interval excluding zero, at **both** cutoffs.
- **Fail:** the interval includes or lies below zero at either cutoff. The earlier "pass" is then to be described as a frequency effect.
- **Trend-matched control:** if the primary passes but this fails, the conclusion is "the graph finds growing topics", not "path structure helps".
- **Popularity and uniform random** are reported whatever they show.

## Secondary: the original 71 concepts

The same control on the committed 71-concept proposals, drawing from the 5 nearest candidates by article count with the same caliper. Most outcomes there are already known and the vocabulary is small, so it is **descriptive** and cannot change the decision.

## Limits known in advance

- Co-indexing is not proof that a link was tested or useful.
- Old articles carry re-mapped MeSH terms, and NLM automated much of its indexing in 2022. Both affect every arm.
- The two cutoffs overlap, so they are not independent.
- 2025 articles may be incompletely indexed in the baseline.

## Deviations

None so far.
