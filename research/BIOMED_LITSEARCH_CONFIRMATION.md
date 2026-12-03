# Biomed retrieval transfer on LitSearch

We tested whether the candidate-coverage gain from embedding graph neighbors and the early-ranking gain from query feedback transfer from NFCorpus to a scientific paper search benchmark. LitSearch contains 597 ML and NLP literature queries and approximately 64,200 cleaned paper records. Some questions were authored by paper authors; others were generated from citation contexts and reviewed. The evaluation uses the chosen release's title and abstract columns only. [LitSearch paper](https://aclanthology.org/2024.emnlp-main.840/) · [Official data snapshot](https://huggingface.co/datasets/princeton-nlp/LitSearch/tree/9573fb284a1026c998df47024b888a163f0f0e25) · [Prior ablation results](BIOMED_NFCORPUS_ABLATIONS.md)

## Locked comparison

The two primary comparisons and generation settings were documented before inspecting LitSearch relevance. BGE-small embeds titles and abstracts. Each query is encoded with the same instruction as the NFCorpus baseline. Graph smoothing adds the mean score of eight nearest embedding neighbors with 50% weight. The graph uses cosine similarities on the indexed paper vectors, with a degree-preserving shuffled graph as a control. Query feedback mixes the original dense score with similarity to the mean of the first three dense results, also at 50% weight. Both feedback arms use identical seed papers. The incumbent hybrid uses reciprocal-rank constant 60 and 35% BM25 weight. [Confirmation plan](BIOMED_RETRIEVAL_CONFIRMATION_PLAN.md)

Every method returns 100 unique candidates. The candidate comparison measures Recall@100, and the ranking comparison measures nDCG@20 on identical candidates. The combination uses graph candidates ordered by the feedback score. A graph shortlist ranked by the original score isolates the ranking effect on that shortlist. The benchmark is a public ML and NLP transfer test. It leaves biomedical relevance, source-passage accuracy, independently judged scientific relationships, and encoder pretraining overlap open.

The downloadable reproducibility receipt includes the paper ranks, aggregate metrics, paired query bootstrap intervals, archive checksums, and run measurements. The Biomed demo catalog and the LitSearch benchmark have separate identities and counts.

## Results

The run covered **64,183 papers**, **597 queries** and **639 query–paper judgments**. There were 0 query rows with a labeled target missing from the index, and 6197 paper records with blank titles and abstracts.

| Method | nDCG@20 | Recall@20 | Recall@100 |
| --- | ---: | ---: | ---: |
| Current BM25 + BGE-small hybrid | 0.494 | 69.92% | 81.23% |
| BGE-small dense | 0.446 | 64.56% | 76.88% |
| Dense shortlist + feedback | 0.431 | 63.13% | 76.88% |
| Graph candidates, graph order | 0.419 | 62.63% | 78.22% |
| Graph candidates, dense order | 0.447 | 64.89% | 78.22% |
| Graph candidates + feedback | 0.431 | 63.38% | 78.22% |
| Shuffled graph candidates + feedback | 0.357 | 49.01% | 52.93% |

| Comparison | Measure | Paired difference | 95% query-bootstrap interval |
| --- | --- | ---: | ---: |
| Graph candidates, graph order vs BGE-small dense | recall@100 | +1.34 pp | -0.17 to +2.85 pp |
| Graph candidates + feedback vs Dense shortlist + feedback | recall@100 | +1.34 pp | -0.17 to +2.85 pp |
| Dense shortlist + feedback vs BGE-small dense | ndcg@20 | -0.0158 | -0.0263 to -0.0052 |
| Graph candidates + feedback vs Graph candidates, dense order | ndcg@20 | -0.0158 | -0.0263 to -0.0053 |
| Graph candidates + feedback vs Shuffled graph candidates + feedback | recall@100 | +25.28 pp | +21.72 to +29.12 pp |
| Graph candidates + feedback vs Current BM25 + BGE-small hybrid | recall@100 | -3.02 pp | -5.19 to -1.00 pp |
| Graph candidates + feedback vs Current BM25 + BGE-small hybrid | ndcg@20 | -0.0630 | -0.0835 to -0.0426 |

The exact graph and shuffle took **35.3 seconds** after encoding. The dense embedding array used **94.0 MiB**, and the eight-neighbor graph used **3.9 MiB**. Batched scoring across all arms took a median **38.5 ms per query**, excluding query encoding and index construction. These are offline run timings.

A separate audit reconstructed the metrics from the saved rankings, verified shortlist membership, and checked the dataset checksums. All 23 repository tests passed. [Per-query receipt](../benchmarks/aggregate/litsearch_confirmation.json)

## Decision

Keep BM25 + BGE-small as Biomed’s default. The graph improved Recall@100 over dense search by 1.34 percentage points, with a 95% interval of −0.17 to +2.85. It beat the degree-preserving shuffle at the same budget. Against dense search, the gain remains uncertain and falls short of the promotion rule for the confidence interval. The downstream feedback treated the highest-ranked papers as relevant and reduced nDCG@20 on both fixed candidate pools. The combined pipeline lost 3.02 points in Recall@100 and 0.063 nDCG@20 against the incumbent hybrid. Neither change met the transfer criteria.

The tested graph used embedding similarity edges. Biomedical passage judgments and typed scientific relations were outside this transfer test. A later biomedical holdout can evaluate whether the same baseline remains best in the target domain. LitSearch adds an evaluation snapshot to the project. The demo catalog contains 155,000 publication records following the earlier expansion. This comparison did not change the catalog or add the LitSearch records to its search index.

## Reproduction

Install NumPy, PyArrow, scikit-learn, PyTorch, ONNX Runtime, and tokenizers. Download the six corpus_clean Parquet shards and the query file from the pinned snapshot. Rename the query file to queries.parquet. Supply the existing checksum-pinned BGE-small ONNX model and tokenizer. Run the two stages below. Each embedding block is resumable, and the evaluation reads relevance judgments after ranking.

```sh
python3 -m research.encode_litsearch --data-dir DATA --cache-dir CACHE --model BGE_SMALL
python3 -m research.evaluate_litsearch_confirmation --data-dir DATA --cache-dir CACHE \
    --model BGE_SMALL --output research/litsearch_confirmation.json
```
