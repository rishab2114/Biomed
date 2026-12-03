# Human small-variant evidence discovery

This records the original 14-paper pilot. Its corpus is frozen in [`seed_papers.json`](seed_papers.json). The 100-paper replay and prior-work assessment are in the [novelty review](NOVELTY_REVIEW.md).

## Research workflow

**User.** A bioinformatics researcher investigating systematically missed germline SNVs or short indels in public whole-genome sequencing benchmarks.

**Question.** Can graph-based literature search surface a useful, testable method–context connection that a researcher would miss with standard retrieval?

**Workflow.** Choose a concept and cutoff, open each paper behind a proposed connection, then write a review card with a sample and reference build, sequencing and calling workflow, variant type, stratum, expected direction, strongest counterevidence and a measurable result that would falsify it. Use links to reproduce the chain. Keep the publication date, quoted evidence locations and experiment identifiers with the card.

For example, `explore 'graph mapping' --as-of 2022` ranks `benchmark coverage` first. Olson provides a bridge from graph mapping to stratified evaluation. Krusche and Zook connect stratification to benchmark coverage. A testable question follows. **After fixing the assessed human samples and confident intervals, does any graph-reference workflow retain higher short-indel recall in low-mappability regions at similar precision?** First use the challenge tables for a descriptive comparison. A controlled comparison must hold the reads and downstream calling configuration fixed where feasible. The literature path itself leaves the outcome open. [Olson](https://pubmed.ncbi.nlm.nih.gov/35720974/) · [Krusche](https://pubmed.ncbi.nlm.nih.gov/30858580/) · [Zook](https://pubmed.ncbi.nlm.nih.gov/30936564/)

Existing tools establish the baseline for the product. PubTator retrieves biomedical papers by entities and relations. The first meaningful Biomed comparison is whether a cited, cross-paper path helps a reviewer specify a valid **genomic context, failure mechanism and test** faster or with fewer substantive errors than literature search alone. [PubTator 3.0](https://pubmed.ncbi.nlm.nih.gov/38572754/)

The [SciSpace search](https://scispace.com/search?q=Which+human+germline+small+variant+benchmarks+report+precision+and+recall+in+low-mappability+regions+and+segmental+duplications+for+short+read+and+graph+reference+workflows%3F) surfaced two additional comparators, verified in PubMed after the initial replay. **StratoMod** already predicts context-specific variant-calling errors and studies how reference choice affects recall. Include it as related work and as a direct prior-work control for claims about predicting missed variants. **SDrecall** is a targeted short-read variant caller for segmental duplications and gives a concrete candidate workflow to benchmark. Its reported sensitivity should be interpreted alongside its benchmark and false-positive counts. [StratoMod](https://pubmed.ncbi.nlm.nih.gov/39397114/) · [SDrecall](https://pubmed.ncbi.nlm.nih.gov/41526966/)

## Completed literature replay

The included 14-paper corpus is purposive. Nine papers through 2022 were used for ranking and four papers dated 2023–2024 supplied later co-mentions. The 2026 paper is available for discovery and sits outside the default replay. Each method ranked the same concept pairs absent in the earlier papers. Eligible anchors had at least four candidate partners and at least one later co-mention. The graph method sums normalized two-hop association scores. The lexical method ranks by the best TF-IDF term match among papers tagged with the candidate. The frequency ranker uses the product of the anchor and candidate's paper counts. Alphabetical order resolves ties.

| Ranker | At least one later co-mention in top 3 | Mean reciprocal rank |
| --- | ---: | ---: |
| Two-hop graph | 10/10 | 0.733 |
| Lexical | 7/10 | 0.498 |
| Popularity | 10/10 | 0.767 |

Popularity matched the graph on top-three hits and had the higher mean reciprocal rank. The replay uses retrospective, hand-assigned concepts, selects anchors with known positives, and treats linked anchors and repeated publications as descriptive counts. Unobserved pairs may occur in other literature, and a later co-mention can be incidental. Discovery quality and genomic accuracy need independent measurement.

## Completed precisionFDA data check

Biomed read the published per-genome results table at the revision and SHA-256 recorded in the [data manifest](datasets.json). It compared difficult-to-map regions with all assessed regions within each of **24 Illumina submissions** on each of HG003 and HG004, for **48 paired submission–sample observations** per variant type. HG002 was excluded. There were no incomplete pairs in this slice. The overall benchmark includes the difficult regions.

| Variant type | Median recall, all assessed regions | Median recall, difficult regions | Median paired recall difference | Median paired precision difference |
| --- | ---: | ---: | ---: | ---: |
| SNV | 99.19% | 90.75% | −8.40 pp | −2.58 pp |
| Short indel | 98.72% | 90.06% | −8.76 pp | −2.39 pp |

Paired differences are medians of the within-submission, within-sample differences. The data establish a descriptive performance gap in these challenge submissions. The two samples are related, the difficult stratum is a subset of the overall benchmark, and results from the same submission share a pipeline. Inferring a graph-versus-linear effect would require a controlled comparison. [PrecisionFDA paper and data](https://pmc.ncbi.nlm.nih.gov/articles/PMC9205427/)

## Proposed evaluation

1. **Freeze a larger corpus and review guide.** Start with PubMed queries around `human germline small variant benchmarking`, `segmental duplication variant calling`, `genome stratifications`, and `pangenome short read variant calling`. Record the exact PubMed query, retrieval date, online publication cutoff, DOI/PMID deduplication, inclusion reasons and evidence pointers. Keep corpus access and ranking inputs matched across methods. Add both direct prior-work controls and hard negatives that share terminology without testing the relationship.
2. **Blind the comparison.** Select and freeze anchor questions before collecting candidates. Compare the graph with a popularity baseline and tuned paper retrieval using the same sources and output limits. Give two independent reviewers shuffled results with the ranker identity removed. Score citation correctness, whether the proposed relationship is already studied, testability, and time to a usable benchmark specification. Record disagreements, resolve them separately and report uncertainty by question. Call a method promising only if it improves review quality or saves time at comparable quality against the stronger baseline.
3. **Extend the published benchmark contrast.** Join the evaluated submissions to the primary method descriptions by submission ID. Check mapper, caller, software versions, training data and configuration before identifying comparable workflows. Compare SNVs and indels separately in the reported low-mappability/segmental-duplication context and across all assessed regions. Record recall and precision denominators for each submission and sample. [Challenge data and methods](https://pmc.ncbi.nlm.nih.gov/articles/PMC9205427/)
4. **Run an independent benchmark once the comparison is feasible.** Pin the same human sample, input read set, query/truth representations, exact reference configuration, comparator, truth VCF, and confident-region and stratum BEDs. Prefer a representation-aware comparator such as hap.py and evaluate only the intersection of assessed regions. Record missing strata, counts, and precision–recall tradeoffs. Treat overlapping strata as overlapping observations. If testing a pangenome, verify that evaluation genomes were held out of graph construction and that projection uses a common coordinate system. An unrelated sample or a second data release is a stronger confirmation than rescoring the same challenge. [GA4GH best practices](https://pubmed.ncbi.nlm.nih.gov/30858580/) · [GIAB stratifications](https://pubmed.ncbi.nlm.nih.gov/39424793/) · [HPRC resources](https://github.com/human-pangenomics/hpp_pangenome_resources/blob/main/README-v1.md)

Store only citation metadata and any redistributable aggregate results in the repository. Keep large benchmark inputs in `local-data/`. Preserve sample IDs, file hashes, versions, usage terms and download dates in a run manifest.
