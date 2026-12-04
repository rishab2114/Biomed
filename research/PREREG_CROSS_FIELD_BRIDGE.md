# Preregistration: cross-field links from a PubMed-wide concept graph

This plan was fixed and committed on 4 December 2026, **before any pair count for this test was retrieved**. The commit that adds this file precedes the commit that adds the results. Any change made after the data are seen will be listed under "Deviations" with its reason.

## Question

The [PubMed novelty replay](BIOMED_PUBMED_NOVELTY.md) found that graph proposals from the local corpus are studied later more often than random ones, but almost all of them pair concepts from the same field. This test asks whether a 2-hop concept graph helps among **cross-field** pairs. Those are the "links a human would not combine" that BioMed is meant to find.

## Data

- **Concepts:** the 71 concepts of `research/papers.json`. Each has a field (genomics benchmarking, chemistry and measurement, or discovery methods), frozen in [`cross_field_concepts.json`](cross_field_concepts.json).
- **Counts:** PubMed record counts from NCBI esearch, matching each concept as an exact phrase in titles and abstracts. These are the same queries and the same cache as the novelty replay.
- **Mapped concepts:** those with at least 5 records up to the cutoff.
- **Graph:** built from every pair of mapped concepts, using shared record counts up to the cutoff.
  - Edge weight: Ochiai, shared / √(n_a·n_b).
  - Score of a pair (a, c): Σ_b w(a,b)·w(b,c) over bridge concepts b.

## Design

- **Cutoffs:**
  - Primary: 2022, with a later window of 2023–2025.
  - Replication: 2020, with a later window of 2021–2023.
- **Anchors:** every mapped concept with at least 3 eligible candidates.
- **Eligible candidates:** mapped concepts from a *different field* that share **zero** PubMed records with the anchor up to the cutoff.
- **Arms**, each proposing 3 candidates per anchor:
  1. **Graph:** highest path score. Ties go by name.
  2. **Popularity:** most PubMed records up to the cutoff. This tests whether the graph only finds frequent concepts.
  3. **Random:** seeded draw, seed `20261204:<anchor>`.
- **Outcome:** a proposal is "studied later" if the pair shares at least one PubMed record in the later window.

## Endpoints and decision rule

- **Primary:** graph minus random, in the share of proposals studied later. The 95% interval comes from an anchor-clustered bootstrap with 5,000 resamples.
- **Pass:** the interval lies above zero at **both** cutoffs.
- **Fail:** the interval includes zero at either cutoff.
- **Secondary:** graph minus popularity, with the same method. It is reported whatever the outcome. If the graph passes the primary but not this, the interpretation is that it mainly finds frequent concepts.
- **Descriptive only:** rates per arm, median expected co-occurrence per arm, and the realised examples.

## What the result will and will not mean

- **A pass** says that a co-occurrence graph built on all of PubMed ranks cross-field, never-studied pairs by their chance of being studied within three years. It does not show that any proposal is useful. That needs the blinded review (priority 3).
- **A fail** says that, with this vocabulary and these sources, the graph cannot anticipate cross-field links better than chance. The next step would be a wider, automatically derived vocabulary, not more tuning of this one.

## Known limits, stated in advance

- **Hindsight.** The 71 concepts and their fields were chosen in 2026.
- **Proxy outcome.** A later co-mention stands in for "studied together".
- **Exact phrases only.** Synonyms are not merged.
- **Shared baseline.** The 2020 and 2022 graphs share the vocabulary, so the two cutoffs are not independent samples.

## Deviations

None so far.
