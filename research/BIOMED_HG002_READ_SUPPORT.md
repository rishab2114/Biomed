# Are the variants newly asserted by GIAB v4.2.1 real? A model-free nanopore read check on HG002 and HG003 (preregistered)

> **Correction in progress (8 Dec, audit):** the HG003 receipt below undercounts reads at some sites because CRAM handles dropped out silently. The decision is not expected to change, since the bias is against support, but the HG003 numbers in this report are being regenerated. See DISCUSSION.md, "Independent audit of the read check".

8 December 2026. A **preregistered check with a decision rule fixed in advance**. It was run once per sample after the read-access fault described below had been fixed.

| Item | Location |
| --- | --- |
| Plan, committed before any HG002 truth, callset or read data were inspected | [`PREREG_HG002_READ_SUPPORT.md`](PREREG_HG002_READ_SUPPORT.md) |
| Runner (site sets, read counting, RTG split run for DRAGEN) | [`run_read_support.py`](run_read_support.py) |
| Receipts: one row per site with depth, ALT reads, genotype, stratum and DRAGEN status, plus read provenance (ETag, size, `.crai` SHA-256) | [`read_support_hg002.json.gz`](../benchmarks/receipts/read_support_hg002.json.gz) · [`read_support_hg003.json.gz`](../benchmarks/receipts/read_support_hg003.json.gz) |
| Analysis and decision | [`evaluate_read_support.py`](evaluate_read_support.py) → [`read_support.json`](../benchmarks/aggregate/read_support.json) |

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
| Not evaluable (depth < 10), newly asserted | 0.0% | 0.4% |
| Median depth, newly asserted / control | 79 / 78 | 61 / 60 |
| **Supported by nanopore reads, newly asserted** | **100.0%** (2,508 of 2,508) | **99.6%** (2,829 of 2,840) |
| Supported, control (reweighted) | 99.97% | 99.90% |
| **Ratio (threshold 0.9)** | **1.000** | **0.997** |
| **Preregistered decision** | **A** | **A** |
| Found by DRAGEN (short reads), newly asserted / control | 82.0% / 99.9% | 87.1% / 99.9% |

**Decision:** both samples give **Reading A**, and neither result is limited. On HG002 every one of the 2,508 SNVs that v4.2.1 newly asserts is supported by nanopore reads. On HG003, 11 are not supported.

### Agreement with the earlier DeepVariant-based HG003 check

The two methods agree. The model-free count gives 99.6% support, the DeepVariant ONT calls gave 98.2%, and both give Reading A. Of the 11 SNVs without read support, 10 are among the 52 that DeepVariant ONT also did not support. Of the other 42 DeepVariant-unsupported SNVs, 41 have read support and 1 is not evaluable. So the earlier list overstated the candidate errors, probably because a calling model rejects some sites that the raw reads do carry.

### Descriptive (not preregistered): allele fractions

A paralogous copy mis-mapped onto a site can push the ALT fraction past 20% without the variant being real, and such sites would usually sit well below 0.5. To check for this, I compared ALT read fractions at evaluable difficult-region sites.

| | HG002 newly asserted | HG002 control | HG003 newly asserted | HG003 control |
| --- | ---: | ---: | ---: | ---: |
| Heterozygous sites | 2,438 | 1,899 | 2,793 | 1,839 |
| Median ALT fraction (IQR) | 0.50 (0.45–0.55) | 0.49 (0.45–0.54) | 0.49 (0.44–0.54) | 0.50 (0.44–0.55) |
| Below 0.35 | 2.9% | 1.9% | 5.6% | 3.9% |
| Homozygous-ALT median | 1.00 | 1.00 | 0.98 | 1.00 |

The newly asserted heterozygous sites look like ordinary heterozygous SNVs, centred on 0.5. There is a slight excess of low fractions: 1.0 point more than the control on HG002 and 1.7 points more on HG003. That excess is small and is left as a lead.

## Read-access fault: what happened and how validity was checked

This is recorded in DISCUSSION.md (8 December).

- **The fault.** In the first complete HG003 run, a network reconnect left open CRAM handles silently returning zero coverage, so 4,925 of 8,850 sites had depth 0.
- **Disclosure.** That receipt was deleted. I had applied the rule to it before spotting the fault; it gave A with 59% not evaluable, which is not a result.
- **The fix.** Zero coverage now reopens the handle and retries, and resumed runs recount every zero-depth site. The counting rules are unchanged.
- **Validity check.** This was added after the fault and is reported in the aggregate. Long-standing SNVs outside difficult regions should almost all be evaluable. In the final receipts 0.0% (HG002) and 0.17% (HG003) of them are not. No site has zero depth except 5 HG002 control sites in difficult regions; these stayed at 0 after fresh handles, which is consistent with no read passing MAPQ ≥ 20.

## What this means for the note

1. **Two samples now.** On HG002 as well as HG003, the variants that v4.2.1 adds inside the shared confident regions are real by independent long-read evidence. So the older release's lenience in difficult regions is not specific to one sample.
2. **No calling model is needed for the conclusion.** The HG003 result no longer rests on a model trained on GIAB-era truth.
3. **Short-read callers miss these variants.** DRAGEN misses 18% of them on HG002 and 13% on HG003. Under v3.3.2 those misses cost nothing.
4. **Candidate v4.2.1 errors shrink.** For HG003 SNVs the list drops from 52 to 11, of which 10 are also DeepVariant-unsupported. HG002 has none.

## Limits

- **Shared mapping artifacts.** Reads were aligned to the same reference. In segmental duplications a mapping artifact shared with v4.2.1's inputs cannot be fully excluded. The MAPQ filter and the allele fractions near 0.5 make it unlikely, not impossible.
- **A ceiling effect.** The control's support is about 99.9%, so the test cannot resolve small differences between sets. It separates "real" from "largely not real", which is what the plan asked.
- **SNVs only.** Indels were not assessed.
- **Read source.** One ONT release and one basecaller for each sample.
- **The fault.** It affected only the deleted receipt, but it is the reason the sanity fields exist. A future rerun should check them first.
