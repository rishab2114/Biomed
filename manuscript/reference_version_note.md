# Most of the change in variant-calling recall between GIAB v3.3.2 and v4.2.1 is a change in what is scored: a scope–truth decomposition of 41 callsets

**Draft, not submitted.** Revised 29 December 2026.

**Author:** Mishra Rishab (family name Mishra; GitHub: rishab2114), sole author. Independent researcher.
**Funding:** this work received no funding. **Competing interests:** the author declares none.
**License:** this text is CC BY 4.0; the code is Apache-2.0.

## Abstract

**Background.** Germline variant callers are scored against Genome in a Bottle (GIAB) benchmarks. A new benchmark release changes both the regions assessed (*scope*) and the variants asserted within them (*truth*), and reported accuracy changes mix the two.

**Methods.** We held the callset, reference, comparator and scoring policy fixed and changed only the release, v3.3.2 to v4.2.1. The change in recall then splits exactly into scope terms and a truth term measured on the coordinates both releases assess. We applied this to five callsets from two caller families, and then, under rules committed beforehand, to 28 precisionFDA Truth Challenge V2 submissions for HG003 and 8 for HG004, covering short, long and combined reads. We checked the newly asserted SNVs in HG002 and HG003 against long and short reads, and those in HG002 against its complete assembly.

**Results.** Scope outweighed truth in 40 of 41 callsets for SNVs and 40 of 41 for indels. The preregistered prediction that newer truth would lower recall in at least 90% of submissions **failed**: it did so in 17 of 28 for SNVs. The effect depended on the technology. The median SNV truth term was −0.092 points for Illumina submissions and +0.001 for PacBio and for nanopore submissions (short against long reads, one-sided exact rank-sum p = 0.0007). On HG003 the truth term came almost entirely from variants that v4.2.1 asserts where v3.3.2 asserted the reference genotype. Nanopore reads carried the asserted allele at over 99% of these SNVs, HiFi reads gave the asserted genotype at over 99.9%, and the HG002 assembly at 2,486 of 2,487 usable sites; Element short reads agreed at about 6%. HiFi was an input to v4.2.1 and the assembly was built mainly from long reads, so these checks are not fully independent.

**Conclusion.** A recall change between these releases is mostly a statement about the benchmark. What remains is small, but it is not neutral: it lowers recall mainly for short-read callsets, because the older release asserted the reference genotype at sites that most short-read pipelines miss. Cross-release comparisons should report the scope and truth terms separately.

## 1. Introduction

GIAB benchmark sets are the reference standard for germline small-variant accuracy. Each release extends the assessable genome and corrects earlier truth records.

- **v3.3.2** (Zook et al. 2019) excluded most difficult regions.
- **v4.2.1** (Wagner et al. 2022) used linked and long reads to add segmental duplications and other difficult regions.
- **v5.0q** (Olson et al. 2026) is built from the complete HG002 assembly and exists for HG002 only. GIAB now lists v4.2.1 as deprecated for HG002 in its favour, although the README distributed with the files still calls them draft sets. v4.2.1 remains the current release for the other six GIAB samples. We study v3.3.2 → v4.2.1 because it is available for several samples. v5.0q is examined separately, for HG002 only, in §3.1 and §3.10.

**What is already reported.** That scores fall when a benchmark grows into harder regions is not new.

- **Wagner et al. 2022** state that v4.2.1 covers 6% more of the autosomal assembled bases, mostly in segmental duplications and low-mappability regions, adds more than 300,000 SNVs and 50,000 indels, and corrects or excludes errors in v3.3.2.
  - For a short-read GATK-BWA callset on HG002 they report 16,615 missed SNVs against v4.2.1 and 1,960 against v3.3.2. Of these, 15,220 and 1,381 lie in low-mappability and segmental-duplication regions. They do not split out truth changes in shared regions.
  - **Their Table S8 is the closest precedent for the decomposition.** It scores one nanopore callset per sample against v3.3.2 on all v3.3.2 regions, on the regions shared with v4.2, and on the dropped regions. For HG002 SNVs, recall is 0.99575, 0.99674 and 0.95214. That is our first term, already published for one callset. The table does not score v4.2 truth on the shared regions, so it cannot separate revised truth from added scope.
  - They curated disputed calls by hand: 433 of 452 sampled false positives and false negatives inside v3.3.2 regions were judged correct in the new benchmark (Table S12).
