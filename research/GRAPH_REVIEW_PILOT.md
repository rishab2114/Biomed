# Graph retrieval and benchmark-review pilot

## Evidence-source check

The frozen review set has 24 questions and two masked, six-paper packets per question. I used six prior-work questions to check whether packets contained specified primary sources. I wrote the source-role criteria after seeing the masked packets and before joining the retrieval-arm key. The criteria therefore support a development diagnosis. The independent decisions and timing defined in the review protocol require human reviewers.

Across 24 questions, the graph-assisted arm changed the source set every time. The two arms shared 2.54 of six papers per question on average. Five of the six source controls had all required evidence roles represented in the frozen 200-paper corpus. Among those five available controls, keyword retrieval covered all specified roles on **four** and graph-assisted retrieval on **two**.

| Task | Keyword | Graph-assisted | What the control measures |
| --- | --- | --- | --- |
| P01 General small-variant benchmarking standard | Miss | Miss | Both packets included a tandem-repeat benchmark. The exact general GA4GH standard was in the corpus but outside both top-six lists. |
| P02 Direct whole-genome HG002 release comparison | Outside corpus | Outside corpus | The target is the v5.0q versus v4.2.1 comparison. The original reviewer question allows discussion of narrower prior assembly-based comparisons. The specific whole-genome paper is absent from this corpus. |
| P03 Continuous benchmarking tool | Hit | Hit | Both surfaced NCBench. |
| P04 Model of difficult-region errors | Hit | Miss | Keyword surfaced StratoMod. The graph packet included difficult-region measurement but missed the particular error-model source. |
| P05 Graph/pangenome versus linear short-read experiment | Hit | Hit | The graph surfaced the Pan-African graph pipeline comparison. Keyword surfaced pangenome-aware DeepVariant. Both support study design, and mapper/caller changes need to be kept explicit when interpreting the measured differences. |
| P06 Analytical chemistry analogy and direct germline evidence | Hit | Partial | Both surfaced Quartet. Keyword also supplied the analytical chemistry reference-material study. Its interlaboratory design supplies an analogy. The human germline benchmark requires its own evidence. |

Primary references for the controls include the [GA4GH guidance](https://pubmed.ncbi.nlm.nih.gov/30858580/), [GIAB draft release comparison](https://www.biorxiv.org/content/10.64898/2026.09.23.752440v1.full), [NCBench](https://pubmed.ncbi.nlm.nih.gov/39345270/), [StratoMod](https://www.nist.gov/publications/stratomod-predicting-sequencing-and-variant-calling-errors-interpretable-machine), [Pan-African comparison](https://pmc.ncbi.nlm.nih.gov/articles/PMC9352875/), [pangenome-aware DeepVariant](https://pmc.ncbi.nlm.nih.gov/articles/PMC12157594/), [analytical chemistry reference-material experiment](https://link.springer.com/article/10.1007/s00216-023-04636-4) and [Quartet](https://pubmed.ncbi.nlm.nih.gov/38012772/).

The source control checks the six retrieved papers. Both arms of the planned independent review will also have access to the same official references. A control miss describes packet retrieval. Reviewer conclusions are measured separately. Keep keyword retrieval as the default for benchmark work while the paired reviewer comparison is pending. The candidate use for graph evidence is to add a complementary study where it contributes to a decision. Before tuning, preserve a fresh set of questions for evaluation.

## Independent review setup

The [review protocol](HG002_WORKFLOW_REVIEW.md), [blinded packets](../ARCHIVE.md#access-to-working-materials) and [reviewer ballots](../ARCHIVE.md#access-to-working-materials) stay frozen. Record staff decisions, citation validity, critical setup errors and elapsed time before using the coordinator key. Score a decision as approved if it is valid, its citations are correct and it contains no critical error. Compare approval and critical-error counts on paired questions. To examine speed at matched quality, look at elapsed time differences on pairs that both arms passed. Report reviewer disagreements and the small size of this study. Reviewers supply the packet-level ratings under their frozen assignments.

To reproduce the source audit and to analyze completed ballots, run from the repository root:

```sh
python3 -m research.run_graph_source_audit mark --marked research/graph_source_masked_scores.json
python3 -m research.run_graph_source_audit unblind --marked research/graph_source_masked_scores.json \
  --key research/hg002_review_key.json
python3 -m research.summarize_graph_review --ballots /path/to/filled-review-ballots.csv
```

[Source criteria](graph_source_controls.json) · [Masked scores](../ARCHIVE.md#access-to-working-materials) · [Method comparison](graph_source_audit.json)
