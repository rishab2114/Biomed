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

- **Not fully independent.** The assembly was built from HiFi and nanopore reads of the same person. *Checked later on 29 December* in Hansen et al. 2026 ([doi](https://doi.org/10.1016/j.cell.2026.06.016)): it was also corrected with short reads, including Element, and with DeepVariant, DeepTrio and DeepPolisher. We found no statement that v4.2.1 was used to correct it. An error shared by those platforms would not show up here.
- **The assembly was still aligned to GRCh38**, as whole chromosomes. Two alignments agree, but both are alignments.
- **Not new in general.** Hansen et al. already compared this assembly with v4.2.1. They found 219 differences outside segmental duplications and 1,015 inside them, mostly attributed to v4.2.1. Their count covers all v4.2.1 regions; ours covers only SNVs newly asserted where v3.3.2 was also confident. So our result does **not** show that v4.2.1 is right in segmental duplications generally. *Checked later* against their Table S8 (exploratory): only 7 of the 1,015 lie where both releases are confident, and none of our 2,508 SNVs is listed, not even the one that disagreed in our own check. The table's "In SegDup?" column appears inverted relative to their text and to GIAB's segmental-duplication regions. [Code](check_hansen_table_s8.py) · [Result](../benchmarks/aggregate/hansen_table_s8.json)
- HG002 only for the direct test, SNVs only, and variants GIAB missed are not covered.

## Checks

- 600 of 600 letters re-read with `samtools` match, as do all 600 GRCh38 reference bases.
- The problem-region filter was recomputed by brute force: it removed no HG002 study site, because none falls in such a region.
- **Process fault:** several alignment jobs ran out of memory and were rerun with the same settings, fewer at a time. All 44 completed.
- **Deviations from the plan:** none.
