# Most of the change in variant-calling accuracy between GIAB releases is a change in what is scored, and the rest is the older release's own error: a scope–truth decomposition across four samples and two callers

**Draft, not submitted.** Revised 8 December 2026.

**Author:** [Full name] (GitHub: rishab2114), sole author. Affiliation: [independent researcher, or affiliation].
**Funding:** none declared. **Competing interests:** none declared. The author must confirm both statements before submission.
**License:** this text is CC BY 4.0; the code is Apache-2.0.

## Abstract

**Background.** Germline small-variant callers are scored against Genome in a Bottle (GIAB) benchmarks, and those benchmarks are revised. A revision changes two things at once. It changes the assessable regions (*scope*), and it changes the variants asserted within them (*truth*). Reported accuracy changes across releases mix the two.

**Methods.** We held the callset, reference FASTA, comparator (RTG Tools 3.12.1 vcfeval) and scoring policy fixed, and changed only the benchmark release. For each sample and variant class, the change in recall splits exactly into three terms:

1. restriction of the old release to the coordinates both releases assess;
2. the change in truth on those shared coordinates;
3. expansion from the shared coordinates to the new release's scope.

We applied this to public DRAGEN callsets for HG002, HG003, HG005 and HG007, all for the final releases v3.3.2 → v4.2.1. (A draft HG002 release, v5.0q, is not used for any headline number; see §3.1.) We then applied it to a public DeepVariant callset for HG003, preregistered before scoring.

**Results.**
- **Scope accounted for 59–98% of the absolute movement in all eight DRAGEN sample-class cases.**
  - In two cases a near-zero headline (+0.003 and +0.017 points) hid opposing scope movements of about 0.1–0.15 points each.
- **On identical coordinates, the newer truth set lowered DRAGEN recall in all eight cases**, by 0.003–0.013 points.
- **A preregistered replication with DeepVariant on HG003 agreed.**
  - Scope was 84% (SNV) and 82% (indel) of the movement.
  - The truth term was again negative, and larger: −0.088 and −0.029 points. Shared-coordinate SNV false negatives rose from 1,070 to 3,544.
- **The truth term is newly asserted variants, not representation.** For HG003, under rules fixed in advance, 99–104% of the extra shared-coordinate misses are variants v4.2.1 asserts where v3.3.2 asserted the reference genotype.
  - 1 Mb block-bootstrap 95% intervals exclude zero for every term. The truth term was −0.088 [−0.104, −0.074] for DeepVariant SNVs and −0.011 [−0.015, −0.008] for DRAGEN SNVs.
- **Nanopore long reads support the newly asserted variants.** In a preregistered check, nanopore (ONT R10.4) calls, which v4.2.1 did not use as a variant source, supported 98.2% of the 2,850 newly asserted HG003 SNVs. Long-standing SNVs had 99.9% support; the preregistered threshold was 90% of that.
  - 99.9% of these sites lie in low-mappability or segmental-duplication regions.
  - The short-read callers found 87.1% (DRAGEN) and 12.4% (DeepVariant) of them.
- **A second preregistered check, with no calling model, replicated this on HG002.** Counting raw nanopore reads that carry the asserted ALT allele, 100% of the 2,508 SNVs that v4.2.1 newly asserts for HG002 were supported (control 99.97%). The same count on HG003 gave 99.6% (control 99.97%). Both are Reading A under a rule fixed in advance. The rule tests ALT presence, not the genotype; ALT fractions also fit the asserted genotype at 2,507 of 2,507 single-ALT HG002 sites and 2,837 of 2,849 HG003 sites (descriptive).
- **A third preregistered check tested the genotype itself, and the two technologies disagreed.** PacBio HiFi gave the asserted genotype at 2,506 of 2,507 (HG002) and 2,835 of 2,837 (HG003) callable sites. Element short reads agreed at only 5.7% and 6.0%, showing the reference base instead. An exploratory analysis attributes this to short reads being placed at a near-identical copy. Among read-based checks, only long reads support the newly asserted variants, and HiFi was itself an input to v4.2.1.
- **The complete HG002 assembly agrees.** In a fourth preregistered check, T2T-HG002 v1.1 carries the asserted genotype at 2,486 of 2,487 usable sites (control 99.9%). It was assembled without placing reads on GRCh38, so the short-read disagreement is a short-read limit. It was built from HiFi and nanopore reads, so it is not fully independent.

