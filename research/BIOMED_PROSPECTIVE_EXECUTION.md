# BioMed proposal execution and evidence audit

Three computational follow-ups ran on public human-genomics benchmark data. A larger retrieval run also produced proposals for 36 frozen questions across the 10,000-paper corpus. The main failure was evidence relevance. In the internal spot-check, zero of 12 selected source passages directly supported the proposed benchmark limitation.

## What we ran

The earlier 11-card pilot underwent an [internal feasibility screen](PROPOSAL_TRIAGE.md). Three cards lacked declared inputs. Five more required data or a comparison that the current receipts could not provide. Three permitted a narrower analysis. The same reviewers who authored this work did the triage. Independent scoring is pending.

| Follow-up | Result | Scope |
| --- | --- | --- |
| Predict difficult-region recall using a separate genome for training | Applying a variant-type offset estimated on HG003 reduced HG004 mean absolute error from **6.66 to 5.98 percentage points**. Improvement was **0.67 points** with a submission-clustered 95% interval of **0.31 to 1.03**. Reversing the genomes improved error by **0.77 points**. | 64 submissions and 128 prediction rows in the primary split. HG003 and HG004 belong to the same benchmark family. This is a test of stratification, with broader transfer still open. |
| Harmonize evaluation regions across releases | Five of six sample-by-variant comparisons had smaller gaps under shared regions, and two reversed direction. On SNPs, the three release-specific gaps ranged from **−0.171 to −0.143 points**, compared with **−0.011 to −0.003** on shared regions. | The query and GRCh38 build were held fixed within each sample. This is a comparison of region choices across benchmark releases. Causal attribution remains open. |
| Check whether the aggregate HG002 gap survives a scorer change | Shared-difficult indel recall shifted by **−0.692 points with RTG** and **−0.706 with hap.py xcmp**. The two estimates differed by **0.014 points**. The differences for both SNPs and indels met the **0.10-point** comparison criterion and had matching signs. | This reuses archived aggregate score receipts. Localized or representation-specific disagreement needs paired call-level outputs. |

The protocol was saved before running these analyses. The public precisionFDA table was downloaded and checked against its pinned SHA-256, and the other outcomes were recomputed from stored denominators and score receipts. A repeated run reproduced the output byte for byte. [Protocol](PROSPECTIVE_EXECUTION_PROTOCOL.md) · [Per-observation output](prospective_execution.json) · [Public challenge analysis archive](https://doi.org/10.5281/zenodo.6384789)

### Structured negative controls

The exact-score verifier accepted all four valid release-gap claims and rejected or abstained on all 32 constructed negatives. The negatives used authentic measured values with wrong sample, region, reference, scorer, metric, or variant class, plus reversed signs and missing endpoints. A number-only comparison accepted 24 of the negatives. These controls test context and arithmetic on structured receipts. They leave judgment of free-text scientific support to the separate evidence review.

## Open-corpus retrieval and evidence fit

The frozen questions span six families of computational testing. All three ranking arms looked across 10,000 indexed titles and produced three candidates per question. The nested arm could also traverse archived Methods-to-Results or Methods-to-Discussion bridges at the 0.65 cosine cutoff. The shuffled arm permuted paper identities to preserve the graph's connectivity pattern. Drafts shared a small, fixed library of source-backed methods and filtered that library by each question's declared inputs. An open paper search does not make this a test of unconstrained method generation.

| Output | Count |
| --- | ---: |
| Frozen questions | 36 |
| Indexed paper titles | 10,000 |
| Shortlisted papers with at least one verified archived passage | 123/123 |
| Candidate slots filled per arm | 108/108 |
| Unique cards after pooling the three arms | 117 |
| Nested cards that hybrid did not surface | 9 across 8 questions |

The shuffled arm returned the same top-three proposal sets as hybrid on all 36 questions. It therefore did not provide a comparably active rerouting control. The nine additions are evidence of changed retrieval. Scientific improvement remains unmeasured.

### Passage-selection check

I drew two different tasks from each family by hashing the original proposal IDs, without reading the ranking-arm key for the relevance judgments. The review looked at the actual selected sentences in their source sections. I then held the paper shortlists fixed and increased the passage pool from **228 to 2,892** verified or source-located passages. This gave each question up to 12 additional source sentences per available section type per paper, plus the archived representatives.

| Internal reading of the same 12 task-paper pairs | Archived representatives | Broader passage selection |
| --- | ---: | ---: |
| Direct support | 0 | 0 |
| Related background | 5 | 4 |
| Off-topic | 7 | 8 |

Nine passages changed. The larger pool did not fix the evidence mismatch in these sampled tasks. For example, a paper could discuss imputation accuracy and still provide no evidence about how SNP and indel recall change under two variant scorers. The spot-check was internal, modest in size, and sequential. The full acceptance rate and comparative quality remain unmeasured. [Paired source-fit audit](../ARCHIVE.md#access-to-working-materials)

## Pending quality measurement

The reviewer packet keeps ranking-arm identities separate. Two independent reviews per card are still needed to compare the number of supported, runnable proposals at the common top-three budget. Missing reviews remain missing. The outputs are candidates for review. Evidence for discovery and novelty remains pending. The verification path can now distinguish a source that exists, a claim that matches structured provenance, and a passage that actually supports the proposed limitation.
