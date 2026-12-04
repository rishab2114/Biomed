# Preregistration: does graph expansion recover complete evidence sets? (SciDocs)

This plan was fixed and committed on 4 December 2026 for work-queue priority 4. It was written **before any retrieval run on SciDocs** and before any ranking was inspected. The only data looked at beforehand were the size of the corpus and query files, and the number of judged-relevant papers per query, which was needed to confirm the endpoint is meaningful.

## Question

Thread D1 records three earlier results at a 100-paper depth. They are suggestive but small, and none is significant:

| Benchmark | Graph only complete | Comparator only complete | Comparator |
| --- | ---: | ---: | --- |
| SciFact-Open | 3 | 0 | BM25 |
| LitSearch | 5 | 1 | Dense |
| LitSearch | 3 | 1 | Hybrid |

The question is whether embedding-graph expansion recovers the *complete* set of judged papers more often than the incumbent hybrid retrieval.

## Benchmark

**BEIR SciDocs**, citation-prediction test split:

| Item | Value |
| --- | --- |
| Queries | 1,000 (each a paper title) |
| Corpus | 25,657 title-and-abstract records |
| Judged-relevant papers per query | Papers the query paper cites: 940 queries have 5, 49 have 4, 10 have 3, 1 has 2 |

Pinned files:

| File | Source | SHA-256 |
| --- | --- | --- |
| `corpus.parquet` | `BeIR/scidocs@acebceec772628c6679d76d6cff30ad517d17f4e` | `e1855cbf47a19e4ff1fc870674c3c441bc5a32a76ecc151851d4452a9aa43a28` |
| `queries.parquet` | same | `f9ad7adff7d396e652789de371f69b5a3adfa8f39e1f37fff728c231e7db3202` |
| `test.tsv` | `BeIR/scidocs-qrels@735ea1048e37b1ebce14c6dc3d33a5edaf66d3dc` | `dcd3d7f77417294bb6f338537f3c28d8a5ea72b30fe6633f407fa85528767e35` |

**Why this benchmark:**

- It has not been used in BioMed.
- Each query has a small, fixed evidence set, as Thread D2 asks.
- It is scientific literature.

**Labels:** relevance comes from citations and is not verified by a human. Missing citations count as non-relevant.

## Arms

All arms use the same settings as the locked LitSearch comparison ([report](BIOMED_LITSEARCH_CONFIRMATION.md)), unchanged:

- **Encoder:** BGE-small, `Xenova/bge-small-en-v1.5`, quantized ONNX, pinned SHA-256 as in `research/run_contextual_graph.py`. The 384-token cap is unchanged.
- **Query text:** the BioMed query prefix plus the query title.
- **Document text:** title and abstract.

| Arm | Definition |
| --- | --- |
| Dense | Cosine ranking. |
| Hybrid (incumbent) | Reciprocal-rank fusion of dense and BM25: constant 60, BM25 weight 0.35, BM25 index from `research/evaluate_open_verifier.make_index`. |
| Graph | 0.5 × dense score + 0.5 × mean dense score of each paper's 8 exact nearest neighbours in the corpus. |
| Shuffled graph (control) | The same, on a degree-preserving shuffle of the neighbour graph, seed 17. |

Every arm returns exactly 100 unique papers.

## Endpoints

- **Primary endpoint:** the share of queries for which all judged papers appear in the top 100 (complete set at 100).
- **Primary comparison:** graph against hybrid. The test is an exact two-sided sign test on discordant queries, where only one arm found the complete set.
  - **Pass:** graph-only exceeds hybrid-only and p < 0.05.
  - **Fail:** anything else.
- **Secondary comparisons,** reported whatever the outcome:
  - Graph against dense.
  - Graph against shuffled graph.
  - Recall@100.
  - Any-found@100.
  - Complete set at 20.

## Decision

Thread D1 gives the stakes:

- **On a fail,** the graph becomes a browsing aid only, and no further retrieval scaling is done with it.
- **On a pass,** it becomes a candidate second-stage expander for audit retrieval. That would still need a human-verified benchmark before any claim about biomedical audits.

## Deviations

None so far.
