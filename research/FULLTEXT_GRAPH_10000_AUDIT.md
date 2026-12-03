# BioMed 10,000-paper graph and retrieval audit

The audited graph contains **1,484,388 nodes and 1,783,283 links** when each unique outer paper pair is counted once and semantic passage links use the existing 0.55 cosine cutoff. The strongest retrieval result was **63.5% Hit@20** for hybrid search. One-hop nested routing recovered **57.7%**, compared with **35.8%** for the matched random-route control.

## Graph inventory

| Layer | Count | Meaning |
| --- | ---: | --- |
| Paper nodes | 10,000 | All papers in the frozen human-genomics corpus |
| Section nodes | 119,363 | Distinct JATS section locations with eligible passages |
| Passage nodes | 1,355,025 | Eligible Methods, Results, or Discussion sentences |
| Paper-to-section edges | 119,363 | Recorded section parentage |
| Section-to-passage edges | 1,355,025 | Recorded passage parentage |
| Outer paper edges | 39,389 | Unique title-and-abstract neighbor pairs |
| Within-paper semantic passage edges | 21,327 | Different representative section types in the same paper |
| Cross-paper semantic passage edges | 248,179 | Representative passages connected across an outer paper link |

The top-five outer graph has 50,000 directed arcs and 10,611 pairs that appear in both directions. Counting either direction gives one connected component across all 10,000 papers. Keeping reciprocal edges gives 2,445 components, including 1,914 isolated papers. Its largest component has 5,830 papers. Of the outer pairs, 21,815 cross acquisition groups. These groups describe how papers entered the corpus and can overlap in subject matter.

Methods account for 57,393 sections and 415,349 passages. Results account for 44,632 sections and 490,380 passages. Discussion accounts for 17,338 sections and 449,296 passages. The 0.55 cross-paper graph includes 50,216 Methods–Results links, 46,316 Methods–Discussion links, and 64,055 Results–Discussion links. Full role counts and all 21 acquisition-group pair counts are in the [inventory](fulltext_graph_inventory.json).

### Semantic cutoff sensitivity

The full-text inventory includes every eligible sentence. Semantic comparisons use **26,672 representatives**, one per available section type per paper. For each role, the representative was the middle eligible sentence in source order among sentences of 12 to 45 words, using the full eligible set when none met that length rule. BGE-small used up to 128 tokens for paper and query inputs and 64 for passage inputs, including the section heading.

| Cosine cutoff | Within-paper links out of 23,948 comparisons | Cross-paper links out of 283,857 comparisons | Permuted-paper control out of 280,031 comparisons |
| ---: | ---: | ---: | ---: |
| 0.55 | 21,327 | 248,179 (87.4%) | 212,863 (76.0%) |
| 0.65 | 11,732 | 107,057 (37.7%) | 46,935 (16.8%) |
| 0.75 | 3,000 | 9,900 (3.5%) | 674 (0.2%) |

The permutation preserves the outer graph topology and changes the paper assigned to each node. The number of compared passage pairs changes because papers have different combinations of section types. At 0.55, 39,163 outer paper pairs had at least one passage bridge. The high acceptance rate on permuted paper pairs shows that 0.55 is a permissive screening cutoff. These edges measure language similarity and require review before being interpreted as scientific support or novel connections.

## Retrieval benchmark and isolated tests

The benchmark reused 137 masked citation contexts from 68 citing papers with 41 distinct known cited targets. Every arm returned 20 unique papers, and each query excluded its citing article. Exact text matching checked the remaining eligible passages and title–abstract records for copies of each query, finding zero. Near-duplicate and model pretraining overlap remain unmeasured. The cited source supplies one known target per query, so other relevant papers may appear among the results.

