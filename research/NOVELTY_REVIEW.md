# Biomed prior-work review and 100-paper evaluation

> **Status, 29 Dec 2026.** The prior-work review still stands. The 100-paper replay was replaced by the [200-paper pool](POOL_200.md) and, for cross-field links, by the [frequency-matched test](BIOMED_FREQUENCY_MATCHED_BRIDGE.md). See the [research index](README.md).

Reviewed 1 December 2026. Scope is literature-assisted **human germline sequencing benchmark design**, biomedical literature discovery, and scientific AI systems with overlapping capabilities.

This review records the 100-paper experiment. See the [chemistry update](archive/CHEMISTRY_UPDATE.md) for the later 120-paper experiment and use `--scope genomics-discovery` to reproduce the full-pool numbers below.

## Verdict

**Most of the broad concept is established.** Biomedical graph discovery, evidence-linked hypothesis generation, temporal replay, AI-generated experiment designs, and contextual variant-calling benchmarks all have direct precedents. The current Biomed prototype is a transparent combination of existing ideas. It ranks concept pairs in a curated literature graph, shows sources for each hop, and reproduces summary statistics from a published sequencing benchmark.

**The narrower contribution is still open.** The closest sources reviewed did not document a prospective comparison of a literature discovery system that proposes **human small-variant benchmark experiments** and validates each proposal's sample, assay, coordinate system, truth release, evaluation mask, performance metric, and counterevidence before review. This is a bounded finding about the reviewed sources. Neither the absence of a direct match in the search nor the retrospective replay establishes novelty. The proposal-validation workflow described below is research design. The current CLI does not generate or check complete experiment cards.

## Evidence searched and included

The default index now contains **100 unique papers** with verified PMIDs and DOIs, source links, curated tags and short evidence summaries. It preserves all 14 original records. The added 86 comprise 50 human genomics papers, 18 biomedical literature discovery papers and 18 biomedical AI or knowledge graph papers. The working scopes are therefore **64 genomics** and **36 discovery/AI**. The Zotero bibliography has 100 entries. The data manifest lists 12 benchmark, registry and tool resources. [Paper corpus](papers.json) · [Original seed](seed_papers.json) · [Data manifest](datasets.json) · [Bibliography](references.bib)

Eleven PubMed queries returned 258 candidate rows, 228 unique PMIDs, before targeted identifier lookups and preservation of the seed. Searches covered benchmarking and difficult genome contexts, pangenomes, literature-based discovery, temporal knowledge graphs, and AI hypothesis generation. The search record gives exact wording and returned identifiers. Two focused SciSpace searches cross-checked domain and methods comparators. Targeted Scite excerpts and primary papers, conference proceedings, project documentation and NIST releases were used for the comparisons below. Where the evidence was a preprint, author-reported result or project description, the review labels it accordingly. The collection is purposive and the review is bounded by the searched sources and date. [Queries and selection record](search_manifest.json)

For newly added records, the replay uses the publication's online year where PubMed reports it, falling back to the issue year. Some preprints may have appeared earlier. The original seed uses its frozen dates. Retrospective comparisons should be rerun with first-public dates checked individually before any publication claim.

## Closest existing work

