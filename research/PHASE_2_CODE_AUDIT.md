# Biomed audit and reverse evidence test

## What the recheck established

- The original precisionFDA result recomputes directly from the checksum-pinned public TSV. Across the 48 matched sample/submission rows per class, median recall fell **8.40 percentage points for SNVs** and **8.76 for indels**. The benchmark analysis does not consume graph outputs.
- A separate parser recomputed precision and recall from all **24 saved RTG endpoints** and matched the published Phase 2 results in the repository. A fresh execution through the hardened input and output checks also reproduced **all eight primary endpoints exactly**. This includes indel recall drops of **2.18** and **2.07 percentage points** for HG003 and HG005 respectively. This is a two-sample, single-caller comparison using published inputs. [Raw endpoint recomputation](phase2_independent_audit.json) · [Fresh primary run](phase2_verified_primary.json) · [Phase 2 report](PHASE_2_RESULTS.md)
- The blinded phrase-level screening counts also reproduced after the code fixes, including graph 6/8 versus keyword 8/8 on the original corpus. The separate corpus tied at 5/8. These results cover evidence retrieval using fixed recipes, and leave comparative experiment quality and independent review open. [Screen](PHASE_2_ATOMS_RESULTS.md)

## Code and approach audit

Reviewed the Biomed-owned numerical benchmark, reference/interval checks, data and abstract ingestion, graph retrieval and label replay, corpus collection, proposal drafting, and unblinding paths. Also traced the imported Cross Engine and GRAPH routines those paths invoke. The unrelated vendored applications remain outside execution-level review. Reviewed the source provenance, exact controls, sample groups, and strength of claims against their respective measurements.

| Issue | Evidence and correction |
| --- | --- |
| Unstable paths under tied graph scores | Changing `PYTHONHASHSEED` changed 12 diagnostic records in the original retrieval audit, including which intermediate terms and PMIDs appeared on tied paths. Those two pre-fix runs selected the same packet papers. Stable graph traversal and tie-breaking now produce byte-identical packets and audits under seeds 0 and 77. Compared with the historical receipts, deterministic sorting reordered or changed source lists on two graph packets across all three corpora. The recorded phrase-screen totals held. In the full-pool abstract graph, deterministic tie-breaking at the 50-neighbour cutoff revised chemistry–genomics Cross Engine paths from 15,477 to 15,492 and discovery–genomics paths from 9,029 to 9,023. The leading pairs and GRAPH shared-neighbour counts held. [Corrected graph output](../ARCHIVE.md#access-to-working-materials) |
| Cached benchmark outputs accepted without an input binding | A result directory could previously be reused if its ROC file parsed. The runner now checks a preparation receipt with raw-file and derived-artifact hashes and binds each result to the exact receipt, sample, mask and output hashes. Legacy directories require a fresh scoring run. The audit checked historical values directly and used a separate directory for the fresh rerun. |
| Invalid numeric values could bypass ROC checks | Comparison with non-finite values could evade the denominator tolerance checks. The parser rejects non-finite or negative values before computing metrics. The original files passed independent reanalysis. |
| Reused packet IDs could permit a mismatched unblinding join | The same alias sequence was used for different corpus/settings combinations. Nondefault configurations now have distinct alias seeds, and the summary validates the exact ordered citation list for each card against the key. This blocks reusing a key from a different evidence packet, even when the ID happens to match. |
| Text-match rubric and curated replay are screening designs | Regex hits can match an unsuitable assay, variant class or context. The temporal replay uses purpose-selected literature, overlapping windows and co-mention proxy labels. Neither establishes useful new experiment proposals. The numerical benchmark remains limited to a particular sample and workflow comparison and the indel classes defined by RTG. |

All 20 Biomed tests passed, along with four imported graph tests and two direct ranking checks. The Biomed tests cover tied paths, unverified benchmark artifacts, malformed ROC counts and incorrectly joined review cards. [Regression tests](../tests/test_audit_regressions.py) · [Benchmark runner](run_phase2.py) · [Unblinding code](summarize_phase2_proposals.py)

## Reverse test with other researchers' findings

Start with an established result, break it into endpoints, then look backward for papers that connect to each piece. Count abstracts mentioning both endpoints and distinct papers on two-hop bridges. Each bridge needs at least two distinct papers on either side and uses endpoint-only papers for each side. Remove the landmark papers and run again. Also rebuild the intermediate-term vocabulary on conservative earlier year caps. This is a retrospective evidence map with supplied endpoints. Literature discovery work such as LION has used a stricter historical rediscovery test with a hidden target. [LION evaluation](https://pmc.ncbi.nlm.nih.gov/articles/PMC6499247/) · [Locked controls](reverse_controls.json)

| External result or control | Original 200 | Expanded 300 |
| --- | ---: | ---: |
| HPRC short-read pangenome mapping and small-variant accuracy | **43** candidates, 10 direct text matches and 33 bridge papers | **49** candidates, 10 direct and 39 bridge papers |
| Isotope-labeled standards for LC–MS matrix effects | **9** candidates, 1 direct and 8 bridge papers | **9**, same counts |
| Deliberately mismatched pangenome ↔ LC–MS matrix effects | **0** | **0** |

The pangenome search recovered the HPRC paper. Excluding it left 42 candidates in the original 200, including nine direct text matches. The earlier subset through 2021 had two direct concept matches and no two-paper-per-side bridge. The isotope-standard path found a tutorial review rather than the two registered landmark articles, whose PMIDs were absent from both corpora. Its subset through 2009 yielded no trace. A candidate count describes where to look. It does not establish that the papers independently validate the result, or that the engine would have predicted it before publication. [HPRC](https://pubmed.ncbi.nlm.nih.gov/37165242/) · [Matrix effects landmark](https://pubmed.ncbi.nlm.nih.gov/21159347/) · [Example trial](https://pubmed.ncbi.nlm.nih.gov/30530114/) · [Recovered review](https://pubmed.ncbi.nlm.nih.gov/32635301/)

The result files store every PMID and the middle terms for each bridge, with separate full-corpus, landmark-removed, and conservative earlier views. [Original 200](reverse_original_200.json) · [Expanded 300](reverse_expanded_300.json) · [Reverse runner](run_reverse_evidence.py)
