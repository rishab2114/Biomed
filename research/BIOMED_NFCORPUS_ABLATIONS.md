# Biomed retrieval ablations on NFCorpus

## Design

This experiment uses the 3,633-document BEIR NFCorpus snapshot. The official development split selects each tunable setting. Development IDs and exact normalized text matching any official test query are excluded. The same 223 test queries from the previous Biomed transfer experiment are reused with their 9,089 link-derived judgments. Their labels are used for scoring. Because their earlier benchmark results informed the choice of what to investigate, this is a held-out comparison within a reused public benchmark. Generalization still requires another evaluation set. [Previous transfer test](BIOMED_NFCORPUS_HOLDOUT.md) · [NFCorpus](https://www.cl.uni-heidelberg.de/statnlpgroup/nfcorpus/)

| Factor | Isolated comparison | Development selection |
| --- | --- | --- |
| Rare terms | Keep BM25 terms occurring in just one document. The baseline requires two documents. | Fixed |
| Text fields | Compare BGE-small using title only or abstract only against title plus abstract. | Fixed |
| Query instruction | Remove the BGE query instruction, preserving the documents and model. | Fixed |
| Hybrid weighting | Vary the BM25 weight with reciprocal-rank constant 60. | Graded nDCG@20 |
| Hybrid rank constant | Vary the constant with BM25 weight 0.35. | Graded nDCG@20 |
| Fusion formula | Test a weighted average of the two normalized retriever scores. Normalize each score relative to the best and 200th-ranked paper for that query. | Graded nDCG@20 |
| Candidate allocation | Reserve a fixed share for BM25 and dense at 100 papers, deduplicate, fill with the locked fusion, and order the result by that fusion. | Recall@100 |
| Query feedback | Mix the original dense score with similarity to the centroid of the first three dense results. | Recall@100 |
| Graph neighbors | Mix each paper's dense score with the mean score of its eight embedding neighbors. Shuffle edges while preserving degrees as a control. Evaluate the calibrated weight and a prespecified 25% graph weight. | Recall@100 |

Settings are selected separately. The resulting scores do not establish how changes would interact when combined. Macro recall gives each query equal weight. nDCG uses the benchmark grades and rewards putting higher-graded papers first. Bootstrap intervals resample queries and are descriptive across this set of comparisons. The 20- and 100-paper scores use equal budgets across the arms. Depth sweeps report the number of relevant candidates accessible as the reading budget expands.

## Results

I tuned on **323 development queries** and scored **223 held-out queries with 9,089 judgments**. The three original baselines reproduced their prior metrics. A separate audit recomputed the top-8 and top-20 scores from the saved paper IDs and the released labels.

| Method or isolated change | nDCG@20 | Recall@20 | Recall@100 | Change in nDCG@20 vs its baseline | Change in Recall@100 vs its baseline |
| --- | ---: | ---: | ---: | ---: | ---: |
| BM25 | 0.272 | 16.07% | 21.70% | | |
| BM25 with singleton terms | 0.283 | 16.79% | 22.42% | +0.0111 | +0.72 pp |
| BGE-small, title and abstract | 0.325 | 19.92% | 31.15% | | |
| BGE-small, title only | 0.305 | 19.02% | 29.24% | −0.0202 | −1.91 pp |
| BGE-small, abstract only | 0.329 | 19.81% | 31.15% | +0.0034 | 0.00 pp |
| BGE-small, query without prefix | 0.325 | 20.22% | 30.52% | −0.0009 | −0.63 pp |
| BGE-small with top-three query feedback | **0.338** | **21.54%** | 32.42% | +0.0130 | +1.27 pp |
| BGE-small with semantic graph | 0.322 | 20.12% | **32.46%** | −0.0032 | +1.31 pp |
| BGE-small with shuffled graph | 0.246 | 16.20% | 25.48% | −0.0796 | −5.67 pp |
| Locked hybrid | 0.324 | 20.50% | 31.14% | | |
| Hybrid with 10% BM25 weight | 0.329 | 20.09% | 31.41% | +0.0054 | +0.27 pp |
| Hybrid with rank constant 10 | 0.336 | 20.61% | 30.79% | +0.0123 | −0.35 pp |
| Hybrid with normalized scores and 20% BM25 weight | 0.336 | 20.50% | 31.91% | +0.0118 | +0.76 pp |
| Hybrid with 10 reserved BM25 slots | 0.324 | 20.50% | 31.62% | 0.0000 | +0.48 pp |

- Query feedback at equal original and feedback weights improved Recall@20 by **1.62 percentage points** against dense retrieval (95% paired interval **+0.57 to +2.73**). Its nDCG@20 gain was **+0.0130** (**+0.0026 to +0.0237**). Its Recall@100 interval spans zero.
- Graph averaging at equal dense and graph weights gained **1.31 points** at 100 (**+0.49 to +2.11**). Its nDCG@20 change was uncertain. The degree-preserving shuffle was substantially worse at that weight. At the fixed 25% weight, real graph links also beat the shuffled graph on nDCG@20 (**+0.0146**, interval **+0.0068 to +0.0225**), but their Recall@100 difference was uncertain. The comparison measures embedding similarity links and has no bearing on the correctness of scientific relationship edges.
- Normalized score fusion improved nDCG@20 by **0.0118** (**+0.0039 to +0.0209**) and Recall@100 by **0.76 points** (**+0.08 to +1.98**) over the locked hybrid, while Recall@20 was nearly unchanged. At 500, it recovered **42.36%**, below the locked hybrid's **46.78%**. The preferred fusion can therefore depend on the candidate budget.
- The title-only arm lost **0.0202 nDCG@20** versus title and abstract (**−0.0370 to −0.0033**). Abstract-only and prefix removal were close enough that their nDCG intervals included zero. Keeping singletons improved standalone BM25. That setting has not been tested inside the new hybrids.

At equal budgets of 200 and 500, the graph reached **40.23%** and **51.49%** recall versus dense retrieval at **37.24%** and **48.03%**. The larger pool recovers more indexed and judged papers. It is a candidate-generation measure and does not measure how useful those additional papers would be to a reader at fixed display depth.

These comparisons support a follow-up with **query feedback for early ranking** and **graph smoothing for candidate coverage**. Score fusion remains a separate candidate at 100 papers. The next independent benchmark should compare the individual winners and a combined pipeline under fixed budgets, since the ablations do not estimate interactions. [Per-query data and paired results](../benchmarks/aggregate/nfcorpus_ablation_results.json)

## Reproduction

Use the same BEIR archive and pinned quantized BGE-small model as in the [first NFCorpus transfer test](BIOMED_NFCORPUS_HOLDOUT.md). An empty cache directory works. The runner embeds document fields once and reuses checked caches on later runs. The project archive includes the code, development grid, held-out per-query results and paired intervals.

```sh
python3 -m research.evaluate_nfcorpus_ablations --dataset NFCORPUS_ZIP \
  --screen research/external_retrieval_100.json --baseline research/nfcorpus_holdout_results.json \
  --model BGE_SMALL_DIRECTORY --cache-dir NFCORPUS_VECTOR_CACHE \
  --output research/nfcorpus_ablation_results.json
```
