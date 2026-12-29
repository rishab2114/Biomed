# Biomed literature expansion and graph evaluation

> **Archived 29 Dec 2026.** The 12,000-record catalog here was later grown to 155,000 records; see [the catalog doubling report](../BIOMED_CATALOG_AND_CONTEXTUAL_GRAPH_DOUBLING.md). Kept as a record of that run.

## Catalog snapshot

The MVP searches 12,000 distinct publication records. The existing 200 curated papers power the literature evidence graph. An additional 11,800 Europe PMC records supply titles, years, journals, PMIDs, DOIs, topic buckets, and source links. Search the catalog by title terms, indexed topic labels, journal, or exact PMID. The 11,800 added records contain bibliographic metadata. The catalog supplies no abstract-level evaluation labels.

| Added records by collection frame | Count |
| --- | ---: |
| Human sequencing and variant calling | 3,900 |
| Analytical measurement and chemistry | 2,900 |
| Biomedical discovery and evidence retrieval | 2,900 |
| Statistical evaluation and reproducibility | 2,100 |
| **Total added** | **11,800** |

The collector uses Europe PMC's source ranking, bounded quotas, an open-access and MED filter, and a first-publication cutoff of 30 November 2026. PMID, DOI, and normalized title are deduplicated against the curated records and across frames. The frames are discovery queries, so a frame label is not a manually confirmed subject classification. The live API may revise records or rank them differently on a later run. The committed [manifest](../mvp_open_catalog_manifest.json) records the queries, accepted counts, cursor pages, source batch digests, and catalog SHA-256. The build checks snapshot integrity before embedding it. The metadata UI and the scored BM25 research comparator use separate search implementations.

| Open data and tools | Role in Biomed |
| --- | --- |
| [Europe PMC](https://europepmc.org/RestfulWebService) | Current metadata snapshot. Abstracts can be retrieved for a future frozen index. Check reuse rights before distributing abstract or full-text data. |
| [OpenAlex](https://help.openalex.org/access/sync/) | Cross-field works and citation links from a published snapshot. Useful for testing citation edges with a fixed date boundary. |
| [Genome in a Bottle](https://www.nist.gov/programs-projects/genome-bottle) | Benchmark truth releases and public human samples for the sequencing audit. These are a different unit from papers or retrieval questions. |
| [LitSearch](https://aclanthology.org/2024.emnlp-main.840/) | An external literature-retrieval benchmark with 597 ML and NLP queries. Useful as a methodology and software control. The human-genomics study needs questions and relevance judgments from its own domain. |
| [Synthetic Data Vault](https://docs.sdv.dev/sdv) | Sequential and relational simulation when representative event histories and a realism target are available. |
| [Synthea](https://synthetichealth.github.io/synthea/) | Synthetic patient and clinical-record generation. Its event model has a different purpose from publication ranking and benchmark provenance. |

## Event-swap checks

The [fixture generator](../build_synthetic_audit_traces.py) recombines 20 ordered workflow events from five symbolic donor templates per trace. It assigns consistent provenance keys for a valid example, then builds a matched hard negative by replacing one join key. Violations include query identity, truth release, reference, assessment region, scoring software and claim receipt. All identifiers are invented. The fixtures contain no people's records or sequences.

The committed file contains 144 traces, paired as 72 valid and 72 hard negatives. Eight synthetic families belong to development (96 traces), and four belong to the synthetic holdout (48 traces). No donor template crosses that split. The label check tests whether provenance joins catch the intended corruption. This fixture generator and its validation exercise operate outside the production audit and the paper ranker. Use the single-field corruptions to test production rules before measuring real-world error detection. Synthetic families do not count toward the independent human-review sample.

## What the graph experiment measured

- The reverse exercise supplied endpoints for a previously published human-pangenome result and found 43 candidate source papers on 200 papers, increasing to 49 on 300. Those counts are evidence leads. The LC–MS positive control returned nine leads and the deliberately mismatched pair returned zero. [Reverse evidence test](../PHASE_2_CODE_AUDIT.md)
- In the equal-eight-paper test, the same six BM25 papers were supplemented with two keyword results or two graph-assisted results. Keyword completed 8 of 12 development questions and graph assistance completed 7 of 12. Both covered 13 of 18 predefined evidence roles. There was one discordant pair, which favored keyword retrieval. [Paired pilot](../GRAPH_SUPPLEMENT_PILOT.md)
- On the 1,200-paper snapshot, increasing depth from 30 to 130 hops raised candidate anchor–term reach from 6,671 to 23,931. The ordered six-paper packets on all ten tested questions stayed the same. [Depth and corpus test](../PHASE_2_SCALE.md)

The graph produced paths connecting published ideas. One cross-field path linked analytical measurement concepts to sequencing benchmark error, which motivated an analyst-defined question about whether benchmark scores remain comparable when the truth release or assessed region changes. The graph did not get hidden topics as its target in those tests. The numerical scoring and its evidence receipts are separate outputs.

## Comparison and next experiment

[LION LBD](https://pmc.ncbi.nlm.nih.gov/articles/PMC6499247/) applied literature graphs to biomedical hypothesis generation and used historical discovery to evaluate ranking. [SciMuse](https://pubmed.ncbi.nlm.nih.gov/43002667/) asked more than 100 research group leaders to rate over 4,400 ideas. Graph-selected concept pairs did not improve expert-rated interest over its titles-only GPT baseline. [BioDisco](https://www.dfki.de/en/web/research/projects-and-publications/publication/17221) combined biomedical graphs and literature retrieval with language-model hypothesis generation, including temporal and human evaluations. [GA4GH benchmarking guidance](https://pubmed.ncbi.nlm.nih.gov/30858580/) already addresses human variant benchmarking and stratified performance. Biomed's current application measures the effects of changing truth releases and regions for fixed callsets and makes the corresponding receipts inspectable.

For a **retrieval** confirmation, freeze an abstract-level corpus, the graph constructed from it, question families, and equal eight-paper budgets. Have reviewers label evidence roles without seeing the ranker. Use the existing [paired confirmation plan](../GRAPH_CONFIRMATION_PLAN.md) as the starting point. The target of 180 independently sourced question families depends on the assumed lift and discordance.

For **topic rediscovery**, separately choose published outcomes after a fixed cutoff. Keep their titles, abstracts, citation links, duplicated preprints, and revealing prompt language out of the search and graph build. Give both arms identical prompts and topic budgets, and use independently reviewed target matches and citations. If adding an LLM, record its version and assess whether it could already know the held-out results. Compare with closed-book and keyword-only baselines. For new forward-looking hypotheses, freeze the proposed topics and date, search prior art outside the 12,000 records, and ask independent experts to assess novelty, testability, and evidence support. A retrospective rediscovery score and a verified original future result are distinct endpoints.
