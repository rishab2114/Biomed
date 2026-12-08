# How much of a change in "variant-calling accuracy" is the benchmark itself? A version-vector decomposition across four GIAB samples

4 December 2026.

- **Type:** reanalysis of committed receipts. Nothing was rerun.
- **Code:** [`evaluate_reference_version_uncertainty.py`](evaluate_reference_version_uncertainty.py).
- **Output:** [`reference_version_uncertainty.json`](../benchmarks/aggregate/reference_version_uncertainty.json).
- **Check:** `python3 -m research.evaluate_reference_version_uncertainty --check`.

## Prior work and what this note adds

A short prior-art check on 4 December 2026 used OpenAlex, PubMed and web search. It found the following.

- **The conceptual framework is published.** Lin (2026) argues that a performance claim for a molecular examination must carry a *joint version vector*: software, parameters, thresholds and reference data. He also argues that its denominator must be defined at the same result layer as the claim. ["From reference materials to examination results: a specification-anchored framework for version-defined qualitative properties", Research Square preprint, doi:10.21203/rs.3.rs-10833905/v1](https://doi.org/10.21203/rs.3.rs-10833905/v1). This note does **not** claim the framing as new.
- **The underlying problem is named.** Dong and Zheng (2025) pose how to define reference values and their uncertainty for nominal properties such as genomic variants ([doi:10.59161/nfzk1459](https://doi.org/10.59161/nfzk1459)).
- **A related somatic study exists.** Hasan (2026) reports a frozen somatic benchmark in which performance depends on benchmark context ([doi:10.21203/rs.3.rs-11210923/v1](https://doi.org/10.21203/rs.3.rs-11210923/v1)).
- **Metrology vocabulary.** The vocabulary for nominal properties and examination uncertainty comes from IFCC–IUPAC ([doi:10.1515/pac-2011-0613](https://doi.org/10.1515/pac-2011-0613)) and from Mari, Narduzzi, Nordin and Trapmann (2019) on foundations of uncertainty for nominal properties ([doi:10.1016/j.measurement.2019.107397](https://doi.org/10.1016/j.measurement.2019.107397)).
- **What was not found:** an empirical study that splits germline accuracy changes between GIAB releases into a scope part and a truth part across several samples.

That empirical decomposition is this note's contribution. It is modest, and the check was not a systematic review. GIAB's own internal analyses may already contain it.

## Design

Within each sample, everything except the benchmark release is held fixed:

- one public DRAGEN query VCF;
- RTG Tools 3.12.1 with genotype matching and the final ROC row;
- one reference FASTA.

| Sample | Old release | New release |
| --- | --- | --- |
| HG002 | v4.2.1 | v5.0q draft |
| HG003, HG005, HG007 | v3.3.2 | v4.2.1 |

The release is split into two components:

- **Scope:** which coordinates are assessable.
- **Truth:** what the release asserts within those coordinates.

The headline change is new truth on the new BED minus old truth on the old BED. It splits exactly into three terms:

1. old truth on the shared BED − old truth on the old BED;
2. **new truth − old truth on the shared BED**, the only term where the coordinates are held fixed;
3. new truth on the new BED − new truth on the shared BED.

Terms 1 and 3 together are the scope effect. Term 2 is the truth effect.

## Result: recall, in percentage points

| Sample | Class | Headline change | Old scope restriction | Truth change on shared coordinates | New scope expansion | Share of movement from scope |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| HG002 | Indel | **−3.296** | +0.056 | −0.013 | **−3.338** | 99.6% |
| HG002 | SNV | −0.431 | +0.118 | −0.025 | −0.524 | 94.2% |
| HG003 | Indel | +0.017 | +0.130 | −0.006 | −0.106 | 80.2% |
| HG003 | SNV | −0.160 | +0.029 | −0.011 | −0.177 | 92.9% |
| HG005 | Indel | +0.003 | +0.152 | −0.006 | −0.144 | 59.3% |
| HG005 | SNV | −0.143 | +0.018 | −0.003 | −0.158 | 97.9% |
| HG007 | Indel | −0.094 | +0.109 | −0.013 | −0.190 | 86.7% |
| HG007 | SNV | −0.171 | +0.025 | −0.006 | −0.191 | 96.6% |

The last column is |scope| / (|scope| + |truth|).

### Findings

1. **Scope dominates.** In 8 of 8 sample-class pairs, most of the movement comes from *which regions are scored*: 59% to 99.6%.
   - The HG002 indel drop of 3.3 points is almost entirely the v5.0q draft adding regions. It brings 58% more truth indels (525,394 → 831,515), and recall in those new regions is about 91%.
   - So a statement like "the caller's indel recall fell 3.3 points" is a statement about the benchmark, not the caller.
2. **A near-zero headline can hide opposing movements.** For HG003 and HG005 indels the headline change is close to zero: +0.017 and +0.003. Underneath it, restricting to the shared regions raised recall by 0.13–0.15 points, and the new regions lowered it by 0.11–0.14 points.
   - A stable headline number therefore does **not** show that the reference did not matter.
   - This supports Lin's point that the denominator must be stated with the claim.
3. **On identical coordinates, the newer truth set was always slightly harsher.** The truth term is negative in all 8 cases, between −0.003 and −0.025 points. False-negative counts on the shared coordinates rose in all 8 as well; for example HG003 SNVs went from 417 to 735 and HG002 SNVs from 3,238 to 4,060.
   - A sign test over the 8 gives p = 0.008. But the 8 cases are not independent: they use two release pairs and one caller family, so this p-value overstates the evidence.
   - The effect is small next to scope. But it is the part a "same regions" comparison does not remove, and it is the closest thing here to the *examination uncertainty of the reference itself*.
4. **Precision tells a related but different story.** The truth term for precision is small and positive everywhere: +0.001 to +0.089 points. For HG002 indels, the −2.2-point headline precision change is again mostly scope.

### What the numbers can and cannot support

- **Truth term versus sampling noise.** The truth term for HG002 indels, −0.013 points, is about the same size as a binomial half-width for one recall value (±0.012 points). Such an interval does not fit a paired comparison of one fixed callset. But it shows the term is too small to matter for most decisions. The false-negative counts are exact, not estimates.
- **Mechanism.** *Update, 8 December:* for HG003, with rules fixed in advance, the truth term is almost entirely variants newly asserted by v4.2.1 where v3.3.2 asserted the reference genotype. Representation changes are negligible ([report](BIOMED_TRUTH_MECHANISM.md)). Block-bootstrap intervals exclude zero for every term. A [preregistered long-read check](BIOMED_ORTHOGONAL_SUPPORT.md) then found that independent nanopore reads confirm 98.2% of those SNVs, 99.9% of which lie in difficult regions. So finding 3 is best read as **v3.3.2's own false reference calls in difficult regions**, corrected by v4.2.1.
- **Scope of the evidence.** There are two release pairs, and HG002's pair includes a draft release. *Update, same day:* a [preregistered second caller](BIOMED_SECOND_CALLER.md) (DeepVariant, HG003) replicated findings 1 and 3. Scope was 84% and 82% of the movement; the truth term was −0.088 (SNV) and −0.029 (indel) points, larger than DRAGEN's.

## Recommendation for anyone reporting variant-calling accuracy

These follow directly from the decomposition. They are an application of Lin's framework, not a new standard.

1. State the full version vector with every accuracy number: truth VCF, BED, comparator and version, reference FASTA, and scoring policy.
2. When comparing across releases, report all three terms, not just the headline change.
3. Treat the truth term on shared coordinates as a lower bound on reference-attributable change. Treat the headline change as uninterpretable without the scope terms.

## Audit notes from this session

- Every value in this note was recomputed from the receipts. The HG002 values match the published report exactly: −3.296, −0.013 and −0.685 points, the last on shared difficult regions.
- **Correction to an earlier claim in this repository.** The [cross-field report](BIOMED_CROSS_FIELD_BRIDGE.md) lists "reference materials + short reads" as unexplored in PubMed before 2022. That is an artifact of exact-phrase matching: GIAB itself is a NIST reference-material program for short- and long-read sequencing. The example is withdrawn as evidence of novelty. See the DISCUSSION.md entry of this date.