- **Olson et al. 2022** (precisionFDA Truth Challenge V2) re-scored the 2016 challenge winners against v4.2 and v3.2. SNV error rates rose by up to 10-fold, which they attribute to wider coverage (92% against 85% for HG002 on GRCh38) and harder regions. They do not separate scope from truth changes in shared regions.
- **Hansen et al. 2026 is the closest precedent for our assembly check (§3.9).** They describe the complete HG002 assembly and compare it with v4.2.1. In regions reliably covered by both, 219 differences remain outside segmental duplications, nearly all attributed to v4.2.1 errors. Within segmental duplications 1,015 differences remain, and 20 inspected examples suggested regions that v4.2.1 should have excluded. They do not report the variants newly asserted since v3.3.2 separately.
- **Olson et al. 2026** present v5.0q. It adds 197 Mb of benchmark regions and 17.8% more small variants than v4.2.1 on GRCh38, and some regions of v4.2.1 are dropped. They validate it by curating discrepancies with five small-variant callsets. The main text compares the size and coverage of the two releases. It does not score one callset against both, separate changed truth from changed regions, or discuss v3.3.2.
- **Krusche et al. 2019** (GA4GH best practices) predates v4.2 and does not compare releases.

In the sources we searched (28–29 December 2026) we did not find the complete three-term split, a paired record-level audit of the shared-coordinate truth term, or a check of the variants newly asserted within shared coordinates. We read the supplements of Wagner et al., Olson et al. 2022 and Hansen et al., but could not obtain those of Krusche et al. or Olson et al. 2026. A narrower search could still miss a closer precedent.

Benchmarking practice is codified by the GA4GH Benchmarking Team (Krusche et al. 2019) and implemented in comparators such as RTG vcfeval (Cleary et al. 2015) and hap.py. Callers are routinely compared across releases, and precisionFDA Truth Challenge V2 results (Olson et al. 2022) were first scored against v4.2, a release that has since been revised.

From a metrology view, a variant benchmark is a reference for a *nominal* property. The uncertainty of such a reference is the subject of IFCC–IUPAC terminology (Nordin et al. 2018) and of work on uncertainty for nominal properties (Mari et al. 2020; Dong and Zheng 2025).

Lin (2026) argues that a molecular examination's performance claim must carry a joint version vector, including reference data, with the denominator defined at the result layer. Hasan (2026) reports benchmark-context dependence for somatic calling.

In that search we found no study that measures, for germline benchmarks across releases and samples, how much of an apparent accuracy change comes from scope and how much from truth. This note provides that measurement. It is a short empirical complement to existing frameworks, not a new framework.

## 2. Methods

### 2.1 Inputs

All inputs are public and pinned by SHA-256 before scoring. Publisher MD5 checksums were matched where available.

| Sample | Callset | Old → new release |
| --- | --- | --- |
| HG002, HG003, HG005, HG007 | DRAGEN 4.2.4, 35×, public deposit (Zenodo 8350256; Behera et al. 2024), hard-filtered | v3.3.2 → v4.2.1 |
| HG003 | DeepVariant 1.10.0 WGS model, 35× NovaSeq PCR-free, Google case-study output (Poplin et al. 2018) | v3.3.2 → v4.2.1 |
| HG003 | 28 precisionFDA Truth Challenge V2 submissions (Olson 2020): 12 Illumina, 7 PacBio HiFi, 2 nanopore, 7 combined | v3.3.2 → v4.2.1 |
| HG004 | 8 of the same submissions | v3.3.2 → v4.2.1 |
| HG002 | The same 8 submissions | v4.2.1 → v5.0q |

- **Reference:** the GRCh38 no-alt analysis set.
- **Difficult regions:** GIAB v3.6 stratifications (Dwarshuis et al. 2024).
- **Selection of submissions:** the first listed submission of each team for each technology, fixed before scoring. Submissions without a methods entry were left out, and so was one whose read type is not stated. Four others (TZMTX, ISKOS, KFA0T, PGXA4) do not state it either; we classed them as Illumina from their aligner and caller. The 8 for HG004 and HG002 were also fixed in advance.
- **Integrity checks:**
  - sample labels against VCF headers;
  - autosomal contig lengths;
  - every REF allele against the common FASTA. Mismatches were allowed only outside the assessed BED, and were counted.

### 2.2 Scoring

- RTG Tools 3.12.1 `vcfeval` with genotype matching, `--ref-overlap` and QUAL ordering.
- RTG SNP and indel subsets; autosomes only; final ROC row.
- Each run is bounded by one BED: either the release's own BED (*all*), or the intersection of both releases' BEDs (*shared*).

### 2.3 Decomposition

Let R(t, s) be recall for truth release t on scope s, with o and n for the old and new release. Then

> R(n, Sₙ) − R(o, Sₒ) = [R(o, S∩) − R(o, Sₒ)] + [R(n, S∩) − R(o, S∩)] + [R(n, Sₙ) − R(n, S∩)]

- The first and third terms are the **scope** effect.
- The middle term is the **truth** effect: the only term with coordinates held fixed.

The identity is exact. The code checks it to 10⁻¹².

### 2.4 Preregistration

