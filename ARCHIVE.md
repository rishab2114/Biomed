# BioMed project archive

The working snapshot for these records is `a8a2da8b0ff4a2a0ff92fb7d01798efb096f49d8`. The project studies public human-genomics benchmarks and the quality of literature retrieval.

| Material | Where to start |
| --- | --- |
| Research manuscript and underlying benchmark methods | [Methods and software paper](research/Biomed_Research_Paper.docx), [HG002 release comparison](research/HG002_RELEASE_COMPARISON.md), [three-sample replication](research/THREE_SAMPLE_REPLICATION.md), [scorer sensitivity](research/HG002_SCORER_SENSITIVITY.md) |
| BioMed source, offline demo, research scripts and tests | [Package](biomed), [MVP source and instructions](mvp), [research directory](research), [test suite](tests) |
| Project discussion, history and decisions | [Current discussion and next work](DISCUSSION.md), [project log](research/PROJECT_LOG.md), [research program](research/BIOMED_RESEARCH_PROGRAM.md), [Phase 2 plan](research/PHASE_2_PLAN.md), [release audit](research/BIOMED_RELEASE_AUDIT.md) |
| Nested graph and citation benchmarks | [10,000-paper audit](research/FULLTEXT_GRAPH_10000_AUDIT.md), [graph counts](research/fulltext_graph_inventory.json), [137-query citation receipt](research/section_citation_results.json) |
| Evidence retrieval, reviewed baselines and ablations | [Exact-passage comparison](research/BIOMED_MATCHED_EVIDENCE_RETRIEVAL.md), [122-query receipt](benchmarks/results.json), [aggregate benchmark exports](benchmarks/aggregate), [complete-set and consistency reanalysis](research/BIOMED_COMPLETENESS_AND_CONSISTENCY.md), [protocol](PROTOCOL.md) |
| Discovery and reviewer feedback | [Discovery benchmark](research/BIOMED_DISCOVERY_BENCHMARK.md), [historical replay](research/discovery_historical_results.json), [prospective execution](research/BIOMED_PROSPECTIVE_EXECUTION.md), [feedback report](research/BIOMED_EVIDENCE_FEEDBACK.md) |
| Research questions, related work and next tests | [Bibliography](research/references.bib), [retrieval confirmation plan](research/BIOMED_RETRIEVAL_CONFIRMATION_PLAN.md), [full-text backlog](research/BIOMED_FULL_TEXT_DISCOVERY_BACKLOG.md), [graph confirmation plan](research/GRAPH_CONFIRMATION_PLAN.md) |

The [research index](research/README.md) lists every report and plan by line of work, says which is current, and points superseded files to what replaced them. Superseded reports that nothing depends on are in [research/archive](research/archive).

## Running the public checkout

Run `python3 verify.py` to check the published exact-passage ranking receipt. Open [the standalone review page](docs/index.html) to browse that experiment. For research commands and data requirements, use [the original working instructions](research/archive/ORIGINAL_README.md) alongside the setup below.

The early graph experiments import two pinned projects into local folders. To recreate that environment from the root of a fresh checkout:

```sh
git clone https://github.com/rishab2114/cross-engine.git upstream/cross-engine
git -C upstream/cross-engine checkout --detach 6b388bd8710d6101daa92263c4b60f5830deadce
git -C upstream/cross-engine apply ../../patches/cross-engine-deterministic-paths.patch
git clone https://github.com/rishab2114/GRAPH.git upstream/graph
git -C upstream/graph checkout --detach 090e599c74d83b9a6f0370890db5ae9bbbf8e34c
python3 -m pip install -r requirements-discovery.txt
python3 -m unittest discover -s tests -v
python3 -m biomed explore 'graph mapping' --as-of 2022 --top 1
python3 mvp/build.py --public
```

The Cross Engine pin is `6b388bd`, which adopted BioMed's sorted path tie-breaking upstream. The local patch keeps one remaining change: a name tie-break when 3-hop routes are restricted to the strongest neighbours. With this pin every `biomed evaluate` edition, `biomed explore` and the public demo data are byte-identical to the original `576e1b5` pin. To rerun an archived experiment exactly as recorded, check out `576e1b5bb44ec7552d6a97f80632052b3f54a3ae` and apply `patches/cross-engine-576e1b5-deterministic-paths.patch`. The GRAPH pin stays at `090e599`, because later GRAPH commits change only modules BioMed does not import.

Open `mvp/biomed-mvp.html` for four benchmark cases, the public literature catalog, and graph browsing. The [demo instructions](mvp/README.md) describe the public build and the full working build. Record substantive new work in [the discussion](DISCUSSION.md) alongside the code or results.

Full-text experiments also use NumPy, ONNX Runtime, tokenizers, and source XML. The [encoder setup](research/CONTEXTUAL_GRAPH_AND_EXPERIMENT_DESIGN.md) identifies the pinned BGE-small model and tokenizer. [Matched retrieval](research/BIOMED_MATCHED_EVIDENCE_RETRIEVAL.md) links the frozen source manifest. Variant-caller replications use RTG Tools and the checksummed inputs listed in their manifests.

## Benchmark files

The [10,000-paper corpus manifest](research/fulltext_corpus_10000.jsonl.gz) contains paper identifiers, titles, XML checksums and section counts. The [node manifest](research/fulltext_graph_nodes.jsonl.gz) contains passage locators and hashes. The [edge arrays](research/fulltext_graph_edges.npz) use the node manifest's positional indices. Extract the two manifests before running the graph scripts.

```sh
gzip -dc research/fulltext_corpus_10000.jsonl.gz > research/fulltext_corpus_10000.jsonl
gzip -dc research/fulltext_graph_nodes.jsonl.gz > research/fulltext_graph_nodes.jsonl
```

The [compressed research receipts](benchmarks/receipts) provide the original full ranked outputs for the nested graph size comparison, the section routing experiment, LitSearch, NFCorpus and SciFact. Use `gzip -dc` to inspect an individual JSON file. The [aggregate exports](benchmarks/aggregate) provide the corresponding headline metrics in plain JSON.

## Access to working materials

The original working archive contains Git history and imported source trees. The public checkout links to the upstream revisions and contains the BioMed-specific tie-breaking patch. Pending reviewer packets and keys, cached article passages, raw XML, model weights, and private discussion transcripts remain in their original locations. The project log, reports and plans record the technical decisions. Some historical references name working-only artifacts and will require the working archive or a rerun. Aggregate benchmark exports keep the statistics and configuration from the original receipts. The exact-passage and citation ranking receipts retain their per-query rows.
