# Biomed full-pool run

> **Archived 29 Dec 2026.** Its path counts were corrected in [the Phase 2 code audit](../PHASE_2_CODE_AUDIT.md) (15,477 became 15,492). Kept as a record of the first run.

This report preserves the initial run. The [later audit](../PHASE_2_CODE_AUDIT.md) made tied paths deterministic and reports the corrected strict-edge path counts.

The selected index is the 200-paper edition: **84 human genomics, 70 analytical chemistry, and 46 biomedical discovery**. The automatic run admits all three scope pairings as candidate endpoints. The original chemistry–genomics command remains available for reproducing the narrower experiment. [Corpus expansion and source record](../POOL_200.md)

## Tagged literature replay

Each split fits the graph on papers available by the training cutoff and checks pairs co-mentioned in later papers. All three scopes are eligible in both phases. Hits@3 counts scored anchors with any later positive in the top three. The splits overlap, and the method uses curated tags and incomplete co-mention labels. The scores describe literature replay performance.

| Training cutoff → evaluation end | Train / later papers | Scored anchors | Graph hits / MRR | Lexical hits / MRR | Popularity hits / MRR |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2022 → 2024 | 89 / 59 | 48 | 33 / 0.547 | 10 / 0.219 | 6 / 0.168 |
| 2023 → 2025 | 122 / 56 | 45 | 21 / 0.417 | 11 / 0.241 | 3 / 0.122 |
| 2024 → 2026 | 148 / 52 | 45 | 25 / 0.462 | 14 / 0.275 | 6 / 0.145 |

The graph led the mixed-field replay in all three windows. To check genomics separately, the benchmark held the genomics anchors, candidate eligibility, and later genomics labels fixed across training scopes. Adding the full pool improved graph hits from **16 to 17**, **11 to 12**, and **15 to 15**. Popularity trained on the full pool had **19, 15, and 15** hits and higher MRR in every window. The mixed-field advantage alone does not establish a genomics improvement.

## Automatic abstract run

All **200 abstracts** were available. Text extraction used one shared index with **1,001 terms**, and each of the three discipline pairings was ranked separately using that index. The stricter setting required at least two papers for each graph hop. Candidate and path counts reflect graph connectivity under the extraction rules.

| Pairing | Eligible term pairs | Cross Engine paths with ≥2 papers per hop | GRAPH shared-neighbour pairs with ≥2 papers per hop |
| --- | ---: | ---: | ---: |
| Chemistry ↔ biomedical discovery | 27,614 | 6,483 | 437 |
| Chemistry ↔ genomics | 71,866 | 15,477 | 1,180 |
| Biomedical discovery ↔ genomics | 30,334 | 9,029 | 695 |

With two papers required per hop, the top Cross Engine suggestions included **reference-material comparability ↔ sequencing error rates** and **knowledge graphs ↔ read mapping**. These are text-derived review leads. Supporting papers establish co-occurrence at each hop. The connections have yet to demonstrate usefulness on a benchmark-design task. [One-paper output](../../ARCHIVE.md#access-to-working-materials) · [Two-paper output](../../ARCHIVE.md#access-to-working-materials)

The original tagged replay and the automatic abstract run answer different questions. The former scores later co-mentions; the latter ranks candidates and records the source evidence behind each link.

### Commands

```sh
python3 -m biomed --edition 200 --scope all evaluate --cutoff 2022 --through 2024
python3 -m research.evaluate_pool --edition 200 --extension all --prior-extension-edition 120
PYTHONHASHSEED=0 python3 -m biomed --edition 200 auto-discover --all-field-pairs --minimum-edge-papers 2
```

The tagged replay runs offline. The automatic command requires the optional dependencies in `requirements-discovery.txt` and retrieves abstracts by PMID unless given local XML with `--abstracts`.
