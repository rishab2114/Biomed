# Newly asserted SNVs against the complete HG002 assembly

29 December 2026. **Preregistered.** **Result: confirmed, with both alignments.**

| Item | Location |
| --- | --- |
| Plan, committed before the assembly was read at any study site (`aae929a`) | [PREREG_ASSEMBLY_CHECK.md](PREREG_ASSEMBLY_CHECK.md) |
| Code | [run_assembly_check.py](run_assembly_check.py) |
| Result | [aggregate](../benchmarks/aggregate/assembly_check.json), [receipt](../benchmarks/receipts/assembly_check.json.gz) |

Recompute with `python3 -m research.run_assembly_check evaluate --check`.

## Question

Long reads support the SNVs that GIAB v4.2.1 newly asserts, but short reads agree at only 6% ([recount](BIOMED_GENOTYPE_RECOUNT.md)). Was that because long reads were placed wrongly on GRCh38? The finished HG002 genome was assembled without placing reads on GRCh38, so it does not share that weakness.

## Result

| HG002 | Published alignment (primary) | Our minimap2 alignment |
| --- | ---: | ---: |
| Newly asserted, same genotype | **2,486/2,487 (99.96%)** | 2,447/2,447 (100%) |
| Control (reweighted) | 99.90% | 100% |
| No-call | 0.8% | 2.4% |
| Decision | **Confirmed** | **Confirmed** |

No usable site shows the reference base on both copies. Where both alignments are usable they always agree (2,427 newly asserted and 5,893 control sites).

**The Element disagreement is therefore a short-read limit**, not evidence against these variants.

## HG003 (descriptive)

If the father's newly asserted heterozygous calls are real, HG002's paternal copy should carry the ALT allele at about half of them. If they were false, at almost none.

| Paternal copy carries ALT | Share | 95% interval |
| --- | ---: | ---: |
| Newly asserted | 1,427/2,764 (51.6%) | 43.4–59.6% |
| Control | 1,821/3,652 (49.9%) | 48.1–51.6% |

This fits real calls. It tests them as a group, not one by one.

## The one disagreement

`chr1:143392719 T>C`: GIAB says C/T, the assembly shows C/C, HiFi reads show T/T, and nanopore reads show a minority of C. Our own alignment could not place it. Unresolved.

## Limits

- **Not fully independent.** The assembly was built from HiFi and nanopore reads of the same person. We also did not check whether GIAB-trained tools were used to polish it. An error shared by those platforms would not show up here.
- **The assembly was still aligned to GRCh38**, as whole chromosomes. Two alignments agree, but both are alignments.
- **Probably not new to GIAB.** Their draft v5.0q benchmark is derived from this assembly.
- HG002 only for the direct test, SNVs only, and variants GIAB missed are not covered.

## Checks

- 600 of 600 letters re-read with `samtools` match, as do all 600 GRCh38 reference bases.
- The problem-region filter was recomputed by brute force: it removed no HG002 study site, because none falls in such a region.
- **Process fault:** several alignment jobs ran out of memory and were rerun with the same settings, fewer at a time. All 44 completed.
- **Deviations from the plan:** none.
