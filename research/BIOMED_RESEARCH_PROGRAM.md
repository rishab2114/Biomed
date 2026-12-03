# Biomed research program

## Scientific objective

Determine whether grounded cross-field retrieval helps researchers design stronger, testable experiments for **public human genome benchmarking**. A successful proposal specifies what to change, what to hold fixed, the primary outcome, the conditions that would falsify the idea, supporting and opposing evidence, and an executable audit trail. Researchers can then reproduce and evaluate the experiment using approved public data.

There are two independently measurable ideas. The software can surface useful evidence, and that evidence may improve how researchers design experiments. We need separate outcomes for both. A path count, document similarity score, or increase in paper count cannot substitute for either outcome.

## What has actually been built

| Prior discussion | Implemented and measured | Question still open |
| --- | --- | --- |
| Cross Engine and GRAPH paths | Frozen word co-occurrence baseline, reverse reconstruction of known topics, and traversal depth sweeps on earlier snapshots | Whether the graph improves source selection over semantic retrieval across unseen questions |
| Human sequencing benchmarks | Fixed-callset audit and three public sample replications on a different release pair, with truth releases, region masks and score receipts | How the localized discrepancy varies by scorer, caller, sample and release pair |
| MVP and evidence sources | Searchable literature catalog, curated audit explorer, two contextual snapshots, and provenance review visibility | Real reviewer time saved and relevance across specialist tasks |
| Synthetic data | 144 synthetic workflow traces of 20 events with single-field hard negatives and a donor-family holdout | Whether performance on real difficult links transfers beyond synthetic controls |
| Contextual modeling | Pretrained BGE title-and-abstract retrieval and passage-to-role suggestions with exact source identifiers | Edge verification, free-form entity extraction and learned graph ranking |
| Confirmatory evaluation | Completed 12-question development replay, completed external 100-query screen, and drafted 100 specialist questions for annotation | Independently judged human-genomics retrieval and experiment proposal quality |

Archive commits and receipts store the design and outputs. See the [project log](PROJECT_LOG.md), [previous contextual experiment](CONTEXTUAL_GRAPH_AND_EXPERIMENT_DESIGN.md), [depth study](PHASE_2_SCALE.md) and [fixed-callset results](HG002_RELEASE_COMPARISON.md).

## Growth policy and current snapshots

For each completed **evaluation round**, freeze the test inputs and scores before promoting the next corpus. A round is a paired comparison between methods, with a shared candidate corpus and retrieval budget. Adding records while evaluating different arms would mix the scale effect with the method effect. Keep earlier snapshots addressable for a size-versus-method comparison. Count unique records after deduplication.

| Pool | Parent | This release | Next two growth targets |
| --- | ---: | ---: | ---: |
| Bibliographic search catalog | 62,000 | **77,500** | 96,875 then 121,094 |
| Source-abstract contextual graph | 200 | **250** | 313 then 392 |
| External retrieval evaluation | 12 prior domain-development questions as historical context | **100 separately scored public test queries** | Keep this public screen fixed |
| Human-genomics and methods question bank | 12 previous development questions | **100 new draft questions** | Freeze the expert-reviewed set after adjudication |

The growth factor is **1.25×**, rounded up to a whole record each round. The first new bibliographic round adds 15,500 PubMed records across five discovery frames. It uses the intersection of publication-date bounds and issue-year eligibility and deduplicates by PMID, DOI and normalized title against every parent tier. The 250-abstract build includes 50 additions from the new catalog, ten per frame. Selection uses a deterministic title screen and requires a retrievable abstract. This is a relevance screen with no claim of representativeness. Its 2,229 passages produced 133 candidate links. Metadata browsing, graph construction, external ranking and domain judging have their own denominators.

Use PubMed and a literature connector such as SciSpace for each expansion round's discovery and prior-art checks. This round used the PubMed connector for human benchmarking literature and SciSpace for retrieval methodology discovery, with PubMed E-utilities for bulk reproducible records. Check identifiers against primary records, sample topical fit before promotion, and log all candidate sources, exact queries, cutoff, access dates and hashes. Zotero can serve as the reviewed bibliography if a writable connector is available. Keep the project registry as the reproducible source of truth for experiments. Connectors do not provide specialist relevance judgments.

