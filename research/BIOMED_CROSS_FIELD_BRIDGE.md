# Cross-field links from a PubMed-wide concept graph: preregistered result

4 December 2026. This is a **preregistered historical replay** against live PubMed counts. The counts are cached so the result reruns offline.

| Item | Location |
| --- | --- |
| Plan, committed before any data were retrieved | [`PREREG_CROSS_FIELD_BRIDGE.md`](PREREG_CROSS_FIELD_BRIDGE.md), commit `972e7c8` |
| Code | [`run_pubmed_bridge.py`](run_pubmed_bridge.py) |
| Output, 2022 cutoff | [`pubmed_bridge_2022.json`](../benchmarks/aggregate/pubmed_bridge_2022.json) |
| Output, 2020 cutoff | [`pubmed_bridge_2020.json`](../benchmarks/aggregate/pubmed_bridge_2020.json) |

Check it with `python3 -m research.run_pubmed_bridge --check`, adding `--cutoff 2020 --through 2023` for the replication.

## Why

The [PubMed novelty replay](BIOMED_PUBMED_NOVELTY.md) showed that the local-corpus graph almost never proposes cross-field links, because the corpus is three sub-corpora with few shared papers. This test builds the concept graph from all of PubMed instead. It then asks whether the graph anticipates which *cross-field, never-studied* concept pairs get studied within three years.

## Setup

- **Graph:** for each mapped concept pair, the number of PubMed records the two share up to the cutoff.
  - Mapped means the concept has at least 5 records.
  - 1,891 pairs were checked at the 2022 cutoff and 1,830 at 2020.
  - 541 and 484 of those pairs shared at least one record.
- **Anchors:** 62 at the 2022 cutoff and 61 at 2020.
- **Eligible candidates for an anchor:** concepts from another field that share zero records with it.
- **Arms:** each proposes 3 candidates per anchor.
  - Graph: the 2-hop path score.
  - Popularity: the most records.
  - Random: a seeded draw.

## Result

| Arm | 2022 → 2023–2025 studied later | 2020 → 2021–2023 studied later | Median expected co-occurrence, 2022 |
| --- | ---: | ---: | ---: |
| Graph | 36/186 (19.4%) | 38/183 (20.8%) | 0.05 |
| Popularity | 31/186 (16.7%) | 36/183 (19.7%) | 0.30 |
| Random | 11/186 (5.9%) | 14/183 (7.7%) | 0.01 |

The intervals below are anchor-clustered bootstrap 95% intervals with 5,000 resamples.

| Comparison | 2022 | 2020 | Preregistered verdict |
| --- | --- | --- | --- |
| **Primary:** graph − random | +13.4 pts [+8.1, +18.8] | +13.1 pts [+7.7, +18.0] | **Pass**: above zero at both cutoffs |
| **Secondary:** graph − popularity | +2.7 pts [−2.7, +7.5] | +1.1 pts [−3.8, +6.0] | No difference |

**Reading,** following the plan written in advance:

1. **The primary result passes.** A co-occurrence graph built on PubMed picks cross-field pairs that are about three times as likely as random cross-field pairs to be studied within three years. This is the first BioMed result showing an advantage on the cross-field links the project is about.
2. **The graph was not shown to beat a popularity ranking.** The plan says to read this as "the graph mainly finds frequent concepts". That reading holds for the *preregistered* comparison.
3. **A descriptive point, not tested.** The graph's proposals are far less frequent than the popularity arm's: the median expected co-occurrence under independence is 0.05 against 0.30. Only 61 of the 186 graph proposals at the 2022 cutoff are also popularity proposals for the same anchor. So the graph reaches the same hit rate as popularity through rarer pairs. That would make its proposals less obvious, but whether it holds at equal frequency is untested. It is the next test (below).

### Audit (9 December): duplicate pairs, dependence and frequency

An external audit pointed out that two anchors can propose the same unordered pair (A → B and B → A). The pair then counts twice, and the anchor bootstrap treats the two copies as separate observations. A reanalysis from the committed outputs, [`evaluate_bridge_dependence.py`](evaluate_bridge_dependence.py) → [`pubmed_bridge_dependence.json`](../benchmarks/aggregate/pubmed_bridge_dependence.json), counts each pair once. It is not preregistered.

