# Evidence verification and wider reverse retrieval

## Recommended design

Explore broadly with several candidate generators. Bring forward a compact set of source passages that fill explicit evidence roles, including candidate contradictory evidence. Verify the source and scientific context before assigning support. Keep retrieval reach, shortlist relevance, and verdict accuracy as separate reported quantities.

| Published method | Adaptation for Biomed |
| --- | --- |
| [FActScore](https://aclanthology.org/2023.emnlp-main.741/) | Break a proposal into checkable assertions. Verify the sample, comparator, metric, direction, and result separately. A single citation should not silently validate everything in a paragraph. |
| [Chain-of-Verification](https://aclanthology.org/2024.findings-acl.212/) | Ask separate, neutral verification questions and run an explicit counterevidence search. For a suspected benchmark effect, independently look up the outcome for each release and the evaluation scope before calculating a gap. |
| [MultiVerS](https://aclanthology.org/2022.findings-naacl.6/) | Compare a scientific verifier that predicts both the verdict and rationales. Supply the target passage and necessary methods context. Match training lineage before evaluating a released model on public benchmarks. |
| [G-Retriever](https://proceedings.neurips.cc/paper_files/paper/2024/hash/efaf1c9726648c8ba363a5c927440529-Abstract.html) and [FactKG](https://aclanthology.org/2023.acl-long.895/) | Use compact evidence subgraphs instead of counting entire components as evidence. Test conjunction, provenance, and multi-hop claims with typed paths; use graph proximity to propose links. |
| [SciFact-Open](https://aclanthology.org/2022.findings-emnlp.347/) | Adopt its pooling approach for broad-corpus evaluation. Pool candidates across methods for review, and track unjudged papers separately from rejected ones. Its published evaluation ranges over 500,000 abstracts. |
| [Selective classification](https://arxiv.org/abs/1705.08500) | Calibrate the acceptance policy on different question families from the final evaluation. Report precision and coverage together, including disagreement, missing context, and cases sent to review. |

SciSpace was used to search verification literature. This round evaluated the existing frozen reverse cases and the HG002 score receipts. It did not rerun the previously blocked inference command.

## Reverse breadth experiment

The candidate search and the evidence shortlist serve different jobs.

1. **Date-restricted title graph.** Search the catalog and count distinct records reachable through query terms plus bridge terms from at most 250 directly ranked titles. Sweep 20, 40, 80 and 160 bridge terms, limiting ubiquitous terms by their document share. All candidates are bibliographic leads. The catalog contains 77,500 records overall, with much smaller eligible pools after each historical cutoff.
2. **Frozen abstract replay.** Rank the 54–89 earlier abstracts in each case by BM25 and by BM25 supplemented by Cross Engine and GRAPH. At each size both methods get the same paper budget. The supplemented arm shares the first 75% of BM25 slots, rounded up. Evaluate at 8, 16, 32, 64 or the available number, and all. Count evidence roles and individual designated precursor papers from the already-known key.

| Historical case | Direct title candidates | With 40 bridge terms | With up to 160 bridge terms |
| --- | ---: | ---: | ---: |
| Pangenome reference | 172 | 573 | 804 |
| Phased comparator | 216 | 999 | 1,429 |
| Challenging genes | 80 | 286 | 346 |

Eight was enough to cover all nine **predefined roles** in these three selected abstract cases. At 32 papers per arm, the graph recovered **19 distinct keyed papers across cases versus 18** for BM25. The extra source on the phased comparator question was PMID 33526886, on hifiasm and phased assembly. It added evidence in a role already covered by a different source. At 8 papers, BM25 had 13 keyed paper hits across cases and graph assistance had 12. At 64 or exhausted, both covered every keyed paper. These figures do not estimate corpus-wide relevance. The curated replay had a small, nonexhaustive key and coarse roles that saturate at eight.

The broad title graph surfaced all three keyed roles for the phased-comparator case by its first 100 candidates under each bridge budget. Expanding from 80 to 160 terms on that case increased candidate volume but reduced keyed role coverage at rank 64 from 3 to 2. Use small evidence reviews for decisions and retain retrieval breadth to surface rare or contradictory sources. Precision across the 1,429 titles remains unknown. [Breadth receipt](reverse_budget_sweep.json)

## Implemented graph verification for a derived claim

A new structured verifier checks a claim such as “indel recall fell by 0.692 percentage points from the old release to the draft.” It resolves both endpoint measurements from the recorded graph and recomputes draft minus old using the matched truth counts and denominators. It verifies the intended release order, shared scope, assay reference, callset, variant class, scorer, metric, and output provenance. A paper about a similar problem cannot substitute for an endpoint in another region or release.

All 32 receipt-derived cases passed. The set includes four supported comparisons, 16 wrong-context substitutions, eight cases with missing evidence or provenance, and four conflicting numeric claims. This is a reproducible structured-rule test, distinct from unstructured claim falsification. It assumes the endpoint records come from the validated graph receipt. The passage model remains review-only. [Verifier receipt](hg002_release_gap_verifier.json)

## Next comparison to run on independently judged sources

Freeze research-family splits and select a development threshold without the test labels. Compare at equal final passage count: passage verifier alone, verified typed graph plus passage verifier, verified typed graph plus independent counterevidence search, and a same-budget shuffled graph. Run retrieval breadth and reranking budgets as separate axes. Judge the original evidence roles and any new proposed roles by pooling, with the method labels hidden. Measure source recovery, false support, wrong-context errors, accepted coverage, and review effort. Only once those gates produce independently measured value should graph attention receive credit for improved ranking.
