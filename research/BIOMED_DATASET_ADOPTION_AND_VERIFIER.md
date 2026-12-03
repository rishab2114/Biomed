# Benchmark adoption and the first Biomed evidence verifier

## What to adopt

Use separate existing resources for retrieval, extraction, verification, and standard vocabulary, with a small Biomed-specific layer for benchmark semantics and experimental decisions. A dataset can be excellent for one task while providing no labels for another.

| Need | Adopt or evaluate | What it supplies | Biomed-specific requirement |
| --- | --- | --- | --- |
| Find relevant papers | [LitSearch](https://aclanthology.org/2024.emnlp-main.840/), with the existing [NFCorpus](https://webserver.cl.uni-heidelberg.de/statnlpgroup/nfcorpus/) screen as a secondary check | 597 expert-reviewed scientific search queries in ML and NLP. NFCorpus is a separate health-literature check with link-derived relevance. | Independently judged human-genomics questions and an equal paper and passage budget across methods |
| Find relevant papers and passages for biomedical questions | [BioASQ Task b](https://participants-area.bioasq.org/datasets/) | Biomedical questions and relevant articles and snippets. Access can require registration. | Genomics benchmark controls, exact metric and region scope, and consequential hard negatives |
| Decide whether evidence supports a claim | [SciFact](https://aclanthology.org/2020.emnlp-main.609/) and [SciFact-Open](https://aclanthology.org/2022.findings-emnlp.347/) | Document-level support/refutation and evidence rationales. The open-domain version tests retrieval and verification over a much larger corpus with pooled labels. | Separate labels for wrong assembly, scorer, release, sample, interval and endpoint. An unjudged document is not automatically a negative. |
| Recognize scientific nodes and relationships | [SciERC](https://aclanthology.org/D18-1360/) and [SciREX](https://aclanthology.org/2020.acl-main.670/) | SciERC annotates scientific terms, pairwise relationships, and coreference. SciREX provides a model for document-level method, task, dataset and metric tuples. | A measured result also needs the precise reference, truth release, callset, variant class, region, scorer, denominator and evidence receipt. |
| Check biomedical relation-extraction transfer | [BioRED](https://pmc.ncbi.nlm.nih.gov/articles/PMC9487702/) | Document-level biomedical entities and relations with novelty annotations. | Gene or disease relationships and benchmark measurement relationships require different labels. Publication novelty and proposal novelty are different outcomes. |
| Normalize concept names and exchange edges | [EDAM](https://www.ebi.ac.uk/ols4/ontologies/edam) and [Biolink](https://biolink.github.io/biolink-model/docs/) | EDAM supplies bioinformatics vocabulary. Biolink supplies a pattern for directed predicates, qualifiers and provenance. | Keep benchmark versions, resolved source identifiers and file checksums in the local schema. Link synonyms without implying that two releases or scopes are interchangeable. |
| Compare verification models | [MultiVerS](https://aclanthology.org/2022.findings-naacl.6/) | A published full-document scientific verifier that predicts a verdict and evidence rationales. | Verify benchmark split and checkpoint overlap before reporting a fair comparison. |

SciSpace was used for the literature-method search and PubMed for the source comparator and genomics benchmarking references. SciFact and the three public SciERC annotation files were acquired and processed. The SciERC audit pins each file and records **500 annotated documents** across train, development and test. It inventories entity, coreference and edge labels. The audit did not fit a SciERC relation extractor. Only manifests, label counts, aggregate scores and head weights are redistributed.

## Trained evidence verifier

The first text verifier pairs a claim with a three-sentence window from a cited abstract. The same lexical window-selection rule is applied to every class. The system keeps the BGE encoder frozen and trains a logistic head on the claim vector, passage vector, their absolute difference and elementwise product. It predicts *supported*, *contradicted*, or *insufficient*. A separate structured check handles *wrong context* for known benchmark qualifiers.

The fit uses **594 training pairs**, after removing 272 of 809 training claims whose cited or evidence papers overlapped the public development set or whose normalized claim repeated across splits. The evaluation covers **322 claim–document pairs** from 300 release-development claims. The split has no exact document ID overlap. Near-duplicate text, paper families and pretraining overlap have not been audited. These are cited-pair results using document-level labels. They are neither an end-to-end retrieval benchmark nor a gold passage-level trial. The selected window contained a full known rationale in only **129 of 209** support or contradiction pairs.

| Model | Macro-F1 | Contradicted F1 | Insufficient F1 | Supported F1 |
| --- | ---: | ---: | ---: | ---: |
| TF-IDF over claim and passage | 0.363 | 0.248 | 0.413 | 0.427 |
| Frozen BGE over claim alone | 0.395 | 0.325 | 0.433 | 0.427 |
| Frozen BGE plus trained claim–passage head | **0.514** | **0.333** | **0.648** | **0.561** |

The trained model accepted **zero** claims as supported at the preset 0.85 score threshold. That implies zero automatic-acceptance coverage at this setting. It does not estimate the precision of accepted claims. Its scores are uncalibrated, and the inference command always marks outputs for human review. In particular, contradiction identification remains weak. Preserve the lexical and claim-only controls to catch a model that learns shortcuts rather than reading evidence.

## Nodes, edges and semantics on real Biomed data

The receipt-backed HG002 graph includes **20 typed nodes and 32 links**, with eight measured endpoints. A Run node links to the scorer, specific truth release, same callset, exact reference, exact shared-region mask, and source receipt. Each attached Measurement node includes the variant class, truth-side recall, denominator, matched truth count, and output digest.

A claim about a particular benchmark result has eight required qualifiers. If a known qualifier differs, the check returns *wrong context*. If a required qualifier or reported value is absent, it returns *insufficient*. It only compares numeric values after the qualifiers match. For example, a draft-release score cannot establish the older-release score even if the same paper and metric are used. Matching identifiers distinguish the same region mask from similarly named regions.

The checks passed 88 receipt-derived controls spanning support, numeric contradiction, wrong context and insufficient evidence. These controls validate software behavior on known records. Automatic extraction of comparable qualifiers from fresh research papers still needs independent annotations. Use concept-level canonical identifiers for synonyms, and retain the paper-specific span and predicate as evidence. A cross-field analogy should have its own relation and justification. It should never be silently converted to measured equivalence or citation evidence.

## Efficient order of work

1. **Freeze separate evaluations.** Keep secondary public benchmarks for fast checks. Use the 100 specialist questions to collect independent passage and relationship judgments. Record support, contradiction, missing information, wrong context and source span. Include near-matches with the wrong release, variant class, endpoint or comparison population and keep related publications and near-duplicates together in a single split.
2. **Fix passage retrieval and test stronger verification before graph learning.** Compare a semantic passage ranker, a cross-encoder reranker and a full-document verifier with the current head. Report evidence recall, contradiction F1 and precision at coverage. Choose the acceptance threshold on validation data and report it on a separate test set. Keep low-confidence or unqualified links in the review queue.
3. **Evaluate the graph increment directly.** On the identical corpus and shortlist budget, compare semantic retrieval, semantic retrieval plus reranking, verified typed paths, degree-matched shuffled paths, and later a relation-aware GNN. Score relevance and evidence completeness as well as edge precision. Require a lift against both semantic and shuffled baselines on sealed scientific question families before promoting learned graph ranking.
4. **Score experiment design separately.** Use the same proposal writer and evidence budget for each arm. Grade source fidelity, reproducible controls, measurable outcomes, falsifiability and prior-art novelty independently. The completed HG002 scorer comparison is an example of a follow-up motivated by retrieval. The masked proposal packet is prepared, with independent ballots pending.

## Reproduction

- [SciFact receipt](scifact_verifier_results.json) · [SciERC audit](scierc_schema_audit.json) · [Qualified graph](hg002_qualified_evidence_graph.json) · [Control receipt](hg002_qualified_edge_controls.json)
- Run `research.train_passage_verifier` with the released SciFact archive and the existing checksum-pinned BGE ONNX model and tokenizer. Python packages are NumPy, scikit-learn, ONNX Runtime and Tokenizers. Use `research.check_passage_verifier` to score text with the generated NPZ head. The head contains only numeric coefficients and class labels.
- Run `research.audit_scierc_schema` on the released archive. It reads the three text annotations and stops without reading the pretrained representations.
- Run `research.build_qualified_evidence_graph` on `research/hg002_scorer_sensitivity_autosomes.json` to regenerate the graph and deterministic controls.