**Conclusion.** An accuracy change reported across benchmark releases is mostly a statement about the benchmark. The remainder, measured on identical coordinates, is largely the older release's false reference calls in difficult regions. Such errors can hide real differences between callers. Reports should state the full benchmark version (truth VCF, BED, comparator, reference, policy), and cross-release comparisons should report the scope and truth terms separately. This applies an existing version-vector framework (Lin 2026) to germline benchmarks; it does not propose a new one.

## 1. Introduction

GIAB benchmark sets are the reference standard for germline small-variant accuracy. Each release extends the assessable genome and corrects earlier truth records.

- **v3.3.2** (Zook et al. 2019) excluded most difficult regions.
- **v4.2.1** (Wagner et al. 2022) used linked and long reads to add segmental duplications and other difficult regions.
- **A draft v5.0q** for HG002 extends scope further. It is not a final release and is not used for any headline number here.
- **What is already reported.** Wagner et al. 2022 state that v4.2.1 covers 6% more of the autosomal assembled bases, mostly in segmental duplications and low-mappability regions; that it adds more than 300,000 SNVs and 50,000 indels; and that it corrects or excludes errors in v3.3.2. For a short-read GATK-BWA callset on HG002 they report 16,615 missed SNVs against v4.2.1 versus 1,960 against v3.3.2 (8.5 times), 15,220 versus 1,381 of them in low-mappability and segmental-duplication regions: the same callset against two releases, attributed to scope, with no split of shared-region truth changes. That scored accuracy falls when a benchmark grows into harder regions is therefore not new. Olson et al. 2022 (precisionFDA Truth Challenge V2) re-scored the 2016 challenge winners against v4.2 as well as v3.2, and report that SNV error rates rose by up to 10-fold because v4.2 covers more of the genome (92% vs 85% for HG002 on GRCh38) and includes more difficult regions; they do not separate scope from truth changes in regions both releases cover, and they do not check the added variants with orthogonal data. Krusche et al. 2019 (GA4GH best practices) predates v4.2 and does not compare releases. **The closest precedent is Wagner et al. Table S8.** It scores one nanopore callset per sample (HG002, HG003, HG004; GRCh38) with hap.py against v3.3.2 on the v3.3.2 regions, against v4.2 on the v4.2 regions, and against v3.3.2 on the regions the two releases share and on those v4.2 dropped. For HG002 SNVs, recall is 0.99575 on all v3.3.2 regions, 0.99674 on the shared regions and 0.95214 on the dropped ones. That is our first term, the effect of restricting the old scope, already published for one callset. The table does not score v4.2 truth on the shared regions, so it cannot separate revised truth from added scope. Wagner et al. also curated disputed calls by hand: 433 of 452 sampled false positives and false negatives inside v3.3.2 regions were judged correct in the new benchmark (Table S12). In the sources we searched (28–29 Dec 2026; see `DISCUSSION.md`), we did not find the complete three-term split, a paired record-level audit of the shared-coordinate truth term, or a genome-wide read-level check of the newly asserted variants. We read the supplements of Wagner et al. and Olson et al.; Olson et al.'s contain no release comparison beyond the main text. We could not obtain the supplement of Krusche et al., which predates v4.2. A narrower search could still miss a closer precedent.

Benchmarking practice is codified by the GA4GH Benchmarking Team (Krusche et al. 2019) and implemented in comparators such as RTG vcfeval (Cleary et al. 2015) and hap.py. Callers are routinely compared across releases, and precisionFDA Truth Challenge V2 results (Olson et al. 2022) are often quoted against a later release.