"Preregistered" here means that the plan and decision rule were committed to the project's public version-control history before the outcome was computed. No external registry was used. The DRAGEN decomposition (§3.1–3.3) was not preregistered.

The second-caller analysis was preregistered and committed before scoring:

- **Primary prediction:** scope dominates for both classes.
- **Secondary:** the truth term is negative.
- **Sanity check:** RTG recall against v4.2.1 is within 0.2 points of Google's published hap.py summary.

The 28-callset extension (§3.10) was committed with five decision rules before any submission was scored, and with the instruction to narrow the title and claims if a rule failed.

For the second caller, a known confound was stated in advance. DeepVariant's models are trained against v4.2.1 truth on other samples, which may favour v4.2.1.

### 2.5 Mechanism and intervals (HG003)

The rules were committed before any per-record output was produced.

- **Runs.** RTG was rerun with `--output-mode split` (8 runs: 2 callers × 2 releases × 2 scopes).
- **Stop rule.** Per-record recall had to match the ROC recall within 0.05 points.
- **Mechanism classes.** Each false-negative truth record on the shared coordinates was compared with the other release's truth on the same coordinates:
  - *identical:* same position, alleles and genotype;
  - *genotype differs;*
  - *allele or representation differs:* another record starting within 10 bp;
  - *absent:* no record within 10 bp.
- **Intervals.** 95% intervals come from 2,000 bootstrap resamples of 1 Mb autosomal blocks, using the same blocks for all runs of a caller.

## 3. Results

### 3.1 Scope dominates

Recall change in percentage points, DRAGEN:

| Sample | Class | Headline | Old-scope restriction | Truth (shared) | New-scope expansion | Scope share |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| HG002 | Indel | −0.064 | +0.078 | −0.009 | −0.134 | 86.3% |
| HG002 | SNV | −0.159 | +0.039 | −0.013 | −0.186 | 92.0% |
| HG003 | Indel | +0.017 | +0.130 | −0.006 | −0.106 | 80.2% |
| HG003 | SNV | −0.160 | +0.029 | −0.011 | −0.177 | 92.9% |
| HG005 | Indel | +0.003 | +0.152 | −0.006 | −0.144 | 59.3% |
| HG005 | SNV | −0.143 | +0.018 | −0.003 | −0.158 | 97.9% |
| HG007 | Indel | −0.094 | +0.109 | −0.013 | −0.190 | 86.7% |
| HG007 | SNV | −0.171 | +0.025 | −0.006 | −0.191 | 96.6% |

The scope share is |scope| / (|scope| + |truth|), where scope = old-scope restriction + new-scope expansion, netted (signed sum) before the absolute value is taken.

- **v5.0q, HG002 only (kept out of every v3.3.2 → v4.2.1 range and count).** Scored v4.2.1 → v5.0q, the HG002 indel recall change was −3.296 points, 99.6% of it scope (SNV −0.431, 94.2%). v5.0q has 58% more truth indels under our scoring (525,394 → 831,515), and recall in the added regions is about 91%. The benchmark files we scored are identical to those in the GIAB release directory on 29 December 2026.

### 3.2 Stable headlines can hide movement

For HG003 and HG005 indels the headline changed by +0.017 and +0.003 points. Underneath:

- restricting to shared coordinates raised recall by 0.13–0.15 points;
- the new scope lowered it by 0.11–0.14 points.

A stable headline is not evidence that the benchmark change did not matter.

### 3.3 The truth term

- **DRAGEN.** On identical coordinates, the newer release lowered recall in 8 of 8 cases, by 0.003–0.013 points. False negatives on shared coordinates rose in all 8; for example, HG003 SNVs went from 417 to 735.
- **Independence.** The cases share one release pair and one caller family, so they are not independent. We do not report a p-value as confirmatory.
- **Precision.** The truth term for precision was small and positive throughout.
- **Scope of this finding.** DRAGEN here uses short reads. §3.10 shows that the direction does not hold for long reads.

### 3.4 Second caller (DeepVariant, HG003)

This analysis was preregistered and scored once. It used the same truth files, comparator, runner and decomposition code; only the callset changed.

| Caller | Class | Headline | Old-scope restriction | Truth (shared) | New-scope expansion | Scope share |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| DeepVariant | SNV | −0.555 | +0.031 | −0.088 | −0.498 | 84.1% |
| DeepVariant | Indel | −0.161 | +0.210 | −0.029 | −0.342 | 82.1% |
| DRAGEN | SNV | −0.160 | +0.029 | −0.011 | −0.177 | 92.9% |
| DRAGEN | Indel | +0.017 | +0.130 | −0.006 | −0.106 | 80.2% |

