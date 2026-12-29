# Are the variants newly asserted by GIAB v4.2.1 real? A model-free nanopore read check on HG002 and HG003 (preregistered)

> **Corrected 8 Dec after an independent audit.** The first HG003 receipt undercounted reads at some sites because CRAM handles dropped out silently. Both receipts were regenerated with per-CRAM counts, and both now match a samtools recount exactly on 639 audit sites. The decisions did not change. See "Audit" below and DISCUSSION.md, "Independent audit of the read check".

8 December 2026. A **preregistered check with a decision rule fixed in advance**. It was run once per sample after the read-access fault described below had been fixed.

| Item | Location |
| --- | --- |
| Plan, committed before any HG002 truth, callset or read data were inspected | [`PREREG_HG002_READ_SUPPORT.md`](PREREG_HG002_READ_SUPPORT.md) |
| Runner (site sets, read counting, RTG split run for DRAGEN) | [`run_read_support.py`](run_read_support.py) |
| Receipts: one row per site with depth, ALT reads, genotype, stratum and DRAGEN status, plus read provenance (ETag, size, `.crai` SHA-256) | [`read_support_hg002.json.gz`](../benchmarks/receipts/read_support_hg002.json.gz) · [`read_support_hg003.json.gz`](../benchmarks/receipts/read_support_hg003.json.gz) |
| Analysis and decision | [`evaluate_read_support.py`](evaluate_read_support.py) → [`read_support.json`](../benchmarks/aggregate/read_support.json) |

**Follow-up, 29 December 2026:** a [genotype-aware recount](BIOMED_GENOTYPE_RECOUNT.md) agrees with HiFi at 99.9% of these sites, but with Element short reads at only 6%.

## Why this check

The [earlier HG003 check](BIOMED_ORTHOGONAL_SUPPORT.md) used DeepVariant ONT calls. DeepVariant's models are trained on GIAB truth, and on HG002 most ONT callers are trained against the v4.2.1 labels themselves. This check uses **no variant-calling model**. It counts nanopore reads that carry the asserted allele.

## Method (fixed in the plan)

- **Reads:** ONT R10.4.1 SUP-basecalled pass CRAMs, GIAB 2023.05 open-data release: 2 flowcells for HG002 and 3 for HG003. These reads postdate v4.2.1.
- **Read filters:** primary alignments with MAPQ ≥ 20, base quality ≥ 10.
- **Site sets:** v4.2.1 SNVs inside the shared BED.
  - *Newly asserted:* no v3.3.2 record within 10 bp.
  - *Control:* a seeded sample (seed 20261208) of 3,000 identical long-standing SNVs per stratum, inside and outside difficult regions.
- **Thresholds:** a site is *evaluable* at depth ≥ 10. It is *supported* with ≥ 3 ALT reads making up ≥ 20% of the depth.
- **Decision:**
  - **A** if s_new ≥ 0.9 × s_ctrl, where the control is reweighted to the newly asserted strata mix.
  - **B** if s_new < 0.5 × s_ctrl.
  - Otherwise **inconclusive**.
  - The result is *limited* if more than 20% of newly asserted sites are not evaluable.

## Result

| | HG002 (primary) | HG003 (secondary) |
| --- | ---: | ---: |
| Newly asserted SNVs | 2,508 | 2,850 |
| … in difficult regions | 99.8% | 99.9% |
| Not evaluable (depth < 10), newly asserted | 0.0% | 0.04% (1 site) |
| Median depth, newly asserted / control | 79 / 78 | 64 / 62 |
| **Supported by nanopore reads, newly asserted** | **100.0%** (2,508 of 2,508) | **99.6%** (2,839 of 2,849) |
| Supported, control (reweighted) | 99.97% | 99.97% |
| **Ratio (threshold 0.9)** | **1.000** | **0.997** |
| **Preregistered decision** | **A** | **A** |
| Found by DRAGEN (short reads), newly asserted / control | 82.0% / 99.9% | 87.1% / 99.9% |

**Decision:** both samples give **Reading A**, and neither result is limited. On HG002 every one of the 2,508 SNVs that v4.2.1 newly asserts is supported by nanopore reads. On HG003, 10 are not supported: 8 sit within 200 bp at chr10:46,488,932–46,489,121, a ninth 2 kb away, and the tenth at chr10:47,924,427.

### Agreement with the earlier DeepVariant-based HG003 check

The two methods agree. The model-free count gives 99.6% support, the DeepVariant ONT calls gave 98.2%, and both give Reading A. All 10 SNVs without read support are among the 52 that DeepVariant ONT also did not support. Of the other 42 DeepVariant-unsupported SNVs, 41 have read support and 1 is not evaluable. So the earlier list overstated the candidate errors, probably because a calling model rejects some sites that the raw reads do carry.

### Descriptive (not preregistered): allele fractions

A paralogous copy mis-mapped onto a site can push the ALT fraction past 20% without the variant being real, and such sites would usually sit well below 0.5. To check for this, I compared ALT read fractions at evaluable difficult-region sites.

| | HG002 newly asserted | HG002 control | HG003 newly asserted | HG003 control |
| --- | ---: | ---: | ---: | ---: |
| Heterozygous sites | 2,438 | 1,899 | 2,802 | 1,839 |
| Median ALT fraction (IQR) | 0.50 (0.45–0.55) | 0.49 (0.45–0.54) | 0.49 (0.44–0.54) | 0.49 (0.44–0.55) |
| Below 0.35 | 2.9% | 1.9% | 4.1% | 3.0% |
| Homozygous-ALT median | 1.00 | 1.00 | 0.98 | 1.00 |

