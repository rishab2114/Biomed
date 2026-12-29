# Chemistry extension and automated discovery check

> **Archived 29 Dec 2026.** This 120-paper edition was replaced by the [200-paper pool](../POOL_200.md). Kept as a record of that run.

This is the record of the 120-paper edition. Use `--edition 120` for its replays. The 200-paper extension has a [separate comparison](../POOL_200.md).

## What ran

Biomed now includes **120 papers**: 64 on genomics, 36 on biomedical discovery and AI, and 20 on analytical chemistry and metrology. The chemistry additions concern validation, measurement interference, quality control, reference materials, and how to compare methods. All 20 have verified PubMed IDs and DOIs. The original 100 records and the 14-paper seed remain available. [Corpus](../papers.json) · [Search record](../search_manifest.json) · [Bibliography](../references.bib)

| Analysis | Human input | What the code did |
| --- | --- | --- |
| Original sequencing result | Selected a published, checksum-verified precisionFDA table and the strata and metrics to compare. | Matched submissions and samples and calculated paired performance gaps. This was an independent reanalysis of published data. |
| Original literature method | Selected papers and assigned concept tags. | Built a co-occurrence graph, ranked paths, and compared results with popularity and lexical baselines. |
| New text-only method | Selected the paper pool and its broad scope labels. Set a general term-extraction rule and the chemistry-to-genomics direction. | Fetched 120 PubMed abstracts, extracted terms, formed and scored candidate pairs, and returned papers for each hop. It ignored the curated concept tags and paper summaries. I did not enter the candidate pairs. |

The new adapter calls the pinned Cross Engine's normalized two- and three-hop `ConceptGraph.path_score` and GRAPH's `build_graph`, shared-neighbour resource-allocation feature, and endpoint-frequency baseline. It retrieves the abstracts for the existing list of PMIDs and runs those scoring components directly. The connection candidates are reproducible graph outputs without an LLM step.

## Original method with chemistry added

The original quantitative result reproduced on the pinned public file. Median paired recall was **8.40 percentage points lower for SNVs** and **8.76 points lower for indels** in difficult-to-map regions. This confirms a benchmark behavior on the evaluated submissions. [PrecisionFDA methods and data](https://pmc.ncbi.nlm.nih.gov/articles/PMC9205427/)

The original tagged method was also rerun using the same genomics candidates and later genomics papers with and without chemistry. The graph results were identical in both conditions. Popularity led in each window.

| Training cutoff → evaluation end | Chemistry papers available at cutoff | Scored genomics anchors | Original graph with or without chemistry, hits@3 | Popularity, hits@3 |
| --- | ---: | ---: | ---: | ---: |
| 2022 → 2024 | 16 | 21 | 15 | 17 |
| 2023 → 2025 | 18 | 23 | 12 | 15 |
| 2024 → 2026 | 19 | 21 | 12 | 14 |

## Automatic chemistry-to-genomics pass

The code used recurring terms from titles and abstracts, retaining up to 24 terms per paper after common-word filtering and TF–IDF weighting. A candidate pairs a term observed only on the chemistry side with one observed only on the genomics side. Intermediate nodes can come from any scope. The run had **642 terms** and **20,072 eligible pairs**. It used all 120 PubMed abstracts, with no missing records.

| Evidence rule | Cross Engine pairs with paths | GRAPH pairs with shared neighbours | Examples of top-ranked output |
| --- | ---: | ---: | --- |
| At least one paper per hop | 20,069 | 7,539 | `quality control → quality → germline`; `lipidomics → community → genome` |
| At least two papers per hop | 1,353 | 45 | `metabolomics → data → sequencing data`; `data analysis → data → calling` |

The extra support requirement removed most links. Broad terms still dominated the surviving top ranks. These outputs are graph associations, and the cited papers support co-occurrence at the individual hops. **Neither run provided a specific, defensible new benchmark hypothesis in its strongest displayed candidates.** We have an automated candidate generator with inspectable provenance. The original method remains the more informative result for the current sequencing question. The two literature methods use different vocabularies, so their scores and candidate counts are not comparable measures of accuracy. Use a shared independently judged benchmark-design task to establish whether one method is better.

The [one-paper results](../../ARCHIVE.md#access-to-working-materials) and [two-paper results](../../ARCHIVE.md#access-to-working-materials) preserve what the software returned, including PMID-linked evidence. A larger number of graph paths indicates connectivity under the extraction rules and does not measure research value.

## Separate quantitative follow-up on the same benchmark

I chose a second analysis question informed by analytical method-comparison literature: do the *same* submissions keep their relative F1 ordering across the overall and difficult-to-map strata? This question was selected by a human. The software computes the results. Studies of agreement and proficiency-test ranking motivate checking pairwise order separately within each context. PrecisionFDA already reported context-specific results, and vcfdist already studies rank sensitivity to different variant representations. [Method agreement](https://pubmed.ncbi.nlm.nih.gov/10501650/) · [Analytical proficiency ranking](https://pubmed.ncbi.nlm.nih.gov/23912826/) · [PrecisionFDA](https://pmc.ncbi.nlm.nih.gov/articles/PMC9205427/) · [vcfdist](https://pubmed.ncbi.nlm.nih.gov/38071244/)

| Sample | Variant class | F1 order reversals among all 276 submission pairs | Reversals when both F1 gaps are at least 0.001 |
| --- | --- | ---: | ---: |
| HG003 | SNV | 6/276 | 2/202 |
| HG003 | Short indel | 35/276 | 14/239 |
| HG004 | SNV | 5/276 | 2/205 |
| HG004 | Short indel | 36/276 | 19/241 |

The top-scoring submission, `W607K`, stayed first in both strata for both samples and variant classes. F1 ordering changed more often for short indels than for SNVs in this dataset, including after small score gaps were removed. The 0.001 F1 threshold is a descriptive sensitivity check, not a significance test. The difficult stratum is part of the overall benchmark, many pairs share submissions, and the two tested genomes are related. The table does not establish an effect attributable to one particular caller or mapping algorithm.

## Reproduce

```sh
python3 -m biomed challenge local-data/anonymized_results_by_genome.tsv
python3 -m research.evaluate_pool --edition 120 --extension chemistry --cutoff 2022 --through 2024
PYTHONHASHSEED=0 python3 -m biomed --edition 120 auto-discover --top 10
PYTHONHASHSEED=0 python3 -m biomed --edition 120 auto-discover --minimum-edge-papers 2 --top 10
python3 -m biomed challenge-stability local-data/anonymized_results_by_genome.tsv
python3 -m biomed challenge-stability local-data/anonymized_results_by_genome.tsv --minimum-f1-gap 0.001
```

The first and last two commands use the published TSV and SHA-256 in the [data manifest](../datasets.json). The PubMed source text is fetched when requested; the repository stores the derived terms and citations. The checked-in run used NetworkX 3.7, pandas 2.2.3 and scikit-learn 1.8.0.
