# Research index

Every report, plan and protocol in this folder, grouped by line of work, with its status as of 29 December 2026. Use it to find the current word on a topic before reading older files.

- **Current decisions and open debates:** [DISCUSSION.md](../DISCUSSION.md)
- **Setup, data and reproduction:** [ARCHIVE.md](../ARCHIVE.md)
- **Full chronology:** [PROJECT_LOG.md](PROJECT_LOG.md)
- **The paper in progress:** [manuscript/reference_version_note.md](../manuscript/reference_version_note.md), with its [readiness check](PUBLICATION_READINESS_REFERENCE_VERSION.md)

Status words used below:

| Status | Meaning |
| --- | --- |
| **Current** | The latest word on its question. |
| **Running** | A preregistered test that has started; no result yet. Do not interpret partial receipts. |
| **Open plan** | Written but not carried out. Most wait on independent human reviewers. |
| **Done plan** | A plan or preregistration that has been carried out. The result file is named. |
| **Historical** | Finished earlier work. Still a valid record, but a later file goes further. |
| **Superseded** | Replaced by the file named. Kept as a record. |

Files named `PREREG_*` are never moved or edited after they are committed: their commit time is the evidence that the plan came before the result, and several runners read them by path. Superseded reports that nothing else depends on are kept in [archive/](archive/), each with a note at the top saying what replaced it. Nothing has been deleted.

## 1. Reference-version note (GIAB variant-calling benchmarks)

This is the line closest to a paper. A recall change between GIAB v3.3.2 and v4.2.1 is split exactly into a change in what is scored (scope) and a change in the truth on shared coordinates.

| File | What it is | Status |
| --- | --- | --- |
| [PUBLICATION_READINESS_REFERENCE_VERSION.md](PUBLICATION_READINESS_REFERENCE_VERSION.md) | Gate check before posting the note | **Current.** Ready except author items: full name and affiliation, funding and competing-interest confirmation, merge and release |
| [../manuscript/reference_version_note.md](../manuscript/reference_version_note.md) | Manuscript draft | **Current.** Waits on the many-caller test below |
| [BIOMED_REFERENCE_VERSION_UNCERTAINTY.md](BIOMED_REFERENCE_VERSION_UNCERTAINTY.md) | The scope and truth decomposition across HG002, HG003, HG005 and HG007 | **Current.** Scope is 59–98% of the movement (final releases) |
| [BIOMED_SECOND_CALLER.md](BIOMED_SECOND_CALLER.md) | DeepVariant on HG003, preregistered | **Current.** Scope 84% (SNV) and 82% (indel) |
| [BIOMED_TRUTH_MECHANISM.md](BIOMED_TRUTH_MECHANISM.md) | What the truth term is made of, with block-bootstrap intervals | **Current.** 99–104% is variants newly asserted over a reference genotype |
| [BIOMED_ORTHOGONAL_SUPPORT.md](BIOMED_ORTHOGONAL_SUPPORT.md) | Nanopore DeepVariant support for the newly asserted HG003 variants | **Historical.** Extended by the three checks below |
| [BIOMED_HG002_READ_SUPPORT.md](BIOMED_HG002_READ_SUPPORT.md) | Model-free nanopore read count, HG002 and HG003 | **Current.** 100% and 99.6% ALT support; corrected 8 Dec after an audit |
| [BIOMED_GENOTYPE_RECOUNT.md](BIOMED_GENOTYPE_RECOUNT.md) | Genotype-aware recount with HiFi and Element reads | **Current.** HiFi agrees (over 99.9%), Element short reads do not (about 6%) |
| [BIOMED_ASSEMBLY_CHECK.md](BIOMED_ASSEMBLY_CHECK.md) | Check against the complete HG002 assembly | **Current.** 2,486 of 2,487 usable sites carry the asserted genotype |
| [PREREG_MANY_CALLERS.md](PREREG_MANY_CALLERS.md) | 28 precisionFDA callsets on HG003, then HG004 and HG002 | **Running** (5 of 44 scorings on 29 Dec) |
| [PREREG_SECOND_CALLER.md](PREREG_SECOND_CALLER.md), [PREREG_TRUTH_MECHANISM.md](PREREG_TRUTH_MECHANISM.md), [PREREG_ORTHOGONAL_SUPPORT.md](PREREG_ORTHOGONAL_SUPPORT.md), [PREREG_HG002_READ_SUPPORT.md](PREREG_HG002_READ_SUPPORT.md), [PREREG_GENOTYPE_RECOUNT.md](PREREG_GENOTYPE_RECOUNT.md), [PREREG_ASSEMBLY_CHECK.md](PREREG_ASSEMBLY_CHECK.md) | Preregistrations for the checks above | **Done plan.** Results in the matching report |
| [HG002_RELEASE_COMPARISON.md](HG002_RELEASE_COMPARISON.md) | First fixed-callset comparison, HG002 v4.2.1 against draft v5.0q | **Historical.** v5.0q is now only an aside in the note |
| [HG002_SCORER_SENSITIVITY.md](HG002_SCORER_SENSITIVITY.md) | RTG against hap.py on the same inputs | **Current.** −0.692 against −0.706 points |
| [THREE_SAMPLE_REPLICATION.md](THREE_SAMPLE_REPLICATION.md) | DRAGEN on HG003, HG005 and HG007 | **Historical.** Extended by the decomposition report |
| [PHASE_2_RESULTS.md](PHASE_2_RESULTS.md) | HG003 and HG005 difficult-region gaps | **Historical** |
| [BIOMED_SPECIALIZATION.md](BIOMED_SPECIALIZATION.md) | Choice of the HG002 audit use case | **Done plan.** Result in HG002_RELEASE_COMPARISON.md |
| [PROSPECTIVE_EXECUTION_PROTOCOL.md](PROSPECTIVE_EXECUTION_PROTOCOL.md) | Three prefixed public-data tests | **Done plan.** Result in BIOMED_PROSPECTIVE_EXECUTION.md |
| [BIOMED_PROSPECTIVE_EXECUTION.md](BIOMED_PROSPECTIVE_EXECUTION.md) | Results of those tests, plus a 36-question evidence audit | **Historical** |
| [audit_read_support/README.md](audit_read_support/README.md) | Scripts for the independent recount audit | **Current** |