- **Primary prediction (scope dominates): passed** for both classes.
- **Secondary (negative truth term): also held**, although the preregistered training confound pointed the other way. The term was 5–8 times larger than DRAGEN's on the same sample.
- **Sanity check: passed.** RTG recall against v4.2.1 matched Google's published hap.py summary within 0.0002 points for SNVs and 0.008 points for indels.
- **Integrity:** zero REF mismatches in 7.37 million autosomal query records.

### 3.5 What the truth term is made of (HG003)

Change in shared-coordinate false negatives, v3.3.2 → v4.2.1, by mechanism:

| Caller | Class | FN change | Identical | Genotype differs | Allele/representation | Absent in v3.3.2 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| DeepVariant | SNV | +2,474 | 0 | +2 | +15 | +2,457 |
| DeepVariant | Indel | +121 | 0 | +1 | −1 | +121 |
| DRAGEN | SNV | +318 | 0 | −9 | +8 | +319 |
| DRAGEN | Indel | +24 | 0 | +1 | −2 | +25 |

- **Newly asserted variants.** Almost all of the truth term comes from variants that v4.2.1 asserts inside coordinates v3.3.2 also called confident, with no v3.3.2 record nearby. So v3.3.2 asserted the reference genotype there.
- **Representation.** Representation changes are negligible: at most 15 records against thousands. A record-level audit (9 Dec, not preregistered) reclassified every false negative by span overlap instead of start-within-10-bp. One record changed class: a DeepVariant indel (chr17:14756245 CT>C), a false negative in both releases, moved from "absent in the other release" to "identical" in both (its counterpart starts outside the shared BED). Nothing else changed for either caller, and the net change in the absent difference is zero.
- **Matching context.** Paired record by record, every truth record identical in both releases had the same outcome under both: zero TP→FN and zero FN→TP transitions, for both callers and both classes (2.8 million SNV and 0.4 million indel records each). Equal counts alone would not have shown this.
- **Numerator, not denominator.** The truth term is a recall change, so it also moves with the number of truth records. Splitting it exactly, the denominator part is at most 0.8% of the term (+0.00001 to +0.00008 points). So the false-negative attribution carries over to recall.
- **Stop rule.** Per-record and ROC recalls agreed within 0.0002 points.

Block-bootstrap 95% intervals, in points:

| Caller | Class | Truth term | Scope total |
| --- | --- | --- | --- |
| DeepVariant | SNV | −0.088 [−0.104, −0.074] | −0.467 [−0.532, −0.405] |
| DeepVariant | Indel | −0.029 [−0.035, −0.023] | −0.132 [−0.169, −0.095] |
| DRAGEN | SNV | −0.011 [−0.015, −0.008] | −0.148 [−0.190, −0.109] |
| DRAGEN | Indel | −0.006 [−0.009, −0.003] | +0.023 [+0.002, +0.044] |

No interval includes zero, and the two callers' SNV truth-term intervals do not overlap.

### 3.6 Are the newly asserted variants real? (HG003, preregistered)

**Design.** The plan was committed before the data were downloaded.

- **Independent evidence:** DeepVariant 1.10.0 calls from ONT R10.4 reads. The v4.2.1 README lists ONT only for excluding regions, not as a variant-calling input.
- **Not independent:** PacBio HiFi calls, which are a v4.2.1 input. They are shown for comparison only.
- **Sites:** each v4.2.1 record on the shared coordinates was labelled *newly asserted* (no v3.3.2 record within 10 bp) or *long-standing* (identical v3.3.2 record).
- **Stop rule:** the analysis was required to reproduce the §3.5 counts. It did, except for two deletions whose anchor base lies 1 bp outside the shared BED; these were explained before results were read.
- **Decision rule, fixed in advance:** the newly asserted SNVs count as real if their ONT support is at least 0.9 times that of long-standing SNVs, reweighted to the same difficult-region mix.

| SNVs | Newly asserted | Long-standing |
| --- | ---: | ---: |
| Sites | 2,850 | 2,807,479 |
| In low-mappability or segmental-duplication regions | 99.9% | 3.7% |
| Supported by ONT (independent) | 98.2% | 99.9% (reweighted) |
| Supported by HiFi (not independent) | 98.6% | 99.9% |
| Found by DRAGEN | 87.1% | 99.9% |
| Found by DeepVariant (short reads) | 12.4% | 99.3% |

- **SNV decision.** The ratio is 0.982, so the newly asserted SNVs are confirmed.
- **Indels** (descriptive only, because ONT is weaker in homopolymers):
  - 160 sites, 87.5% of them in difficult regions.
  - Support: ONT 93.7% against 98.5% for the control; DRAGEN 79.7%; DeepVariant 20.3%.
- **For GIAB.** The 64 newly asserted sites without ONT support are listed in the receipt as candidate v4.2.1 errors.

