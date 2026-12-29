# Are the variants newly asserted by GIAB v4.2.1 real? An independent long-read check (HG003, preregistered)

> **Status, 29 Dec 2026.** Still valid, and extended by the model-free [read-support check](BIOMED_HG002_READ_SUPPORT.md), the [genotype recount](BIOMED_GENOTYPE_RECOUNT.md) and the [assembly check](BIOMED_ASSEMBLY_CHECK.md). The model-free count left 10 unsupported HG003 SNVs, against 52 in this check.

8 December 2026. A **preregistered check with a decision rule fixed in advance**, run once.

| Item | Location |
| --- | --- |
| Plan, committed before the long-read data were downloaded | [`PREREG_ORTHOGONAL_SUPPORT.md`](PREREG_ORTHOGONAL_SUPPORT.md), commit `a4b5ded` |
| Runner (2 new RTG runs plus a site classification over both truth sets) | [`run_orthogonal_support.py`](run_orthogonal_support.py) |
| Receipt: counts per site set, stratum and callset, plus the list of sites ONT does not support | [`orthogonal_support.json.gz`](../benchmarks/receipts/orthogonal_support.json.gz) |
| Analysis and decision | [`evaluate_orthogonal_support.py`](evaluate_orthogonal_support.py) → [`orthogonal_support.json`](../benchmarks/aggregate/orthogonal_support.json) |

## Inputs

- **Independent evidence:** DeepVariant 1.10.0 on HG003 ONT R10.4 (Google case-study output; MD5 matched).
  - The GIAB v4.2.1 README lists ONT only for excluding regions, not as a source of variant calls.
- **Not independent:** DeepVariant 1.10.0 on HG003 PacBio HiFi (MD5 matched).
  - PacBio CCS calls were inputs to v4.2.1, so this agreement is partly circular. It is shown only for comparison.
- **Sites:** all v4.2.1 truth records starting inside the shared BED.
  - *Newly asserted:* no v3.3.2 record starts within 10 bp.
  - *Long-standing (control):* the v3.3.2 record is identical.
  - 159 changed records fit neither set and are excluded.

## Stop rule

The newly asserted sites missed by the short-read callers had to reproduce the mechanism analysis's "absent" counts exactly. Three of the four counts matched exactly: DRAGEN SNV 369, DRAGEN indel 32 and DeepVariant SNV 2,496.

DeepVariant indels gave 126 against 128. The two missing records were found before any result was read:

- **The records:** both are deletions (chr3:19855745 and chr17:14756245).
- **The cause:** the VCF anchor base sits 1 bp outside the shared BED while the deleted bases overlap it. RTG evaluates such records, but this plan's site sets require the start to be inside the BED.
- **Handling:** the exception is written into the code with both records named.

## Result

### SNVs: the preregistered decision

| | Newly asserted | Long-standing (control) |
| --- | ---: | ---: |
| Sites | 2,850 | 2,807,479 |
| **In difficult regions** (low mappability or segmental duplication) | **99.9%** | 3.7% |
| **Supported by ONT** (independent) | **98.2%** | 99.9% (reweighted to the same strata) |
| Supported by HiFi (not independent) | 98.6% | 99.9% |
| Found by DRAGEN (short reads) | 87.1% | 99.9% |
| Found by DeepVariant (short reads) | **12.4%** | 99.3% |

**Decision:** the ONT support ratio is 0.982 (threshold 0.9), so **Reading A** applies. The newly asserted SNVs are supported by an independent technology about as often as long-standing ones.

### Indels (descriptive; no decision rule)

| | Newly asserted | Long-standing |
| --- | ---: | ---: |
| Sites | 160 | 417,175 |
| In difficult regions | 87.5% | 1.0% |
| Supported by ONT | 93.7% | 98.5% (reweighted) |
| Supported by HiFi | 96.8% | — |
| Found by DRAGEN | 79.7% | — |
| Found by DeepVariant | 20.3% | — |

## What this means for the note

1. **The truth term is the older benchmark's own error, now corrected.**
   - On HG003, v3.3.2 asserted the reference genotype at about 2,850 SNV sites inside its high-confidence regions where there is in fact a variant.
   - Independent nanopore reads confirm 98% of them, and almost all lie in low-mappability or segmental-duplication regions.
   - So "the newer truth set is harsher on identical coordinates" really means **"the older truth set was too lenient in difficult regions it called confident."**
   - This is a measured lower bound on the error of a GIAB release inside its own confident regions, which is the reference's own examination uncertainty that the note set out to describe.
2. **It explains the caller difference.**
   - DeepVariant (short-read model) finds only 12% of these real variants; DRAGEN finds 87%.
   - Under v3.3.2, missing these variants cost a caller nothing, because the benchmark said "no variant" there. A caller that *found* them was instead charged false positives.
   - So an old benchmark can hide, and even invert, a real difference between callers in difficult regions. *Why* DRAGEN does better there was not tested.
3. **Residue for GIAB.** The receipt lists all 64 newly asserted sites that ONT does not support: 52 SNVs, 10 indels and 2 boundary records. These are candidates for errors in v4.2.1 itself.

## Limits

- **One sample**, and **one caller family** for the long-read evidence.
- **Model bias.** DeepVariant's ONT model is trained on v4.2.1-era truth from other samples. That could bias it toward v4.2.1-like calls, but the reads themselves are independent.
- **ONT and indels.** ONT indel calls are weaker in homopolymers, so the indel numbers are descriptive only.
- **HiFi is circular,** and is not counted as confirmation.
- **Shared mapping artifacts.** Almost all sites are in segmental duplications. If ONT alignments and v4.2.1's inputs shared the same mis-mapping there, agreement would not be confirmation. Long reads make that less likely, not impossible. Long-read calls from a different caller family, or GIAB curation, would test it.
