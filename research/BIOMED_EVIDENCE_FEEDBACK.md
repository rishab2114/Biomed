# BioMed evidence review and model feedback

BioMed's discovery runner now checks whether a source directly supports a proposed limitation in public human-genomics benchmarks. For each question and ranking arm it tries up to three ranked sources. It advances to the next distinct passage when a review is missing, disputed, insufficient, or contradictory. Two agreeing reviews are required to admit a passage. The run abstains when the shortlist is exhausted. Passage admission establishes source support for the limitation. The proposal's usefulness, feasibility, and novelty require their own evaluation.

| Check | Result |
| --- | --- |
| Discovery entry point using the frozen ranking | 36 questions across 10,000 indexed titles. Reverified archived passages in all 123 shortlisted papers. |
| Review queue and evidence replay | 117 unique cards. Checked 324 slots across 108 question-and-arm combinations. All 108 abstained while judgments were pending. |
| Existing BGE-small and SciFact head on internal passage misses | 0 of 21 accepted at the 0.85 cutoff. The highest-scoring label was support on 1 of 21. The audit contained only negatives. |
| Existing head on constructed measurement controls | Accepted 0 of 4 exact positives and 0 of 24 mutated negatives at the 0.85 cutoff. Highest-score classification would have called all 28 supported. |
| Existing structured measurement verifier | Correctly rejected the wrong scorer and then verified the exact pair in all four retry checks. |
| Fit command on current review queue | 0 eligible examples. Candidate checkpoint pending. |
| Training smoke check with synthetic fixtures | Exercised fitting, calibration, held-out evaluation, and checkpoint writing over 90 training, 36 calibration, and 108 test fixtures. |
| Regression suite | 50 tests passed. |

The measurement controls were constructed from authentic public HG002 scorer receipts with deliberately changed qualifiers or sign. The existing receipt verifier remains authoritative for exact numeric claims. The learned head is a candidate for ranking free-text evidence for review. The experiment leaves the model's real-world support recall unresolved. [Archived head audit](../ARCHIVE.md#access-to-working-materials) · [Replay receipt](../ARCHIVE.md#access-to-working-materials) · [Fit receipt](evidence_feedback_fit_status.json)

BioMed also has a tested DeBERTa natural-language inference cross-encoder that reads the claim and passage together. Its earlier cited-document SciFact comparison makes it a candidate for a future head-to-head test on the same specialist splits. [DeBERTa comparison](BIOMED_CROSS_ENCODER_EVALUATION.md)

## How the feedback loop works

1. Collect independent judgments on each claim and exact source passage. Each row binds the judgment to a fingerprint of the card's benchmark conditions and archived source. Disagreement remains unresolved.
2. Hold question families apart before labeling and exclude papers appearing across partitions. The first batch retains 34 training candidates, 7 calibration candidates, and 22 test candidates after excluding 18 shared papers. Reuse of identical passages or normalized questions across partitions also fails validation.
3. Once agreed labels are available, train a new classifier head on frozen BGE-small embeddings of the question, benchmark conditions, and exact passage. Learn from reviewed examples of support, insufficient evidence, and contradiction. Calibrate the decision cutoff on the calibration set.
4. Evaluate the new head against the incumbent on the same held-out set. Checkpoint eligibility requires at least 100 reviewed test pairs, at least 90% support precision, and better evidence admission through more correct supports, fewer false supports, or both. The incumbent and candidate have separate weights. Deployment requires an explicit decision.

Each later training round can collect reviewed misses and false matches from the preceding model, then use a fresh test cohort. Repeated evaluation on the same test cohort guides debugging. A fresh cohort measures whether the update generalizes. The system consumes reviewer labels, and its own predictions are never inserted as training targets.

The next data work is to add enough independent evidence judgments to both the training and held-out sets. The 117-card pilot alone is too small for the current release criterion after grouping by source and question family. [Partition file](evidence_feedback_split.json) · [Reviewer instructions](EVIDENCE_REVIEW_GUIDE.md)