### 3.7 Model-free replication on HG002 and HG003 (preregistered)

**Why.** DeepVariant's ONT model is trained on GIAB-era truth, and most ONT callers are trained on HG002 against v4.2.1 labels. So this check counts reads instead of using calls.

**Design.** The plan was committed before any HG002 data were inspected.
- **Reads:** ONT R10.4.1 SUP pass CRAMs from the GIAB 2023.05 open-data release.
- **Filters:** primary alignments, MAPQ ≥ 20, base quality ≥ 10.
- **Support:** a site is evaluable at depth ≥ 10, and supported with ≥ 3 ALT reads making up ≥ 20% of the depth.
- **Control:** 3,000 seeded long-standing SNVs in each stratum, reweighted to the newly asserted mix.
- **Decision rule:** the same as §3.6. HG002 is also scored v3.3.2 → v4.2.1 with DRAGEN.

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

- **Decision.** Reading A for both samples; neither is limited by depth.
- **Agreement with §3.6.** On HG003, all 10 SNVs without read support were also unsupported by DeepVariant ONT; 9 lie in one 3-kb cluster on chr10. 41 of the 52 DeepVariant-unsupported SNVs do have read support.
- **Allele fractions** (descriptive). Newly asserted heterozygous sites have a median ALT fraction of 0.50 on HG002 and 0.49 on HG003, the same as the control. Paralogous mis-mapping would usually pull them lower.
- **HG002 decomposition (DRAGEN, v3.3.2 → v4.2.1).** Scope accounts for 92% (SNV) and 86% (indel) of the movement. The SNV truth term is −0.013 points, close to HG003's −0.011.
- **Process faults, disclosed.** A network fault in a first HG003 run silently returned zero depth at 4,925 sites; that run was discarded. A separate audit then found that reopened handles could still drop one CRAM's reads (72 of 328 audited HG003 sites, all biased against support). Counts are now kept and verified per CRAM. The final receipts match a `samtools mpileup` recount exactly at all 639 audited sites, and 0.0% of control SNVs outside difficult regions are not evaluable.

### 3.8 Genotype-aware recount with HiFi and short reads (preregistered)

**Design.** Same sites as §3.7. The most likely of the 10 diploid genotypes was called from raw base counts (depth ≥ 10, lead ≥ 20 Phred) and compared with the asserted one. PacBio HiFi (Revio) was fixed in advance as primary and Element AVITI short reads as secondary.

| Same genotype | HG002 | HG003 |
| --- | ---: | ---: |
| HiFi, newly asserted | 2,506 / 2,507 | 2,835 / 2,837 |
| HiFi, control (reweighted) | 100.0% | 99.97% |
| Element, newly asserted | 114 / 1,999 (5.7%) | 142 / 2,368 (6.0%) |
| Element, control (reweighted) | 99.3% | 99.6% |

- **Decision.** Confirmed with HiFi in both samples; not confirmed with Element in either.
- **Independence.** HiFi was used to build v4.2.1, so this is new data from the same platform family, not independent confirmation.
- **Why Element disagrees** (exploratory). Element depth at these sites is less than half that at control sites (29 against 78 for HG002), while HiFi depth is normal. The 151 bases around the variant, taken from a HiFi read, match another GRCh38 location better than their own at 289 and 296 of 300 sampled sites (difficult controls: 106 and 115 of 300). Short reads carrying the variant are therefore expected to be placed at the other copy.
- **What this leaves open.** The same similarity means a mapping error shared by long reads cannot be excluded from read counts alone. §3.9 tests this.

### 3.9 The complete HG002 assembly (preregistered)

**Design.** At each §3.7 HG002 site, the maternal and paternal bases of T2T-HG002 v1.1 (Hansen et al. 2026) were read through the alignment published with the assembly (primary) and through our own minimap2 `asm5` alignment (Li 2018). Sites not covered exactly once on both copies, or inside the assembly's published problem regions, are no-calls. Thresholds are those of §3.8.

| HG002 | Published alignment | minimap2 |
| --- | ---: | ---: |
| Same genotype, newly asserted | 2,486 / 2,487 | 2,447 / 2,447 |
| Same genotype, control (reweighted) | 99.90% | 100% |
| No-call, newly asserted | 0.8% | 2.4% |