From a metrology view, a variant benchmark is a reference for a *nominal* property. The uncertainty of such a reference is the subject of IFCC–IUPAC terminology (Nordin et al. 2018) and of work on uncertainty for nominal properties (Mari et al. 2019; Dong and Zheng 2025).

Lin (2026) argues that a molecular examination's performance claim must carry a joint version vector, including reference data, with the denominator defined at the result layer. Hasan (2026) reports benchmark-context dependence for somatic calling.

We found no study that measures, for germline benchmarks across releases and samples, how much of an apparent accuracy change comes from scope and how much from truth. This note provides that measurement. It is a short empirical complement to existing frameworks, not a new framework.

## 2. Methods

### 2.1 Inputs

All inputs are public and pinned by SHA-256 before scoring. Publisher MD5 checksums were matched where available.

| Sample | Callset | Old → new release |
| --- | --- | --- |
| HG002, HG003, HG005, HG007 | DRAGEN 4.2.4, 35×, public deposit (Zenodo 8350256; Behera et al. 2024), hard-filtered | v3.3.2 → v4.2.1 |
| HG003 | DeepVariant 1.10.0 WGS model, 35× NovaSeq PCR-free, Google case-study output (Poplin et al. 2018) | v3.3.2 → v4.2.1 |

- **Reference:** the GRCh38 no-alt analysis set.
- **Difficult regions:** GIAB v3.6 stratifications (Dwarshuis et al. 2024).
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

The second-caller analysis was preregistered and committed before scoring:

- **Primary prediction:** scope dominates for both classes.
- **Secondary:** the truth term is negative.
- **Sanity check:** RTG recall against v4.2.1 is within 0.2 points of Google's published hap.py summary.

A known confound was stated in advance. DeepVariant's models are trained against v4.2.1 truth on other samples, which may favour v4.2.1.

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

- **Draft v5.0q, HG002 only (not final; excluded from every range and count in this note).** Against the draft, scored v4.2.1 → v5.0q, the HG002 indel recall change was −3.296 points, 99.6% of it scope (SNV −0.431, 94.2%). The draft adds 58% more truth indels (525,394 → 831,515) and recall in the added regions is about 91%. Draft numbers may change before release.

### 3.2 Stable headlines can hide movement

For HG003 and HG005 indels the headline changed by +0.017 and +0.003 points. Underneath:

- restricting to shared coordinates raised recall by 0.13–0.15 points;
- the new scope lowered it by 0.11–0.14 points.

A stable headline is not evidence that the benchmark change did not matter.

### 3.3 The truth term

- **DRAGEN.** On identical coordinates, the newer release lowered recall in 8 of 8 cases, by 0.003–0.013 points. False negatives on shared coordinates rose in all 8; for example, HG003 SNVs went from 417 to 735.
- **Independence.** The cases share one release pair and one caller family, so they are not independent. We do not report a p-value as confirmatory.
- **Precision.** The truth term for precision was small and positive throughout.

### 3.4 Second caller (DeepVariant, HG003)

This analysis was preregistered and scored once. It used the same truth files, comparator, runner and decomposition code; only the callset changed.

| Caller | Class | Headline | Old-scope restriction | Truth (shared) | New-scope expansion | Scope share |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| DeepVariant | SNV | −0.555 | +0.031 | −0.088 | −0.498 | 84.1% |
| DeepVariant | Indel | −0.161 | +0.210 | −0.029 | −0.342 | 82.1% |
| DRAGEN | SNV | −0.160 | +0.029 | −0.011 | −0.177 | 92.9% |
| DRAGEN | Indel | +0.017 | +0.130 | −0.006 | −0.106 | 80.2% |

- **Primary prediction (scope dominates): passed** for both classes.
- **Secondary (negative truth term): also held**, although the preregistered training confound pointed the other way. The term was 3–8 times larger than DRAGEN's on the same sample.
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
- **Process faults, disclosed.** A network fault in a first HG003 run silently returned zero depth at 4,925 sites; that run was discarded. An independent audit then found that reopened handles could still drop one CRAM's reads (72 of 328 audited HG003 sites, all biased against support). Counts are now kept and verified per CRAM. The final receipts match a `samtools mpileup` recount exactly at all 639 audited sites, and 0.0% of control SNVs outside difficult regions are not evaluable.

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