## 2. Literature retrieval benchmarks

The default is hybrid keyword and dense search. The graph's one significant result is complete-set recall on SciDocs, whose labels are citations rather than human judgments.

| File | What it is | Status |
| --- | --- | --- |
| [FULLTEXT_GRAPH_10000_AUDIT.md](FULLTEXT_GRAPH_10000_AUDIT.md) | 10,000-paper full-text graph and citation benchmark | **Current.** Hybrid 63.5% Hit@20, graph routing 57.7% |
| [BIOMED_MATCHED_EVIDENCE_RETRIEVAL.md](BIOMED_MATCHED_EVIDENCE_RETRIEVAL.md) | Exact-passage test at matched budgets (result of [../PROTOCOL.md](../PROTOCOL.md) and [EVIDENCE_RETRIEVAL_PROTOCOL.md](EVIDENCE_RETRIEVAL_PROTOCOL.md)) | **Current.** Graph 7/15, hybrid 6/15, direct passage search 7/15 |
| [BIOMED_SCIDOCS_COMPLETE_SET.md](BIOMED_SCIDOCS_COMPLETE_SET.md) | Preregistered complete-set recall test ([plan](PREREG_SCIDOCS_COMPLETE_SET.md)) | **Current.** Graph 11.1% against hybrid 8.5%, p = 0.00007 |
| [BIOMED_COMPLETENESS_AND_CONSISTENCY.md](BIOMED_COMPLETENESS_AND_CONSISTENCY.md) | Complete-set and consistency reanalysis of earlier receipts | **Current** |
| [BIOMED_HYBRID_HYDE_MISS_AUDIT.md](BIOMED_HYBRID_HYDE_MISS_AUDIT.md) | Defines the default hybrid on SciFact-Open | **Current** |
| [BIOMED_LITSEARCH_CONFIRMATION.md](BIOMED_LITSEARCH_CONFIRMATION.md) | Transfer test on LitSearch ([plan](BIOMED_RETRIEVAL_CONFIRMATION_PLAN.md)) | **Current.** Hybrid kept |
| [BIOMED_BGE_M3_FULL_COMPARISON.md](BIOMED_BGE_M3_FULL_COMPARISON.md) | BGE-M3 against BGE-small | **Current.** BGE-small kept |
| [BIOMED_SEMANTIC_GRAPH_ATTENTION.md](BIOMED_SEMANTIC_GRAPH_ATTENTION.md) | Trained graph-attention reranker | **Current.** Lost by 14 points to frozen semantic search |
| [BIOMED_BGE_M3_RERANKING.md](BIOMED_BGE_M3_RERANKING.md) | M3 reranking in a narrow window | **Historical** |
| [BIOMED_NFCORPUS_HOLDOUT.md](BIOMED_NFCORPUS_HOLDOUT.md), [BIOMED_NFCORPUS_ABLATIONS.md](BIOMED_NFCORPUS_ABLATIONS.md) | NFCorpus transfer and single-factor ablations | **Historical.** Gains did not transfer to LitSearch |
| [BIOMED_SCIFACT_OPEN_EXTERNAL_ROUND.md](BIOMED_SCIFACT_OPEN_EXTERNAL_ROUND.md), [BIOMED_TRIPLE_DIGIT_VERIFIER_ROUND.md](BIOMED_TRIPLE_DIGIT_VERIFIER_ROUND.md) | Earlier SciFact rounds | **Historical** |
| [GRAPH_SUPPLEMENT_PILOT.md](GRAPH_SUPPLEMENT_PILOT.md), [GRAPH_REVIEW_PILOT.md](GRAPH_REVIEW_PILOT.md), [PHASE_2_ATOMS_RESULTS.md](PHASE_2_ATOMS_RESULTS.md), [PHASE_2_ROBUSTNESS.md](PHASE_2_ROBUSTNESS.md) | Small graph-against-keyword pilots | **Historical.** Keyword tied or led |
| [PHASE_2_SCALE.md](PHASE_2_SCALE.md) | Traversal depth and corpus size | **Current.** Depth changed 0 of 10 rankings |
| [PHASE_2_ATOMS_PROTOCOL.md](PHASE_2_ATOMS_PROTOCOL.md) | Masked card screen | **Done plan.** Result in PHASE_2_ATOMS_RESULTS.md |
| [GRAPH_CONFIRMATION_PLAN.md](GRAPH_CONFIRMATION_PLAN.md) | 180 sealed human-written questions | **Open plan.** Questions not written |
| [PHASE_2_REVIEW_PROTOCOL.md](PHASE_2_REVIEW_PROTOCOL.md), [HG002_WORKFLOW_REVIEW.md](HG002_WORKFLOW_REVIEW.md) | Blinded reviewer studies | **Open plan.** Packets ready, no reviewers |