- **Decision.** Confirmed with both alignments. No usable site shows the reference base on both copies.
- **HG003** (descriptive). HG002's paternal copy carries the ALT allele at 1,427 of 2,764 (51.6%, 95% interval 43.4–59.6%) of the father's newly asserted heterozygous SNVs, against the 50% expected if they are real.
- **Agreement with Hansen et al. 2026.** They found 1,015 differences between this assembly and v4.2.1 within segmental duplications. That count covers all v4.2.1 regions, including those v3.3.2 did not assess. Ours covers only SNVs newly asserted on shared coordinates, so the two results do not conflict, and ours does not show that v4.2.1 is correct in segmental duplications generally. Their Table S8 confirms this (exploratory): only 7 of the 1,015 lie on coordinates both releases assess, 31 of our 2,508 HG002 SNVs lie in segmental duplications, and none of the 2,508 is on their list. (The table's segmental-duplication column appears to be inverted: all 1,015 rows marked "NO" lie inside GIAB's segmental-duplication regions, and none of the 219 marked "YES" does. We follow their main text.)
- **Independence.** The assembly does not depend on placing individual reads on GRCh38. It was built from HiFi and ultra-long nanopore reads, then corrected using HiFi, nanopore and short reads (including Element), partly with DeepVariant, DeepTrio and DeepPolisher (Hansen et al. 2026). DeepVariant models are trained on GIAB truth. We found no statement that v4.2.1 was used to correct the assembly; it was used for comparison. v5.0q is derived from the same assembly.

### 3.10 Twenty-eight submissions, another person and v5.0q (preregistered)

**Design.** §3.1–3.4 rest on two short-read caller families. We therefore repeated the split on precisionFDA Truth Challenge V2 submissions, unchanged as submitted. All planned submissions were scored and none was excluded. One without usable QUAL values was given a constant QUAL, which cannot change which calls match.

| Rule, fixed in advance | SNV | Indel | Outcome |
| --- | ---: | ---: | --- |
| 1. Scope outweighs truth in ≥ 90% (HG003, 28 submissions) | 27/28 | 27/28 | Passed |
| 2. SNV truth term lower for Illumina than for long reads (12 against 9) | p = 0.0007 | – | Passed |
| 3. Truth term negative in ≥ 90% (HG003, 28 submissions) | 17/28 | 18/28 | **Failed** |
| 4. Scope outweighs truth in ≥ 7 of 8 (HG004) | 8/8 | 8/8 | Passed |
| 5. Scope outweighs truth in ≥ 7 of 8 (HG002, v4.2.1 → v5.0q) | 8/8 | 8/8 | Passed |

Medians for HG003, v3.3.2 → v4.2.1, in points:

| Reads | Submissions | SNV recall, truth term | SNV precision, truth term | Indel recall, truth term | SNV scope share |
| --- | ---: | ---: | ---: | ---: | ---: |
| Illumina | 12 | −0.092 | +0.008 | −0.029 | 85.8% |
| PacBio HiFi | 7 | +0.001 | +0.101 | +0.001 | 96.1% |
| Nanopore | 2 | +0.001 | +0.101 | +0.008 | 98.0% |
| Combined | 7 | +0.001 | +0.101 | +0.001 | 96.1% |

- **Scope.** Across all 28, the median scope share was 92.1% (SNV) and 94.8% (indel). The two exceptions are different submissions. For H9OJ3 SNVs, two scope terms of +1.575 and −1.620 points almost cancel, leaving −0.044 against a truth term of −0.093. For 4HL0B indels, all net effects are below 0.03 points.
- **Direction.** Rule 3 failed, so the statement that newer truth lowers recall is limited to short-read callsets. All 12 Illumina submissions had a negative truth term for both classes. Leaving out the four whose read type we inferred gives p = 0.003 for rule 2 (exploratory).
- **Why the two technologies differ.** This fits §3.5–3.8. The 2,850 newly asserted SNVs are about 0.10% of the shared SNV truth. A callset that misses them loses about that much recall under v4.2.1. A callset that finds them was charged false positives by v3.3.2, and gains about that much precision. Illumina submissions show the first pattern and most long-read submissions the second.
- **Exceptions within a technology** (exploratory). The PacBio submission TG5TE behaves like short reads (−0.095); it was aligned with BWA. The PacBio submission KPXT2 (−0.064) is unexplained. The mildest Illumina value (−0.025) is DRAGEN's alt-aware mode for difficult regions.
- **HG004.** The pattern repeats: the median SNV truth term was −0.084 for the 3 Illumina submissions and +0.001 for the 2 nanopore ones.
- **v5.0q.** SNV recall fell by 0.36–1.37 points and indel recall by 3.2–15.0 points between v4.2.1 and v5.0q. Scope accounted for 91–96% (SNV) and at least 99.6% (indel).
- **Check against NIST's published results.** For the same submissions scored with hap.py against v4.2, our recall against v4.2.1 differs by a median of 0.006 (SNV) and 0.004 points (indel). The largest gaps are 0.024 and 0.46 points, the latter for a nanopore indel callset.

## 4. Discussion

**What this adds.** This adds a measurement, not a concept. The version-vector argument (Lin 2026) predicts that undeclared reference changes confound performance claims. Here the size of that confounding is measured for germline small variants: it is mostly scope, in 40 of 41 callsets for each variant class. In some cases the headline rose while recall on fixed coordinates fell.

