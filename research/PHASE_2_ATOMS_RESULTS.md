# Phase 2 proposal evidence and random-paper test

## Masked drafting and evidence screening

Drafted and screened **90 cards** from masked retrieval packets across three corpora, including 72 design cards and 18 prior-work controls. Each of the three retrieval arms supplied six citations. For every question, the three arms used the same analyst-written benchmark recipe, so differences below reflect the evidence retrieved. Recipes were frozen before scoring. The evidence search used exact phrase patterns on frozen PubMed titles and abstracts. Card fields include sample or eligibility, controlled comparison, metric, falsifier, and a missing input or design check. [Protocol](PHASE_2_ATOMS_PROTOCOL.md) · [Recipes](phase2_proposal_templates.json) · [Score receipts](../ARCHIVE.md#access-to-working-materials)

| Corpus | Graph, both evidence roles found | BM25 keyword, both roles found | Popularity, both roles found |
| --- | ---: | ---: | ---: |
| Original 200 | 6/8 | 8/8 | 6/8 |
| Separate 200 | 5/8 | 5/8 | 5/8 |
| Original 200 plus 100 randomly sampled papers | 6/8 | 7/8 | 6/8 |

All methods hit one of the two registered exact-paper controls on the original and expanded corpora. Those exact controls are outside the separate 200 by design. Each design card identifies at least one remaining input or compatibility check. The reported counts are **phrase-level evidence coverage**. Card feasibility, claim entailment, and independent blinded scientific review remain pending.

A masked spot-check illustrates the gap between matching words and supporting a comparison. For Q01, VCboost studies long-read filtering of false positives, while the proposed test concerns short-read indel recall. For Q02, DuploMap establishes why duplication identity can challenge alignment, but the paper focuses on long reads and does not establish a matched short-read error gradient. For Q03, VarSCAT supplies a useful repeat-annotation method, while the X/Y benchmark in the same packet does not directly establish the proposed autosomal indel comparison. [VCboost](https://pubmed.ncbi.nlm.nih.gov/42566707/) · [DuploMap](https://pubmed.ncbi.nlm.nih.gov/33035301/) · [VarSCAT](https://pubmed.ncbi.nlm.nih.gov/37566612/) · [X/Y benchmark](https://pubmed.ncbi.nlm.nih.gov/39779690/)

The card drafts are separate from their method key. [Original 200 cards](../ARCHIVE.md#access-to-working-materials) · [Separate 200 cards](../ARCHIVE.md#access-to-working-materials) · [Expanded 300 cards](../ARCHIVE.md#access-to-working-materials)

## Random-paper augmentation

Sampled **25 papers per topic** from four fixed, scoped PubMed relevance frames with seed 40217. The topics were analytical chemistry, biotechnology through bioprocess measurement, human biomedical measurement, and basic human cell biology. Eligibility required a PubMed abstract and DOI, and excluded PMIDs and DOIs in both previous sets. The random draw is within each topic-defined frame. [Expanded 300-paper corpus](random_expanded_papers.json) · [Candidate pools, exact queries and selected IDs](random_snapshot.json)

Keeping the retrieval settings fixed, the larger index changed the graph shortlist on all ten questions. The graph retrieved newly added papers **five times across four questions**. Keyword search and popularity each retrieved newly added papers twice across two questions. None of the added papers triggered either registered evidence-role rule on the eight design prompts. The existing papers also moved in the rankings when the corpus was enlarged. This single draw provides no evidence that random expansion improved coverage. The graph's extra exposure to the random articles is a reason to measure evidence relevance rather than the count of new connections. [Expanded retrieval audit](../ARCHIVE.md#access-to-working-materials)

## How the related work tackles the same problem

| Method | What it selects or measures | Biomed comparison |
| --- | --- | --- |
| **SciMuse** | Uses concept pairs from a large scholarly graph and a common LLM to write research ideas. More than 100 group leaders rated over 4,400 suggestions. Graph-selected pairs failed to improve expert-rated interest over a titles-only GPT baseline. | Use an equal-information no-graph baseline with the same drafter. Treat idea interest and the ability to run a genomics experiment as separate outcomes. [Paper and published reference](https://arxiv.org/abs/2405.17044v4) |
| **The Alien Space of Science and idea atoms** | An LLM extracts conceptual units from papers, clusters them into idea atoms, and scores sets on coherence and how likely existing author communities would be to propose them. The trained demonstration used 16,068 LLM-research papers. | The current Biomed prototype uses analyst-defined pieces with explicit roles, such as sample, read or callset, query build, truth, region mask, comparator and criterion. This makes a concrete task auditable. Author histories, a biomedical atom vocabulary and an availability validation would be needed for an Alien Space replication. Corpus rarity is a separate baseline. [Alien Space paper](https://arxiv.org/abs/2603.01092v3) |
| **GRAPH and Cross Engine** | The imported Cross Engine ranks normalized two- and three-hop paths. GRAPH adds shared-neighbour resource allocation. The upstream GRAPH tree also documents an exploratory Alien Space adaptation for a different problem. | Current Biomed uses the two graph rankers for evidence retrieval. The frozen proposal recipes have explicit assumptions and let us test whether cited evidence supports each role. [Ranker](run_phase2_retrieval.py) · [Upstream Alien Space notes](https://github.com/rishab2114/GRAPH/blob/090e599c74d83b9a6f0370890db5ae9bbbf8e34c/docs/alien-space-evaluation.md) |
| **Impact4Cast** | Forecasts the growth and citation impact of new concept combinations using an evolving graph. | Predicted publication impact answers a different question from whether a benchmark comparison can be run. Use impact or popularity as a separate ranking baseline. [Paper](https://arxiv.org/abs/2402.08640) |
| **Swanson-style A–B–C and BioDisco** | A–B–C literature discovery uses an intermediate concept to find indirect links. BioDisco adds knowledge graphs, literature retrieval, feedback, and expert or temporal evaluation. | Graph paths propose connections. Direct evidence and executable benchmark constraints decide whether to act on them. [Literature discovery review](https://doi.org/10.1016/j.jbi.2017.08.011) · [BioDisco](https://ijcai.org/proceedings/2026/752) |
| **ResearchAgent** | Retrieves related scientific papers using a graph and underlying concepts, then uses LLMs to formulate questions, methods and experiments and critique drafts. | This is a close proposal-generation baseline. Give a common drafting process the same evidence budget, then assess benchmark specificity, compatible inputs and reproducibility. [Paper](https://aclanthology.org/2025.naacl-long.342/) |

## Decision

The graph has **yet to beat keyword search on this task**. Keep the two-hop and three-hop scores as candidates for one retrieval arm. Improve the next test by having separate reviewers assess the masked cards for citation entailment and input feasibility, and by using a common open-ended drafter to test whether graph evidence changes the proposed experiments. Add a titles-only comparison before attributing a benefit to the graph. Compare typed atom combinations by feasibility and overlooked prior-work or benchmark opportunities, with random valid combinations and a rarity baseline. The random-paper addition remains an experimental condition.

## Reproduce

Use [the retrieval runner](run_phase2_retrieval.py) with the locked [expanded snapshot](random_snapshot.json) and the original and four sampled PubMed XML files. Generate the masked cards with [the proposal runner](run_phase2_proposal_screen.py) and unblind with [the summary runner](summarize_phase2_proposals.py). The expanded retrieval packets, audit and masked cards reproduced byte for byte. All 16 repository tests passed. The archive preserves identifiers, query frames, checksums, scores and proposal drafts.
