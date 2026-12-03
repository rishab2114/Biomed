# Biomed BGE-M3 reranking check

## Question and scope

Does BGE-M3 recover more judged evidence at rank 20 when it rescored the papers closest to that cutoff? The frozen two-way hybrid supplies 100 candidates per claim. This CPU screening run allows reranking only at positions 13 through 28, so positions 1–12 remain available and all systems return the same set of 100 papers. The output compares directly with the previous hybrid and controls for which candidates the encoders could see. Full-corpus dense retrieval with M3 and reranking across all 100 candidates are separate experiments. [Prior hybrid results](BIOMED_HYBRID_HYDE_MISS_AUDIT.md)

## Methods

- Use BGE-small and BGE-M3 dense embeddings at a cap of 384 tokens to compare the encoders under the same candidate and length budget. Model-specific tokenization and query formatting follow their respective implementations. The same BM25 plus small-model hybrid determines candidate positions in every arm.
- Compare M3's dense dot product with its token-level late interaction. For each query token, take its maximum cosine score over the candidate's token embeddings, then average across query tokens. Strip padding, use the released projection head, and keep input abstracts intact up to the chosen cap. Compare 384 tokens with a 768-token cap using the same candidates. Reuse scores exactly for abstracts that fit at 384. [BGE-M3 authors and methods](https://arxiv.org/abs/2402.03216) · [Pinned int8 ONNX conversion](https://huggingface.co/gpahal/bge-m3-onnx-int8/tree/2b34e84df040034d4b9eabb62383a87c18955822)
- Score pure reranking and a blend with the hybrid order inside the window. Choose each blend weight by macro Recall@20 on 129 development claims and nDCG@20 for ties. The allowed weights include zero, which means keeping the original ranking. Lock the settings before processing the labels for 206 held-out SciFact-Open claims. This is a reused evaluation set with exact paper and claim disjointness from development. Its labels cover a pooled set of judged evidence. [SciFact-Open](https://aclanthology.org/2022.findings-emnlp.347/)

The primary arm is the calibrated 384-token multi-vector blend against the existing hybrid. Dense and longer-context comparisons diagnose which changes drive any measured differences.

Recall counts both supporting and contradicting papers when published annotations mark them as evidence. The evaluation measures ranking of papers, and passage verification still requires its own labels. The accompanying receipt records model checksums, baseline checksums, the development grid, per-claim scores, paired intervals, and CPU inference time.

A diagnostic using the previous receipt found that this window can reach **33 of the 106 judged pairs** outside the baseline top 20. Giving the eight movable top-20 positions to known evidence wherever possible yields an oracle of **93.00% Recall@20**. This bound describes the window and uses held-out labels only for measurement.

## Reranking-window results

| Method | Recall@20 | nDCG@20 |
| --- | ---: | ---: |
| Existing BM25 + BGE-small hybrid | 88.41% | 0.673 |
| BGE-small dense, 384 tokens | 88.10% | 0.672 |
| BGE-M3 dense, 384 tokens | 88.81% | 0.673 |
| BGE-M3 late interaction, 384 tokens | **89.70%** | **0.676** |
| BGE-M3 dense, 768 tokens | 88.45% | 0.673 |
| BGE-M3 late interaction, 768 tokens | 88.82% | 0.674 |

Development selected full M3 weight inside the window for all four configurations. The primary 384-token late-interaction arm gained **1.29 percentage points** over the hybrid, with a descriptive paired interval of **−1.49 to +4.14 points**. It improved 14 claims, worsened 11 and tied on 181. The matched dense comparison gained **0.71 points** over BGE-small dense, with an interval of **−1.74 to +3.17**. The test leaves both gains uncertain. Increasing the cap lowered the point estimates for both M3 scoring methods. Every arm used the same 100-paper shortlist and therefore had **99.24% Recall@100**.

The test window contained 2,854 distinct abstracts. Inference took 434 seconds for the 384-token pass and 352 seconds to rescore the 1,382 abstracts that exceeded 384 tokens. The separate full-index pass scores M3 dense across 11,234 abstracts and reuses their token vectors to rerank the 100-paper hybrid shortlist. [Window receipt](../benchmarks/aggregate/scifact_bge_m3_window.json)

## Reproduction

Use the archives and prior embedding cache described in the [hybrid benchmark](BIOMED_HYBRID_HYDE_MISS_AUDIT.md), the pinned BGE-small ONNX directory, and the tokenizer and int8 ONNX files from the pinned BGE-M3 conversion. Use the existing Python retrieval environment with ONNX Runtime and tokenizers.

```sh
python3 -m research.evaluate_bge_m3 --original ORIGINAL --external OPEN \
  --reference research/scifact_open_external_round.json --prior research/scifact_hybrid_retrieval.json \
  --embeddings scifact_semantic_embeddings.npz --small BGE_SMALL_DIRECTORY --m3 BGE_M3_DIRECTORY \
  --output research/scifact_bge_m3_window.json

python3 -m research.evaluate_bge_m3 --full-dense --original ORIGINAL --external OPEN \
  --reference research/scifact_open_external_round.json --prior research/scifact_hybrid_retrieval.json \
  --embeddings scifact_semantic_embeddings.npz --m3 BGE_M3_DIRECTORY --cache-dir M3_SHARDS \
  --output research/scifact_bge_m3_full.json
```