| Existing system or study | Documented overlap with Biomed | Where the reviewed evaluation differs |
| --- | --- | --- |
| [LION LBD](https://pubmed.ncbi.nlm.nih.gov/30304355/) and [MeSH co-occurrence link prediction](https://pubmed.ncbi.nlm.nih.gov/27435341/) | Use literature-derived associations and indirect paths to surface biomedical links. LION also provides inspectable literature evidence. | Their task is biomedical link discovery. LION discusses why later co-occurrence alone fails as a ground-truth label for biological importance. |
| [SemNet 2.0](https://pubmed.ncbi.nlm.nih.gov/35936510/) and [LinkExplorer](https://pubmed.ncbi.nlm.nih.gov/35139158/) | Rank biomedical concepts or predicted links and expose graph explanations. | Explainable paths are already available. The published evaluations focus on relation or concept rankings rather than whether proposed genomics tests can be run faithfully. |
| [PubTator 3.0](https://pubmed.ncbi.nlm.nih.gov/38572754/) | Large biomedical literature search with normalized entities and relationship search. | This is a stronger retrieval baseline than matching a few words in curated summaries. |
| [SKiM-GPT](https://pubmed.ncbi.nlm.nih.gov/41408154/) | Combines A–B–C co-occurrence leads with retrieved PubMed evidence and LLM hypothesis assessment. It shows sources and reasons and compares its scores with biologists' ratings. | Validates literature-supported disease–gene–drug judgments on 14 hypotheses. It directly anticipates the idea of expert review for graph-derived biomedical hypotheses. |
| [eGoT](https://pubmed.ncbi.nlm.nih.gov/42412787/) | Builds a graph from biomedical publications and uses graph and vector retrieval for multi-hop, evidence-traceable synthesis and hypothesis generation. | Reports retrieval benchmarks and biomedical examples. Its published tests address retrieval and plausible links across evidence sources. |
| [BioDisco](https://ijcai.org/proceedings/2026/752) | Combines knowledge graphs, literature retrieval, multi-agent refinement, temporal evaluation and human assessment for biomedical hypothesis generation. | The closest overall precedent for the broad concept. Its reported expert evaluations focus on generated biomedical hypotheses, including cardiovascular disease and immunology examples. |
| [Temporal biomedical graphs](https://pubmed.ncbi.nlm.nih.gov/39196748/) and [time-aware hypergraphs](https://pubmed.ncbi.nlm.nih.gov/42157957/) | Predict later biomedical associations or sets of co-mentioned concepts from historical evidence. | The temporal evaluation idea is established. These methods go beyond Biomed's current two-hop and pairwise replay. |
| [ResearchAgent](https://aclanthology.org/2025.naacl-long.342/) and [Google Co-Scientist](https://doi.org/10.1038/s41586-026-10644-y) | Use scientific literature to formulate research problems, methods or experiments. Co-Scientist reports selected biomedical experimental validations. | Evidence-backed experiment planning and hypothesis refinement are already established at the general level. Neither paper evaluated the specific human-germline benchmarking task above. |
| [Biomni](https://doi.org/10.1126/science.adz4351), [BioMedAgent](https://doi.org/10.1038/s41551-026-01634-6) and [Pipette](https://www.biorxiv.org/content/10.64898/2026.04.08.717332v1) | Plan or execute biomedical data analyses. The Pipette preprint explicitly builds a literature-derived graph of compatible bioinformatics steps. | Tool compatibility and workflow execution have close prior art. Pipette's reported evaluations concern workflow reproduction, including RNA sequencing examples. |
| [Generative AI for genomic variant literature retrieval](https://doi.org/10.1186/s13059-026-04237-1) | Compares five AI tools using blind expert assessment on summaries for 40 human variants, including citation quality. | A direct precedent for evaluating AI and literature in genomics. The task is interpretation of given variants. |
| [StratoMod](https://pubmed.ncbi.nlm.nih.gov/39397114/) and [SDrecall](https://pubmed.ncbi.nlm.nih.gov/41526966/) | StratoMod predicts context-dependent variant-calling errors and studies reference choice. SDrecall targets short variants in segmental duplications. | Direct controls for common proposals about missed variants. The prediction problem and approaches to improving recall in duplicated regions already exist. |
| [GIAB/precisionFDA](https://pubmed.ncbi.nlm.nih.gov/35720974/), [GA4GH best practices](https://pubmed.ncbi.nlm.nih.gov/30858580/), [NCBench](https://pubmed.ncbi.nlm.nih.gov/39345270/) and [vcfdist](https://pubmed.ncbi.nlm.nih.gov/38071244/) | Provide public benchmark data, context-specific precision and recall, continuous standardized evaluation and representation-aware comparison. | The benchmark and scoring layers have mature predecessors. Biomed can reuse them to test whether it helps choose *which comparison to run*. |

The comparison is based on published objectives and evaluations. It makes no claim about undocumented features or whether other teams have internally tried the same task. Author-reported performance from separate benchmarks cannot be compared as a head-to-head ranking.

## What the expanded prototype actually measured

All three rankers saw the same candidate pool *within* each replay. Candidates were concept pairs absent in the earlier records, and a positive required a later co-mention in the curated corpus. An anchor was scored only if it had at least four candidates and at least one later positive. `Hits@3` is the number of scored anchors with any positive in the top three. Mean reciprocal rank (MRR) gives more weight to earlier hits.

| Corpus and time window | Train / later papers | Anchors | Graph hits / MRR | Lexical hits / MRR | Popularity hits / MRR |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original seed, through 2022 → 2023–2024 | 9 / 4 | 10 | 10 / 0.733 | 7 / 0.498 | 10 / 0.767 |
| Full pool, through 2022 → 2023–2024 | 38 / 30 | 33 | 22 / 0.568 | 12 / 0.351 | 14 / 0.363 |
| Full pool, through 2023 → 2024–2025 | 50 / 35 | 33 | 19 / 0.472 | 9 / 0.254 | 9 / 0.294 |
| Full pool, through 2024 → 2025–2026 | 68 / 32 | 33 | 20 / 0.504 | 11 / 0.318 | 7 / 0.219 |
| Genomics only, through 2022 → 2023–2024 | 27 / 20 | 21 | 15 / 0.629 | 11 / 0.427 | 17 / 0.711 |
| Genomics only, through 2023 → 2024–2025 | 35 / 22 | 23 | 12 / 0.517 | 9 / 0.311 | 15 / 0.584 |
| Genomics only, through 2024 → 2025–2026 | 47 / 17 | 21 | 12 / 0.432 | 9 / 0.354 | 14 / 0.530 |

On the combined corpus, the graph ranked later tags better than these baselines. To test whether the methods papers helped *genomics*, the matched replay used the same eligible genomics concepts and same later genomics papers for both indexes. The graph obtained **15/21, 12/23 and 12/21** in the three windows with either index, with identical MRR. The frequency baseline led in each window. The two scopes shared **zero exact tags** by each training cutoff and only the generic `reproducible benchmarking` tag across the full 100. This explains why the additional material could be read and searched but could not supply meaningful cross-scope graph paths in the current test. Deliberate, independently reviewed cross-field relationships are the missing input.

The replay has overlapping windows, hand-picked papers and tags, repeated anchors, and incomplete positive labels. It measures retrospective tag retrieval within this collection. It cannot establish discovery quality, a causal advantage from adding another field, or sequencing accuracy. The lexical ranker is a lightweight prototype baseline. The prior precisionFDA data check remains a reproduction of published outcomes.

Reproduce from the repository root:

```sh
python3 -m biomed --scope genomics-discovery evaluate --cutoff 2022 --through 2024
python3 -m biomed --scope genomics evaluate --cutoff 2022 --through 2024
python3 -m research.evaluate_pool --edition 100 --cutoff 2022 --through 2024
python3 -m biomed --corpus research/seed_papers.json evaluate
```

## Which example ideas survive the overlap check?

| Candidate | Assessment | Implication |
| --- | --- | --- |
| “Use graph references to reduce missed human variants in hard-to-map regions.” | **Already studied.** HPRC reports changes in small-variant accuracy, and StratoMod tests where graph-based reference mapping matters. Personalized references also have direct experimental comparisons. [HPRC](https://pubmed.ncbi.nlm.nih.gov/37165242/) · [StratoMod](https://pubmed.ncbi.nlm.nih.gov/39397114/) · [Personalized Pangenome References](https://pubmed.ncbi.nlm.nih.gov/38168361/) | Use as an already-known control. A proposal repeating it should receive no novelty credit. |
| “Change the scoring method to see whether indel-caller rankings are stable.” | **Already studied.** vcfdist directly studies ranking stability across variant representations in the precisionFDA submissions. [vcfdist](https://pmc.ncbi.nlm.nih.gov/articles/PMC10710436/) | Use as a second direct control. An exact replication is valuable for validating scoring, with replication identified explicitly. |
| “Check whether the apparent advantage of a fixed short-read workflow survives a truth-set update on the same difficult intervals.” | **Partially anticipated.** GIAB has compared fixed callsets over benchmark releases, and newer benchmark releases and workflows are available. The reviewed sources did not answer every precise workflow-pair × release × shared-stratum comparison. [Earlier GIAB comparison](https://pubmed.ncbi.nlm.nih.gov/36452119/) · [HG002 v5.0q](https://www.nist.gov/programs-projects/genome-bottle) | A narrowly defined replication or extension. Predefine the two workflows, shared confident intervals, segmental duplication vs tandem-repeat strata, reference build, decision metric and precision tolerance before seeing results. Analyze newly assessable intervals separately. |

## Evaluation that would establish a contribution

**Test the output, including its evidence and feasibility.** Define 24 human benchmark-design questions before running models, covering low mappability, duplications, tandem repeats, variant representation, reference changes and truth-set portability. Include questions with definite prior answers as controls. Ask for one proposed comparison per question with both original citations and a feasible data specification. Give ordinary retrieval and a generic evidence-grounded planner the same source cutoff, corpus access, output schema, and time or model budget. Compare three Biomed conditions: genomics only, cross-field sources without typed bridges, and cross-field sources with typed bridges.

**Make transfer testable.** Require each proposed transfer to identify the wording in its source paper, the assumption that must hold in human variant scoring, the expected benefit, and a counterexample or counterevidence search. A method for filtering indirect literature links, for instance, might inspire rejecting benchmark suggestions whose only support comes from the same source lineage. That transfer is an evaluation hypothesis. Two papers sharing generic vocabulary supply little evidence for it. Review bridge annotations before exposing adjudicators to later outcomes.

**Reject invalid experiments before scoring novelty.** Every draft must state the public sample, assay and caller versions, compatible reference and comparator, released truth set and confident-region mask, stratum definition, primary metric, and a result that would disconfirm the proposal. Flag sample overlap with training, build mismatches, unclear denominators, and confounded changes in pipelines. For the truth-release sensitivity check, compare the same fixed query calls against both variants of truth on common assessed intervals and report SNVs and indels separately.

**Use blind paired review.** Randomize draft order and remove system labels. Two bioinformatics reviewers judge whether each proposal is feasible, directly supported and already tested. Resolve disagreements with a frozen rubric and an independent adjudicator. Primary outcome is the share of questions producing a feasible, citation-supported experiment that adds a genuine comparison beyond direct prior work. Report paired differences and uncertainty by question, alongside false novelty claims, invalid controls, and review time. Run one locked comparison on public data only after a candidate passes review. If expert assessment and actual run readiness show no lift over ordinary retrieval plus the same planner, report that result.

**Positioning:** Biomed is currently a transparent research prototype for evaluating literature-led design of human variant benchmarks. Its potential contribution depends on independently verified cross-field transfer and measurable improvement in the quality or cost of benchmark design.
