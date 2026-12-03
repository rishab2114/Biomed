# Biomed external check on SciFact-Open

## Setup

This round uses the separate public SciFact-Open claims, rather than adding more cases from the SciFact development split used in the earlier experiment. The release has 279 claims and 460 explicitly annotated claim–paper pairs. The retrieval comparison uses the released **12,236-paper pooled candidate subset**, which contains the evidence in all 460 judged pairs. It does not evaluate the full 500,000-abstract search problem. We report evidence recall on **206 claims with annotated evidence**. The remaining 73 claims have no annotated evidence to use as a recall denominator. Unjudged documents are not treated as false support.

The paired comparison kept the previous graph method and ranking blend fixed. Each method had 200 candidates and a final shortlist of 100 papers. The control randomizes the paper–term graph while preserving degree. No SciFact-Open labels were used to fit or tune the reranker. The verifier used 361 original training pairs after excluding exact held-out claim and gold-paper overlap. The check confirmed zero shared claim IDs with original training and development. Paper-family, near-duplicate, and upstream training overlap were not independently audited. [SciFact-Open paper](https://aclanthology.org/2022.findings-emnlp.347/) · [Release schema](https://github.com/dwadden/scifact-open/blob/main/doc/data.md)

## Retrieval results

| Method | Recall at 100 | nDCG at 100 |
| --- | ---: | ---: |
| BM25 | 94.43% | 0.621 |
| Degree-preserving shuffled graph | 94.67% | 0.583 |
| Graph expansion | **97.25%** | 0.622 |
| BM25 with verifier reranking | 93.38% | 0.615 |
| Graph with verifier reranking | 96.38% | **0.628** |

Graph expansion improved known-evidence recall on 10 claims and tied BM25 on 196. Its mean gain was **2.82 percentage points**, with a descriptive paired query-bootstrap interval of **0.97 to 5.02 points**. It also beat the degree-preserving shuffled graph by **2.57 points**. At 200 candidates, graph recall was 98.41% versus 96.30% for BM25. These intervals resample the existing claims and do not capture uncertainty from new domains or unjudged abstracts.

The graph improved recall for evidence identified from citations by **3.42 points** (190 claims, 91.89% to 95.32%). For evidence the benchmark identified through pooling, the gain was **2.02 points** (81 claims, 96.20% to 98.22%). A claim can contribute to both groups. The two groups share the same candidate corpus and the published judgments are incomplete.

On the graph shortlist, verifier reranking raised nDCG slightly while losing annotated evidence on four claims. It reduced recall by 0.87 percentage points. For this use, recovering the relevant supporting and contradicting papers is the priority, so the graph list is a stronger candidate list than this reranker at the tested cutoff. [Results and per-claim receipt](../benchmarks/aggregate/scifact_open_external_round.json)

## Verifier decisions

On the 460 known support and contradiction pairs, the unthresholded model predicted support for 296, including **124 pairs labeled contradiction**. The other 172 support predictions had supporting evidence labels. These figures apply only to known support and contradiction evidence. They do not estimate performance on the unjudged papers. The fixed 0.85 score cutoff accepted zero pairs, so acceptance precision at that cutoff is unmeasured. These results support keeping the free-text verifier as a review aid.

The graph ranking and text-verifier findings answer different questions. This benchmark found an evidence-recall benefit from the graph and an unresolved false-support problem in the verifier. An independent review on at least 100 domain-specific claims remains necessary to assess human-genome benchmarking evidence, including wrong-region and wrong-release cases.

## Reproduction

Download the two public releases and run `research.evaluate_scifact_open_pool` with the original SciFact archive, the SciFact-Open archive, and the prior checksum receipt. The new receipt pins both input archives, preserves query scores, and records the labeled-pair decisions. It distributes no claims or abstracts. The runner uses NumPy, SciPy and scikit-learn.

```sh
python3 -m research.evaluate_scifact_open_pool --original PATH_TO_SCIFACT \
  --archive PATH_TO_SCIFACT_OPEN --previous research/scifact_verifier_results.json \
  --output research/scifact_open_external_round.json
```

Two runs reproduced the retrieval results, per-claim scores, paired comparisons, and verifier decisions. The repository test suite ran 23 tests with 22 passing and one skipped because optional discovery dependencies were unavailable.