**The truth term.**
- It is small, but it is the part a "same regions" comparison does not remove.
- It is the closest available estimate of the reference's own examination uncertainty between releases.
- It is not neutral between callers. On HG003 SNVs it was −0.088 points for DeepVariant and −0.011 for DRAGEN, with intervals that do not overlap. Across 28 submissions its median was −0.092 for Illumina and close to zero for long reads. So the revision changes the measured gap between technologies on identical coordinates.
- Its main cause, where we examined it, is newly asserted variants, almost all in difficult regions. Nanopore reads, HiFi reads and the complete HG002 assembly support them. Short reads do not, probably because they are placed at near-identical copies (§3.8). So the truth term mostly measures the **older release's false reference calls inside its confident regions**. This is strong evidence, not proof, because the supporting data share long-read platforms (§3.9).
- These errors were not neutral between callers. Under v3.3.2 a caller lost nothing by missing these variants and was charged false positives for finding them. On HG003, DRAGEN finds 87% of the newly asserted SNVs and DeepVariant 12%, so the old benchmark hid a real difference between these two callsets in difficult regions. Why DRAGEN does better there was not tested.

**Recommendations**, an application of existing frameworks:
1. Report the full benchmark version with every accuracy figure.
2. Report all three terms when comparing across releases.
3. Do not interpret a headline change without the scope terms.

**Limitations.**
- **Callers.** The 36 precisionFDA v3.3.2 → v4.2.1 callsets are not independent. Many use DeepVariant, they share the same reads, and 8 submissions appear for two samples. The pass counts therefore describe this set and are not a sample from all pipelines. The rank-sum p-value treats submissions as independent, so it is optimistic. All submissions date from 2020, HG002 was the challenge's open training sample, and many callers were trained on GIAB truth.
- **Samples.** HG002, HG003 and HG004 are a family trio. HG005 and HG007 were scored with one caller only.
- **Long reads.** Only two nanopore submissions, both from 2020 chemistry and software.
- **Release pairs.** The mechanism was studied for v3.3.2 → v4.2.1 only. For v4.2.1 → v5.0q we report the split for one person, not its causes.
- **Mechanism and intervals.** These are estimated for HG003 only. Blocks of 1 Mb are not fully independent. "Absent" uses a 10 bp start window, so a long upstream deletion spanning a site would be misclassified; this was not measured.
- **Prior-art search.** Short, not systematic. Wagner et al. Table S8 already reports the first of the three terms for one callset per sample (§1). GIAB's internal analyses may already contain this split.
- **Ground truth.** GIAB truth was taken as given except at the newly asserted variants of HG002 and HG003. The mechanism was not examined for HG005 or HG007.
  - The supporting evidence is mostly from long reads. HiFi was an input to v4.2.1, and the assembly was built mainly from HiFi and nanopore reads (§3.9). An error shared by those platforms would not be detected.
  - The 10 HG003 SNVs without nanopore read support were not adjudicated.
  - The read-count test has a ceiling: control support is about 99.9%, so it cannot resolve small differences.

## Data and code availability

- **Repository:** https://github.com/rishab2114/Biomed, release [tag, to be added by the author at submission].
- **Benchmarks, callsets, reference and stratifications:** every URL and SHA-256 is in `research/hg002_release_manifest.json`, `research/replication_manifest.json`, `research/replication_manifest_deepvariant.json` and `research/replication_manifest_hg002.json`. The DRAGEN callsets are at Zenodo (doi:10.5281/zenodo.8350256) and the precisionFDA submissions at NIST (doi:10.18434/mds2-2336).
- **Reads:** URL, size and index SHA-256 for each file are in the receipts.
  - Nanopore: Oxford Nanopore open data, GIAB 2023.05 (`benchmarks/receipts/read_support_hg00{2,3}.json.gz`).
  - PacBio HiFi (Revio, 2023) and Element AVITI (2024): GIAB (`benchmarks/receipts/genotype_recount_*.json.gz`).
- **Assembly:** T2T-HG002 v1.1 with its GRCh38 chains and issue regions, from the Human Pangenome open-data bucket. URL and SHA-256 are in `benchmarks/receipts/assembly_check.json.gz`.
- **Code, by section:**

