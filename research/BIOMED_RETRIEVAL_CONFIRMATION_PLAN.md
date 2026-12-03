# Biomed retrieval confirmation plan

## Starting evidence

On 223 NFCorpus queries, top-three pseudo-relevance feedback raised BGE-small Recall@20 from 19.92% to 21.54%. Averaging paper scores over semantic neighbors raised Recall@100 from 31.15% to 32.46%. Both comparisons kept the output budget fixed. These effects were measured separately on a reused benchmark. The combined system, new scientific questions, and the accuracy of typed edges remain open. [Ablation report](BIOMED_NFCORPUS_ABLATIONS.md)

## Run the next comparison

Use the official LitSearch clean corpus and all eligible queries as the first independent transfer test. LitSearch contains 597 scientific literature queries in ML and NLP, with roughly 64,200 records in its clean corpus. Index title and abstract. Keep the released target papers and use the same corpus for every arm. Record query and paper IDs, checksums, missing records, and counts before scoring. Keep the labeled query file out of retrieval and parameter selection. Copy the NFCorpus settings before opening LitSearch relevance judgments. [LitSearch paper](https://aclanthology.org/2024.emnlp-main.840/) · [Released dataset](https://huggingface.co/datasets/princeton-nlp/LitSearch)

| Arm | Candidate selection | Ranking |
| --- | --- | --- |
| Dense baseline | BGE-small top 100 | Original dense score |
| Graph only | Graph-smoothed dense top 100 | Graph-smoothed score |
| Feedback only | BGE-small top 100 | Feedback-adjusted dense score |
| Combined | Graph-smoothed dense top 100 | The same feedback-adjusted dense score |
| Shuffled-graph control | Same graph formula with degree-preserving shuffled edges | The same feedback-adjusted dense score |
| Current system baseline | BM25 + BGE-small top 100, locked 35% BM25 weight and RRF constant 60 | Original hybrid order |

Use the same three seed papers from the unmodified initial dense ranking for both feedback arms. Use normalized BGE-small vectors. Graph smoothing combines the paper's score and the mean score of its eight nearest paper neighbors with equal weights. Query feedback combines the original query score and the similarity to the mean of its three dense seed embeddings with equal weights. These choices follow the NFCorpus development settings. Use deterministic tie-breaking by paper ID. Use no citation edges, title/abstract generation, or new encoder in this round. At larger corpus scale, record the graph build time and index size. Build exact neighbors in blocks or predefine and audit approximate-neighbor accuracy before measuring retrieval. Preserve per-query results and report duplicate or missing IDs.

## How to read the outcome

- **Candidate coverage.** Compare Recall@100 for graph versus dense and combined versus feedback-only. Compare real and shuffled graph retrieval at the same budget.
- **Top-20 usefulness.** Compare feedback-only to dense on the same 100 papers, and report nDCG@20 and Recall@20. A secondary diagnostic reorders the identical graph shortlist by its original dense score to further isolate feedback from candidate selection.
- **Deployment decision.** Compare the combined pipeline with the current hybrid on paired query scores. Advance a graph configuration as a candidate only if Recall@100 improves by at least one percentage point and the paired 95% interval is above zero. Advance feedback as a candidate only if the nDCG@20 improvement is at least 0.01 and its paired interval is above zero. These are proposed project thresholds, not thresholds estimated from LitSearch. For either change, check for regressions on the other measure and report latency and index size. Record negative or inconclusive outcomes as well.
- **Scientific domain validation.** LitSearch establishes transfer to general research retrieval. Repeat the frozen arms on biomedical evidence queries before changing Biomed's default. BioASQ Task b supplies article and snippet judgments and has access requirements on some downloads. A specialist holdout can instead use fixed abstract pools and independent source and passage judgments, with study families kept together. [BioASQ data](https://participants-area.bioasq.org/datasets/)

## After retrieval

Test whether suggested links identify the correct passage, study scope, comparator and evidence relationship. Use blinded reviews of retrieved and missed pairs before using typed edges in graph training. Keep concept extraction, relationship verification and experiment-proposal quality separate. The proposed next comparison concerns document retrieval, and any discovery claim requires its own evaluation.
