# Preregistration: genotype-aware recount of newly asserted SNVs on other read technologies

Fixed and committed on 29 December 2026, **before any read at these sites was counted in these datasets**. A timing check read depth only, at 120 random chr1 positions. Later changes go under "Deviations".

## Question

The [nanopore read check](PREREG_HG002_READ_SUPPORT.md) asked whether the ALT allele is present. It did not test the **genotype**. Do other technologies give the same genotype that GIAB v4.2.1 asserts at the SNVs it newly added inside regions both releases cover?

## Data

- **Sites:** exactly those of the nanopore check. Newly asserted SNVs: HG002 2,508, HG003 2,850. Controls: 6,000 long-standing SNVs per sample (same seed).
- **PacBio HiFi (Revio, 2023), primary.** HG002 48x, HG003 46x, GRCh38-GIABv3, pbmm2.
- **Element AVITI (2024, short reads, ~80x), secondary.** GRCh38-GIABv3, BWA-MEM.

**Independence, stated in advance.** v4.2.1 was itself built with PacBio HiFi and 10x linked reads. The Revio data are new runs on a newer instrument, but the same platform family, so agreement there is *not* independent confirmation. Element was not used to build v4.2.1, but its short reads often cannot be placed in difficult regions. The two checks have different weaknesses.

## Genotype rule

- Reads: MAPQ ≥ 20, base quality ≥ 10; no secondary, supplementary, duplicate or QC-fail reads.
- From the A/C/G/T counts, compute the likelihood of all 10 diploid genotypes (per-base error 0.01, flat prior). The call is the most likely one.
- **No-call** if depth < 10, or if the best genotype leads the second by less than 20 Phred.
- **Concordant** if the called allele pair equals the asserted one. Phase is ignored. Multi-allelic sites are handled the same way.

## Endpoint and decision rule (per sample and technology)

- **c_new:** concordance among called newly asserted sites. **c_ctrl:** the same for controls, reweighted to the newly asserted set's difficult / not-difficult mix.
- **Invalid** if c_ctrl < 0.95: the method fails on known variants.
- **Confirmed** if c_new ≥ 0.95 and c_new ≥ c_ctrl − 0.03.
- **Not confirmed** if c_new < 0.90.
- **Intermediate** otherwise.
- **Limited** is added if more than 20% of the newly asserted sites are no-calls.
- The overall conclusion uses HiFi in both samples. Element is reported beside it whatever it shows. Every discordant site is listed in the receipt.

## Limits known in advance

- SNVs only. Newly asserted indels are not tested.
- Reads mis-placed from a near-identical copy can mimic a heterozygote on any platform.
- It does not test variants GIAB may have missed.

## Deviations

None so far.
