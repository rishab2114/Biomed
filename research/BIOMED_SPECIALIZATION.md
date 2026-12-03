# Biomed specialization and HG002 benchmark preflight


**Result update.** The fixed-callset comparison described below is complete. Read the [HG002 release comparison](HG002_RELEASE_COMPARISON.md) for scoring, reference audits and review materials.

## First use case

Build an evidence-backed benchmark audit for bioinformatics teams comparing **public human germline single-nucleotide variants (SNVs) and short insertions or deletions (indels) in difficult genomic regions**. Start with short-read callsets and Genome in a Bottle (GIAB). The first user is a researcher or pipeline engineer preparing a paper, rerunning a benchmark, or migrating between benchmark releases.

A user supplies a public callset, sample, reference build, and two benchmark releases. Biomed checks whether the inputs are compatible, measures which regions both releases assess, proposes a reproducible comparison, and cites the evidence behind its decisions. The output should be a small comparison report and a machine-readable manifest. In the literature layer, store edges for sample, reference build, benchmark release, variant class, genomic region and metric, with a source for each connection. Paper co-mentions remain clues for retrieval.

## How the original work led here

| Stage | Observed result | Interpretation |
| --- | --- | --- |
| Original 14-paper replay | The graph ranked later co-mentions in the top three for 10/10 eligible anchors, lexical retrieval for 7/10 and popularity for 10/10. Popularity had higher mean reciprocal rank, 0.767 vs 0.733. | The graph surfaced an inspectable path from **graph mapping → stratified evaluation → benchmark coverage**. That path suggested a controlled test of graph-based mapping for short indels in low-mappability regions. |
| Original precisionFDA analysis | Across 48 paired sample–submission rows per variant class, median recall was **8.40 percentage points lower for SNVs** and **8.76 lower for short indels** in difficult-to-map regions than across all assessed regions. | These are differences in existing benchmark results, computed independently of the literature graph. The design establishes a descriptive gap. |
| Public DRAGEN follow-up | Difficult-region indel recall fell **2.18 and 2.07 points** for HG003 and HG005. Using common assessed intervals narrowed the gaps to **1.33 and 1.39 points**, respectively. | The direction persisted in this follow-up and the size depended on the assessment boundaries. The two samples used separate read sets. |
| Follow-up literature retrieval | On original 200-paper phrase checks, graph 6/8 and BM25 8/8. Both scored 5/8 on a disjoint 200-paper corpus. | Keyword retrieval is the default baseline. Independent reviewers still need to assess the quality of the resulting experiments. |
| 300–1,200 papers and 30–130 hops | More hops reached more terms. Within each corpus every depth produced the same ranked six-paper packets. | Further specialization should come from better evidence and validation of benchmark comparisons. |

[Original pilot](PILOT.md) · [Phase 2 benchmark](PHASE_2_RESULTS.md) · [Independent code audit](PHASE_2_CODE_AUDIT.md) · [Retrieval evidence screen](PHASE_2_ATOMS_RESULTS.md) · [Depth and corpus-size experiment](PHASE_2_SCALE.md)

The core science and tooling have substantial precedent. GIAB provides benchmark truth sets and stratifications. NCBench runs reproducible continuous variant-calling benchmarks. StratoMod models errors across genomic contexts, including low mappability. The opportunity to test is whether a provenance-aware audit catches scope mistakes and helps researchers validate a comparison faster. The project has established neither a general graph gain nor a new sequencing result.

[Genome in a Bottle](https://www.nist.gov/programs-projects/genome-bottle) · [NCBench](https://pubmed.ncbi.nlm.nih.gov/39345270/) · [StratoMod](https://www.nist.gov/publications/stratomod-predicting-sequencing-and-variant-calling-errors-interpretable-machine)

## Completed HG002 preflight

Compared the GRCh38 autosomal small-variant assessment BEDs for **one public sample, HG002**, using the older GIAB v4.2.1 release and the v5.0q draft. The two masks were partitioned into shared, older-release-only and draft-only regions. “Difficult” uses the same GIAB v3.6 low-mappability or segmental-duplication union as Phase 2.

| Region | Base pairs | Difficult base pairs |
| --- | ---: | ---: |
| Shared | 2,496,207,096 | 115,962,724 |
| v4.2.1 only | 46,035,747 | 29,303,940 |
| v5.0q draft only | 83,105,444 | 16,425,607 |

The draft mask is **37,069,697 bp larger overall**, while **129,141,191 bp change inclusion status**. The two exclusive regions have very different difficult-region shares, about 64% for v4.2.1-only and 20% for v5.0q-only. A direct comparison of headline scores could therefore reflect a change in which regions are evaluated. This preflight measures intervals. No variants were scored.

The draft BED matched the official published MD5. The output records local SHA-256 values for both release files and verifies the difficult BED against the prior locked manifest. An independent endpoint sweep reproduced all six counters for every autosome. The [machine-readable result](hg002_release_mask_preflight.json) records input URLs, hashes and chromosome totals. Fetch each URL to its indicated filename in `local-data/hg002-release-pilot`, and place the difficult-region BED at `local-data/phase2/difficult.bed.gz`. Reproduce from the repository root with:

```sh
python3 -m research.compare_release_masks \
  --data local-data/hg002-release-pilot \
  --difficult local-data/phase2/difficult.bed.gz
```

## Next experiments and decisions

1. **Score one fixed callset on both releases.** Use the deposited HG002 35× DRAGEN callset. Verify the query and each truth file, VCF sample and reference alleles, GRCh38 FASTA, and GIAB release-specific usage instructions. Pin versions and checksums before scoring. Use the v5.0q README’s recommended hap.py with the RTG vcfeval engine and the matching small-variant VCF and BED. Score each release on its full autosomal mask and on the shared mask. Report precision, recall and raw denominators separately for SNVs and short indels, then split out the difficult stratum and its disjoint complement. Where supported by the truth release, report each exclusive region with that release’s labels as a descriptive result. Inspect a sample of discordant calls on the shared mask for representation and benchmark differences. Stop on sample, reference or truth-file incompatibility. [Deposited HG002 callset](https://zenodo.org/records/8350256) · [v5.0q usage guide](https://ftp-trace.ncbi.nlm.nih.gov/giab/ftp/release/AshkenazimTrio/HG002_NA24385_son/v5.0q/NIST_HG002_v5.0q_variant-benchmarksets_README.md)
2. **Compare the audit against the existing workflow.** Freeze 24 new tasks, six each covering reference/build, mask and stratification, metrics, and prior work. Include cases where a comparison must be rejected or qualified. Have two independent reviewers compare shuffled packets from a strong keyword/official-documentation workflow and the same workflow with graph evidence added. Hold the source collection, time and packet budget constant. Separately compare the audit checklist with the ordinary benchmark workflow on the executable tasks. Track critical setup errors, reviewer-approved comparisons, evidence correctness and time to approval. Advance the audit if it has zero sample/build errors and produces more valid comparisons at similar review time, or saves time at comparable quality. Treat 24 tasks as a pilot with paired counts and uncertainty.
3. **Decide what to share from the evidence.** A reproducible HG002 benchmark migration case study is the first publication target. Demonstrate the interval audit, run the scoring experiment and explain which conclusions change under the shared mask. Claim a graph contribution only if the blinded comparison shows one. Clinical use, improved variant callers and broader sample generalization require separate evidence.

An LLM is optional for drafting prose from a validated manifest. Sample ID, build, checksums and region compatibility are deterministic checks. Humans review the scientific claims.
