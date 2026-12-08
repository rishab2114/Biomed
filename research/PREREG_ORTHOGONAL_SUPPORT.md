# Plan: are the variants newly asserted by v4.2.1 real, and where are they?

8 December 2026. Written and committed **before** the long-read callsets were downloaded and before any site was stratified.

## Why

The [mechanism split](BIOMED_TRUTH_MECHANISM.md) found that the truth term is almost entirely variants v4.2.1 asserts inside coordinates where v3.3.2 asserted the reference genotype. Two readings are possible, and they mean different things for the note:

- **A:** v3.3.2 missed real variants, and v4.2.1 corrected them. The truth term then measures how many old "confident reference" calls were wrong.
- **B:** v4.2.1 added false variants.

The same split also left open why DeepVariant misses about eight times as many of these sites as DRAGEN.

## Independent evidence

- **Primary.** DeepVariant 1.10.0 on HG003 ONT R10.4: Google's case-study output `gs://deepvariant/case-study-outputs/1.10.0/ont-r104/ont-r104_HG003.deepvariant.vcf.gz`, published MD5 `f568df38b7c2c3dcb768f214363288ae`.
  - The v4.2.1 README lists ONT only for excluding regions (coverage and assembly), not as a variant-calling input. So the ONT *reads* are independent of v4.2.1's variant assertions.
  - The DeepVariant ONT *model* is trained against v4.2.1 truth on other samples. That is a stated, unavoidable bias toward v4.2.1-like calls.
- **Secondary, not independent.** DeepVariant 1.10.0 on HG003 PacBio HiFi, MD5 `430f9184356cb67ff423531f78820567`.
  - The v4.2.1 README lists PacBio CCS DeepVariant and GATK calls among its inputs. HiFi agreement is reported for completeness and is **not** counted as confirmation.

## Site sets

All sites are v4.2.1 truth records whose start lies inside the shared BED, the same BED as all earlier runs.

- **Newly asserted:** no v3.3.2 truth record (inside the shared BED) starts within 10 bp of the record's span. This is the "absent" rule of the mechanism plan, applied here to all records, not only false negatives.
- **Long-standing (control):** a v3.3.2 record has the same position, REF, ALT and unphased genotype.
- **Classes:** SNV and indel as before. Other records are excluded and counted.
- **Strata:**
  - *difficult*: the record start lies in the GIAB v3.6 union of low-mappability and segmental-duplication regions, i.e. the already prepared `shared-difficult.bed`;
  - *not difficult*: otherwise.

## Measurements

- **Support.** A site is *supported* by a callset when it is a true positive in an RTG 3.12.1 `vcfeval` run with baseline v4.2.1, that callset as the calls, the shared BED, and the same settings as every earlier run (genotype matching, `--ref-overlap`, QUAL, split output). Otherwise it is *not supported*.
- **Short-read status.** The same, from the existing DRAGEN and DeepVariant shared-BED split runs.
- **Consistency check (stop rule).** The number of newly asserted sites that are false negatives in the existing short-read runs must equal the "absent in the other release" counts of the [mechanism receipt](../benchmarks/aggregate/truth_mechanism.json) for each caller and class. Any difference stops the analysis until it is explained.

## Decision rules (SNVs, ONT; fixed now)

- **Comparison.** Let *s_new* be the ONT support rate among newly asserted SNVs. Let *s_ctrl* be the support rate among long-standing SNVs, reweighted to the newly asserted set's mix of difficult and not-difficult sites.
- **Reading A is supported** if s_new ≥ 0.9 × s_ctrl. The note then says that the newer release mostly corrects variants the older one missed, and that short-read callers miss many of them too.
- **Reading B is supported** if s_new < 0.5 × s_ctrl. The note then says that the newly asserted variants lack independent support, and finding 3 is reworded as possible v4.2.1 error.
- **Otherwise inconclusive.** The note reports the rates and says the question is open.

Indels are reported with the same numbers but no decision rule, because ONT indel accuracy in homopolymers is known to be weaker.

## Descriptive outputs (no decision rule)

- The fraction of newly asserted sites in difficult regions, compared with long-standing sites (enrichment).
- Miss rates on newly asserted sites per short-read caller, by stratum. This tests the *description* "DeepVariant's excess misses concentrate in difficult regions"; it does not test why.
- An exact list of newly asserted sites not supported by ONT, kept in the receipt for GIAB.

## Limits stated in advance

- One sample.
- The long-read callsets come from one caller family (DeepVariant), whose models are trained on v4.2.1-era truth.
- A site that ONT fails to call is not proof that the variant is absent.