| Retrieval method | Hit@10 | Hit@20 | MRR@20 |
| --- | ---: | ---: | ---: |
| BM25 | 48.2% | 56.9% | 0.348 |
| Dense titles and abstracts | 43.8% | 54.0% | 0.314 |
| Hybrid keyword and dense | **51.1%** | **63.5%** | 0.332 |
| Outer graph only | 47.4% | 53.3% | 0.284 |
| Global representative passage search | 16.1% | 23.4% | 0.095 |
| Dense shortlist plus passage reranking | 42.3% | 54.0% | 0.252 |
| Outer shortlist plus passage reranking | 42.3% | 53.3% | 0.246 |
| Routing without passage guidance | 46.0% | 56.9% | 0.254 |
| Nested graph, one hop | 46.7% | 57.7% | 0.274 |
| Nested graph, two hops | 46.7% | 56.9% | 0.274 |
| Random routing with the same four seed papers | 35.8% | 35.8% | 0.250 |
| Dense shortlist plus Methods only | 38.7% | 54.0% | 0.191 |
| Dense shortlist plus Results only | 40.9% | 54.0% | 0.211 |
| Dense shortlist plus Discussion only | 41.6% | 54.0% | 0.201 |

Hit@K is the share of queries with the known source among the first K results. MRR gives more credit when the source appears earlier. Hybrid had the best top-10 and top-20 coverage. BM25 had the best MRR in this run. One-hop routing found seven top-20 citations that hybrid missed. Hybrid found 15 that one-hop routing missed.

- **Outer links alone.** Hit@10 increased from 43.8% to 47.4% relative to dense abstracts. The paired increase was 3.6 percentage points with a 95% interval of −0.6 to +8.2. At 20, coverage decreased by one query.
- **Passages as rerankers.** Using the same dense shortlist, Methods, Results, and Discussion alone each scored below the abstract ranking at 10. The combined passage reranker also scored below it. Hit@20 stays identical when candidate membership is held fixed.
- **Inner guidance during routing.** One-hop passage-guided routing recovered one additional top-20 citation relative to the same paper-only routing design. The paired difference was 0.7 points with a 95% interval of −3.3 to +5.1. A second hop tied the first at 10 and recovered one fewer citation at 20.
- **Real versus random routing.** Both started with the same four dense seeds and returned the same number of candidates. One-hop routing improved top-20 coverage by 21.9 points with a 95% interval of +15.2 to +29.2. The random route control retains the strong seed papers, so it is much stronger than uniform random retrieval over the entire corpus.

Intervals resample citing papers. The fixed candidate budget and representative sample are important to the interpretation. The static top-five graph inventory and the query-conditioned portal routes are distinct computations. Passage representatives were sampled for scalable routing and retrieval. Exhaustive passage retrieval and independent evaluations of experiment novelty were outside this audit.

### Corpus size in isolation

The same model, token caps, representative selection, queries, and output budget were also run on the original 145-paper subset. The scores below isolate the effect of expanding the candidate pool in the current implementation. They are separate from the earlier benchmark that allowed up to 16 passages per section type.

| Method | Hit@20 at 145 papers | Hit@20 at 10,000 papers | Change |
| --- | ---: | ---: | ---: |
| Dense titles and abstracts | 66.4% | 54.0% | −12.4 pp |
| Hybrid | 70.8% | 63.5% | −7.3 pp |
| Outer only | 63.5% | 53.3% | −10.2 pp |
| Nested graph, one hop | 65.0% | 57.7% | −7.3 pp |
| Nested graph, two hops | 64.2% | 56.9% | −7.3 pp |

## Verification

- Rechecked all 10,000 XML checksums, duplicate identifiers, and the original 145 source hashes.
- Reconciled 1,474,388 containment edges and all 50,000 outer arc scores. Recomputed exact top-five neighborhoods for a repeatable sample of 128 papers.
- Independently recomputed 23,948 within-paper candidate scores, 283,857 cross-paper candidate scores, and 280,031 permutation-control scores. Checked emitted edge identities, thresholds, and aggregate totals.
- Reconstructed all 3,836 shortlists across both corpus sizes, checked every target rank, and recalculated the reported hit rates. All 37 software tests passed.

The [verification receipt](fulltext_graph_verification.json), [rankings and isolated comparisons](../benchmarks/receipts/fulltext_graph_benchmark.json.gz), [node catalog](fulltext_graph_nodes.jsonl.gz), and [semantic edge arrays](fulltext_graph_edges.npz) are packaged with the code. Hybrid remains the default for known-evidence search. The graph offers a second exploration route with direct section and passage provenance.
