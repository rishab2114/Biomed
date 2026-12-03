# Contextual graph and experiment design

## What changed

The lexical graph and BM25 remain development controls. The new retrieval arm uses a pretrained BGE encoder on frozen PubMed titles and abstracts. It indexes complete papers for semantic retrieval and compares individual abstract passages with eight evidence-role descriptions for candidate graph edges. The descriptions specify scientific relationships, such as comparing over the same assessment regions or measuring variation across analytical methods. The model receives passage text and the descriptions. The model does not read the old human topic tags or tune on the task labels in this run.

The graph records the paper, passage index and digest, proposed relationship, role definition, and model similarity. It distinguishes exact provenance (*paper contains passage*) from inferred provenance (*passage is a candidate for this evidence role*). Similarity ranks candidates and has no probability interpretation. The eight role descriptions, thresholds and top-18 limit are prototype choices. The graph currently maps passages to predefined evidence roles, with free-form concept induction and claim-level verification still to evaluate. Straightforward verification cases include methods merely mentioned, negative findings, conflicting evidence, different reference builds, and same terms with different meanings.

Internal spot checks exposed why validation matters. One passage assigned to shared assessment scope describes regions a benchmark misses without comparing identical coordinates. Another used precision and recall for literature retrieval rather than variant calling. A paired-measurement agreement edge did have a supporting passage. These [seven review examples](../ARCHIVE.md#access-to-working-materials) are calibration material and provide no unbiased estimate of edge accuracy.

## Controlled development replay

The 12 questions, 18 evidence roles, 200-paper corpus, and eight-source budget are inherited from the prior development pilot. No question labels were changed. The typed graph arm keeps the top six semantic papers and allocates two slots to graph candidates. The previous graph arm retains its original six BM25 sources plus two graph-selected papers.

| Arm | Complete questions | Expected evidence roles reached |
| --- | ---: | ---: |
| BM25 | 8 of 12 | 13 of 18 |
| Previous word co-occurrence graph | 7 of 12 | 13 of 18 |
| Semantic retrieval | 8 of 12 | 14 of 18 |
| Semantic retrieval and typed graph | 9 of 12 | 15 of 18 |

The new arm built 122 candidate relationships from 1,668 abstract passages. Its extra completed question concerned comparing phased small variants when equivalent haplotypes are encoded differently. It surfaced [vcfdist](https://pubmed.ncbi.nlm.nih.gov/38071244/), which the other three arms missed within that question's eight-paper budget. The result is a single additional question on a reused development set. Independent evidence review and a sealed generalization study remain necessary. [Run receipt](../ARCHIVE.md#access-to-working-materials) · [Confirmation plan](GRAPH_CONFIRMATION_PLAN.md)

Reproduction requires the same five checksum-pinned PubMed XML inputs used by the supplement pilot and Python with NumPy, ONNX Runtime and Tokenizers. Download the quantized ONNX artifact and tokenizer referenced in the [model repository](https://huggingface.co/Xenova/bge-small-en-v1.5/tree/main). Store them under the input names `model.onnx` and `tokenizer.json`. The runner verifies their SHA-256 values.

```sh
python3 -m research.run_contextual_graph path/to/working-*.xml \
  --model path/to/model-files \
  --output research/contextual_graph_replay.json \
  --graph research/contextual_graph.json
```

## Model experiments that advance the research goal

| Component | Candidate comparison | Outcome |
| --- | --- | --- |
| Scientific retrieval | BGE vs SPECTER2 vs BM25, with the same text and paper budget | Evidence-role coverage and verified relevance, including terminology shifts and cross-field analogies |
| Grounding and edge verification | Dual-encoder similarity vs passage-pair cross-encoder and expert labels | Precision of each relationship, rejection of hard negatives, and evidence coverage at matched precision |
| Graph reasoning | Typed path rules vs a relation-aware GNN or Heterogeneous Graph Transformer | Incremental value over the best semantic/reranking baseline and a degree-matched shuffled-edge graph on sealed questions, with link prediction scored separately |
| Experiment design | Same generator with BM25, semantic, and graph evidence packets | Independently judged testability, appropriate controls, source fidelity, prior-art overlap, and downstream reproducibility |

For model training, record the question family, passage, relation, context, rationale and supporting source. Include hard negatives for the wrong method, endpoint, release, or region. Keep related studies, paired reports, and their near-duplicates in a single split. Freeze the dated corpus and citation links before evaluation. Use synthetic traces and evidence swaps to test consistency. Use independently reviewed examples for the evaluation of experiment quality.

The intended output is a reviewable experiment proposal containing a question, a cross-field rationale, supporting and opposing evidence, a falsifiable prediction, controls, an outcome, a decision rule, and a reproduction receipt. Have experts label methods, feasibility and novelty separately. Use external prior-art searches, since retrieval within one catalog cannot establish priority.

An example follow-up combines the existing HG002 comparison with evidence about representation-sensitive benchmarking. Test whether the remaining shared hard-to-map recall gap is sensitive to the choice of comparator. Compare scorers on an identical eligible phased subset and disclose the fraction excluded by that eligibility rule. Maintain the same callsets, reference and shared region definitions within each pair. Measure matched difficult and relatively easy strata, with prespecified eligibility and paired interval-block uncertainty where an interval-level estimate is needed. Include a representation-equivalent control and independently sourced public human benchmark cases where the data are comparable. A change concentrated in known representation-discordant loci supports comparator sensitivity. Persistence across comparators and independent samples would support further study of benchmark-release differences. This is a human-specified proposal informed by evidence, with novelty unassessed. [vcfdist](https://www.nature.com/articles/s41467-023-43876-x) · [GA4GH benchmarking guidance](https://www.nist.gov/publications/best-practices-benchmarking-germline-small-variant-calls-human-genomes)

## Interpreting the HG002 recall change

With a fixed query and scoring policy, indel recall was 99.745% against the older release and 96.449% against the draft using their respective assessment regions, a 3.296 percentage-point drop. Using the same coordinates it dropped 0.013 points overall and 0.685 in the shared hard-to-map region. The shared complement changed +0.003 points. Each scope has a definite numerical result under the specified inputs. Release-specific results compare different eligible regions and different truth records. Even on the shared coordinates, truth composition and representation can differ. Other samples used an earlier release pair and showed smaller indel shifts, so they establish neither the same magnitude nor the same direction for a new sample. [HG002 receipts and discordance analysis](HG002_RELEASE_COMPARISON.md) · [Three-sample comparison](THREE_SAMPLE_REPLICATION.md)

## Catalog expansion

The 50,000 new publications use [PubMed E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25499/), ten initial topic discovery queries over titles and abstracts, a human-sequencing backfill query, and an end date of 30 November 2026. Metadata was deduplicated against the prior 12,000 by PMID, DOI, and normalized title. Records assigned to future journal issue years were excluded and backfilled. The source frame describes why a record was retrieved. It is a retrieval category with no individual relevance judgment. The release contains bibliographic metadata, no new full-text rights determination, and no assumption that all 62,000 papers have an accessible abstract. The model comparison still uses the original 200 abstracts. [Snapshot manifest](mvp_catalog_expansion_manifest.json)