## 3. Evidence verifier and reviewer feedback

The learned text verifier has never accepted a valid case at its 0.85 threshold. The receipt-based structured verifier passes its controls.

| File | What it is | Status |
| --- | --- | --- |
| [BIOMED_CROSS_ENCODER_EVALUATION.md](BIOMED_CROSS_ENCODER_EVALUATION.md) | DeBERTa cross-encoder against the BGE head | **Current.** Macro-F1 0.523 against 0.514 |
| [BIOMED_VERIFIER_CONTEXT_AND_GRAPH_ATTENTION.md](BIOMED_VERIFIER_CONTEXT_AND_GRAPH_ATTENTION.md) | How much context the verifier sees | **Current** for the baseline; its attention-model plan is open |
| [BIOMED_EVIDENCE_FEEDBACK.md](BIOMED_EVIDENCE_FEEDBACK.md) | Review loop that retrains the verifier | **Open plan.** Waits on reviewer labels for 117 cards |
| [EVIDENCE_REVIEW_GUIDE.md](EVIDENCE_REVIEW_GUIDE.md) | Instructions for reviewers | **Open plan** |
| [BIOMED_DATASET_ADOPTION_AND_VERIFIER.md](BIOMED_DATASET_ADOPTION_AND_VERIFIER.md), [BIOMED_VERIFIER_AND_SEARCH_BREADTH.md](BIOMED_VERIFIER_AND_SEARCH_BREADTH.md) | First verifier and dataset choices | **Historical** |

## 4. Graph discovery (proposing links between concepts)

The graph beats random, popularity and frequency-matched controls at predicting which never-co-mentioned cross-field pairs are studied later. About 94% of its proposals are never studied, hits are usually one article, and no blinded expert has rated any proposal.