## Completed 100-query evidence screen

This run sampled 100 distinct query IDs deterministically from the released BEIR NFCorpus test split, with 3,633 candidate documents and eight retrieval slots per query. NFCorpus links lay health questions to medical papers through published direct and indirect links. The labels are useful for an out-of-domain retrieval check and do not independently validate specialist genome-sequencing answers. This run uses document-level nutrition evidence roles. The genomics MVP uses passage-level evidence roles and has its own separate development receipts. Model weights and the score configurations were fixed for this replay.

| Arm | nDCG@8 | Recall@8 | Hit@8 |
| --- | ---: | ---: | ---: |
| BM25 | 0.343 | 0.143 | 69% |
| BGE semantic retrieval | 0.346 | 0.129 | 62% |
| BGE plus role-graph reranking | 0.328 | 0.119 | 63% |

The role graph lowered mean nDCG@8 by 0.018 versus semantic retrieval alone, with 4 wins, 72 ties and 24 losses. An exploratory percentile interval from 5,000 paired query-level resamples is approximately −0.028 to −0.010. It describes this screen under the resampling assumptions. It is not a family-level estimate for genomics. The graph arm reallocated two existing shortlist slots and retained the other six. Keep strong baselines and investigate which draft edges displace better references before fitting a graph model.

The 12 legacy questions remain development material. The 100 new specialist questions are an annotation bank, not an additional scored result. None of the 100 external questions were generated for this run. Only source identifiers and numeric receipts are redistributed. The external archive remains under the benchmark's source terms.

## Contextual graph and edge definitions

| Structure | Semantics | Current status |
| --- | --- | --- |
| Paper to abstract passage | The source paper contains a particular passage, keyed by PMID, passage index and digest | Provenance recorded |
| Passage to evidence role | The passage is a semantic candidate for a defined relationship, for example reporting a metric or comparing measurement methods | BGE proposes candidates from source text |
| Passage review decision | Supported, insufficient, wrong scientific context, unsupported, or pending | Seven internal spot checks on the 200-paper graph, bound to exact passage and edge. Four are excluded by default. |
| Measurement fact | A fixed callset and scorer evaluated against a named release, reference assembly and region, yielding a measured endpoint | Verified benchmark audit receipts, in the separate audit graph |
| Citation, method, comparator, population, region and experimental claim relationships | Typed links describing the exact scientific assertion and its scope | Extend after evaluation of extraction and verification |

A phrase like “precision and recall” might refer to retrieving articles or to scoring variant calls. The earlier graph would surface both as candidates. The current interface and provenance layer preserve the difference between a candidate and a checked edge. The reviewed literature-search passage is marked wrong context and excluded from default browsing. The 250-paper snapshot shows new suggestions as pending. It uses the original eight role definitions. The next schema extension should assign concrete entities and attach qualifiers such as study domain, comparator, region, benchmark release, endpoint and polarity at the assertion level.

For a cross-field analogy, represent a separate relation such as “shares measurement-design principle” and keep both source domains visible. Require an explicit rationale for why the analogy might transfer. A compatible reading in chemistry can motivate a benchmark control in sequencing while leaving the genomic inference open for testing.

## Evaluation and training plan