The newly asserted heterozygous sites look like ordinary heterozygous SNVs, centred on 0.5. There is a slight excess of low fractions: 1.0 point more than the control on HG002 and 1.1 points more on HG003. That excess is small and is left as a lead.

### What "supported" means, and genotype fit (descriptive, added 9 December)

The preregistered rule asks only whether enough reads carry an asserted **ALT** allele. It does not test the asserted genotype. An external audit showed synthetic cases it would pass: a homozygous-ALT site with 80% reference reads, and a 1/2 site with one ALT allele absent. So "supported" in this report means *ALT-allele support*.

To see how far genotypes also fit, an evaluable site counts as genotype-consistent when its ALT fraction is 0.2–0.8 for a heterozygous call or ≥ 0.8 for homozygous ALT ([aggregate](../benchmarks/aggregate/read_support.json), `genotype_consistency`).

| | HG002 newly asserted | HG002 control | HG003 newly asserted | HG003 control |
| --- | ---: | ---: | ---: | ---: |
| Heterozygous, fraction 0.2–0.8 | 2,442 / 2,442 | 3,787 / 3,789 | 2,795 / 2,805 | 3,691 / 3,692 |
| Homozygous ALT, fraction ≥ 0.8 | 65 / 65 | 2,194 / 2,198 | 42 / 44 | 2,300 / 2,306 |
| Multiallelic (1/2), not split by allele | 1 | 3 | 0 | 2 |

The 10 heterozygous HG003 misfits are the 10 unsupported sites. The two homozygous ones have ALT fractions of 0.78 and 0.79. So beyond ALT presence, the asserted genotypes also fit the reads at almost every site. The multiallelic sites cannot be checked per allele, because the receipt sums reads over the asserted ALTs.

**Decision guard.** The audit also showed that `decision(0, 0)` returned A, because 0 ≥ 0.9 × 0. A ratio is meaningless when the method fails on known variants, so the rule now returns inconclusive unless the control's support is at least 0.9. This guard was added after the fact and is not preregistered. It changes nothing here, since the controls are at 99.97%.

## Read-access fault: what happened and how validity was checked

This is recorded in DISCUSSION.md (8 December).

- **The fault.** In the first complete HG003 run, a network reconnect left open CRAM handles silently returning zero coverage, so 4,925 of 8,850 sites had depth 0.
- **Disclosure.** That receipt was deleted. I had applied the rule to it before spotting the fault; it gave A with 59% not evaluable, which is not a result.
- **The fix.** Zero coverage now reopens the handle and retries, and resumed runs recount every zero-depth site. The counting rules are unchanged.
- **Validity check.** This was added after the fault and is reported in the aggregate. Long-standing SNVs outside difficult regions should almost all be evaluable. In the final receipts 0.0% of them are not, on both samples. No site has zero depth except 5 HG002 control sites in difficult regions; these stayed at 0 after fresh handles, which is consistent with no read passing MAPQ ≥ 20.

## Audit: a second dropout, found and fixed

An independent audit (8 December) recounted a seeded sample of sites (seed 777; 311 HG002, 328 HG003) with `samtools mpileup` under the same filters ([`research/audit_read_support/`](audit_read_support/)).

- **What it found.** HG002 matched exactly. On HG003, 72 of 328 sites were short by a whole CRAM's reads: a *reopened* handle could also return nothing after a network fault, and the first fix accepted that second zero. Every resulting class change went against support.
- **The fix.** Counts are now kept per CRAM (`depth_by_cram` in the receipts). A zero from any CRAM is retried on fresh handles with backoff, then re-verified in two fresh-process passes.
- **After the rerun.** Both receipts match samtools exactly on every audit site (311 of 311 and 328 of 328, depth and ALT reads). No site has a zero from one CRAM next to depth ≥ 10 in another. The HG002 aggregate was unchanged. HG003 moved from 11 to 10 unsupported and from 0.4% to 0.04% not evaluable, and its decision stayed A.

## What this means for the note

1. **Two samples now.** On HG002 as well as HG003, the variants that v4.2.1 adds inside the shared confident regions are real by independent long-read evidence. So the older release's lenience in difficult regions is not specific to one sample.
2. **No calling model is needed for the conclusion.** The HG003 result no longer rests on a model trained on GIAB-era truth.
3. **Short-read callers miss these variants.** DRAGEN misses 18% of them on HG002 and 13% on HG003. Under v3.3.2 those misses cost nothing.
4. **Candidate v4.2.1 errors shrink.** For HG003 SNVs the list drops from 52 to 10, all of them also DeepVariant-unsupported and 9 of them in one 3-kb cluster on chr10. HG002 has none.

## Limits

- **Shared mapping artifacts.** Reads were aligned to the same reference. In segmental duplications a mapping artifact shared with v4.2.1's inputs cannot be fully excluded. The MAPQ filter and the allele fractions near 0.5 make it unlikely, not impossible.
- **A ceiling effect.** The control's support is about 99.9%, so the test cannot resolve small differences between sets. It separates "real" from "largely not real", which is what the plan asked.
- **SNVs only.** Indels were not assessed.
- **Read source.** One ONT release and one basecaller for each sample.
- **The fault.** It is the reason the sanity fields exist. A future rerun should check them first, and repeat the samtools comparison.
- **Partial undercounts.** The retry logic catches zero counts, not partial ones. As a check (9 December), each CRAM's count was compared with its usual share of depth at every site with depth ≥ 30. Seven of about 17,300 sites fell more than 4 SD low; a `samtools mpileup` recount reproduced every one of them exactly, so they are real flowcell coverage differences.
- **Genotypes.** The rule tests ALT presence (see above). The genotype fit is descriptive.
