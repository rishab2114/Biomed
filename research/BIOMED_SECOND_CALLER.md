# Second caller: the reference-version decomposition with DeepVariant on HG003 (preregistered)

4 December 2026. This is a **preregistered independent replication with a second caller family**, scored once.

| Item | Location |
| --- | --- |
| Plan, committed before scoring | [`PREREG_SECOND_CALLER.md`](PREREG_SECOND_CALLER.md), commit `461ab14` |
| Locked inputs | [`replication_manifest_deepvariant.json`](replication_manifest_deepvariant.json) |
| Runner (the unchanged release pipeline with a different manifest) | [`run_second_caller.py`](run_second_caller.py) |
| Score receipt | [`second_caller_results.json`](second_caller_results.json) |
| Decomposition | `second_caller` block of [`reference_version_uncertainty.json`](../benchmarks/aggregate/reference_version_uncertainty.json) |

## Inputs and checks

**Correction to the plan's wording (review, same day).**
- The plan says the callset's SHA-256 would be pinned in the manifest "after download and before scoring". It was computed before scoring, but the manifest was committed together with the results (`df8078c`), so git history cannot prove the order.
- What *is* provable: the publisher's MD5 was in the plan committed before scoring (`461ab14`), and the scored file matches it. So the input was fixed in advance by that hash.

- **Callset:** DeepVariant 1.10.0 WGS on HG003, 35× NovaSeq PCR-free, from Google's public case-study output. It matched the published MD5 `cda1e3f8863069276b512ca971551b92`.
- **Truth sets:** GIAB v3.3.2 and v4.2.1, the same hashed files as the DRAGEN run.
- **Integrity:**
  - The sample label in the VCF is `HG003`.
  - The REF check against the common GRCh38 FASTA found 0 mismatches in 7,368,854 autosomal query records, 3,437,117 v3.3.2 records and 4,000,097 v4.2.1 records.
  - RTG reported no complexity exclusions.

## Result: recall, in percentage points

| Caller | Class | Headline | Old-scope restriction | Truth (shared) | New-scope expansion | Scope share |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| DeepVariant | SNV | −0.555 | +0.031 | **−0.088** | −0.498 | 84.1% |
| DeepVariant | Indel | −0.161 | +0.210 | **−0.029** | −0.342 | 82.1% |
| DRAGEN (earlier) | SNV | −0.160 | +0.029 | −0.011 | −0.177 | 92.9% |
| DRAGEN (earlier) | Indel | +0.017 | +0.130 | −0.006 | −0.106 | 80.2% |

False negatives on the shared coordinates, v3.3.2 → v4.2.1:

| Class | DeepVariant | DRAGEN |
| --- | ---: | ---: |
| SNV | 1,070 → 3,544 | 417 → 735 |
| Indel | 892 → 1,013 | 514 → 538 |

## Verdict against the plan

1. **Primary: scope dominates. Pass.** For both classes, |scope| > |truth|: 84% and 82% of the movement.
2. **Secondary: the truth term is negative. It is, for both classes.**
   - The plan named a confound that should push the term *positive*: DeepVariant is trained against v4.2.1 truth on other samples.
   - The term is negative anyway, and 3–8 times larger than DRAGEN's.
   - So "on identical coordinates the newer truth set is harsher" now holds for two caller families. **Its size depends on the caller.**
3. **Sanity check: pass.**
   - RTG recall against v4.2.1 matches Google's own hap.py summary within 0.0002 points for SNVs (99.3758 against 99.3756) and 0.008 points for indels (99.4154 against 99.4238).
   - The truth totals agree to within 16 SNVs and 83 indels. The remaining gap is the expected comparator and contig differences.

## What this changes

- **Gate 4 of the [publication readiness check](PUBLICATION_READINESS_REFERENCE_VERSION.md) is closed:** the main claim holds for a second caller.
- **Comparing callers across releases inherits this problem.** The truth term differs by caller (−0.088 against −0.011 for SNVs). A cross-release comparison of two callers is therefore also not neutral: the release revision penalised DeepVariant more than DRAGEN on the same coordinates. This is only one sample, so it is a reason to look, not a finding.
- **Still open:** why the truth term is larger for DeepVariant. The mechanism split (gate 5) is the next step: which of the 2,474 extra SNV false negatives are genotype relabels, representation changes or newly asserted records.

## Limits

- One sample for the second caller.
- The DeepVariant training set is taken from its documentation and was not verified here.
- Two callers do not span the space of short-read callers.
