# Biomed catalog and contextual graph expansion

## Scope

The searchable paper catalog grew from **77,500 to 155,000** publication records. The abstract-backed contextual graph grew from **250 to 500** papers. This round increased the available corpus and changed how the expanded prototype connects papers. The previous SciFact-Open report is a separate, frozen 206-claim benchmark and used a graph derived from shared terms.

PubMed-indexed journal articles with abstracts were collected through Europe PMC in ten subject areas. The collector recorded all search queries, cursor page checksums, and a payload checksum. The build rechecked each growth receipt and rejected identity duplicates using PMID, DOI, or normalized title. Subject labels are acquisition categories and may overlap in scientific meaning. The catalog stores bibliographic metadata and source links. The embedded 500-paper graph uses retrieved abstract text and stores passage anchors and hashes. [Europe PMC article API](https://dev.europepmc.org/RestfulWebService)

Each category added 7,750 records and contributed 25 abstracts to the graph sample. The categories were human genome sequencing, clinical genetics and rare disease, analytical chemistry, measurement and assay validation, evidence retrieval and synthesis, biomedical machine learning, biostatistics and reproducibility, clinical diagnostic evaluation, imaging and signal measurement, and cell biology and microscopy.

## What a link means

| Link | How it is created | What it records |
| --- | --- | --- |
| Paper term in the prior benchmark | A weighted token from the paper's abstract | A lexical connection used for retrieval |
| Paper contains passage | A sentence is located in a PubMed abstract | A source location and a text hash |
| Passage suggests evidence role | Frozen BGE compares the sentence with a written relationship definition | A proposed relationship requiring review |
| Paper is a semantic neighbor of paper | Both papers rank among each other's five nearest title-and-abstract embeddings | A source-backed similarity suggestion, with one passage pointer from each paper |

The 250 added abstracts were sampled reproducibly from the ten catalog categories using a PMID hash, with 25 per category and a minimum abstract length. The original 250 papers were retained. All 500 use the same model, input cap, and preprocessing. The existing abstract-role method uses eight relationship definitions. The new paper-to-paper links use embeddings alone, so neither category labels nor citation lists determine those links. Each link stores the abstract passage pair with the highest embedding similarity between the two papers. A close passage can still reflect general language or a shared method rather than actual evidence for a claim. [BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5)

In the MVP, open **Contextual graph**, choose **Similar abstracts**, and select a starting paper. Each match opens its source and can become the starting paper for another hop. The older role-based view and its review decisions are also accessible.

The build encoded **4,806 abstract passages** and produced **540 reciprocal paper links** covering **413 of 500 papers**, plus **136 suggested evidence-role links**. The reciprocal filter limits each paper to five semantic neighbors and leaves 87 papers without that type of link. Structural checks validated the counts, the retention of the previous 250 papers, and that both passage anchors on every semantic link belong to its endpoint papers.

All 23 repository tests passed. A Chromium check loaded the standalone build, confirmed the catalog count, found an added paper by PMID, exercised keyword search, and followed a semantic link to a new starting paper.

## Where a graph attention network fits

A GAT would learn how to weight neighbors for a defined task. For paper discovery, train it to prioritize reviewed useful links among paper, passage, and evidence-role nodes. Treat citation, semantic similarity, and reviewed scientific relationships as different edge types. Compare against BM25, frozen semantic search, an untrained typed graph, and the same architecture on shuffled edges at a common paper budget. Hold out papers and question families, and mask supervision edges to prevent answer leakage. Citation-informed embeddings such as SciNCL are another candidate for the plain semantic baseline. [Graph Attention Networks](https://arxiv.org/abs/1710.10903) · [SciNCL](https://aclanthology.org/2022.emnlp-main.802/)

Classifying human genome benchmark regions would be a separate supervised experiment. Its nodes would represent benchmark intervals and have measured features and independent labels. Evaluation would hold out samples, chromosomes or genomic regions, and releases as appropriate. The current paper graph can surface evidence for choosing evaluation strata. This round ran pretrained inference and graph construction. GAT training, independently reviewed link accuracy, and supervised region validation remain open.

## Reproduction

From the checkout at the 77,500-paper version, run the collector and register the completed SciFact-Open round. Build the new graph with the pinned BGE artifacts, then run `python3 mvp/build.py`. The portal's main paper catalog search continues to use an offline lexical index. Semantic exploration operates over the 500 abstracts.

```sh
python3 -m research.collect_catalog_doubling --round 2 --cache PATH_TO_CATALOG_CACHE
python3 -m research.record_catalog_round \
  --evaluation research/scifact_open_external_round.json \
  --manifest research/geometric_catalog_2.json --output research/catalog_round_2.json
python3 -m research.build_contextual_neighbors \
  --previous research/contextual_graph_250.json --additions research/geometric_catalog_2.jsonl \
  --cache PATH_TO_ABSTRACT_CACHE --model PATH_TO_BGE_FILES \
  --output research/contextual_graph_500.json --receipt research/contextual_neighbors_500.json
python3 mvp/build.py
```
