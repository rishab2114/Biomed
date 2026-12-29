# Preregistration: newly asserted SNVs against the complete HG002 assembly

Fixed and committed on 29 December 2026, **before the assembly was read at any study site**. A feasibility test read 12,000 random positions on chr1, chr9 and chr17, all away from study sites. Later changes go under "Deviations".

## Question

HiFi and nanopore reads support the SNVs that GIAB v4.2.1 newly asserts, but short reads do not ([report](BIOMED_GENOTYPE_RECOUNT.md)). Every check so far placed individual reads on GRCh38, so long reads could share a placement error. Does the finished HG002 genome, which was assembled without placing reads on GRCh38, carry the asserted alleles?

## Data

- **Assembly:** T2T-HG002 v1.1, maternal and paternal copies (human-pangenomics bucket).
- **Primary alignment to GRCh38:** the chains published with the assembly (`v1.1_to_GRCh38.bigChain`). We did not make or tune them.
- **Second alignment:** our own minimap2 `asm5`, each assembled chromosome against the same GRCh38 chromosome. Primary alignments of at least 50 kb and MAPQ ≥ 5.
- **Problem regions:** `hg002v1.1_issues.v4.bed`, published with the assembly.
- **Sites:** the same 2,508 newly asserted HG002 SNVs and 6,000 controls as in the read checks.

## Rule

- For each parental copy, take the assembly base aligned to the site.
  - **Usable** only if exactly one aligned block covers the site and the assembly position is outside the problem regions.
  - If no block covers it but one alignment skips it with a gap of at most 50 bp, the copy has a **deletion** there. That counts as disagreement.
- **Genotype** = maternal base + paternal base. If either copy is unusable, the site is a **no-call**.
- **Agreement:** the genotype equals the asserted one. Phase is ignored.

## Decision

Same thresholds as the read recount, on the primary alignment. Controls are reweighted to the difficult / not-difficult mix.

- **Invalid** if control agreement < 95%.
- **Confirmed** if agreement ≥ 95% and within 3 points of control.
- **Not confirmed** if agreement < 90%.
- **Intermediate** otherwise.
- **Limited** is added if more than 20% are no-calls.
- If the second alignment gives a different decision, the result is reported as **alignment-dependent**.

## HG003 (descriptive)

HG003 has no complete assembly, but is HG002's father, so HG002's paternal copy carries one of HG003's two alleles. If HG003's heterozygous calls are real, the paternal copy should carry the ALT allele at **about half** of them; if they are false, at almost none. Reported for the 2,850 newly asserted sites and for controls, with a 1 Mb block bootstrap. It cannot change the decision.

## Limits known in advance

- **Not fully independent.** The assembly was built from HiFi and nanopore reads of the same person. It removes the *placement on GRCh38* weakness, not a chemistry error shared by those platforms.
- The assembly must still be aligned to GRCh38, as whole chromosomes rather than single reads.
- GIAB's own draft v5.0q benchmark is derived from this assembly, so GIAB may already have made this comparison. No v5.0q file is used here.
- SNVs only. Variants that GIAB missed are not tested.

## Deviations

None so far.
