# PubMed-wide novelty check for proposed concept links

4 December 2026. This is a **historical replay against live PubMed counts**. The live counts were retrieved once and cached, and the committed aggregates rerun offline from that cache.

- Code: [`biomed/novelty.py`](../biomed/novelty.py) and [`run_pubmed_novelty.py`](run_pubmed_novelty.py).
- Cache: [`pubmed_novelty_cache.json`](pubmed_novelty_cache.json).
- Outputs:
  - Cutoff 2022: [`pubmed_novelty_replay.json`](../benchmarks/aggregate/pubmed_novelty_replay.json)
  - Cutoff 2020: [`pubmed_novelty_replay_2020.json`](../benchmarks/aggregate/pubmed_novelty_replay_2020.json)
- Check without network: `python3 -m research.run_pubmed_novelty --check`. For 2020, add `--cutoff 2020 --through 2023 --output benchmarks/aggregate/pubmed_novelty_replay_2020.json`.

## Why

BioMed's discovery mode proposes concept pairs that never co-occur in its frozen corpus. That says nothing about whether the pair is new to the literature. Discussion thread D4 and work-queue priority 5 asked for a check against all of PubMed.

## What the check does

1. Each concept is searched in PubMed as an exact title/abstract phrase (`"x"[tiab]`), counting records published up to the cutoff year. The search uses NCBI E-utilities esearch with `rettype=count`. Requests identify the tool as `biomed-novelty`, carry no personal details, and are spaced at three per second.
2. Labels:

   | Label | Meaning |
   | --- | --- |
   | Unmappable | One concept has fewer than 5 records, so a zero is about wording, not novelty. |
   | Unexplored | 0 shared records. |
   | Rare | 1–5 shared records. |
   | Established | More than 5 shared records. |

3. "Studied later" means at least one shared record in the years after the cutoff.
4. The expected number of shared records if the two concepts were independent, n_a·n_b/N, is stored with each pair. It is used for the frequency check below.

On the command line:

- `biomed novelty "commutability" "error rates" --as-of 2022 --through 2025` checks one pair.
- `biomed explore ... --novelty` labels every proposal it prints.

## Replay design

- For every anchor concept in the corpus frozen at the cutoff year, each method proposes its top 3 concepts that never co-occur with the anchor in that corpus.
- Methods:
  - Graph: Cross Engine 2-hop path score.
  - Lexical similarity.
  - Popularity: GRAPH's endpoint-frequency baseline.
  - A seeded random draw from the same eligible concepts, as the control.
- Outcome: the share of PubMed-novel proposals (unexplored or rare at the cutoff) that were studied later.

| | Cutoff 2022 | Cutoff 2020 (replication) |
| --- | --- | --- |
| Studied-later window | 2023–2025 | 2021–2023 |
| Anchors | 71 | 65 |
| Proposals per arm | 213 | 195 |

## Results, cutoff 2022

| Arm | Novel at cutoff | Studied later | Rate (Wilson 95%) | Unexplored → studied later |
| --- | ---: | ---: | --- | ---: |
| Graph | 125 | 32 | 25.6% (18.8–33.9) | 14/83 (16.9%) |
| Lexical | 128 | 19 | 14.8% (9.7–22.0) | 8/102 (7.8%) |
| Popularity | 170 | 27 | 15.9% (11.2–22.1) | 13/144 (9.0%) |
| Random | 150 | 20 | 13.3% (8.8–19.7) | 8/126 (6.3%) |

Anchor-clustered bootstrap, 5,000 resamples, difference in studied-later rate among novel proposals:

| Comparison | All novel proposals | Same-field proposals only |
| --- | --- | --- |
| Graph − random | +12.3 pts [+3.4, +21.3] | +3.7 pts [−10.2, +16.4] |
| Graph − lexical | +10.8 pts [+1.5, +20.2] | +9.0 pts [−0.8, +18.7] |
| Graph − popularity | +9.7 pts [+0.7, +19.0] | +0.6 pts [−17.2, +17.1] |

### The field confounder

The corpus has three scopes:

| Scope | Concepts |
| --- | ---: |
| Genomics benchmarking | 27 |
| Chemistry and measurement | 30 |
| Discovery methods | 14 |

Each concept is assigned the scope where most of its papers sit. Novel proposals split by scope as follows:

| Arm | Same field: studied later / novel | Cross field: studied later / novel |
| --- | ---: | ---: |
| Graph | 30/122 (24.6%) | 2/3 |
| Lexical | 10/64 (15.6%) | 9/64 (14.1%) |
| Popularity | 6/25 (24.0%) | 21/145 (14.5%) |
| Random | 9/43 (20.9%) | 11/107 (10.3%) |

**Reading.**