| File | What it is | Status |
| --- | --- | --- |
| [BIOMED_FREQUENCY_MATCHED_BRIDGE.md](BIOMED_FREQUENCY_MATCHED_BRIDGE.md) | Preregistered test against equally common concepts ([plan](PREREG_FREQUENCY_MATCHED_BRIDGE.md)) | **Current.** +4.5 points (2022), +5.5 (2020) |
| [PREREG_GRAPH_VS_SIMILARITY.md](PREREG_GRAPH_VS_SIMILARITY.md) | The same test against embedding similarity and a learned ranker | **Running** |
| [BIOMED_CROSS_FIELD_BRIDGE.md](BIOMED_CROSS_FIELD_BRIDGE.md) | First preregistered cross-field test ([plan](PREREG_CROSS_FIELD_BRIDGE.md)) | **Historical.** Tied popularity; settled by the frequency-matched test |
| [BIOMED_PUBMED_NOVELTY.md](BIOMED_PUBMED_NOVELTY.md) | PubMed-wide novelty replay of local graph proposals | **Historical.** Lead was mostly same-field pairs |
| [BIOMED_DISCOVERY_BENCHMARK.md](BIOMED_DISCOVERY_BENCHMARK.md) | Retrospective rediscovery pilot | **Historical.** BM25 and the shuffled graph ranked higher |
| [NOVELTY_REVIEW.md](NOVELTY_REVIEW.md) | Prior-work review and 100-paper replay | **Historical** prior-work verdict; replay superseded |
| [POOL_200.md](POOL_200.md), [PILOT.md](PILOT.md) | 200-paper and 14-paper discovery replays | **Historical** |
| [PHASE_2_CODE_AUDIT.md](PHASE_2_CODE_AUDIT.md) | Code audit; corrects earlier path counts | **Current** for the counts |
| [PROPOSAL_TRIAGE.md](PROPOSAL_TRIAGE.md) | Feasibility screen of 11 proposal cards | **Historical** |
| [BIOMED_REVERSE_STUDY_REPLAY.md](BIOMED_REVERSE_STUDY_REPLAY.md) | Replay with three studies held back | **Historical.** Graph added 0 roles |
| [CONTEXTUAL_GRAPH_AND_EXPERIMENT_DESIGN.md](CONTEXTUAL_GRAPH_AND_EXPERIMENT_DESIGN.md), [BIOMED_CATALOG_AND_CONTEXTUAL_GRAPH_DOUBLING.md](BIOMED_CATALOG_AND_CONTEXTUAL_GRAPH_DOUBLING.md) | Typed-role graph and catalog growth to 155,000 records | **Historical** |
| [BIOMED_FULL_TEXT_DISCOVERY_BACKLOG.md](BIOMED_FULL_TEXT_DISCOVERY_BACKLOG.md) | Section-level discovery idea | **Open plan** |
| `PHASE_2_AUTONOMOUS_DISCOVERY.md` (branch `phase2/autonomous-discovery`, pull request #2) | Question-free discovery mapping | **Open plan.** Not merged; idle since 10 Dec |

## 5. Programme, plans and project records

| File | What it is | Status |
| --- | --- | --- |
| [BIOMED_RESEARCH_PROGRAM.md](BIOMED_RESEARCH_PROGRAM.md) | Original five-step programme | **Historical.** Steps 1–4 (labels, verifier, model, review) still open |
| [PHASE_2_PLAN.md](PHASE_2_PLAN.md) | Phase 2 plan | **Done plan** for the benchmark; reviewer arm open |
| [BIOMED_RELEASE_AUDIT.md](BIOMED_RELEASE_AUDIT.md) | Audit of the 4 Dec public snapshot | **Historical** |
| [PROJECT_LOG.md](PROJECT_LOG.md) | Chronology up to the public handoff | **Historical.** New entries go in DISCUSSION.md |
| [../mvp/README.md](../mvp/README.md), [../mvp/validation/README.md](../mvp/validation/README.md) | Offline demo; reviewer pilot of the demo | **Current**; the pilot is an open plan |
| [../audits/README.md](../audits/README.md) | Second-model audit tool | **Current.** Not yet run (no API key) |

## Archive

| File | Replaced by |
| --- | --- |
| [archive/ORIGINAL_README.md](archive/ORIGINAL_README.md) | README.md, ARCHIVE.md and this index as entry points. Still the command reference for early experiments |
| [archive/CHEMISTRY_UPDATE.md](archive/CHEMISTRY_UPDATE.md) | [POOL_200.md](POOL_200.md) |
| [archive/FULL_POOL_RUN.md](archive/FULL_POOL_RUN.md) | [PHASE_2_CODE_AUDIT.md](PHASE_2_CODE_AUDIT.md) for corrected path counts |
| [archive/PHASE_2_HOP_TEST.md](archive/PHASE_2_HOP_TEST.md) | [PHASE_2_SCALE.md](PHASE_2_SCALE.md) |
| [archive/CATALOG_EXPANSION_AND_SYNTHETIC_EVAL.md](archive/CATALOG_EXPANSION_AND_SYNTHETIC_EVAL.md) | [BIOMED_CATALOG_AND_CONTEXTUAL_GRAPH_DOUBLING.md](BIOMED_CATALOG_AND_CONTEXTUAL_GRAPH_DOUBLING.md) |

## Keeping this index current

When a report is added, replaced or finished, update its row here in the same commit. Move a report into `archive/` only when nothing in code or in DISCUSSION.md links to it, and add a note at its top naming what replaced it.
