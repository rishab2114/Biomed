# Graph expansion and complete evidence sets on SciDocs: preregistered result

4 December 2026. **Independent evaluation on a benchmark BioMed had not used before.** The plan was committed before any retrieval was run.

| Item | Location |
| --- | --- |
| Plan | [`PREREG_SCIDOCS_COMPLETE_SET.md`](PREREG_SCIDOCS_COMPLETE_SET.md), commit `f8164d3` |
| Code | [`evaluate_scidocs_complete_set.py`](evaluate_scidocs_complete_set.py) |
| Aggregate | [`scidocs_complete_set.json`](../benchmarks/aggregate/scidocs_complete_set.json) |
| Per-query receipt (ranks of every judged paper, per arm) | [`scidocs_complete_set.json.gz`](../benchmarks/receipts/scidocs_complete_set.json.gz) |

## Setup

- **Data:**
  - BEIR SciDocs: 1,000 queries (paper titles), 25,657 titles and abstracts.
  - 2–5 judged papers per query, all of them papers the query paper cites.
  - Input files are pinned by SHA-256.
- **Arms:** the same as the locked LitSearch comparison.
  - BGE-small dense.
  - Hybrid (incumbent): BM25 + dense reciprocal-rank fusion.
  - Graph: dense score mixed with the mean score of each paper's 8 nearest neighbours.
  - Degree-preserving shuffled graph (control).
- **Depth:** 100 papers per arm.
- **Run:** about 29 minutes on CPU.

## Result

| Arm | Complete set @100 | Any found @100 | Recall @100 | Complete set @20 |
| --- | ---: | ---: | ---: | ---: |
| Graph | **11.1%** | 87.6% | 48.8% | 3.4% |
| Hybrid (incumbent) | 8.5% | 86.8% | 46.4% | 2.4% |
| Dense | 8.1% | 86.7% | 45.6% | 2.5% |
| Shuffled graph | 1.5% | 64.6% | 24.2% | 0.3% |

Complete-set comparisons are exact sign tests on queries where only one arm found the full set:

| Comparison | Graph only | Other only | p |
| --- | ---: | ---: | ---: |
| **Primary:** graph vs hybrid @100 | 34 | 8 | **0.00007** |
| Graph vs dense @100 | 35 | 5 | 0.000001 |
| Graph vs hybrid @20 | 11 | 1 | 0.006 |
| Graph vs dense @20 | 10 | 1 | 0.012 |
| Graph vs shuffled @100 | 96 | 0 | < 10⁻²⁸ |

**Preregistered verdict: pass.**

- Embedding-graph expansion recovered the complete set of judged papers more often than the incumbent hybrid, at both depths.
- The shuffled control collapses. So the gain comes from the real neighbour structure, not from mixing scores.

## Reading

1. **This is the first significant graph win in BioMed.** It is on the endpoint that D1 and D2 identified: finding *every* relevant paper, not just one.
2. **It agrees with the earlier small results.** SciFact-Open (3–0) and LitSearch (5–1 and 3–1) pointed the same way, and this test is large enough to settle it at this benchmark.
3. **The effect is real but modest in absolute terms.**
   - Complete-set recovery rises from 8.5% to 11.1%.
   - Recall@100 rises by 2.4 points.
   - Most five-citation sets are still not found by any method at depth 100.
4. **Caution about the labels.** The relevant papers are *citations*, and papers cited together tend to be near each other in embedding space. Neighbour averaging favours exactly that structure. The win may therefore be stronger on citation-derived labels than on human judgments of evidence. Per the plan, any claim about biomedical evidence audits needs a human-verified benchmark (work-queue priority 1).

## Consequence for the work queue

Following the decision rule in the plan, graph expansion becomes a **candidate second-stage expander for audit retrieval**. Two things should come next, and neither is more scaling:

- Repeat the test on a human-verified multi-evidence set.
- Measure what the extra recall costs. The retrieval budget is unchanged, but the graph needs an exact nearest-neighbour pass over the whole corpus, and that grows with corpus size.
