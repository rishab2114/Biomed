# Plan: what is the "truth term" made of, and how uncertain are the three terms?

8 December 2026. Written and committed before any per-record output was produced. This is a descriptive analysis with fixed rules, not a hypothesis test. The fixed rules stop the categories from being tuned after seeing the data.

## Why

The [decomposition](BIOMED_REFERENCE_VERSION_UNCERTAINTY.md) found that, on identical coordinates, the newer GIAB release lowers recall for both callers. Two questions follow:

- The publication-readiness check (gates 5 and 6) asks *why* it does: genotype relabels, representation changes, newly asserted variants, or changes in the matching context.
- It also asks how uncertain each term is.

## Inputs

- **Sample:** HG003.
- **Callers:**
  - DRAGEN 35×: the same file and SHA-256 as in `replication_manifest.json`.
  - DeepVariant 1.10.0: as in `replication_manifest_deepvariant.json`.
- **Truth:** GIAB v3.3.2 and v4.2.1, with the same files, prepared BEDs (`all`, `shared`) and RTG 3.12.1 settings as the scored runs.
- **The only change:** `--output-mode split` instead of `roc-only`, so that every baseline record is labelled TP or FN.

## Rules, fixed in advance

1. **Variant class.**
   - A baseline record is an *SNV* if REF and every ALT are 1 bp.
   - It is an *indel* if any ALT differs in length from REF.
   - Anything else (MNP, same-length complex) is excluded and counted.
2. **Counts.**
   - Recall is computed from split records as TP/(TP+FN).
   - These per-record recalls are compared with the committed ROC-based values, and the difference is reported. A difference above 0.05 points for any run stops the analysis until it is explained.
3. **Mechanism classes.** Each FN baseline record on the shared BED, in either release, is compared with the *other* release's truth records on the same BED:
   - **identical:** same position, REF, ALT and genotype (unphased, allele order ignored). The truth record did not change, so a change in outcome is a *matching-context* effect: neighbouring records changed.
   - **genotype differs:** same position, REF and ALT, different genotype.
   - **allele or representation differs:** the other release has a record starting within 10 bp of this record's span, but none with the same position, REF and ALT.
   - **absent in the other release:** no other-release record within that window. In the newer release this is a *newly asserted* variant. In the older one, the variant was *withdrawn*.
4. **Accounting.**
   - The change in shared-coordinate false negatives (new − old) is written as Σ over classes of (new-release FN in class − old-release FN in class).
   - This sum is exact by construction. It is reported per caller and class.
5. **Uncertainty.**
   - The autosomes are cut into consecutive 1 Mb blocks, and per-block TP and FN counts are stored for all 8 runs (2 callers × 2 releases × 2 scopes).
   - Blocks are resampled with replacement, 2,000 times, with seed 20261208. The same blocks are used for all runs of a caller, so the comparison stays paired.
   - The report gives 95% percentile intervals for the headline and for each of the three terms.

## How the result will be read

- **If "allele or representation differs" carries most of the truth term,** the truth term is largely a comparator/representation effect. Finding 3 of the note is then downgraded to that.
- **If "absent" (newly asserted) carries most of it,** the newer release asserts variants in old high-confidence regions that callers miss. That is a statement about truth content, and the note keeps finding 3.
- **If the block-bootstrap interval for the truth term includes zero** for a caller and class, the note must say that term is not distinguishable from zero for that case.
