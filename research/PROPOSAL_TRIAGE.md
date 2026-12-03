# Internal triage of the 11 pilot proposals

This review checked the supplied comparator, required inputs, and whether the proposed operation could answer the question with the available public data. It is an internal feasibility screen. The two independent reviewer sheets and novelty judgments remain open.

| Card | Disposition | Reason |
| --- | --- | --- |
| P01-42593 | Defer exact test | Normalizing calls alone cannot distinguish release composition from matching effects. The promised test needs matched call records, masks, and re-scoring after normalization. |
| P01-97903 | Missing inputs | Confidence, outcome labels, and a held-out partition were undeclared. Calibration alone would answer a different question from a release gap. |
| P02-21681 | Execute a narrower analysis | Compare stratified and pooled recall on fixed published submissions, then use one genome to estimate a correction tested on another. Aggregate results can test the value of stratification, with individual feature explanations outside scope. |
| P03-48242 | Defer exact test | Normalization requires paired scorer decisions at matched loci to measure whether disagreements are localized around representation changes. The available receipt is aggregate. |
| P03-10328 | Execute a narrower analysis | Recalculate the aggregate release gap for both scoring tools on shared difficult regions. The missing paired per-record decisions leave localization unanswered. |
| P04-20312 | Missing inputs | Comparing phased local representations requires phase data absent from the declared inputs. |
| P04-84739 | Defer exact test | Attribution to boundary effects or allele differences needs individual records, window membership, and a paired alignment comparator. Published summary scores cannot distinguish the two. |
| P05-84358 | Missing inputs | The task did not identify independently matched replicate callsets across technologies. |
| P05-87273 | Execute a narrower analysis | Use the existing release-specific and shared-region scores on GRCh38 as a test of mask harmonization. A reference-build effect would require matched scoring across builds. |
| P06-46908 | Defer exact test | Block-level review requires intersecting identities for technical replicates and localized agreement counts. Challenge submissions use different pipelines and cannot substitute for technical replicates. |
| P06-26420 | Defer exact test | Normalization does not measure block agreement without matched replicate records and a common region definition. |

Three cards had missing declared inputs. The remaining eight required a check of whether the input actually supported the proposed measurement. Three adapted analyses had usable data. Their execution protocol is [PROSPECTIVE_EXECUTION_PROTOCOL.md](PROSPECTIVE_EXECUTION_PROTOCOL.md).