1. **The graph's lead is mostly a field effect.** The graph almost never proposes a link across fields: 3 of its 125 novel proposals. Same-field pairs are studied later more often for every method. Among same-field pairs, the graph is not clearly better than random or popularity. Lexical similarity is the only comparator it still leads, and that interval crosses zero.
2. **Bridges between fields are rare in this corpus.** Only 16 of 71 anchors have even three cross-field candidates reachable by a 2-hop path, so the path score has little to work with. This structure follows from how the corpus was assembled, as three sub-corpora with few shared papers.
3. **The frequency check does not explain the lead.** Popularity proposals are studied later mainly when the pair was expected to co-occur often anyway. In the top tertile of expected co-occurrence, 21 of 64 popularity proposals were studied later. The graph keeps a higher rate in the lowest expected tertile: 9/45, against 2/55 for random and 2/50 for popularity. So the graph is not simply proposing frequent concepts.
4. **This is not yet evidence of cross-domain discovery.** What the graph does well here is suggest the *next* link inside a field: an adjacent topic that the field reaches within three years. That is useful for scoping a literature review. It is not the "concepts a human would not combine" use case the project aims for.

### Examples

These graph proposals were unexplored in PubMed up to 2022 and co-mentioned in 2023–2025. A co-mention is not proof that the link was tested.

| Proposed pair | Scope | Shared records later |
| --- | --- | ---: |
| Phased haplotypes + segmental duplications | Genomics | 2 |
| Phased haplotypes + sequencing platforms | Genomics | 2 |
| Machine learning + segmental duplications | Genomics | 2 |
| Segmental duplications + variant representation | Genomics | 1 |
| Model evaluation + temporal evaluation | Discovery methods | 1 |
| Analytical validation + measurement interference | Chemistry | 1 |
| Interlaboratory comparisons + metabolomics | Chemistry | 1 |
| Ontology + pooled quality control | Chemistry | 1 |
| Knowledge graphs + metabolomics | Discovery methods → chemistry | 3 |

Only the last example crosses fields.

## Replication, cutoff 2020

Criterion fixed before the run: cutoff 2020, window 2021–2023, top 3, the same seed and thresholds. The replication passes if the anchor-clustered 95% interval for graph − random, among novel proposals, lies above zero.

**Result: passes.** 65 anchors and 195 proposals per arm; the window is 2021–2023.

| Arm | Novel at cutoff | Studied later | Rate (Wilson 95%) | Same field | Cross field |
| --- | ---: | ---: | --- | ---: | ---: |
| Graph | 107 | 28 | 26.2% (18.8–35.2) | 27/104 | 1/3 |
| Lexical | 109 | 21 | 19.3% (13.0–27.7) | 12/55 | 9/54 |
| Popularity | 155 | 19 | 12.3% (8.0–18.4) | 5/23 | 14/132 |
| Random | 119 | 15 | 12.6% (7.8–19.8) | 5/33 | 10/86 |

| Comparison | All novel proposals | Same-field proposals only |
| --- | --- | --- |
| Graph − random | +13.6 pts [+3.2, +24.0] | +10.8 pts [−3.5, +23.9] |
| Graph − lexical | +6.9 pts [−4.6, +18.5] | +4.1 pts [−9.1, +16.7] |
| Graph − popularity | +13.9 pts [+2.5, +25.4] | +4.2 pts [−16.4, +23.3] |

**Reading.**

- The pooled graph − random result replicates.
- The field pattern also replicates: the graph proposed 3 cross-field novel pairs out of 107.
- The same-field gap over random is larger than in 2022 but still includes zero. It was not part of the preset criterion.
- In 2020 the graph does not lead lexical similarity.
- In the lowest tertile of expected co-occurrence, the graph's advantage was small (2/36 against 0/36 for random). So in 2020, more of the lead comes from pairs that were expected to co-occur more often.

## Limits

- **Hindsight in the tags.** The curated concept tags in `research/papers.json` were assigned in 2026. Concepts that later became popular may be over-represented. An automatic, text-derived term set at each cutoff would remove this.
- **Co-mention as a proxy.** "Studied later" is a shared title/abstract mention, not a study that tested the link. Rare pairs can co-occur by chance in broad reviews.
- **Exact phrases only.** "Segmental duplication" and "segmental duplications" are different queries, so a phrase can miss records. Unmappable labels mark the worst cases, but synonyms are not merged.
- **Post hoc checks.** The tertile, field and bootstrap checks for 2022 were chosen after seeing the 2022 result. The 2020 criterion was fixed in advance, but only for the pooled comparison.
- **PubMed coverage.** PubMed misses much of computer science and chemistry. Unexplored labels for those pairs are weaker than for biomedical pairs.

## Next test

Fix the following in advance, then run it at both cutoffs:

1. **Cross-field graph arm.** For anchors with at least three cross-field candidates reachable by a 2-hop path, the graph proposes its top 3 *cross-field* candidates. Compare them with a random draw from the same cross-field candidates.
2. **Passing result.** The graph's studied-later rate among novel cross-field pairs is higher than random's, with an anchor-clustered interval above zero.
3. **Sample size.** At about 16 anchors this will be underpowered. A larger, bridged corpus with papers that span the fields should come first.
4. **Combine with blinded review.** Run it alongside the blinded usefulness review (priority 3). A co-mention later is not the same as a useful suggestion now.
