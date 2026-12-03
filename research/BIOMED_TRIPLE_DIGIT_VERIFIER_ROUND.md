# Triple-digit evaluation of graph retrieval and support verification

## Result

Keep graph expansion as a candidate generator. Its improvement in annotated evidence recall was small in this setup. Reranking the graph's candidates with the tested verifier made no measurable difference at the 100-paper cutoff. The separate text verifier failed the preset calibration requirement. The provenance-based route passed the generated safeguards for recorded benchmark claims.

## Experimental design

- Source is the checksum-pinned release of [SciFact](https://aclanthology.org/2020.emnlp-main.609/). Index all 5,183 abstracts. The main test comprises 120 released development claims, sampled deterministically as 60 supporting and 60 contradicting claims. The sensitivity analysis uses all 188 claims in that release partition with evidence labels. The sensitivity analysis overlaps with the principal sample.
- Use 100 BM25 seeds when expanding the abstract term graph, 200 candidates per method, and equally sized final 100-document lists. The graph expansion selects related terms based on their recurrence across lexical seeds and the terms' document frequency. The comparison includes a randomized graph with the same paper and term degrees.
- Fit a local logistic text head with lexical and claim–passage interaction features. The passage comes from the existing three-sentence selector. Use the complement of its insufficient-evidence probability as a small ranking signal so candidate counterevidence can also move up. The ranking blend is 75% original retrieval score and 25% predicted evidence relevance, with no held-out tuning.
- Remove training claims with exact paper or normalized-claim overlap with the released development set. Split retained training data by shared paper and claim components. Fit on **448 pairs** and reserve **146 calibration pairs from 121 claims**. Evaluate on **322 cited claim–document pairs**, including those with insufficient evidence. Research-family, near-duplicate, and pretraining overlap have not been independently audited.
- Count recall of designated evidence. An unjudged document receives no recall credit and is not turned into a false-support label. Metrics are about finding known evidence and classifying the separately judged pairs. The public development set has been used in prior Biomed experiments.

## Retrieval

| Method | Candidate recall at 200, primary | Final recall at 100, primary | Final recall at 100, all 188 |
| --- | ---: | ---: | ---: |
| BM25 | 95.83% | 94.00% | 95.37% |
| Graph expansion | 97.92% | 95.00% | 96.28% |
| Degree-preserving shuffled graph | — | 94.00% | 95.37% |
| BM25 with verifier reranking | Same BM25 pool | 94.83% | 95.90% |
| Graph with verifier reranking | Same graph pool | 95.00% | 96.28% |

On the primary sample, graph expansion improved per-claim recall in two cases, lost in zero, and tied in 118 versus BM25. Its mean advantage was 1.0 percentage point. A paired 999-resample query-level bootstrap gave a descriptive 95% interval from 0.0 to 2.84 percentage points. It does not establish an externally replicable advantage. Graph plus verifier had the same recall as the graph alone on all 120 claims. Across the larger 200-paper pool, the graph supplied more annotated evidence than BM25, with a smaller difference after ranking down to 100.

The graph-only shortlist recovered 95.83% of the supporting evidence and 94.17% of the contradicting evidence on the sampled strata. BM25 recovered 94.17% and 93.83% respectively. See the [per-query and per-stratum metrics](../benchmarks/aggregate/scifact_open_graph_verifier_120.json).

## Free-text acceptance and structured verification

I chose a calibration target of at least 95% observed support precision while accepting at least 30 calibration pairs. No score threshold from 0.50 through 0.99 met the target. Among thresholds covering at least 30 pairs, the best observed calibration precision was **22/30 (73.3%)**. At the unchanged 0.85 diagnostic threshold, the model accepted **0/322** evaluation pairs. Its three-way macro-F1 was 0.490 on the evaluation pairs, below the earlier 0.523 cross-encoder development result. Zero automatic acceptances give no estimate of acceptance precision. The text classifier remains a retrieval experiment and a review aid.

The receipt-based verifier now binds its two endpoint lookups to the SHA-256 of a trusted source receipt before reading any measurements. It applies the existing scope rules and recomputes the signed gap from matched counts and denominators. The caller supplies the digest from the trusted registry. An input document with an arbitrary self-signed digest is outside that trust model.

All **120 generated controls** passed across the two pinned HG002 receipts. They exercise 12 canonical comparisons, 12 conflicting numbers, 48 mismatched contexts, and 48 incomplete or unauthenticated requests. Examples include a wrong receipt checksum, missing measurements, swapped releases, and a precision claim attached to recall data. These controls validate handling of known records. They are not independent scientific or free-text verification examples. [Control receipt](receipt_verifier_stress_120.json)

## What this round changes

The graph can help broaden the candidate pool, but this verifier did not select a better 100-paper graph shortlist. The published verifier-feedback work remains a method to compare on independently judged evidence. The next scientific comparison should pool judgments from competing methods and use separate research families for calibration and evaluation. Keep exact receipt-backed checks for numeric claims and report review coverage and false support separately for text claims. No GAT was trained in this round.

[SciFact-Open pooled assessment](https://aclanthology.org/2022.findings-emnlp.347/) · [Scientific retrieval with verifier feedback](https://doi.org/10.1145/3731120.3744614) · [GraphCheck](https://aclanthology.org/2025.findings-emnlp.1345/)

## Reproduction

Run from the repository root with Python, NumPy, SciPy and scikit-learn. The lexical experiment does not require ONNX or network access once the SciFact archive is available.

```sh
python3 -m research.evaluate_open_verifier --archive PATH_TO_SCIFACT \
  --previous research/scifact_verifier_results.json \
  --output research/scifact_open_graph_verifier_120.json
python3 -m research.stress_receipt_verifier --directory research \
  --output research/receipt_verifier_stress_120.json
```
