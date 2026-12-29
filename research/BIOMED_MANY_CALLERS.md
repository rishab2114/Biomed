# Does the scope–truth result hold for 28 submissions, another person and v5.0q?

29 December 2026. [Plan, committed first](PREREG_MANY_CALLERS.md) · [Results](../benchmarks/aggregate/many_callers.json) · [Receipt](../benchmarks/receipts/many_callers.json) · [Code](run_many_callers.py)

**Yes for the main claim, no for a secondary one.** Four of five preregistered rules passed. The rule that newer truth lowers recall in at least 90% of submissions **failed**, so that claim is now limited to short-read callsets.

| Rule | SNV | Indel | Outcome |
|---|---|---|---|
| 1. Scope outweighs truth in ≥ 90% (HG003, 28 submissions, v3.3.2 → v4.2.1) | 27/28 | 27/28 | Passed |
| 2. SNV truth term lower for Illumina (12) than long reads (9) | p = 0.0007 | – | Passed |
| 3. Truth term negative in ≥ 90% | 17/28 | 18/28 | **Failed** |
| 4. Scope outweighs truth in ≥ 7 of 8 (HG004, a new person) | 8/8 | 8/8 | Passed |
| 5. Scope outweighs truth in ≥ 7 of 8 (HG002, v4.2.1 → v5.0q) | 8/8 | 8/8 | Passed |

All 44 planned scorings finished. None was excluded. One submission (YGOTK) had no usable QUAL and got a constant, as the plan allows.

## The new finding

On coordinates both releases assess, the revision treats technologies differently (median, HG003 SNVs, percentage points):

- **Illumina:** recall −0.092, precision +0.008.
- **PacBio, nanopore and combined:** recall about +0.001, precision about +0.101.

The likely reason is the 2,850 SNVs that v4.2.1 newly asserts (about 0.10% of shared truth). Callsets that miss them lose recall. Callsets that find them were charged false positives by v3.3.2.

## Exceptions

- **H9OJ3 (SNV):** two large scope terms almost cancel (+1.575 and −1.620), leaving less than the truth term.
- **4HL0B (indel):** all net effects are below 0.03 points.
- **TG5TE** is PacBio but aligned with BWA, and behaves like short reads. **KPXT2** is PacBio and unexplained. These readings are exploratory.

## Limits

Submissions share callers and the same reads, and all date from 2020. The counts describe this set. The p-value treats submissions as independent, so it is optimistic. Four Illumina labels were inferred from the methods; without them p = 0.003 (exploratory). Only two are nanopore. HG002–HG004 are one family.

## Evidence type

A preregistered new comparison on existing public data, scored and checked by the same team. Not an independent evaluation.
