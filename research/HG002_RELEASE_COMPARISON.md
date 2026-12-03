# HG002 fixed-callset benchmark release comparison

This experiment scores one published Illumina 35× DRAGEN 4.2.4 callset from sample HG002 against the GIAB v4.2.1 and v5.0q draft small-variant benchmarks. The primary comparison uses the same public query, reference, comparator and shared autosomal assessment BED for both releases. A secondary comparison applies each release's own BED. The analysis separates SNVs and indels and records the eligible truth and query denominators.

## Input gate and reference check

The public query matched the deposit's MD5 and identified sample `PrecisionFDA_v2_HG002_hg38`. Both truth VCFs identified `HG002` and matched the query's autosomal contig lengths. The draft VCF, index and BED matched the publisher's MD5 values. SHA-256 values for all inputs were recorded before primary scoring in the [locked manifest](hg002_release_manifest.json).

The strict all-record check, using a common NCBI GRCh38 no-ALT FASTA, found zero REF mismatches among 4,789,717 query records and 4,048,342 v4.2.1 truth records. It found 92 among 5,702,387 draft autosomal records. None of those 92 REF spans overlapped the released draft assessment BED. The draft release's configuration points to a masked GIAB GRCh38 FASTA. Comparing both reference FASTAs showed identical sequence within the draft autosomal mask and therefore within the shared mask. The older full mask contained 13 merged intervals with reference sequence differences. On the masked FASTA, the draft VCF had zero REF mismatches and the older truth VCF had 17 inside its own mask. This independently explained why the two release files passed different all-record checks. [Reference comparison receipt](hg002_reference_comparison.json)

Both release comparisons read and evaluate records bounded by the same per-run BED. This kept the 92 outside-mask REF conflicts out of the draft run while preserving one common FASTA. This bounded-input configuration can affect variants at evaluation boundaries. RTG Tools 3.12.1 was invoked directly with genotype matching, its default record filtering and QUAL ordering. Metrics use the final ROC row, with the same algorithm and filters throughout. The tool may exclude complex regions and alleles above its supported size. The variant categories follow RTG's SNP and INDEL subsets.

The [original interval preflight](hg002_release_mask_preflight.json) found 2,496,207,096 shared bases, 46,035,747 v4.2.1-only bases and 83,105,444 v5.0q-only bases. The draft BED adds 37,069,697 net autosomal bases. The release's exclusion table lists 2,739,407,815 total GRCh38 bases; 160,095,275 of them are on chrX or chrY and outside this experiment. The remaining 2,579,312,540 autosomal bases match the draft BED partition exactly.

