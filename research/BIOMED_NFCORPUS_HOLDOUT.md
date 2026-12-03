# Biomed transfer test on the NFCorpus holdout

## Design

This experiment tests whether retrieval choices from SciFact carry over to consumer-language searches for biomedical papers. It uses the BEIR NFCorpus snapshot with 3,633 title-and-abstract records. The earlier Biomed screen used 100 of the 323 test query IDs. Those IDs and any exact normalized query-text matches to them are excluded. The 223 remaining queries are from the same public corpus as the earlier screen, so topical similarities and possible encoder pretraining overlap remain. [NFCorpus dataset](https://www.cl.uni-heidelberg.de/statnlpgroup/nfcorpus/) · [BEIR release](https://github.com/beir-cellar/beir/wiki/Datasets-available) · [Earlier screen](BIOMED_RESEARCH_PROGRAM.md)

- **Candidate retrieval.** Compare BM25, BGE-small and the locked SciFact hybrid. The hybrid uses reciprocal-rank fusion with constant 60, 65% dense weight and 35% BM25 weight. No NFCorpus judgments were used to tune the fusion or reranking settings. [SciFact hybrid](BIOMED_HYBRID_HYDE_MISS_AUDIT.md)
- **Reranking.** Use a fixed pool of 100 hybrid candidates. BGE-M3 dense, BGE-M3 token similarity and MiniLM query–abstract cross-encoding each reorder slots 13–28. A separate MiniLM arm reorders the first 28 slots. The comparison uses the 384-token configurations. The cross-encoder receives the query and abstract together within that cap. [M3 window benchmark](BIOMED_BGE_M3_RERANKING.md) · [MiniLM published model](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2)
- **Measures.** The primary measure is nDCG@20 with graded gains of \(2^{grade}-1\). Report macro Recall@20 and Recall@100 for documents with a positive label. Paired intervals resample queries. NFCorpus grades come from source-page links and are not direct expert assessments of evidence or clinical validity. The set measures retrieval in this corpus. [Dataset methodology](https://www.cl.uni-heidelberg.de/~riezler/publications/papers/ECIR2016.pdf)

## Results

The holdout contains **223 queries** and **9,089 positive query–paper judgments**.

| Method | nDCG@20 | Recall@20 | Recall@100 |
| --- | ---: | ---: | ---: |
| BM25 | 0.272 | 16.07% | 21.70% |
| BGE-small dense | 0.325 | 19.92% | 31.15% |
| Locked BM25 + BGE-small hybrid | 0.324 | 20.50% | 31.14% |
| MiniLM at ranks 13–28 | 0.324 | 20.33% | 31.14% |
| MiniLM over the top 28 | 0.335 | 19.85% | 31.14% |
| BGE-M3 dense at ranks 13–28 | 0.326 | 20.55% | 31.14% |
| BGE-M3 token similarity at ranks 13–28 | 0.326 | 20.34% | 31.14% |

| Paired comparison | Change in nDCG@20 | 95% query-bootstrap interval |
| --- | ---: | ---: |
| Hybrid minus BGE-small dense | -0.0015 | -0.0138 to +0.0113 |
| MiniLM at ranks 13–28 minus hybrid | -0.0001 | -0.0037 to +0.0033 |
| MiniLM over the top 28 minus hybrid | +0.0109 | -0.0014 to +0.0244 |
| BGE-M3 dense at ranks 13–28 minus hybrid | +0.0023 | -0.0016 to +0.0062 |
| BGE-M3 token similarity at ranks 13–28 minus hybrid | +0.0018 | -0.0019 to +0.0057 |

Dense and hybrid top-20 lists recovered **715** positive judgments in common, **116** for dense alone and **121** for hybrid alone. Both missed **8,137**. These pair totals differ from macro recall, which weights each query equally.

A separate audit recomputed top-8 and top-20 metrics from the released judgments, checked every held-out ID and matched the aggregate scores. All 23 repository tests passed. [Per-query results](../benchmarks/aggregate/nfcorpus_holdout_results.json)

## Candidate coverage and decision

| Candidate ranker | Recall at 100 | Recall at 200 | Recall at 500 |
| --- | ---: | ---: | ---: |
| BM25 | 21.70% | 25.09% | 32.60% |
| BGE-small dense | 31.15% | 37.24% | 48.03% |
| Locked hybrid | 31.14% | 37.57% | 46.78% |

The locked hybrid's extra Recall@20 over dense retrieval was **0.58 percentage points**, with a paired interval of **−0.13 to +1.30**. Its nDCG@20 point estimate was slightly lower and Recall@100 was almost identical. The SciFact hybrid gain therefore did not clearly transfer. MiniLM over the top 28 achieved the highest nDCG@20, but its interval against the hybrid included zero and its Recall@20 decreased. The M3 window results were near the hybrid, with intervals spanning zero.

The depth sweep is descriptive and changes the candidate budget. Its larger recall gains show that many published links are to papers outside the top 100. This makes candidate coverage the priority on this benchmark. Keep BGE-small and the hybrid as comparison baselines. The more expensive rerankers have no clearly established gain on this holdout. MiniLM took about **80 seconds** to score 6,244 query–paper pairs. M3 took **362 seconds** to score the window using 2,078 distinct abstracts. The workloads differ, so the raw times describe these two runs.

## Reproduction

Use the checksum-pinned BEIR archive, the BGE-small checkpoint from the [hybrid benchmark](BIOMED_HYBRID_HYDE_MISS_AUDIT.md), the pinned int8 [BGE-M3 conversion](https://huggingface.co/gpahal/bge-m3-onnx-int8/tree/2b34e84df040034d4b9eabb62383a87c18955822) and [MiniLM conversion](https://huggingface.co/Xenova/ms-marco-MiniLM-L-6-v2/tree/a091443). The last directory contains the downloaded model and tokenizer. The runner can reuse the BGE-small corpus vector cache on replay.

```sh
python3 -m research.evaluate_nfcorpus_holdout --dataset NFCORPUS_ZIP \
  --screen research/external_retrieval_100.json --reference research/scifact_hybrid_retrieval.json \
  --small BGE_SMALL_DIRECTORY --m3 BGE_M3_DIRECTORY --cross MINILM_DIRECTORY \
  --cache nfcorpus_dense_cache.npz --output research/nfcorpus_holdout_results.json
```