**Design.** At each §3.7 HG002 site, the maternal and paternal bases of T2T-HG002 v1.1 were read through the alignment published with the assembly (primary) and through our own minimap2 `asm5` alignment. Sites not covered exactly once on both copies, or inside the assembly's published problem regions, are no-calls. Thresholds are those of §3.8.

| HG002 | Published alignment | minimap2 |
| --- | ---: | ---: |
| Same genotype, newly asserted | 2,486 / 2,487 | 2,447 / 2,447 |
| Same genotype, control (reweighted) | 99.90% | 100% |
| No-call, newly asserted | 0.8% | 2.4% |

- **Decision.** Confirmed with both alignments. No usable site shows the reference base on both copies.
- **HG003** (descriptive). HG002's paternal copy carries the ALT allele at 1,427 of 2,764 (51.6%, 95% interval 43.4–59.6%) of the father's newly asserted heterozygous SNVs, against the 50% expected if they are real.
- **Independence.** The assembly does not depend on placing reads on GRCh38, but it was built from HiFi and nanopore reads. GIAB's draft v5.0q is derived from the same assembly, so GIAB may already know this result.

## 4. Discussion

**What this adds.** This adds a measurement, not a concept. The version-vector argument (Lin 2026) predicts that undeclared reference changes confound performance claims. Here the size of that confounding is measured for germline small variants: it is mostly scope. In two cases the headline rose slightly while recall on fixed coordinates fell.

**The truth term.**
- It is small, but it is the part a "same regions" comparison does not remove.
- It is the closest available estimate of the reference's own examination uncertainty between releases.
- Its direction was the same for both callers, but its size was not: −0.088 against −0.011 points for HG003 SNVs. So a cross-release comparison *between* callers is not neutral either: the revision penalised one caller more than the other on identical coordinates; the block-bootstrap intervals do not overlap. The mechanism is newly asserted variants. Nanopore long reads support them on two samples (short reads do not, §3.8; the complete HG002 assembly does, §3.9): 98–100% depending on sample and method, with no calling model in the HG002 check. Almost all lie in difficult regions. So the truth term mostly measures the **older release's reference calls inside its confident regions at sites where independent reads carry the ALT allele**: 2,839 of the 2,849 evaluable newly asserted HG003 SNVs and all 2,508 for HG002. This is strong evidence that those reference calls were wrong, not proof. The reads were aligned to the same reference, so a shared mapping artifact in segmental duplications cannot be fully excluded (§5).
- These errors were not neutral between callers. Under v3.3.2 a caller lost nothing by missing these variants and was charged false positives for finding them. DRAGEN finds 87% of them and DeepVariant 12%, so the old benchmark hid a real difference between the callers in difficult regions. Why DRAGEN does better there was not tested.

**Recommendations**, an application of existing frameworks:
1. Report the full benchmark version with every accuracy figure.
2. Report all three terms when comparing across releases.
3. Do not interpret a headline change without the scope terms.

**Limitations.**
- **Callers.** Two caller families; one sample for the second caller. DeepVariant's training data is taken from its documentation, not verified.
- **Release pairs.** One release pair (v3.3.2 → v4.2.1). The headline cases use no draft; the HG002 v5.0q draft appears only as a labelled aside in §3.1.
- **Mechanism and intervals.** These are estimated for HG003 only. Blocks of 1 Mb are not fully independent. "Absent" uses a 10 bp start window, so a long upstream deletion spanning a site would be misclassified; this was not measured.
- **Prior-art search.** Short, not systematic. Wagner et al. Table S8 already reports the first of the three terms for one callset per sample (§1). GIAB's internal analyses may already contain this split.
- **Ground truth.** Apart from the nanopore checks (§3.6, DeepVariant ONT calls on HG003; §3.7, raw read counts on HG002 and HG003, SNVs only, one ONT release), GIAB truth was taken as given. The HiFi recount (§3.8) is not independent of v4.2.1, and short reads do not reproduce the newly asserted genotypes. The complete assembly (§3.9) does, but was built from the same long-read platforms. The unsupported sites (10 HG003 SNVs by read count) were not adjudicated. The read-count test has a ceiling: control support is about 99.9%, so it cannot resolve small differences. Because nearly all disputed sites are in segmental duplications, a mapping artifact shared by ONT alignments and v4.2.1's inputs cannot be fully excluded.

