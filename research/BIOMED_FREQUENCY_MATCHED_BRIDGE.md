# Cross-field links: the graph against equally common concepts

29 December 2026. **Preregistered historical replay** on the full PubMed baseline. **Result: pass at both cutoffs.**

| Item | Location |
| --- | --- |
| Plan, committed before any count was computed (`2065e1e`) | [PREREG_FREQUENCY_MATCHED_BRIDGE.md](PREREG_FREQUENCY_MATCHED_BRIDGE.md) |
| Code | [run_frequency_matched_bridge.py](run_frequency_matched_bridge.py), [mesh_scan.c](mesh_scan.c) |
| Receipt and result | [receipt](../benchmarks/receipts/frequency_matched_bridge.json.gz), [aggregate](../benchmarks/aggregate/frequency_matched_bridge.json) |

Recompute with `python3 -m research.run_frequency_matched_bridge evaluate --check`.

## Question

The [first cross-field test](BIOMED_CROSS_FIELD_BRIDGE.md) beat random pairs, but those were rarer concepts. Does the graph still win against concepts that are **just as common**?

## Result

1,000 anchors per cutoff, 3 proposals each, about 23,000 proposable MeSH terms from that year's own vocabulary. Every proposed pair had zero shared articles up to the cutoff. The outcome is at least one shared article in the next three years.

| Cutoff | Control | Graph | Control | Graph − control (95% interval) |
| --- | --- | ---: | ---: | ---: |
| 2022 (primary) | **Equally common** | 165/2,989 (5.5%) | 30/2,998 (1.0%) | **+4.5 points [+3.0, +6.2]** |
| 2022 | Equally common and equally trending | 162/2,834 (5.7%) | 17/2,843 (0.6%) | +5.1 [+3.6, +6.6] |
| 2022 | Most popular | 165/2,991 (5.5%) | 36/3,000 (1.2%) | +4.3 [+2.2, +6.0] |
| 2022 | Uniform random | 165/2,991 (5.5%) | 10/3,000 (0.3%) | +5.2 [+3.7, +6.8] |
| 2020 (replication) | **Equally common** | 190/2,980 (6.4%) | 27/2,994 (0.9%) | **+5.5 [+3.8, +7.3]** |
| 2020 | Equally common and equally trending | 183/2,830 (6.5%) | 31/2,842 (1.1%) | +5.4 [+3.7, +7.1] |
| 2020 | Most popular | 190/2,986 (6.4%) | 47/3,000 (1.6%) | +4.8 [+2.9, +6.6] |
| 2020 | Uniform random | 190/2,986 (6.4%) | 5/3,000 (0.2%) | +6.2 [+4.7, +7.9] |

- **Matching worked.** At 2022 the median article count is 9,942 for graph picks and 9,930 for controls.
- **The earlier pass was not just frequency.** Path structure carries information beyond how common, or how fast-growing, a concept is.
- **The graph also beats popularity here**, which the 71-concept test could not establish.

## What it does not show

- **About 94% of proposals were not studied** in the window. This is a better-than-chance filter, not a discovery engine.
- **The hits are weak.** The median hit has one later article. Two or more later articles: 38 of 3,000 graph proposals at 2022 and 44 of 3,000 at 2020, against 0 and 3 for the matched control (descriptive).
- **"Cross-field" is loose.** It means different MeSH categories, such as a chemical and a disease, not different disciplines. Many hits are plainly related, for example "Fructose Intolerance" with "Fructose-Bisphosphatase", or "Duloxetine" with "Transcranial Magnetic Stimulation". The graph may often be finding obvious links nobody had yet co-indexed.
- **No comparison with meaning-based similarity.** Cross Engine's own trace found cosine similarity separated later-studied pairs at least as well as the path score. This test does not overturn that.
- **Same-paper indexing** is not evidence that a link was tested or useful. The two cutoffs overlap and are not independent.

## Secondary: the original 71 concepts (descriptive)

Graph 6/47 against 3/46 at 2022, +6.2 points [−15.4, +28.9]. Graph 8/45 against 0/46 at 2020, +17.8 [+1.7, +40.5]. About three quarters of the proposals had no equally common partner, so this says little.

## Checks

- **Extraction:** the scanner found exactly the 185,711 descriptors in a file counted separately. Every file matched NCBI's MD5.
- **Live PubMed:** 28 pairs, 56 counts. 52 match exactly and 4 differ by one; the live index is newer than the baseline.
- **A stopped run.** The first run halted at an integrity check, before any outcome, because 32-bit floats cannot count "Humans" (over 16.7 million articles) exactly. Counts are now integers.
- **Deviations from the plan:** none in the rules.

## Next

Test the graph against embedding similarity on the same anchors, with matched frequency. A graph that adds nothing beyond similarity would not justify its cost.
