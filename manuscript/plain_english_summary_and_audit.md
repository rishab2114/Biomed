# Why a DNA analysis score can change when the software stays the same

GIAB study · Plain-language summary · 29 December 2026

## What changed?

Imagine marking the same exam twice. The second time, you drop some questions, add others and revise a few answers to questions you kept. A different mark could come from any of those changes.

Genome in a Bottle (GIAB) provides a benchmark for software that finds differences between a person’s DNA and a reference sequence. We kept the software’s reported variants fixed and scored them against two releases, v3.3.2 and v4.2.1. We separated the effect of changing the regions scored from the effect of changing the answers in regions that stayed.

**In 40 of 41 comparisons for each type of DNA change, the regions scored made the bigger difference.** The exceptions were different. In 39 of 41 comparisons the result held for both types together.

![Scope share by variant class](scope_share.svg)

**How to read the figure.** Each dot represents one software result for one sample. Points to the right of 50% mean that changes in coverage mattered more. SNVs are single-letter changes. Indels are insertions or deletions.

## Why the distinction matters

For one sample, HG005, the overall score for indels rose only 0.003 percentage points. Removing some regions improved recall by 0.152 points. Adding others lowered it by 0.144 points. Those changes almost cancelled. Recall is the fraction of benchmark variants the software finds.

A fair comparison should identify the benchmark release and report what happened on the regions the two releases share.

<!-- page -->

## One prediction failed

We expected the new answers to lower recall in at least 90% of 28 submissions for HG003. That happened in 17 for single-letter changes and 18 for insertions and deletions. All 12 Illumina submissions lost recall in both groups. The typical loss for single-letter changes was 0.092 percentage points. The median change for PacBio and nanopore submissions was close to zero.

These submissions share data and software, and only two used nanopore alone. They describe this challenge in 2020. They cannot tell us which technology will perform best today.

## Were the new answers credible?

The updated benchmark recorded 2,850 single-letter changes in HG003 at positions the old benchmark treated as unchanged. Long reads supported 2,839 of the 2,849 positions with enough data. Results from two short-read methods differed sharply. DRAGEN found 87.1% of the 2,850 changes and DeepVariant found 12.4%.

In another sample, HG002, a complete genome assembly agreed at 2,486 of 2,487 usable positions. Some long-read technologies contributed to both the benchmark and the supporting evidence. Agreement cannot rule out shared errors.

The Element short-read check agreed at 114 of 1,999 positions with a call in HG002. It could not assign a genotype at 509 of 2,508 positions (20.3%). That crossed the study’s 20% threshold for a **limited result**.

## What the revision checked

| Check | Outcome |
| --- | --- |
| Results reconstructed from saved scores | 40/41 for each class and 39/41 for both |
| Manuscript checks | Selected table rows and statements compared with stored results |
| Bibliography | 17 records identified. Krusche’s notice is an Author Correction. |
| Earlier research | The Hansen supplement was examined. The Krusche and Olson 2026 supplements remain unchecked. |

**Open issue.** The original challenge check compared reference letters only in the newer regions. The corrected code checks both releases together. It has passed small test cases. The original 44 files still need that check. No scores were changed.

The study remains a draft. An outside researcher should review the method and the author should verify the interpretation, affiliation and disclosures before submission.
