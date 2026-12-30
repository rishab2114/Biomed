# How GIAB coverage and variant labels change recall across 41 callsets

**Mishra Rishab** · Independent researcher · [rishab2114](https://github.com/rishab2114)

Draft for review · 29 December 2026

## Abstract

**Background.** A variant caller can receive a different score when the Genome in a Bottle (GIAB) benchmark changes, even when the calls stay fixed. We asked how much of the change in recall arose from the regions assessed and how much from revised variant labels within shared regions.

**Methods.** We compared GIAB v3.3.2 with v4.2.1 in 41 callset–sample pairs, holding each callset, reference sequence and scoring procedure fixed. We compared changes in coverage (scope) and in shared-region labels (truth) for single-nucleotide variants (SNVs) and insertions and deletions (indels).

**Results.** Scope outweighed truth in 40 of 41 callsets for SNVs and 40 of 41 for indels. The exceptions differed, leaving 39 of 41 for both classes together. Across 28 HG003 submissions the shared-region term was negative in 17 for SNVs and 18 for indels. Both fell below the predicted 90%. Median SNV changes on shared regions were −0.092 percentage points for Illumina and approximately +0.001 for PacBio and nanopore. Submissions shared pipelines and data.

**Interpretation.** In two HG003 callsets, most additional misses involved variants newly recorded in regions that both releases assessed. Long-read data supported most newly recorded SNVs, although some evidence shared technologies with the benchmark. Reporting each component makes comparisons across releases easier to interpret.

![Figure 1. Scope share across the 41 primary comparisons](scope_share.svg)

**Figure 1. Net scope share by variant class.** Each dot represents a callset–sample pair. Above 50%, the magnitude of the net scope term exceeds that of the label change on shared coordinates. Vertical offsets separate overlapping points. H9OJ3 and 4HL0B are the two exceptions. The separate HG002 v5.0q analysis is excluded.

<!-- page -->

## 1. Introduction

Recall measures the fraction of benchmark variants a caller recovers (Krusche et al. 2019). Releasing a new benchmark changes which parts of the genome enter that fraction. It can also change which variants count as correct within the same regions. Restricting both releases to their common coordinates lets us measure this second effect for a fixed callset.

GIAB v3.3.2 excluded most segmental duplications (Zook et al. 2019, Wagner et al. 2022). With linked and long reads, v4.2.1 covered 6% more assembled autosomal bases in HG002. Wagner et al. (2022) reported 16,615 missed SNVs for a fixed GATK–BWA callset against v4.2.1 versus 1,960 against v3.3.2. Low-mappability and segmental-duplication regions accounted for 15,220 and 1,381 of those misses, respectively.

Their Table S8 provides a close precedent. It evaluates a nanopore callset on the older regions and on their intersection with v4.2 using the older labels. This yields a restriction term for a related release pair. The table does not give the corresponding score with newer labels on the same intersection. In Table S12, reviewers judged the new benchmark correct in 433 of 452 sampled disagreements inside the older regions.

Olson et al. (2022, Figure 4C) found up to a tenfold increase in SNV error rates when they rescored earlier precisionFDA winners against v4.2 versus v3.2. Coverage rose from 85% to 92% for HG002 on GRCh38. Those releases differ from the pair studied here.

The [NIST release overview](https://www.nist.gov/programs-projects/genome-bottle) identifies the assembly-based v5.0q as the successor to v4.2.1 for HG002. Olson et al. (2026) report about 200 Mb of additional sequence and about 18% more small variants. We retain the multi-sample v3.3.2 to v4.2.1 comparison as primary and examine v5.0q separately.

### What this study adds

We estimate all three terms across multiple callsets and assess which records account for the shared-region change in HG003. We also compare newly asserted variants with read and assembly evidence. Our targeted search on 28–29 December 2026 included supplements from Wagner et al. (2022), Olson et al. (2022) and Hansen et al. (2026). We could not review the Krusche et al. (2019) and Olson et al. (2026) supplements. The search cannot establish priority.

Benchmark definitions matter for nominal properties such as genotypes (Nordin et al. 2018, Mari et al. 2020, Dong and Zheng 2025). Lin (2026) discusses version-defined qualitative results. Hasan (2026) examines benchmark dependence in somatic calling. Here we measure a caller-specific change in germline recall. Estimating an intrinsic uncertainty for the reference would require additional assumptions.

<!-- page -->

## 2. Methods

### 2.1 Inputs and selection

A callset is a list of variants for a sample. The primary unit is a callset–sample pair. The same submission can appear for a second sample. We used the GRCh38 no-alt reference and autosomes only. The union of low-mappability regions and segmental duplications in GIAB v3.6 defined the difficult stratum (Dwarshuis et al. 2024).

**Table 1. Callsets and benchmark releases.** Rows one through four form the primary comparison. The final two rows use HG002 only.

| Sample | Caller or submission group | Pairs | Release comparison |
| --- | --- | ---: | --- |
| HG002, HG003, HG005, HG007 | DRAGEN 4.2.4, hard-filtered, 35× (Behera et al. 2025) | 4 | v3.3.2 → v4.2.1 |
| HG003 | DeepVariant 1.10.0 WGS, 35× NovaSeq PCR-free (Poplin et al. 2018) | 1 | v3.3.2 → v4.2.1 |
| HG003 | precisionFDA Truth Challenge V2, round A | 28 | v3.3.2 → v4.2.1 |
| HG004 | Selected submissions from A, round B | 8 | v3.3.2 → v4.2.1 |
| HG002 | Same submissions as B, round C | 8 | v4.2.1 → v5.0q |
| HG002 | DRAGEN 4.2.4, separate comparison | 1 | v4.2.1 → v5.0q |

From the NIST challenge archive (Olson 2020), we selected the first listed submission per team and technology in the methods file. We excluded entries without methods and C6JUX, whose technology was unspecified. We inferred Illumina for TZMTX, ISKOS, KFA0T and PGXA4 from aligner and caller information. The eight IDs for rounds B and C were fixed in the [many-caller plan](https://github.com/rishab2114/Biomed/commit/7c0c71c9e556c1f54700f00fa8284bc2318dc248).

### 2.2 Scoring and input checks

We used RTG Tools 3.12.1 vcfeval (Cleary et al. 2015) with genotype matching, `--ref-overlap`, QUAL ordering and the final ROC row for each variant class. Both record selection and scoring used either the release’s own interval file (BED) or the intersection of the two BEDs. We retained passing or unfiltered calls. YGOTK received constant QUAL because fewer than 1,000 of the first 200,000 records had populated quality scores.

**Reference-allele check.** The initial replication checked sample labels, contig lengths and reference alleles. The challenge extension first checked query reference alleles only in the newer BED, omitting old-only regions. We then repeated the check on the union of both BEDs for all 44 original variant call files (VCFs). [It found zero mismatches](https://github.com/rishab2114/Biomed/blob/e7ae83462cddf9e77b2892b0c4b0d649a588b0fc/benchmarks/receipts/many_caller_union_check.json) among 245,028,368 assessed records. The planned limit was 0.01%, so no callset was excluded and no score changed.

<!-- page -->

### 2.3 Separating the effects of scope and labels

Let R(t, S) denote recall against release t on region set S. Let O and N denote the old and new regions, and I their intersection. Recall equals matched benchmark variants divided by all assessed benchmark variants. We held the query VCF fixed and calculated four scores per class.

**Table 2. Components of the change.** We multiply each difference by 100 to report percentage points. The truth term includes changes in labels, representation and the number of assessed variants.

| Component | Difference in recall | Interpretation |
| --- | --- | --- |
| A · Restriction | R(old, I) − R(old, O) | Drop old-only regions |
| B · Truth | R(new, I) − R(old, I) | Change labels within shared regions |
| C · Expansion | R(new, N) − R(new, I) | Add new-only regions |

> **Total change** = R(new, N) − R(old, O) = A + B + C  
> **Net scope** = A + C  
> **Scope share** = |A + C| / (|A + C| + |B|)

The identity holds by cancellation. The implementation checks it to 10⁻¹². We count scope as dominant when |A + C| exceeds |B|. Opposing scope effects can cancel. A share of 90% describes relative magnitudes and need not equal 90% of the observed total. A zero denominator leaves the share undefined. Figures use unrounded values. Rounding table entries separately can affect the last digit.

### 2.4 Analysis plans

The initial DRAGEN comparisons were exploratory. Subsequent analyses used dated GitHub plans linked in Table 13. These document the order of recorded work without an external registry. The [second-caller plan](https://github.com/rishab2114/Biomed/commit/461ab1472ca5c6a1a6cd0752094048dda338921f) predicted scope dominance in both classes and a negative truth term. It required agreement within 0.2 points of Google’s published hap.py summary.

The [challenge plan](https://github.com/rishab2114/Biomed/commit/7c0c71c9e556c1f54700f00fa8284bc2318dc248) recorded the five rules in Table 3 before the [first partial results](https://github.com/rishab2114/Biomed/commit/c6b880dd969ce60900d0246c3cdef1a28705c5d6). We tested the SNV truth term with a one-sided exact rank-sum test at 0.05, comparing 12 Illumina-only with nine long-read-only submissions and excluding combined methods. Shared methods and inputs limit the interpretation of this test.

The [8 December read plan](https://github.com/rishab2114/Biomed/commit/22dff9a25afc602bfed685e78e88941fa0559cb5) preceded the new HG002 read-support results. An [earlier HG002 analysis](https://github.com/rishab2114/Biomed/tree/07ddf81fc4e73bd0f9e55eba917d89d2e60aaf46/research) had already used the same DRAGEN file for v4.2.1 and v5.0q. The timing claim concerns the new read analysis only.

<!-- page -->

## 3. Results

### 3.1 Scope dominated most comparisons

All planned challenge submissions were scored. Scope dominated both classes in the initial five pairs and in all eight HG004 pairs. In HG003, 27 of 28 challenge submissions met the rule for each class. Across the 41 primary pairs, median scope shares were 92.9% for SNVs and 94.4% for indels.

**Table 3. Five prespecified decisions.** Rules 1–3 concern HG003. Rule 2 compares only single-technology submissions. Rule 5 uses a separate release pair.

| Rule, fixed in advance | SNV | Indel | Outcome |
| --- | ---: | ---: | --- |
| 1. Scope outweighs truth in ≥ 90% (HG003, 28 submissions) | 27/28 | 27/28 | Passed |
| 2. SNV truth term lower for Illumina than for long reads (12 against 9) | p = 0.0007 | – | Passed |
| 3. Truth term negative in ≥ 90% (HG003, 28 submissions) | 17/28 | 18/28 | **Failed** |
| 4. Scope outweighs truth in ≥ 7 of 8 (HG004) | 8/8 | 8/8 | Passed |
| 5. Scope outweighs truth in ≥ 7 of 8 (HG002, v4.2.1 → v5.0q) | 8/8 | 8/8 | Passed |

**Table 4. Median changes on shared coordinates by technology in HG003.** Recall and precision changes are in percentage points. The last column uses the full decomposition.

| Reads | Submissions | SNV recall | SNV precision | Indel recall | SNV scope share |
| --- | ---: | ---: | ---: | ---: | ---: |
| Illumina | 12 | −0.092 | +0.008 | −0.029 | 85.8% |
| PacBio HiFi | 7 | +0.001 | +0.101 | +0.001 | 96.1% |
| Nanopore | 2 | +0.001 | +0.101 | +0.008 | 98.0% |
| Combined | 7 | +0.001 | +0.101 | +0.001 | 96.1% |

Across all 28, the median scope share was 92.1% (SNV) and 94.8% (indel). For H9OJ3 SNVs, two scope terms of +1.575 and −1.620 points almost cancel, leaving −0.044 against a truth term of −0.093. For 4HL0B indels the net scope term was +0.019 versus −0.026 for truth.

**Direction and dependence.** All 12 Illumina submissions had a negative truth term for both classes. The one-sided p-value was 0.000653. Excluding four inferred assignments gave p = 0.00276 in an exploratory analysis. Both calculations assume exchangeable submissions. Neither addresses shared reads or pipelines.

PacBio submissions TG5TE (−0.095) and KPXT2 (−0.064) had unusually negative SNV terms. The smallest absolute Illumina term was W607K (−0.025). For HG004, the median SNV truth term was −0.084 for the 3 Illumina submissions and +0.001 for the 2 nanopore ones.

<!-- page -->

### 3.2 Stable scores can hide opposing changes

**Table 5. DRAGEN recall changes from v3.3.2 to v4.2.1.** The headline is the difference between full-release scores. The three component columns are percentage points. Scope share uses the signed sum of restriction and expansion.

| Sample | Class | Headline | Restriction | Truth | Expansion | Scope share |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| HG002 | Indel | −0.064 | +0.078 | −0.009 | −0.134 | 86.3% |
| HG002 | SNV | −0.159 | +0.039 | −0.013 | −0.186 | 92.0% |
| HG003 | Indel | +0.017 | +0.130 | −0.006 | −0.106 | 80.2% |
| HG003 | SNV | −0.160 | +0.029 | −0.011 | −0.177 | 92.9% |
| HG005 | Indel | +0.003 | +0.152 | −0.006 | −0.144 | 59.3% |
| HG005 | SNV | −0.143 | +0.018 | −0.003 | −0.158 | 97.9% |
| HG007 | Indel | −0.094 | +0.109 | −0.013 | −0.190 | 86.7% |
| HG007 | SNV | −0.171 | +0.025 | −0.006 | −0.191 | 96.6% |

For HG005 indels, restricting the older benchmark to shared coordinates raised recall by 0.152 points. Expanding to the newer regions lowered it by 0.144 points. After the change in labels, the headline rose only 0.003 points. The similar pattern in HG003 shows how aggregate scores can conceal movement in both directions.

### 3.3 Changes on the same coordinates

DRAGEN recall fell on shared regions in all eight sample–class comparisons, by 0.003–0.013 points. False negatives rose in all eight. For example, HG003 SNVs went from 417 to 735. Shared-region precision increased in all eight. These observations share the same caller family and release pair.

### 3.4 Comparing two short-read callsets in HG003

**Table 6. Matched HG003 comparison.** Units and columns follow Table 5. The repeated DRAGEN rows provide a direct comparison and count only once in the primary total.

| Caller | Class | Headline | Restriction | Truth | Expansion | Scope share |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| DeepVariant | SNV | −0.555 | +0.031 | −0.088 | −0.498 | 84.1% |
| DeepVariant | Indel | −0.161 | +0.210 | −0.029 | −0.342 | 82.1% |
| DRAGEN | SNV | −0.160 | +0.029 | −0.011 | −0.177 | 92.9% |
| DRAGEN | Indel | +0.017 | +0.130 | −0.006 | −0.106 | 80.2% |

The same scoring procedure applied to DeepVariant yielded scope dominance and negative truth terms in both classes. The SNV truth term was about eight times as large in magnitude as DRAGEN’s. Training on related benchmark labels could influence agreement. The analysis did not independently establish the training data for each model.

The DeepVariant query had no reference mismatches among 7,368,854 autosomal records. The v4.2.1 RTG recall agreed with the [Google case-study summary](https://storage.googleapis.com/deepvariant/case-study-outputs/1.10.0/wgs/wgs_HG003.happy.summary.csv) within 0.0002 points for SNVs and 0.008 points for indels, satisfying the planned tolerance.

<!-- page -->

### 3.5 What changed in the HG003 records?

For both callers we repeated scoring with split output across two releases and two region sets. The eight runs agreed with ROC recall within 0.0002 points, below the 0.05-point stopping threshold. We classified each missed record by its counterpart in the other release. We compared position, alleles and unphased genotype first, then looked for another record starting within 10 bases of the record’s span.

**Table 7. Net change in false negatives on shared regions.** Each column subtracts the earlier release’s count from the later count. “Absent, net” subtracts misses on withdrawn variants from misses on newly asserted variants. Counts can exceed the net change when another category decreases.

| Caller | Class | FN change | Identical | Genotype differs | Allele or form | Absent, net |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| DeepVariant | SNV | +2,474 | 0 | +2 | +15 | +2,457 |
| DeepVariant | Indel | +121 | 0 | +1 | −1 | +121 |
| DRAGEN | SNV | +318 | 0 | −9 | +8 | +319 |
| DRAGEN | Indel | +24 | 0 | +1 | −2 | +25 |

Nearly all additional misses involved variants newly recorded in v4.2.1 within regions where v3.3.2 implied a reference genotype. In the paired record audit, no identical record switched between matched and missed under either caller. Changes in the number of benchmark records accounted for at most 0.8% of the truth term in these four comparisons.

**Sensitivity to representation.** A later [span-overlap audit](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/benchmarks/receipts/truth_mechanism_record_audit.json) looked for overlapping records, including upstream deletions. It reclassified one DeepVariant indel in both releases from absent to identical. Its anchor lay outside the shared BED. The net difference was unchanged. This sensitivity check covered the audited false negatives.

**Table 8. Paired block-bootstrap 95% intervals for HG003.** Values are percentage points. We resampled 1 Mb autosomal blocks 2,000 times with seed 20261208, using paired blocks across runs for each caller.

| Caller | Class | Truth term | Scope total |
| --- | --- | --- | --- |
| DeepVariant | SNV | −0.088 [−0.104, −0.074] | −0.467 [−0.532, −0.405] |
| DeepVariant | Indel | −0.029 [−0.035, −0.023] | −0.132 [−0.169, −0.095] |
| DRAGEN | SNV | −0.011 [−0.015, −0.008] | −0.148 [−0.190, −0.109] |
| DRAGEN | Indel | −0.006 [−0.009, −0.003] | +0.023 [+0.002, +0.044] |

All eight intervals shown exclude zero. These intervals describe genomic variability within HG003. Nearby blocks can be correlated, and the intervals do not capture variation between people or pipelines. The [complete interval results](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/benchmarks/aggregate/truth_mechanism.json) include the headline and both individual scope terms.

<!-- page -->

### 3.6 Support from long-read calls in HG003

A newly asserted variant had no older record within the specified window. Long-standing controls matched the older position, alleles and genotype. We used calls from Oxford Nanopore Technologies (ONT) and PacBio HiFi. The benchmark used HiFi as an input and ONT to help exclude regions. Training on related labels can also affect ONT calls.

**Table 9. Agreement with newly asserted and long-standing HG003 SNVs.** The first two rows describe the unweighted site sets. We reweighted all four control agreement rates to match the difficult-region mix of the new sites.

| SNVs | Newly asserted | Long-standing |
| --- | ---: | ---: |
| Sites | 2,850 | 2,807,479 |
| In low-mappability or segmental-duplication regions | 99.9% | 3.7% |
| ONT calls (model-dependent) | 98.2% | 99.9% (reweighted) |
| HiFi calls (shared platform) | 98.6% | 99.9% |
| Found by DRAGEN | 87.1% | 99.9% |
| Found by DeepVariant (short reads) | 12.4% | 99.3% |

The ONT SNV support ratio of 0.982 exceeded the planned 0.90 threshold. Of 160 new indels, 140 were in difficult regions. Among 158 evaluable indels the rates were ONT 93.7% against 98.5% for the control, DRAGEN 79.7% and DeepVariant 20.3%. The [64 flagged sites](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/benchmarks/receipts/orthogonal_support.json.gz) comprise 52 unmatched SNVs, 10 unmatched indels and 2 unevaluated indels. Failure to match alone cannot establish a benchmark error.

### 3.7 Direct read support in HG002 and HG003

We counted alternate-allele (ALT) observations in primary ONT R10.4.1 SUP alignments from the 2023.05 release. Minimum mapping and base qualities were 20 and 10. Sites needed depth ≥10. Support required ≥3 ALT reads at ≥20% allele fraction. Controls included 3,000 sampled long-standing SNVs per stratum.

**Table 10. ONT read support.** Rates use evaluable sites. Control rates account for the difficult-region mix. Both samples exceeded the planned support ratio.

| SNVs | HG002 | HG003 |
| --- | ---: | ---: |
| Newly asserted | 2,508 | 2,850 |
| In difficult regions | 99.8% | 99.9% |
| Not evaluable | 0.0% | 0.04% |
| ALT read support, newly asserted | 100.0% | 99.6% |
| ALT read support, control (reweighted) | 99.97% | 99.97% |
| Allele fraction fits the genotype, newly asserted (descriptive) | 2,507 / 2,507 | 2,837 / 2,849 |
| Ratio (threshold 0.9) | 1.000 | 0.997 |
| Found by DRAGEN, newly asserted | 82.0% | 87.1% |

All 2,508 HG002 sites and 2,839/2,849 evaluable HG003 sites met the read criterion. The HG002 allele-fraction check excluded one multiallelic site. Of 52 HG003 SNVs missed by the ONT caller, 41 had direct read support, 10 fell below threshold and one lacked depth. Nine of the 10 clustered within 3 kb on chromosome 10.

<!-- page -->

### 3.8 Genotype agreement and missing calls

We evaluated PacBio HiFi (Revio, primary) and Element AVITI (secondary) at the same sites. We used mapping quality ≥20, base quality ≥10 and a fixed 1% base-error probability. We compared ten diploid genotypes with equal priors. Calls required depth ≥10 and a lead of at least 20 Phred over the runner-up. We ignored phase.

Control agreement below 95% invalidated the comparison. Confirmation required ≥95% agreement and a shortfall of no more than three percentage points relative to control. Agreement below 90% failed confirmation. Other valid results were intermediate. More than 20% no-calls triggered a limited-result flag.

**Table 11. Agreement among called sites and missingness among all newly asserted sites.** Controls were reweighted by difficulty. Different technologies yielded different evaluable subsets.

| Same genotype | HG002 | HG003 |
| --- | ---: | ---: |
| HiFi, newly asserted | 2,506 / 2,507 | 2,835 / 2,837 |
| HiFi, control (reweighted) | 100.0% | 99.97% |
| Element, newly asserted | 114 / 1,999 (5.7%) | 142 / 2,368 (6.0%) |
| Element, control (reweighted) | 99.3% | 99.6% |
| HiFi no-calls | 1 / 2,508 (0.04%) | 13 / 2,850 (0.46%) |
| Element no-calls | 509 / 2,508 (20.3%) | 482 / 2,850 (16.9%) |

HiFi met the confirmation rule in both samples. Element did not meet it in either. **The HG002 Element result was limited** because 509/2,508 sites lacked a call. Agreement of 5.7% refers to the remaining 1,999. These HiFi data came from a newer instrument in a platform family that contributed to v4.2.1.

**Exploratory placement analysis.** In HG002, median Element depth was 29 at new sites versus 78 at controls. We sampled 300 sites per person where the Element genotype lacked the asserted ALT. A 151-base HiFi sequence carrying the ALT matched another location better at 289 and 296 of 300 sampled sites (difficult controls: 106 and 115 of 300), respectively for HG002 and HG003. One HG002 control lacked a usable HiFi sequence. This selected comparison suggests ambiguous placement. It cannot establish where individual Element reads aligned.

### 3.9 Assembly comparison in HG002

We compared both parental copies of T2T-HG002 v1.1 using the published alignment and a second minimap2 alignment with the asm5 preset (Li 2018). Each copy required exactly one covering alignment outside published problem regions. The same agreement and no-call thresholds applied.

**Table 12. Assembly genotype agreement.** Both alignments passed on different usable subsets of the same assembly.

| HG002 | Published alignment | minimap2 |
| --- | ---: | ---: |
| Same genotype, newly asserted | 2,486 / 2,487 | 2,447 / 2,447 |
| Same genotype, control (reweighted) | 99.90% | 100% |
| No-call, newly asserted | 0.8% | 2.4% |

<!-- page -->

### Comparison with published assembly evidence

The primary alignment left 21 no-calls, the second 61. No usable newly asserted site showed the reference base on both copies. HG002’s paternal copy carried the ALT at 1,427 of 2,764 (51.6%, 95% interval 43.4–59.6%) newly asserted heterozygous sites in HG003, the father. This descriptive transmission check is consistent with 50%.

Hansen et al. (2026) reported 219 differences in reliably comparable regions and 1,015 within segmental duplications. They attributed nearly all of the 219 to v4.2.1 errors. For the 1,015, their inspection of 20 randomly selected variants suggested that v4.2.1 should have excluded these regions. The newer benchmark therefore contains known errors.

Our exploratory comparison with their [Table S8](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/benchmarks/aggregate/hansen_table_s8.json) found that only 7 of the 1,015 lie on coordinates both releases assess, 31 of our 2,508 HG002 SNVs are within duplications and none of the 2,508 positions appears in that table. The spreadsheet’s duplication labels appear reversed relative to the GIAB v3.6 mask. All 1,015 rows marked NO intersected the mask and none of the 219 marked YES did. We used coordinates for this exploratory comparison.

The assembly incorporates HiFi and nanopore reads, with additional polishing using short reads, including Element. These platforms overlap with the supporting evidence. This comparison does not establish general accuracy in duplicated regions.

### 3.10 Separate checks against other benchmarks

For the eight HG002 challenge submissions scored from v4.2.1 to v5.0q, SNV recall fell by 0.36–1.37 points and indel recall by 3.2–15.0 points. Net scope accounted for 91–96% of the combined absolute movement for SNVs and at least 99.6% for indels. These eight pairs do not enter the primary 41.

In a separate DRAGEN comparison, the HG002 indel recall change was −3.296 points, with a scope share of 99.6% (SNV −0.431, 94.2%). The number of assessed indels increased by 58% (525,394 → 831,515). The difference in definition and denominator matters when comparing this number with all small variants reported by Olson et al. (2026).

**Absolute differences from published scores.** For the 28 HG003 submissions, we compared RTG recall on v4.2.1 with published hap.py recall on v4.2. The two sets of recall scores differ by a median of 0.006 (SNV) and 0.004 points (indel). The largest gaps are 0.024 and 0.46 points. For the eight HG004 submissions the respective median absolute gaps were 0.011 and 0.011 points. Both comparator and release differ, so this comparison cannot isolate either effect.

<!-- page -->

## 4. Discussion

### What changes when the regions stay fixed?

The distinction matters even when a benchmark’s overall score hardly changes. Removing difficult sites can improve a score while adding other difficult sites lowers it. Restricting comparisons to the shared regions removes those two scope effects but leaves the effect of revised labels. That effect depends on the callset and comparison rules.

In HG003, the 2,850 newly asserted SNVs made up about 0.10% of shared SNV truth. Missing most of them could therefore cost roughly a tenth of a percentage point of recall. A correct call at one of these positions could instead have counted as a false positive under the older benchmark. This pattern is consistent with the higher measured precision of several long-read submissions under v4.2.1.

Short-read performance varied substantially. DRAGEN recovered 87.1% of these SNVs and the short-read DeepVariant callset recovered 12.4%. That gap argues against treating read length as a sufficient explanation. Alignment, filtering, training data and caller design may all matter. This observational comparison cannot separate them.

### Limits of the evidence

The challenge submissions date from 2020 and share reads, callers and aligners. Eight IDs recur across samples. Only two nanopore submissions were available. HG002 was a training sample in the challenge and forms a family trio with HG003 and HG004. Only DRAGEN was evaluated on HG005 and HG007. No population-wide inference follows from these pass counts.

We examined the record-level mechanism in two HG003 callsets. Our read checks covered HG002 and HG003 SNVs, and assembly evidence concerned HG002. Neither resolves the mechanism for v5.0q, the 10 unsupported HG003 SNVs or the accuracy of every indel.

**Read-access failures.** We discarded an HG003 run that returned zero depth at 4,925 sites after a network failure. A second audit found missing reads from one file at 72 of 328 checked sites. Recounts tracked each file separately. The corrected records agreed with a samtools mpileup recount at all 639 audited sites. This check concerns the audited subset.

### Conclusion

Report the benchmark version and the regions assessed alongside each accuracy measure. When a release changes, report the old-region restriction, the label change on shared regions and the new-region expansion separately. That distinction helps readers identify changes in the test before attributing a score difference to a caller.

<!-- page -->

## Data and code availability

The [analysis snapshot](https://github.com/rishab2114/Biomed/tree/407e327bf1d48ae6ad838093661ea287bf6784d2) preserves the original scoring code, plans and saved results used here. It predates the correction to the challenge input check. The [revision history](https://github.com/rishab2114/Biomed/pull/1/commits) records subsequent changes. The original scores remain the basis for this draft.

**Table 13. Analysis files and timestamped plans.** Links identify the code for the reported results and the original plan commits. The initial comparisons were descriptive.

| Analysis | Code and evaluation | Plan |
| --- | --- | --- |
| Initial comparisons | [Replication](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/run_release_replication.py), [HG002](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/run_hg002_replication.py), [decomposition](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/evaluate_reference_version_uncertainty.py) | Exploratory |
| Second caller | [DeepVariant](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/run_second_caller.py) | [4 Dec](https://github.com/rishab2114/Biomed/commit/461ab1472ca5c6a1a6cd0752094048dda338921f) |
| Challenge extension | [Scoring and evaluation](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/run_many_callers.py) | [29 Dec](https://github.com/rishab2114/Biomed/commit/7c0c71c9e556c1f54700f00fa8284bc2318dc248) |
| Mechanism | [Scoring](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/run_truth_mechanism.py), [evaluation](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/evaluate_truth_mechanism.py), [audit](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/audit_truth_mechanism.py) | [8 Dec](https://github.com/rishab2114/Biomed/commit/eadb41d208f1414eb5b8267c8ba3bb5fe6f1ef8c) |
| Long-read calls | [Scoring](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/run_orthogonal_support.py), [evaluation](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/evaluate_orthogonal_support.py) | [8 Dec](https://github.com/rishab2114/Biomed/commit/a4b5dedf07a150d1f2fa0082484b0bdb5c8914ae) |
| ONT reads | [Counting](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/run_read_support.py), [evaluation](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/evaluate_read_support.py) | [8 Dec](https://github.com/rishab2114/Biomed/commit/22dff9a25afc602bfed685e78e88941fa0559cb5) |
| Genotypes | [Recount and evaluation](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/run_genotype_recount.py) | [29 Dec](https://github.com/rishab2114/Biomed/commit/2065e1e60bf2cfc6d4d87098a45df401bd20ea08) |
| Assembly | [Comparison](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/run_assembly_check.py), [exploratory Table S8 check](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/check_hansen_table_s8.py) | [29 Dec](https://github.com/rishab2114/Biomed/commit/aae929a6264fd521c7ee4d44d1655df3bdfff343) |

**Sources.** The [DRAGEN deposit](https://doi.org/10.5281/zenodo.8350256), [three-sample manifest](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/replication_manifest.json), [HG002 manifest](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/replication_manifest_hg002.json), [v5.0q manifest](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/hg002_release_manifest.json) and [DeepVariant manifest](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/replication_manifest_deepvariant.json) identify the initial callsets, reference, stratification and release files. The [NIST dataset](https://doi.org/10.18434/mds2-2336), [challenge records](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/benchmarks/receipts/many_callers.json) and [published scores](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/many_callers_published_recall.csv) identify submissions by ID, sample, round and file hashes. Rounds A, B and C map to HG003, HG004 and HG002, respectively.

The [saved records](https://github.com/rishab2114/Biomed/tree/407e327bf1d48ae6ad838093661ea287bf6784d2/benchmarks/receipts) include read_support, genotype_recount and assembly_check files. Streamed read provenance includes URLs, file sizes, object identifiers and index checksums. Index checksums cover the indexes alone. The assembly record identifies T2T-HG002 v1.1, alignment resources and issue regions.

### Declarations

**Ethics and interests.** The study used publicly released reference-sample data. No new samples were collected. The author declares no funding or competing interests. Code is licensed under Apache 2.0 and text and results under CC BY 4.0. Third-party terms apply to source data.

**AI assistance.** Claude Code (Anthropic) assisted with code, analyses, literature searches and drafting. The project’s commit records identify Claude Opus 5.5, Sonnet 5.5 and Opus 5.6 at different stages. OpenAI Codex assisted with the audit, calculations from stored results, revisions and software tests. The author is responsible for interpretation and the manuscript.

<!-- page -->

## References

Behera S, et al. Comprehensive genome analysis and variant detection at scale using DRAGEN. *Nat Biotechnol* 43, 1177–1191 (2025, online 2024). [10.1038/s41587-024-02382-1](https://doi.org/10.1038/s41587-024-02382-1)

Cleary JG, et al. Comparing variant call files for performance benchmarking of next-generation sequencing variant calling pipelines. *bioRxiv* (2015). [10.1101/023754](https://doi.org/10.1101/023754)

Dong L, Zheng Y. Challenge and progress in biometrology to improve the reliability of multi-omics in life science. Bureau International des Poids et Mesures (2025). [10.59161/nfzk1459](https://doi.org/10.59161/nfzk1459)

Dwarshuis NJ, et al. The GIAB genomic stratifications resource for human reference genomes. *Nat Commun* 15, 9029 (2024). [10.1038/s41467-024-53260-y](https://doi.org/10.1038/s41467-024-53260-y)

Hansen NF, Dwarshuis N, Ji HJ, et al. A complete diploid human genome benchmark for personalized genomics. *Cell* 189(16), 4857–4875.e31 (2026). [10.1016/j.cell.2026.06.016](https://doi.org/10.1016/j.cell.2026.06.016)

Hasan MM. Prospectively frozen external benchmarking reveals benchmark-context dependence in somatic variant calling. *Research Square* preprint (2026). [10.21203/rs.3.rs-11210923/v1](https://doi.org/10.21203/rs.3.rs-11210923/v1)

Krusche P, et al. Best practices for benchmarking germline small-variant calls in human genomes. *Nat Biotechnol* 37, 555–560 (2019). [10.1038/s41587-019-0054-x](https://doi.org/10.1038/s41587-019-0054-x). Author Correction, 37, 567 (2019). [10.1038/s41587-019-0108-0](https://doi.org/10.1038/s41587-019-0108-0)

Li H. Minimap2: pairwise alignment for nucleotide sequences. *Bioinformatics* 34(18), 3094–3100 (2018). [10.1093/bioinformatics/bty191](https://doi.org/10.1093/bioinformatics/bty191)

Lin G. From reference materials to examination results: a specification-anchored framework for version-defined qualitative properties. *Research Square* preprint (2026). [10.21203/rs.3.rs-10833905/v1](https://doi.org/10.21203/rs.3.rs-10833905/v1)

Mari L, Narduzzi C, Nordin G, Trapmann S. Foundations of uncertainty in evaluation of nominal properties. *Measurement* 152, 107397 (2020). [10.1016/j.measurement.2019.107397](https://doi.org/10.1016/j.measurement.2019.107397)

Nordin G, et al. Vocabulary on nominal property, examination, and related concepts for clinical laboratory sciences (IFCC-IUPAC Recommendations 2017). *Pure Appl Chem* 90(5), 913–935 (2018). [10.1515/pac-2011-0613](https://doi.org/10.1515/pac-2011-0613)

Olson ND. precisionFDA Truth Challenge V2: Calling variants from short- and long-reads in difficult-to-map regions. National Institute of Standards and Technology, dataset (2020). [10.18434/mds2-2336](https://doi.org/10.18434/mds2-2336)

Olson ND, et al. PrecisionFDA Truth Challenge V2: calling variants from short and long reads in difficult-to-map regions. *Cell Genomics* 2, 100129 (2022). [10.1016/j.xgen.2022.100129](https://doi.org/10.1016/j.xgen.2022.100129)

Olson ND, Dwarshuis N, Hansen NF, et al. The Genome In A Bottle HG002 assembly-based variant benchmark set enables comprehensive benchmarking of small and structural variants. *bioRxiv* preprint (2026). [10.64898/2026.09.23.752440](https://doi.org/10.64898/2026.09.23.752440) · [Preprint v1](https://www.biorxiv.org/content/10.64898/2026.09.23.752440v1)

Poplin R, et al. A universal SNP and small-indel variant caller using deep neural networks. *Nat Biotechnol* 36, 983–987 (2018). [10.1038/nbt.4235](https://doi.org/10.1038/nbt.4235)

Wagner J, et al. Benchmarking challenging small variants with linked and long reads. *Cell Genomics* 2, 100128 (2022). [10.1016/j.xgen.2022.100128](https://doi.org/10.1016/j.xgen.2022.100128)

Zook JM, et al. An open resource for accurately benchmarking small variant and reference calls. *Nat Biotechnol* 37, 561–566 (2019). [10.1038/s41587-019-0074-6](https://doi.org/10.1038/s41587-019-0074-6)