[GIAB releases](https://www.nist.gov/programs-projects/genome-bottle) · [Draft instructions](https://ftp-trace.ncbi.nlm.nih.gov/giab/ftp/release/AshkenazimTrio/HG002_NA24385_son/v5.0q/NIST_HG002_v5.0q_variant-benchmarksets_README.md) · [Draft exclusion totals](https://ftp-trace.ncbi.nlm.nih.gov/giab/ftp/release/AshkenazimTrio/HG002_NA24385_son/v5.0q/HG002_GRCh38_v5.0q_smvar.exclusion_stats.txt) · [Public callset](https://zenodo.org/records/8350256)

## Primary results

Scores are percentages. Truth denominators are the number of evaluated truth records in the relevant RTG subset.

| Assessment | Variant | Old precision | Draft precision | Old recall | Draft recall | Recall change (pp) | Old truth count | Draft truth count |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Each release’s own BED | SNV | 99.945% | 99.728% | 99.784% | 99.353% | -0.431 | 3,365,115 | 3,555,764 |
| Each release’s own BED | Indel | 99.866% | 97.665% | 99.745% | 96.449% | -3.296 | 525,394 | 831,515 |
| Same shared BED | SNV | 99.969% | 99.970% | 99.902% | 99.877% | -0.025 | 3,294,504 | 3,298,856 |
| Same shared BED | Indel | 99.888% | 99.899% | 99.800% | 99.787% | -0.013 | 517,257 | 514,618 |

The headline indel recall difference was **−3.296 percentage points** under release-specific scopes and **−0.013 points** over the shared BED. The corresponding SNV differences were **−0.431** and **−0.025 points**. The fixed caller and query VCF make this a benchmark sensitivity analysis. The overlap controls genomic scope, while the truth records and variant representations can still differ within it. The results describe one deposited callset and one pair of benchmark releases.

## Stratified and release-exclusive results

Where possible, each stratum and its disjoint complement were scored as separate bounded runs. The release-exclusive row uses each release's respective truth and coordinates. Retained counts are from the ROC endpoints. Machine-readable results contain precision, recall, F1 and truth/query counts for all 28 endpoints.

| Assessment | Variant | Old precision | Draft precision | Old recall | Draft recall | Old truth count | Draft truth count |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Each release’s difficult regions | SNV | 99.352% | 98.023% | 97.361% | 94.428% | 259,259 | 273,492 |
| Each release’s difficult regions | Indel | 99.185% | 92.936% | 97.152% | 86.056% | 17,519 | 39,710 |
| Each release’s complement | SNV | 99.993% | 99.861% | 99.986% | 99.750% | 3,105,856 | 3,282,272 |
| Each release’s complement | Indel | 99.889% | 97.780% | 99.834% | 96.892% | 507,673 | 791,198 |
| Shared difficult regions | SNV | 99.601% | 99.613% | 98.691% | 98.320% | 219,210 | 220,308 |
| Shared difficult regions | Indel | 99.497% | 99.440% | 98.145% | 97.460% | 14,286 | 14,171 |
| Shared complement | SNV | 99.995% | 99.995% | 99.988% | 99.988% | 3,075,294 | 3,078,548 |
| Shared complement | Indel | 99.899% | 99.908% | 99.846% | 99.849% | 502,778 | 500,255 |
| Each release’s exclusive regions | SNV | 98.790% | 96.285% | 94.294% | 92.626% | 70,611 | 256,908 |
| Each release’s exclusive regions | Indel | 98.457% | 94.224% | 96.214% | 91.029% | 8,135 | 316,950 |

On shared difficult regions, indel recall was **98.145% versus 97.460%**, a **−0.685 percentage-point** difference. Aggregate agreement over the overlap can hide a local shift. RTG reported 26 complexity exclusions in the draft full-region run and zero in either shared-region run. The released-input mask counts and scorer-denominator checks were reproduced independently from the stored artifacts. [Full results and output checksums](hg002_release_results.json)

## Discordant query records on shared coordinates

The split VCFs contained 1,613 distinct false-positive query records against v4.2.1 and 1,515 against the draft. The lists shared 1,456 exact query record keys. The remaining 157 and 59 keys were classified as false positives by one release only. The audit inspected the first five biallelic SNVs and first five biallelic indels in genomic order per direction. All 20 of those exact query records appeared in the other release's true-positive output. Same-anchor checks found changed truth records and cases with no exact matching truth record at that anchor despite a haplotype-level match. This small ordered sample illustrates classification switches. It cannot estimate how often differences reflect genotype, representation, or local matching context. Different truth-side and query-side counts are expected with haplotype-aware matching. [Discordance audit](hg002_shared_discordance.json)

## Reproduce

Use Python 3.11+, Java and enough scratch space for the FASTA index and scored output VCFs. Run from the repository root.

```sh
data=local-data/hg002-release-pilot
phase2=local-data/phase2
python3 -m research.run_hg002_release fetch --data "$data" --phase2 "$phase2"
python3 -m research.run_hg002_release prepare --data "$data" --phase2 "$phase2"
for release in v4.2.1 v5.0q; do
  for scope in all shared all-difficult shared-difficult all-complement shared-complement release-only; do
    python3 -m research.run_hg002_release score --data "$data" --phase2 "$phase2" \
      --release "$release" --scope "$scope"
  done
done
python3 -m research.run_hg002_release summarize --data "$data" --phase2 "$phase2"
python3 -m research.audit_hg002_discordance --data "$data"
```

## Workflow evaluation

[The 24-task review protocol](HG002_WORKFLOW_REVIEW.md) freezes questions about reference and sample checks, region scopes, scoring and prior work. Both retrieval arms use the same original 200-paper snapshot and six-paper budget. The 48 blinded packets and coordinator key reproduced across hash seeds 0 and 77. Independent grading and the timed workflow comparison are pending.
