# Plan: replicate the "newly asserted variants are real" check on HG002, with model-free nanopore read evidence

8 December 2026. Written and committed **before** any HG002 truth, callset or read data were downloaded or inspected. The only things looked at were file listings and the CRAM header, to confirm the reference genome.

## Why

The [HG003 check](BIOMED_ORTHOGONAL_SUPPORT.md) found that independent ONT calls confirm 98.2% of the SNVs that GIAB v4.2.1 newly asserts where v3.3.2 asserted the reference genotype. Two weaknesses remain:

- **One sample.**
- **A model trained on GIAB.** The ONT evidence came from DeepVariant, whose models are trained on GIAB v4.2.1 truth from other samples.

On HG002 the second weakness would be worse. Common ONT callers (DeepVariant, Clair3) usually *train on HG002* against v4.2.1 labels, so their HG002 calls would be circular. This check therefore uses **no variant-calling model**: it counts nanopore reads carrying the asserted allele.

## Inputs

- **Truth:** GIAB HG002 GRCh38 v3.3.2 and v4.2.1, VCF and BED from the GIAB FTP, pinned by SHA-256 at download and checked against the GIAB `md5sum` files where present.
  - This is the same release pair as HG003. HG002's v5.0q draft is **not** used: it is derived from an assembly that uses ONT reads, so ONT would not be independent of it.
- **Short reads (descriptive only):** the DRAGEN 35× HG002 callset already pinned in `hg002_release_manifest.json`.
- **Reads:** ONT R10.4.1 SUP-basecalled HG002, the GIAB 2023.05 open-data release. The two pass CRAMs are `giab_2023.05/analysis/hg002/sup/PAO83395.pass.cram` and `PAO89685.pass.cram` on `ont-open-data.s3.amazonaws.com`.
  - They are aligned with minimap2 to the same GRCh38 no-alt analysis set as every other run here, and read remotely by region with their `.crai` indexes.
  - These data postdate v4.2.1 (2020), so they cannot have been used to build it.
- **Pipeline:** BEDs, shared masks, the difficult stratification (GIAB v3.6 low-mappability and segmental-duplication union) and RTG settings are exactly as in the release pipeline. HG002 gets its own manifest.

## Site sets (same rules as HG003)

- **Sites:** v4.2.1 truth SNVs starting inside the shared BED.
  - *Newly asserted:* no v3.3.2 record starts within 10 bp.
  - *Long-standing:* an identical v3.3.2 record.
- **Control sample:** a seeded random sample (seed 20261208) of long-standing SNVs, up to 3,000 in the difficult stratum and up to 3,000 outside it.
- **Indels are not assessed.** Model-free ONT indel evidence is unreliable in homopolymers.

## Read evidence at each site, fixed now

- **Reads counted:** primary alignments with MAPQ ≥ 20. Secondary, supplementary, duplicate and QC-fail reads are excluded. Bases need base quality ≥ 10. Both flowcells are pooled.
- **Evaluable:** depth of at least 10 such reads.
- **Supported:** at least 3 reads carry an asserted ALT base, *and* the reads carrying any asserted ALT make up at least 20% of the depth.
- **Not evaluable:** sites below the depth threshold. Their fraction is reported for both sets.

## Decision rule (HG002 SNVs)

- **Comparison.** *s_new* is the support rate among evaluable newly asserted SNVs. *s_ctrl* is the control's rate, reweighted to the newly asserted set's difficult and not-difficult mix.
- **Readings:**
  - **A** (the newly asserted variants are real; v3.3.2 had false reference calls) if s_new ≥ 0.9 × s_ctrl.
  - **B** (they lack independent read support) if s_new < 0.5 × s_ctrl.
  - Otherwise **inconclusive**.
- **Limited result.** If more than 20% of newly asserted SNVs are not evaluable, the result is labelled *limited* whatever the ratio.

## Secondary: the same model-free test on HG003

- **Purpose:** to check the earlier HG003 conclusion without any calling model.
- **Same rules,** on the HG003 newly asserted SNVs and a control sample drawn the same way.
- **Reads:** the HG003 ONT SUP pass CRAMs from the same release (`giab_2023.05/analysis/hg003/sup/*.pass.cram`).
- **Reading:** the same decision rule is applied and reported. If it disagrees with the earlier DeepVariant-based HG003 decision, both are reported and the note says the HG003 conclusion depends on the method.

## Also reported (descriptive)

- The HG002 v3.3.2 → v4.2.1 three-term decomposition with DRAGEN. This adds a fifth sample-release pair to the note.
- The difficult-region fraction of newly asserted against long-standing SNVs.
- DRAGEN's miss rate on the newly asserted SNVs.

## Limits stated in advance

- **MAPQ filter.** In segmental duplications even long reads can map ambiguously. The MAPQ ≥ 20 filter removes some of those, at the price of more non-evaluable sites.
- **Allele fractions.** A fixed 20% threshold does not model ONT error profiles. The control calibrates the rate, but not the cause of individual failures.
- **Reference alignment.** Reads aligned to the reference share any reference-based mapping artifact.