| | 2022 | 2020 |
| --- | --- | --- |
| Unique pairs, graph / popularity / random | 147 / 150 / 174 (39 / 36 / 12 duplicates) | 148 / 153 / 176 (35 / 30 / 7 duplicates) |
| Studied later, unique pairs | 18.4% / 13.3% / 6.3% | 19.6% / 16.3% / 8.0% |
| Graph − random, unique pairs | +12.0 pts | +11.6 pts |
| … pair bootstrap 95% | [+5.2, +19.3] | [+4.3, +19.5] |
| … concept-cluster bootstrap 95% | [+3.7, +22.1] | [+2.3, +23.0] |
| … random reweighted to the graph arm's frequency mix | +8.9 pts | +6.8 pts |
| Graph − popularity, unique pairs | +5.0 pts [−3.1, +13.2] | +3.3 pts [−5.4, +12.0] |

The concept-cluster bootstrap resamples concepts, so it keeps dependence through any shared concept, not only through the anchor.

- **The primary result survives.** Counted once per pair, graph − random is +12.0 and +11.6 points, and every dependence-aware interval excludes zero.
- **Part of it is frequency.** Random pairs are much rarer than graph pairs (median expected co-mention 0.01 against 0.05), and frequent pairs are studied later more often in every arm. Reweighted to the graph arm's frequency mix (tertiles of expected co-mention), the advantage shrinks to +8.9 and +6.8 points. Tertiles are coarse and this has no interval, so a frequency-matched random arm is the proper test. That was already the planned next test (below).
- **Graph versus popularity** is still not established, as the preregistered result already said.

## Examples relevant to genome sequencing

All of these were proposed by the graph at the 2022 cutoff. All had zero shared PubMed records up to 2022 and were co-mentioned in 2023–2025. A co-mention is not proof that the link was tested.

| Pair | Fields | Shared records 2023–2025 |
| --- | --- | ---: |
| Genome assembly + liquid chromatography mass spectrometry | Genomics × chemistry | 3 |
| Reference materials + short reads (withdrawn as a novelty example; see note) | Chemistry × genomics | 2 |
| Metabolomics + segmental duplications | Chemistry × genomics | 2 |
| Analytical validation + small variants | Chemistry × genomics | 1 |
| Analytical validation + short reads | Chemistry × genomics | 1 |
| Batch effects + population diversity | Chemistry × genomics | 1 |
| Batch effects + hypothesis generation | Chemistry × discovery | 3 |
| Data curation + entity normalization | Chemistry × discovery | 1 |

**Correction (4 December 2026).** "Reference materials + short reads" is not a genuinely unexplored link. GIAB is itself a NIST reference-material program for sequencing, and the zero count before 2022 comes from exact-phrase matching. The other examples have not yet been checked the same way, so treat every "unexplored" label as provisional until it passes a synonym-aware prior-art check.

Several pairs carry a known idea from clinical chemistry into sequencing quality, such as analytical validation, reference materials and batch effects. That is the kind of transfer BioMed was meant to surface. Whether the transfer was useful is a question for the blinded review, not for co-mention counts.

## Limits

These were stated in advance in the plan:

- **Hindsight.** The 71 concepts and their fields were chosen in 2026, with hindsight.
- **Proxy outcome.** "Studied later" means a later co-mention in a title or abstract.
- **Exact phrases only.** Matching does not merge synonyms.
- **Not independent.** The 2020 and 2022 cutoffs share the vocabulary, so they are not independent samples.

## Next test

**Done 29 December 2026: passed at both cutoffs.** See the [frequency-matched report](BIOMED_FREQUENCY_MATCHED_BRIDGE.md). The plan below is kept as written.

The next test should be preregistered the same way:

- **Design:** graph against a **frequency-matched** random arm. For each graph proposal, draw a random eligible candidate whose expected co-occurrence lies in the same decile. This separates "path structure" from "concept frequency".
- **Unit of analysis:** score each unordered pair once, and use a concept-cluster bootstrap (added after the 9 December audit).
- **Vocabulary:** run it on an automatically extracted vocabulary, for example MeSH terms at each cutoff, to remove the hindsight in the concept list.
