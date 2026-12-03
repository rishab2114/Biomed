# Phase 2 retrieval robustness

## Design locked before the reruns

Hold the ten development questions, six-paper budget and two common keyword seed slots fixed. Change one graph parameter at a time on the original 200-paper corpus. Compare one, two (baseline) and three supporting papers per graph edge with at most four query terms. Also test at most eight query terms at the baseline edge threshold. Use the same abstract snapshot and compare the proportion of the baseline graph shortlist retained, paper diversity relative to BM25, and retrieval of the two previously listed exact-paper controls. Neither stability nor exact-control retrieval measures whether a proposal can run.

Use a fresh, disjoint PubMed corpus of the same size and scope counts as a corpus-shift check. Keep graph settings at baseline for the first fresh-corpus run. The original two exact-paper controls are outside the fresh corpus by definition, so their absence cannot score as a failure. Use the same questions on both corpora to diagnose sensitivity, then use registered unseen questions and relevant controls before claiming transfer. Establish feasibility with blinded proposal review and compare all three methods. The development settings are specified in the [review protocol](PHASE_2_REVIEW_PROTOCOL.md).

## Prior-work boundary

Graph-aided biomedical hypothesis discovery and evidence retrieval are established, including [BioDisco](https://ijcai.org/proceedings/2026/752), [eGoT](https://pubmed.ncbi.nlm.nih.gov/42412787/) and [SKiM-GPT](https://pubmed.ncbi.nlm.nih.gov/41408154/). NIST's [StratoMod](https://www.nist.gov/publications/stratomod-predicting-sequencing-and-variant-calling-errors-interpretable-machine) already evaluates genomic contexts in variant calling, and [Illumina](https://www.illumina.com/content/dam/illumina-marketing/emailers/2025/DRAGEN_v4.4_Webinar_Presentation.pdf#page=65) has published difficult-region error counts for HG005 and other samples. The narrow open contribution is an evaluation of whether graph-sourced cross-field evidence systematically improves benchmark design and produces executable comparisons under fixed standards. It remains an open evaluation question, even if an exact published workflow was not identified in the searches. [Original prior-work review](NOVELTY_REVIEW.md)

## Results

The benchmark comparison was unchanged. These reruns changed literature retrieval only.

| Corpus and graph settings | Mean papers retained from the original graph top six | Mean graph papers absent from the same-run BM25 top six |
| --- | ---: | ---: |
| Original, two papers per edge, up to four terms | 6.0 | 3.3 |
| Original, one paper per edge | 2.7 | 3.3 |
| Original, three papers per edge | 3.1 | 1.0 |
| Original, up to eight terms | 3.1 | 3.2 |
| Alternate 200, original settings | Inapplicable | 2.6 |

All three changes replaced at least one graph-retrieved document on every question. Both comparison rankers were unchanged on the original corpus. All three arms recovered the known comparator for Q10 and missed the two registered papers for Q09 under every original-corpus setting. The stricter edge threshold also pushed the graph closer to BM25. That is retrieval sensitivity, without a quality ranking of the configurations.

The alternate corpus used the same 84 genomics, 70 chemistry, and 46 discovery/AI counts. Every record has a PubMed abstract and DOI. It shares no PMID, DOI or exact title with the original. Query-based sampling is purposive and paper titles can still refer to related work. We locked the nine PubMed queries, round-robin rank selection, paper IDs and abstract checksums. The same ten questions show how retrieval changes under a corpus swap. Previously registered exact-paper checks on this new corpus are inapplicable. [Alternate corpus](alternate_200_papers.json) · [Search and snapshot record](alternate_snapshot.json) · [Per-question retrieval results](phase2_robustness.json)

Molecular genetic examination guidance already explicitly discusses commutability of DNA standards in library preparation, sequencing and analysis. Treat the Biomed chemistry link as a successful rediscovery of a relevant measurement concept. The specific question remains whether adding graph-supplied papers improves how researchers design and validate public human variant benchmarks. [Molecular genetic examination guidance](https://www.jccls.org/wp-content/uploads/2022/03/ISO-15189-Application-Guidance-Document-for-Molecular-Genetic-Examination.pdf#page=27)

Keep the baseline locked for fresh reviewer tasks. Use blinded judgments of feasible, documented benchmark designs rather than paper divergence to score the result. Tune settings on a development task set only after collecting such judgments. Then evaluate once on questions and controls withheld from tuning.
