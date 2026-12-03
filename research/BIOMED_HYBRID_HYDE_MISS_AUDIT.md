# Biomed hybrid retrieval and missed-evidence audit

## Design

Both baselines rank abstracts from the same disjoint 11,234-paper SciFact-Open index. Evaluation uses 206 claims and 460 published supporting or contradicting claim–paper judgments. The benchmark authors assembled these judgments from older citation-linked evidence and human assessment of pooled candidates. Unjudged papers can contain useful evidence. Recall here measures coverage of those published judgments, not precision or claim-verdict accuracy. [SciFact-Open](https://aclanthology.org/2022.findings-emnlp.347/)

I compared reciprocal-rank fusion at two rank constants and a weighted combination of normalized scores. Weights and the fusion method were picked using 129 SciFact-Orig development claims with 141 judged pairs in a separate 4,987-abstract index. I used Recall@20 first, nDCG@20 for ties, and a smaller added weight for a remaining tie. No held-out judgments were used to choose the settings. The test claims have already been used to evaluate earlier Biomed models, so a fresh benchmark is still required before generalizing the result. [Reciprocal-rank fusion](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf) · [Comparison of fusion functions](https://arxiv.org/abs/2210.11934)

For HyDE, a locally run Qwen2.5-0.5B-Instruct Q4_K_M model generated one short hypothetical abstract snippet from the query. I embedded the snippet using the document encoder and ranked the real abstracts by that embedding. I also tested adding the HyDE ranking to dense search and to the lexical–dense hybrid. Those weights were selected on the development set. Queries outside the generation scope fell back to their original ranker. This is a specific HyDE configuration with a small local generator and the same BGE features as the direct retriever. Synthetic snippets serve as search inputs and carry no evidence labels. [Original HyDE study](https://aclanthology.org/2023.acl-long.99/) · [Generator](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF)

## Held-out results

Development calibration selected reciprocal-rank fusion with a rank constant of 60, a 65% semantic weight and a 35% BM25 weight. The hybrid-with-HyDE arm then combined 90% of that hybrid ranking with 10% of the HyDE ranking using a second reciprocal-rank fusion. HyDE generated snippets for 116 development claims and 185 held-out claims. The remaining queries used the direct routes.

| Method | Recall@20 | nDCG@20 | Recall@100 |
| --- | ---: | ---: | ---: |
| BM25 | 74.74% | 0.575 | 94.27% |
| Direct semantic search | 87.36% | 0.666 | 97.91% |
| BM25 + semantic | 88.41% | 0.673 | 99.24% |
| HyDE search with direct fallback | 85.86% | 0.674 | 97.40% |
| Semantic + HyDE | 87.59% | **0.686** | 97.88% |
| BM25 + semantic + HyDE | **88.99%** | 0.677 | **99.24%** |

The BM25–semantic hybrid gained **1.05 percentage points** at 20, with a paired query-bootstrap interval of **−0.96 to +3.38** points. At 100 it gained **1.33 points**, with an interval of **+0.31 to +2.53** points. It improved recall on nine claims and tied on 197 at 100. The three-way hybrid gained **1.63 points** at 20 against direct semantic search, with an interval of **−0.37 to +3.92**. The top-20 gains are inconclusive. These intervals describe uncertainty over the evaluated queries and do not account for the benchmark's incomplete evidence judgments.

At 20, adding HyDE to the two-way hybrid gained **0.58 points** with a descriptive paired interval of **+0.05 to +1.29**. Four claims improved and the other 202 tied. Five papers entered the top 20 from ranks 21–23 and one paper dropped out. At 100, mean recall was identical for the two combinations.

Use the BM25–semantic hybrid as the next experimental top-100 candidate generator. At the top 20, the two-way hybrid recovered 18 BM25-only pairs and two that both baselines missed, while displacing 21 pairs found by semantic search. Claim-averaged recall can rise while the raw total of recovered pairs falls, because the recovered pairs can come from claims with fewer gold papers. Retain HyDE as an optional reranking input for an independent test. A repeat with the same generated queries reproduced the calibration, aggregate metrics and individual evidence ranks. A separate audit recomputed recall from all 460 evidence ranks, and all 23 repository tests passed. [Full evaluation receipt and per-pair ranks](../benchmarks/aggregate/scifact_hybrid_retrieval.json)

## Miss audit

| Held-out judgment in the first 20 | Claim–paper pairs | Mean fraction of query content words present in the abstract |
| --- | ---: | ---: |
| Both rankers retrieved it | 251 | 66.5% |
| BM25 alone retrieved it | 41 | 67.9% |
| Semantic search alone retrieved it | 104 | 44.1% |
| Neither ranker retrieved it | 64 | 51.1% |

These are counts of evidence pairs. The benchmark recall first scores each claim and then averages over claims, so a claim with many annotated papers does not carry more weight. Taking the union of both top-20 lists recovers **93.45%** of known evidence on average at a budget of up to 40 papers. At 100 papers per ranker, only one of the 460 judged pairs was absent from both lists. Of the 105 pairs that semantic search missed at 20, 91 were already in its own top 100. Most of those misses therefore remain reachable in a reranking stage.

### Examples visible in the answer key

| Evidence case | BM25 rank | Semantic rank | What to test |
| --- | ---: | ---: | --- |
| UK bariatric-surgery cohort for the diabetes-surgery claim | 1 | 28 | Preserve exact wording about the study population and outcome. [Cohort paper](https://doi.org/10.1371/journal.pmed.1001925) |
| *Surgery for Diabetes* review for the same claim | 27 | 1 | Retrieve related phrasing such as metabolic surgery and glucose outcomes. [Review](https://doi.org/10.1007/s40137-013-0023-0) |
| Perceived age cohort for a claim about cellular aging and older appearance | 213 | 2 | Test alternate terminology such as perceived age and molecular markers of aging. [Cohort paper](https://doi.org/10.1136/bmj.b5262) |

The first two papers are both in the answer key for the same claim, with contradiction labels. Hybrid retrieval moved them to ranks 16 and 5 respectively. The examples suggest likely vocabulary and ranking effects. Of the 41 keyword-only hits at 20, 16 abstracts were truncated by the dense encoder. Only two had exact query terms appearing exclusively beyond the cutoff. This diagnostic leaves open whether relevant passages after truncation used different wording.

## Next diagnostic

Use the hybrid top 100 as a candidate pool for a separately calibrated passage-level ranker, since most dense top-20 misses already occur by rank 100. Preserve exact names, abbreviations, outcomes and version identifiers as auditable features. Label same-topic wrong-context pairs as hard examples, especially mismatches in study population, comparator, region, or release. Score evidence relevance and contradiction separately from retrieval rank. Report top-20 recovery and have reviewers judge a blinded sample of unjudged results before claiming higher precision.

## Reproduction

Use the same two public archives, checksum-pinned BGE model and cache from the [semantic graph-attention benchmark](BIOMED_SEMANTIC_GRAPH_ATTENTION.md). The scripts use Python with the existing retrieval dependencies, Node.js with `node-llama-cpp`, and the stated GGUF weights. The JSON receipt preserves source and generator hashes, settings, per-claim scores, and per-evidence ranks. Hypothetical query text is regenerated locally.

```sh
python3 -m research.evaluate_hybrid_retrieval --original ORIGINAL --external OPEN \
  --reference research/scifact_open_external_round.json --export queries.json

node research/generate_hyde.mjs queries.json QWEN_MODEL_GGUF hypothetical_passages.json

python3 -m research.evaluate_hybrid_retrieval --original ORIGINAL --external OPEN \
  --reference research/scifact_open_external_round.json --previous research/scifact_graph_attention.json \
  --model BGE_DIRECTORY --embeddings scifact_semantic_embeddings.npz --generated hypothetical_passages.json \
  --output research/scifact_hybrid_retrieval.json
```