## Data and code availability

- **Inputs:** every input URL and SHA-256 is listed in `research/hg002_release_manifest.json`, `research/replication_manifest.json`, `research/replication_manifest_deepvariant.json` and `research/replication_manifest_hg002.json`. Nanopore read provenance (ETag, size, index SHA-256) is in `benchmarks/receipts/read_support_hg00{2,3}.json.gz`.
- **Code:**
  - `research/run_release_replication.py`
  - `research/run_second_caller.py`
  - `research/evaluate_reference_version_uncertainty.py`
- **Receipts and aggregates:** committed in the repository, and recomputable offline with `--check`.
- **License:** code under Apache-2.0 (`LICENSE`); text and results under CC BY 4.0 (`LICENSE-docs.md`); third-party data keep their own terms (`NOTICE`).

## Use of AI tools

Analysis code, text and the literature check were drafted with Claude Code, an AI assistant (Anthropic), under the direction of the author. AI tools are not authors. The author is solely responsible for the content. All numbers are recomputed from committed receipts by code in the repository.

## References

1. Behera S, et al. Comprehensive genome analysis and variant detection at scale using DRAGEN. *Nat Biotechnol* (2024). doi:10.1038/s41587-024-02382-1
2. Cleary JG, et al. Comparing variant call files for performance benchmarking of next-generation sequencing variant calling pipelines. *bioRxiv* (2015). doi:10.1101/023754
3. Dong L, Zheng Y. Challenge and progress in biometrology to improve the reliability of multi-omics in life science. In: *150th anniversary of the Metre Convention — From Units to the Universe* (2025). doi:10.59161/nfzk1459
4. Dwarshuis NJ, et al. The GIAB genomic stratifications resource for human reference genomes. *Nat Commun* (2024). doi:10.1038/s41467-024-53260-y
5. Hasan MM. Prospectively frozen external benchmarking reveals benchmark-context dependence in somatic variant calling. *Research Square* preprint (2026). doi:10.21203/rs.3.rs-11210923/v1
6. Krusche P, et al. Best practices for benchmarking germline small-variant calls in human genomes. *Nat Biotechnol* 37 (2019). doi:10.1038/s41587-019-0054-x
7. Lin G. From reference materials to examination results: a specification-anchored framework for version-defined qualitative properties. *Research Square* preprint (2026). doi:10.21203/rs.3.rs-10833905/v1
8. Mari L, Narduzzi C, Nordin G, Trapmann S. Foundations of uncertainty in evaluation of nominal properties. *Measurement* (2019). doi:10.1016/j.measurement.2019.107397
9. Nordin G, et al. Vocabulary on nominal property, examination, and related concepts for clinical laboratory sciences (IFCC-IUPAC Recommendations 2017). *Pure Appl Chem* (2018). doi:10.1515/pac-2011-0613
10. Olson ND, et al. PrecisionFDA Truth Challenge V2: calling variants from short and long reads in difficult-to-map regions. *Cell Genomics* (2022). doi:10.1016/j.xgen.2022.100129
11. Poplin R, et al. A universal SNP and small-indel variant caller using deep neural networks. *Nat Biotechnol* (2018). doi:10.1038/nbt.4235
12. Wagner J, et al. Benchmarking challenging small variants with linked and long reads. *Cell Genomics* (2022). doi:10.1016/j.xgen.2022.100128
13. Zook JM, et al. An open resource for accurately benchmarking small variant and reference calls. *Nat Biotechnol* (2019). doi:10.1038/s41587-019-0074-6

All DOIs were resolved through OpenAlex on 4 December 2026.