1. **Freeze assessment splits and obtain relevance judgments.** The 100-question specialist bank spans release comparisons, difficult regions, representation, references, platforms, analytical measurement, statistics, retrieval, graph modeling and proposal evaluation. Two domain reviewers should independently label evidence at the passage level. They should record primary source, what evidence role it fills, scope, and a rationale. Adjudicate disagreements and retain both initial labels. Group related questions and their studies by research family before splitting. Exclude shared preprints, derivatives and cutoff-violating citations from temporal tests.
2. **Train a small verifier first.** Keep the current encoder frozen. Compare BGE and a scientific embedding model such as SPECTER2, then compare a cross-encoder that reads both the passage and the claim. Use real observed errors as hard negatives, including a correct term in the wrong domain, wrong reference or release, wrong endpoint, an unsupported comparison, and an explicit contrary result. Use synthetic swaps to check invariants. Reserve the independently judged set for evaluation and aim for strong edge precision before trusting edges in proposal design.
3. **Test whether graph structure earns its place.** Use the same evidence budget for BM25, dense retrieval, dense retrieval plus reranking, typed paths, a degree-matched shuffled graph, and a relation-aware model. Train a GNN or HGT only once reviewed typed links and independently grouped outcomes exist at adequate scale. Evaluate unseen papers as well as hidden edges, report out-of-context error rates, and pre-specify what increase in evidence coverage or task completion would justify deployment. Use paired uncertainty intervals and group resampling on domain families when they represent the sampling unit.
4. **Evaluate proposal quality directly.** Give the same model and prompt different evidence packets under the same source count and word budget. Blind reviewers to the retrieval arm. Score source fidelity, testability, required controls, clarity of the decision rule, feasibility, and novelty separately. Report disagreement, incomplete prior-art checks, overlapping ideas and rerun outcomes. Temporal rediscovery provides a known target; forward-looking suggestions require independent prior-art screening and prospective validation.
5. **Run the first meaningful proposal.** Test whether the hard-to-map indel recall gap persists across eligible scorers on identical public callsets, truth releases and shared coordinates. Include utility checks for equivalent representations and disclose exclusions imposed by eligibility. Prespecify the matched hard-to-map and easier comparison strata. The earlier 3.296-point full-region gap largely contracts on shared masks, while 0.685 points remain in the shared difficult stratum. That motivates the test and leaves the explanation open. Use published GA4GH practice and comparator documentation when locking the protocol.

The criterion for a research contribution is reproducible improvement on held-out questions or proposal quality, plus prospective follow-through on at least one experiment. More data is a scaling measure. Model weights are currently pretrained, with no Biomed-specific fine-tuning or graph neural model training completed.

## Reproduction and promotion workflow

1. Download the pinned BEIR NFCorpus archive and the approved BGE quantized ONNX files. Use the model hashes checked by the existing contextual runner.
2. Run `python3 -m research.run_external_100 path/to/nfcorpus.zip --model path/to/model --output research/external_retrieval_100.json`.
3. Stage a catalog round with `python3 -m research.collect_geometric_catalog --round 1`. Later rounds use the previous nested snapshot. Live PubMed ordering may change.
4. Bind the completed evaluation and the next catalog manifest with `python3 -m research.record_catalog_round --evaluation research/external_retrieval_100.json --manifest research/geometric_catalog_1.json --output research/catalog_round_1.json`.
5. Use `research.expand_context_250` and the original five pinned abstract XML files for the contextual construction receipt. New source XML is kept outside the distributed archive. The emitted hashes identify the exact source retrieval.
6. Rebuild with `python3 -m mvp.build`. The build verifies the manifest chain and deduplicates the catalog across all tiers.

## Sources and reproducibility

- [PubMed record on best practices for clinical variant calling](https://pubmed.ncbi.nlm.nih.gov/33106175/) · [GA4GH benchmarking and stratification](https://www.nist.gov/publications/best-practices-benchmarking-germline-small-variant-calls-human-genomes) · [vcfdist](https://pubmed.ncbi.nlm.nih.gov/38071244/)
- [NFCorpus official benchmark](https://webserver.cl.uni-heidelberg.de/statnlpgroup/nfcorpus/) · [BEIR snapshot and checksum](https://huggingface.co/datasets/BeIR/nfcorpus-qrels/blob/main/README.md) · [LitSearch](https://aclanthology.org/2024.emnlp-main.840/)
- [SPECTER2 evaluation](https://aclanthology.org/2023.emnlp-main.338/) · [Cross-encoder reranking](https://www.sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html) · [Heterogeneous Graph Transformer](https://www.microsoft.com/en-us/research/publication/heterogeneous-graph-transformer/)
- [Geometric manifest](geometric_catalog_1.json) · [250-abstract construction receipt](contextual_growth_250.json) · [100-question specialist draft](../ARCHIVE.md#access-to-working-materials) · [External 100-query metrics](external_retrieval_100.json)
