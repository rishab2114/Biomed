# Bounded graph traversal up to 30 hops

> **Archived 29 Dec 2026.** The depth question is answered at larger scale in [the Phase 2 scale report](../PHASE_2_SCALE.md). Kept as a record of that run.

The established retrieval pipeline still uses Cross Engine's two- and three-hop path scoring by default. An optional bounded traversal can expand supported co-occurrence paths up to 30 edges from each question anchor. Each depth retains at most 32 paths, with at most 16 neighbours considered per expanded term. Each path must use distinct terms and only edges admitted by the paper-support threshold. Ranking multiplies normalized co-occurrence weights and applies a 0.85 factor per hop. This score measures relative path strength for this experiment.

For the depth comparison, run the same bounded algorithm at three and 30 hops. Keep the original 200 papers, abstract snapshot, ten questions, four anchors, two supporting papers per edge and six-paper output budget fixed. The shared-neighbour GRAPH score, BM25, popularity and keyword seed policies remain fixed. Compare reachable candidate terms and paper shortlists before looking at outcomes. The established Cross Engine ranking is a separate compatibility check because it sums path scores and uses a different search algorithm. Graph reach and phrase matches are descriptive. Independent scientific review is required to judge whether a new paper improves a proposal.

## Results on the original 200 papers

| Same bounded algorithm | 3-hop limit | 30-hop limit |
| --- | ---: | ---: |
| Deepest path explored | 3 | 30 |
| Candidate anchor–term pairs reached, summed across 40 question anchors | 679 | 4,532 |
| Path extensions examined | 8,197 | 202,713 |
| Design prompts with both phrase-level evidence roles | 7/8 | 7/8 |
| Exact-paper retrieval controls | 1/2 | 1/2 |

The graph changed the paper set for one of ten questions. On the linear-versus-pangenome question, the extra depth replaced an Alzheimer's literature-graph paper with a measurement-calibration paper. BM25 and popularity paper sets were identical across depth settings. The extra depth increased available connections considerably and supplied a different cross-field lead on one question. The preset screen did not register a gain from that lead. The paper swap does not establish a better experiment.

The default run reproduced its earlier packets and audit byte for byte. The 30-hop packets and audit reproduced under two Python hash seeds, and 22 tests passed. Diagnostics record the deepest route and PMIDs for each edge. These routes reflect co-mentions used by the ranker.

[Comparison receipt](../phase2_hop_comparison.json) · [Three-hop audit](../../ARCHIVE.md#access-to-working-materials) · [Thirty-hop audit](../../ARCHIVE.md#access-to-working-materials) · [Runner](../run_phase2_retrieval.py)