| Section | Code | Plan |
| --- | --- | --- |
| 3.1–3.3 | `research/run_release_replication.py`, `research/evaluate_reference_version_uncertainty.py` | none |
| 3.4 | `research/run_second_caller.py` | `research/PREREG_SECOND_CALLER.md` |
| 3.5 | `research/run_truth_mechanism.py` | `research/PREREG_TRUTH_MECHANISM.md` |
| 3.6 | `research/run_orthogonal_support.py` | `research/PREREG_ORTHOGONAL_SUPPORT.md` |
| 3.7 | `research/run_read_support.py` | `research/PREREG_HG002_READ_SUPPORT.md` |
| 3.8 | `research/run_genotype_recount.py` | `research/PREREG_GENOTYPE_RECOUNT.md` |
| 3.9 | `research/run_assembly_check.py`, `research/check_hansen_table_s8.py` | `research/PREREG_ASSEMBLY_CHECK.md` |
| 3.10 | `research/run_many_callers.py` | `research/PREREG_MANY_CALLERS.md` |

- **Results:** receipts and aggregates are committed in the repository.
- **License:** code under Apache-2.0 (`LICENSE`); text and results under CC BY 4.0 (`LICENSE-docs.md`); third-party data keep their own terms (`NOTICE`).

## Ethics

This study used only public, consented reference-sample data released by GIAB and its partners. No new human samples or data were collected.

## Use of AI tools

Claude Code (Anthropic) was used, under the author's direction, to write and run analysis code, search the literature and draft text. The author is responsible for the content.

## References

1. Behera S, et al. Comprehensive genome analysis and variant detection at scale using DRAGEN. *Nat Biotechnol* 43, 1177–1191 (2025; online 2024). doi:10.1038/s41587-024-02382-1
2. Cleary JG, et al. Comparing variant call files for performance benchmarking of next-generation sequencing variant calling pipelines. *bioRxiv* (2015). doi:10.1101/023754
3. Dong L, Zheng Y. Challenge and progress in biometrology to improve the reliability of multi-omics in life science. In: *150th anniversary of the Metre Convention — From Units to the Universe* (2025). doi:10.59161/nfzk1459
4. Dwarshuis NJ, et al. The GIAB genomic stratifications resource for human reference genomes. *Nat Commun* 15, 9029 (2024). doi:10.1038/s41467-024-53260-y
5. Hansen NF, Dwarshuis N, Ji HJ, et al. A complete diploid human genome benchmark for personalized genomics. *Cell* 189(16), 4857–4875.e31 (2026). doi:10.1016/j.cell.2026.06.016
6. Hasan MM. Prospectively frozen external benchmarking reveals benchmark-context dependence in somatic variant calling. *Research Square* preprint (2026). doi:10.21203/rs.3.rs-11210923/v1
7. Krusche P, et al. Best practices for benchmarking germline small-variant calls in human genomes. *Nat Biotechnol* 37, 555–560 (2019). doi:10.1038/s41587-019-0054-x. Publisher correction: doi:10.1038/s41587-019-0108-0
8. Li H. Minimap2: pairwise alignment for nucleotide sequences. *Bioinformatics* 34(18), 3094–3100 (2018). doi:10.1093/bioinformatics/bty191
9. Lin G. From reference materials to examination results: a specification-anchored framework for version-defined qualitative properties. *Research Square* preprint (2026). doi:10.21203/rs.3.rs-10833905/v1
10. Mari L, Narduzzi C, Nordin G, Trapmann S. Foundations of uncertainty in evaluation of nominal properties. *Measurement* 152, 107397 (2020). doi:10.1016/j.measurement.2019.107397
11. Nordin G, et al. Vocabulary on nominal property, examination, and related concepts for clinical laboratory sciences (IFCC-IUPAC Recommendations 2017). *Pure Appl Chem* 90(5), 913–935 (2018). doi:10.1515/pac-2011-0613
12. Olson ND, et al. PrecisionFDA Truth Challenge V2: calling variants from short and long reads in difficult-to-map regions. *Cell Genomics* 2, 100129 (2022). doi:10.1016/j.xgen.2022.100129
13. Olson ND, Dwarshuis N, Hansen NF, et al. The Genome In A Bottle HG002 assembly-based variant benchmark set enables comprehensive benchmarking of small and structural variants. *bioRxiv* preprint (2026). doi:10.64898/2026.09.23.752440. https://www.biorxiv.org/content/10.64898/2026.09.23.752440v1
14. Olson ND. precisionFDA Truth Challenge V2: Calling variants from short- and long-reads in difficult-to-map regions. National Institute of Standards and Technology, dataset (2020). doi:10.18434/mds2-2336
15. Poplin R, et al. A universal SNP and small-indel variant caller using deep neural networks. *Nat Biotechnol* 36, 983–987 (2018). doi:10.1038/nbt.4235
16. Wagner J, et al. Benchmarking challenging small variants with linked and long reads. *Cell Genomics* 2, 100128 (2022). doi:10.1016/j.xgen.2022.100128
17. Zook JM, et al. An open resource for accurately benchmarking small variant and reference calls. *Nat Biotechnol* 37, 561–566 (2019). doi:10.1038/s41587-019-0074-6
