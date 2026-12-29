# Genotype-aware recount of the newly asserted SNVs

29 December 2026. **Preregistered.** **Result: confirmed by PacBio HiFi in both samples; not confirmed by Element short reads in either.**

| Item | Location |
| --- | --- |
| Plan, committed before any read was counted (`2065e1e`) | [PREREG_GENOTYPE_RECOUNT.md](PREREG_GENOTYPE_RECOUNT.md) |
| Code | [run_genotype_recount.py](run_genotype_recount.py) |
| Result | [aggregate](../benchmarks/aggregate/genotype_recount.json), receipts `benchmarks/receipts/genotype_recount_*` |

Recompute with `python3 -m research.run_genotype_recount evaluate --check`.

## Preregistered result

| Sample | Reads | Same genotype, newly asserted | Control | No-call | Decision |
| --- | --- | ---: | ---: | ---: | --- |
| HG002 | HiFi (primary) | 2,506/2,507 (99.96%) | 100.0% | 0.04% | **Confirmed** |
| HG003 | HiFi (primary) | 2,835/2,837 (99.93%) | 99.97% | 0.5% | **Confirmed** |
| HG002 | Element | 114/1,999 (5.7%) | 99.3% | 20.3% | **Not confirmed** (limited) |
| HG003 | Element | 142/2,368 (6.0%) | 99.6% | 16.9% | **Not confirmed** |

By the rule, the overall conclusion rests on HiFi: **confirmed**. But the Element result is not a gap in coverage. At nearly every failing site (1,882 of 1,885 and 2,225 of 2,226) Element confidently shows the reference base only.

**What I expected, and got wrong.** The plan predicted that short reads would often fail to be placed. It did not predict confident *wrong-looking* calls. I had also written in `DISCUSSION.md` that a second technology failing more than a few percent of these genotypes would change my position. Element meets that condition, so it needed an explanation, not a footnote.

## Why Element disagrees (exploratory, added after seeing the result)

1. **Element is missing reads there.** Median depth is 29 (HG002) and 33 (HG003), against 78 and 79 at control sites. HiFi depth is normal: 54 and 51, against 52 and 50.
2. **Dropping the mapping-quality filter does not bring the variant back:** only 33 of 1,882 and 45 of 2,225 sites. My first guess, that the reads were present but ambiguous, was wrong.
3. **The variant-carrying sequence looks like somewhere else.** From a HiFi read with the variant I took 151 bases around the site and searched GRCh38. It fits another location **better than its own** at 289 of 300 and 296 of 300 sampled sites, against 106 and 115 of 300 difficult control sites. A 150-base read carrying the variant is therefore expected to be placed at the other copy.

This explains the Element result as a limit of short reads. It also matches the known history: v3.3.2, built largely from short reads, called the reference genotype at exactly these sites. The sites are therefore *selected* to be ones where short reads miss the variant.

## What remains uncertain

- **HiFi is not independent.** v4.2.1 was itself built with HiFi. Nanopore reads, which were not used to call its variants, support the ALT allele but were not tested for genotype under this rule.
- **The same fact cuts both ways.** If a sequence fits another copy better, a long read could in principle be misplaced too. Normal HiFi depth and flanks of many kilobases argue against that, but do not prove it. Only a method that does not map reads to GRCh38, such as a complete HG002 assembly, would settle it.
- **No short-read confirmation exists** for these sites. Any claim should say "supported by long reads".
- SNVs only.

## Three sites where HiFi disagrees

`chr1:143392719 T>C` (HG002), `chr1:120499707 T>C` and `chr1:145497689 G>A` (HG003). Element disagrees at all three as well, but nanopore reads show the ALT allele at each. They are unresolved, not proven errors.

## Checks

- An independent `samtools mpileup` recount matched all four bases exactly at 183 of 183 sites, including 23 discordant ones.
- A faster base lookup replaced pysam's `count_coverage` after 500 of 500 sites agreed.
- Zero-depth sites were re-read by a fresh process.
- **Deviations from the plan:** none in the rules. The explanation section is not preregistered.

## Next

**Done 29 December 2026: the assembly agrees at 2,486 of 2,487 sites.** See the [assembly check](BIOMED_ASSEMBLY_CHECK.md). The plan below is kept as written.

Check the newly asserted sites against the complete HG002 (T2T Q100) assembly, which avoids read mapping. That would test the shared weakness of every check so far.
