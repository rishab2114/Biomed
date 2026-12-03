# Biomed at 200 papers

The corpus grew from 120 to **200 papers**. The expansion adds 50 in analytical chemistry and metrology, 20 in human genomics, and 10 in biomedical discovery methods. The resulting pool has **70 chemistry, 84 genomics, and 46 discovery papers**. Every record has a verified PubMed ID and DOI. Three of the added genomics records are explicitly marked as preprints. Earlier editions remain reproducible. [Paper corpus](papers.json) · [Search provenance](search_manifest.json) · [Zotero bibliography](references.bib)

## Research sources

| Tool | Use in this edition |
| --- | --- |
| Healthcare Public Data | Searched PubMed, screened candidate records and resolved identifiers for the expanded corpus. |
| Undermind | Ran a semantic search for method agreement and commutability. Verified the details of papers by Nilsson, Markus, Linsinger and Miller and included those papers. |
| Life Sciences Databases | Used NCBI Datasets to verify the GRCh38.p14 reference assembly accession `GCF_000001405.40`. [NCBI assembly record](https://www.ncbi.nlm.nih.gov/datasets/genome/GCF_000001405.40/) |
| Life Sciences Literature | Used NCBI Entrez EFetch to verify the 80 added records and retrieve a common PubMed abstract snapshot for the old and new evaluations. |
| SciSpace | Cross-checked the chemistry search for metrology, validation, and reference-material commutability. Its results included the IFCC calibration-effectiveness recommendations and a study of alternative commutability regressions. [IFCC paper](https://pubmed.ncbi.nlm.nih.gov/29348164/) · [Regression comparison](https://pubmed.ncbi.nlm.nih.gov/35647783/) |
| Zotero | Checked desktop connectivity and built a 200-entry BibTeX import file. The local Zotero connector was unavailable. No entries were imported into a live collection. |

The chemistry papers emphasize measurement validation, quality controls, matrix effects, calibration, uncertainty, reference material suitability and false-discovery estimation. Source titles and abstracts drove automatic extraction. The curated literature tags were used separately for the original ranking method. The selection is a working corpus, not a systematic review.

## Original method on the same genomics targets

The comparison holds the 84-paper genomics set, held-out labels and candidate eligibility rule fixed within each window. Each condition adds either zero chemistry papers, up to the old 20, or up to the new 70, using only papers already published by the training cutoff. Hit rates count anchors with a later genomics co-mention in their top three; each scored anchor has at least one later co-mention among its matched candidates.

| Cutoff → evaluation end | Anchors | Graph, genomics only | Graph, original chemistry | Graph, expanded chemistry | Popularity, expanded chemistry |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2022 → 2024 | 22 | 16 | 16 | 17 | 19 |
| 2023 → 2025 | 24 | 11 | 11 | 12 | 15 |
| 2024 → 2026 | 22 | 15 | 15 | 15 | 15 |

The first two windows gained one top-three match apiece. The third had no hit-count change. With expanded chemistry, graph MRR was 0.636, 0.501 and 0.535, compared with popularity MRR of 0.773, 0.570 and 0.567. These are descriptive results under a manually selected and tagged corpus, overlapping dates and incomplete co-mention labels. They do not establish better benchmark proposals. [First replay](../ARCHIVE.md#access-to-working-materials) · [Second](../ARCHIVE.md#access-to-working-materials) · [Third](../ARCHIVE.md#access-to-working-materials)

The original sequencing reanalysis also reproduced the paired recall gaps of **−8.40 percentage points for SNVs and −8.76 for indels** on the same checksum-verified precisionFDA TSV. The expanded literature did not enter this calculation. [Published precisionFDA data and methods](https://pmc.ncbi.nlm.nih.gov/articles/PMC9205427/)

## Automatic source-text run

Both editions were scored from the same PubMed retrieval snapshot. All 200 abstracts were available. The software extracted terms and produced pairs and paths without consulting the supplied concept tags or summaries. Exact-phrase patterns are statistical terms, and can include awkward phrases created by token filtering.

| Edition | Eligible pairs | Cross Engine paths, one / two supporting papers per hop | GRAPH shared-neighbour pairs, one / two supporting papers per hop |
| --- | ---: | ---: | ---: |
| 120 papers | 20,072 | 20,069 / 1,353 | 7,539 / 45 |
| 200 papers | 71,866 | 71,866 / 15,477 | 33,695 / 1,180 |

**Most specific useful lead for review.** At two papers per hop, Cross Engine put `commutability demonstrated → error → error rates` first. The chemistry side drew on two parts of the IFCC commutability recommendations. The genomics side drew on two platform and workflow evaluations. These sources support the wording on each side of the link. They do not test whether a workflow's error rates transfer from one evaluation population to another. The chemistry papers also come from the same guidance series, so their agreement is not independent corroboration. [IFCC calibration criterion](https://pubmed.ncbi.nlm.nih.gov/29348164/) · [IFCC difference-in-bias criterion](https://pubmed.ncbi.nlm.nih.gov/29348165/) · [Linked-read workflow](https://pubmed.ncbi.nlm.nih.gov/37941142/) · [Avidity sequencing evaluation](https://pubmed.ncbi.nlm.nih.gov/40713517/)

The software surfaced the link. The possible interpretation is a human judgment: investigate whether a caller's measured performance on one human reference material holds across another compatible benchmark population, with assay, caller, variant type and assessed-region controls. The earlier prior-work review already identified related genomics comparisons. A candidate worth checking is useful progress, with novelty and measurement impact still unverified. GRAPH's highest-ranked results largely remained broader combinations. More candidates alone do not demonstrate a gain in lead quality. [One-paper output](../ARCHIVE.md#access-to-working-materials) · [Two-paper output](../ARCHIVE.md#access-to-working-materials) · [Prior-work review](NOVELTY_REVIEW.md)

```sh
python3 -m research.evaluate_pool --edition 200 --extension chemistry --prior-extension-edition 120
PYTHONHASHSEED=0 python3 -m biomed --edition 200 auto-discover --minimum-edge-papers 2
```
