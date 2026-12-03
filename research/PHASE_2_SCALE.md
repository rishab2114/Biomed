# Graph depth and geometric corpus expansion

## Frozen comparison

Compare 30, 60, 90 and 130 maximum hops on nested 300-, 600- and 1,200-paper PubMed abstract snapshots. Scope and scale are development choices. The base is the existing 300-paper pool. Draw 150 additional eligible papers in each of six topic-defined PubMed relevance frames. Append the first 50 in each seeded draw for 600 papers and all 150 per field for 1,200. Fields are AI, biology, medicine, biomedicine, chemistry and biotech. The AI frame targets retrieval, literature discovery, knowledge graphs and relevant evaluation. Draw without reusing PMIDs, normalized titles or DOIs from the base or the existing alternate 200. Each addition requires a title, abstract and DOI.

Hold the ten genomics benchmark questions, six-paper shortlist, first two keyword seed papers, the comparison arms and graph expansion limits constant. Compare depths within each corpus first, then look at corpus changes at a fixed depth. Retain bounds of 32 current paths and at most 16 outgoing neighbours per path. Penalize each additional edge with the established 0.85 multiplier. All graph paths use paper-backed co-mentions, and the same term cannot repeat within one path. A reached term and the final-ranked paper are different outcomes.

Measure deepest path, cumulative eligible anchor–term pairs, explored extensions, final paper membership changes, two exact-paper control tasks, and eight fixed benchmark recipes' phrase-level evidence coverage. Run keyword and popularity at each scale under the same paper budget. The baseline 30-hop comparison on 200 papers is historical context. Stop the grid after 1,200 papers. Nested single draws, ten development questions and a lexical proxy are limits of the experiment. Independent assessment of evidence relevance and protocol quality remains a separate requirement.

## Results

All four limits were reached on each corpus. The table counts eligible anchor–term pairs reached by the graph, summed across the question anchors. The same term can contribute under more than one anchor.

| Papers | 30 hops | 60 hops | 90 hops | 130 hops |
| --- | ---: | ---: | ---: | ---: |
| 300 | 3,514 | 6,324 | 9,138 | 10,828 |
| 600 | 6,382 | 10,819 | 14,743 | 20,433 |
| 1,200 | 6,671 | 12,591 | 18,325 | 23,931 |

**Depth changed zero of the ten graph paper rankings at all three corpus sizes.** At 1,200 papers, 130 hops examined 1,142,849 path extensions versus 278,245 at 30 hops, about 4.1 times as many. It produced the same papers in the same order. This is a result about the tested bounded traversal, scoring and six-paper output policy. A longer path stays eligible as a co-occurrence lead and receives a lower score per extra hop. A different reranking policy would require a separate experiment.

Corpus growth did change the graph's shortlist on all ten questions at each doubling when the hop limit stayed at 30. This was a combined topic expansion. It cannot isolate the effect of adding AI papers. The ten graph packets included 13 slots occupied by newly added papers at 600 and 14 at 1,200, counted across questions. This includes five and one slots respectively from the new AI sample.

| Papers | Graph, both phrase-level evidence roles | Keyword search | Popularity |
| --- | ---: | ---: | ---: |
| 300 | 6/8 | 7/8 | 6/8 |
| 600 | 6/8 | 6/8 | 6/8 |
| 1,200 | 5/8 | 6/8 | 5/8 |

Every method recovered 1/2 exact-paper controls at every size and depth. The graph's evidence-phrase score decreased rather than increasing with the largest corpus. That result describes these nested draws and recipes. The rubric can miss useful material and can accept text with unsuitable assay contexts. Neither broader reach nor matching phrases establishes a better benchmark experiment.

The run added 50 papers per field at 600 and 150 per field at 1,200, including the relevant AI frame. That frame includes biomedical graph retrieval and literature-discovery methods, with eGoT indexed in the combined corpus. All three corpora have the stated number of unique PMIDs and DOIs. Each smaller pool is contained in the larger one. The two 130-hop runs on the largest pool yielded byte-identical packets and audits under different Python hash seeds. All 23 repository tests passed. [600-paper corpus](papers_600.json) · [1,200-paper corpus](papers_1200.json) · [Sampling frames](sampling_frames.json) · [Grid results and cited path examples](../ARCHIVE.md#access-to-working-materials)

## What Biomed is and what is worth sharing

Biomed is a research prototype that retrieves papers, shows the intermediate terms and source papers linking them, and provides a workflow for writing a traceable human sequencing benchmark. The evidence gate checks source spans and input preparation. The separate benchmark runner reproduced the original precisionFDA reanalysis and verified recall on public HG003 and HG005 callsets. The reverse test maps published results back to candidate papers, with direct and indirect connections reported separately. [Benchmark and reverse audit](PHASE_2_CODE_AUDIT.md)

Biomedical literature graphs, multi-hop retrieval, and graph-supported hypothesis generation already exist. eGoT uses literature-derived graphs and multi-round querying. SciMuse directly compared graph-selected ideas with a titles-only LLM baseline and reported no increase in expert-rated interest. Biomed's narrower contribution is the auditable combination of retrieval, evidence checking, a runnable public-genomics benchmark, and measured cases where increasing graph depth or adding papers failed to improve the chosen evidence screen. [eGoT](https://pubmed.ncbi.nlm.nih.gov/42412787/) · [SciMuse](https://arxiv.org/abs/2405.17044v4)

This is worth sharing as a reproducible methods note or demonstration for people building research-discovery systems. A straightforward title is **What happens when a biomedical literature graph goes from 30 to 130 hops?** The measured story is that reach expanded while the ranked recommendations stayed fixed. The more ambitious claim that the system improves experiment design still requires independent review and fresh task sets. The corpus, development questions, and result selection should be clear in any shared description.

## Reproduce

[Sampling script](build_geometric_corpora.py) · [Retrieval runner](run_phase2_retrieval.py) · [Screen](run_phase2_proposal_screen.py) · [Grid validator](summarize_scale.py) · [600-paper snapshot](../ARCHIVE.md#access-to-working-materials) · [1,200-paper snapshot](../ARCHIVE.md#access-to-working-materials)

The corpus files contain bibliographic records and PMIDs. The snapshot files pin the PubMed XML used in each exact replay. A new PubMed fetch may reflect updated abstracts or metadata and change those checksums.
