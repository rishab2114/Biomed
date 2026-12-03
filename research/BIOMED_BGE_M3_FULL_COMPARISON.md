# Biomed BGE-M3 full-corpus comparison

## Design

The full pass compares BGE-small and the pinned int8 BGE-M3 export on the same **11,234** SciFact-Open abstracts. It tests 206 claims with 460 published evidence judgments. Both document encoders use a 384-token cap and their own tokenizer and query formatting. The dense score ranks the full corpus. The M3 hybrid pairs that score's rank with BM25 using Biomed's existing reciprocal-rank constant and weights. The weights were fixed before this comparison. [Baseline hybrid](BIOMED_HYBRID_HYDE_MISS_AUDIT.md) · [SciFact-Open source](https://aclanthology.org/2022.findings-emnlp.347/)

The two shortlist arms use the same 100 papers already retrieved by the BGE-small hybrid. They reorder them using either M3's dense similarity or its mean maximum token similarity. This separates the encoder's contribution to candidate selection from its contribution to ranking the candidates we already have. The earlier near-cutoff check used positions 13 through 28 and also compared 384 and 768 tokens. [Near-cutoff results](BIOMED_BGE_M3_RERANKING.md)

Recall is averaged across claims. An abstract can count as known evidence if the dataset labels it as supporting or contradicting the claim. The benchmark uses pooled judgments, so unjudged abstracts and evidence outside the test corpus are outside these measurements. The same held-out set was used in earlier Biomed evaluations, and confidence intervals resample its claims. A separate benchmark would test generalization.

## Results

| Method | Recall@20 | nDCG@20 | Recall@100 |
| --- | ---: | ---: | ---: |
| BM25 | 74.74% | 0.575 | 94.27% |
| BGE-small dense | 87.36% | 0.666 | 97.91% |
| BGE-M3 dense | 81.79% | 0.593 | 95.52% |
| BM25 + BGE-small | 88.41% | 0.673 | 99.24% |
| BM25 + BGE-M3, same fusion weights | 85.30% | 0.617 | 97.99% |
| BGE-M3 dense reranking of the existing top 100 | 82.85% | 0.601 | 99.24% |
| BGE-M3 token reranking of the existing top 100 | 85.23% | 0.661 | 99.24% |

| Paired comparison at 20 | Change in recall | 95% query-bootstrap interval | Improved / worsened / tied claims |
| --- | ---: | ---: | ---: |
| M3 dense vs small dense | -5.57 pp | -9.61 to -1.54 pp | 13 / 40 / 153 |
| M3 hybrid vs small hybrid | -3.11 pp | -6.57 to +0.14 pp | 15 / 27 / 164 |
| M3 dense top-100 rerank vs small hybrid | -5.56 pp | -9.60 to -1.30 pp | 15 / 40 / 151 |
| M3 token top-100 rerank vs small hybrid | -3.18 pp | -6.96 to +0.88 pp | 20 / 28 / 158 |

For **BGE-small dense** and **BGE-M3 dense**, their first 20 papers recovered 289 judged pairs in common, 66 for the first method only, and 31 for the second method only. Both missed 74. These raw pair counts weight claims with more judgments more heavily than macro recall does.

For **BM25 + BGE-small** and **BGE-M3 token reranking of the existing top 100**, their first 20 papers recovered 311 judged pairs in common, 43 for the first method only, and 38 for the second method only. Both missed 68. These raw pair counts weight claims with more judgments more heavily than macro recall does.

A separate audit checked all **11,234 embeddings**, **20,600 token scores**, all **460 annotations** and the full rerankers’ shortlist membership. All 23 repository tests passed. [Complete per-claim receipt](../benchmarks/aggregate/scifact_bge_m3_full.json)

## Decision

Keep BM25 + BGE-small as the Biomed default. On this benchmark, M3 dense retrieved less judged evidence than BGE-small at both cutoffs. Swapping M3 into the existing fusion or using it to rerank all 100 candidates also reduced the top-20 point estimate. The candidate membership remained fixed for both full-shortlist rerankers, so their 99.24% Recall@100 is inherited from the original hybrid.

The near-cutoff M3 token arm reached 89.70% Recall@20 by reranking only positions 13 through 28, with a +1.29-point difference over the hybrid and an interval spanning zero. That remains a candidate for independent validation. The tested M3 configuration used int8 ONNX at 384 tokens on the full index, with the 768-token comparison confined to the earlier window.

## Reproduction

Resume or reproduce the full pass with the model, tokenizer, archives and small-model embedding cache listed in the [reranking report](BIOMED_BGE_M3_RERANKING.md). The runner writes resumable checkpoints in 512-abstract batches. Each checkpoint includes the 1,024-dimensional dense vectors and any token-level scores for candidates in that batch. The run resumed from 8,704 already encoded abstracts after an environment interruption.

```sh
python3 -m research.evaluate_bge_m3 --full-dense --original ORIGINAL --external OPEN \
  --reference research/scifact_open_external_round.json --prior research/scifact_hybrid_retrieval.json \
  --embeddings scifact_semantic_embeddings.npz --m3 BGE_M3_DIRECTORY --cache-dir M3_SHARDS \
  --output research/scifact_bge_m3_full.json
```
