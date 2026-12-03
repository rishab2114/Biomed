# Biomed semantic graph attention benchmark

## Research question

Can a trained model use the neighborhood of a scientific paper to retrieve more evidence for a new question than the same pretrained text embeddings can retrieve directly? This experiment concerns evidence retrieval. Claim verification and the scientific value of generated proposals require their own labels and tests.

## Fixed design

- **Inputs.** The pinned BGE encoder maps a claim and each abstract to dense vectors. It uses a 384-token input cap. Each paper has eight directed semantic neighbors, computed from the highest abstract-embedding cosine similarities. No citation links, manually tagged concepts, or term-overlap edges are inputs to the learned models.
- **Training.** Original SciFact supplies document-level evidence positives. Each training slate adds hard semantic distractors. Unjudged papers in these slates act as presumed negatives, so some may contain useful evidence. PCA whitening is fit only on the training documents. The rankers use six epochs and three fixed seeds. They retain the frozen semantic score as an input through a residual connection.
- **Graph attention.** Two attention heads weight the eight neighbors of a current paper using the claim, the paper itself, and the neighboring paper embeddings. The model combines the neighbor representation with the direct claim–paper score. This first model uses a single similarity edge type. [Graph Attention Networks](https://arxiv.org/abs/1710.10903) · [Query-dependent graph attention](https://openreview.net/forum?id=F72ximsx7C1)
- **Leakage controls.** The training abstract index excludes all documents with SciFact-Open evidence labels, including normalized exact text duplicates. The evaluation index excludes overlapping training papers by ID and normalized abstract text. All published evidence judgments remain in the evaluation index. Question IDs are disjoint and normalized exact claim text overlap is removed. Near-duplicates, related studies, and upstream encoder pretraining overlap were outside this check. This filtered corpus differs from the earlier full released candidate-pool run. [SciFact-Open](https://aclanthology.org/2022.findings-emnlp.347/)

The released claim set was previously used for a lexical baseline. Its labels are held out from the new model's training, while an independent second benchmark remains necessary for confirmation. The disjoint index retains 11,234 of the 12,236 publicly released candidate abstracts, including every paper in the 460 annotated claim–paper judgments. Supervised training uses 346 claims across a 4,987-abstract index.

## Comparison

The text-only and graph-attention rankers see the same 200 candidates selected by frozen semantic search. Neighbors may come from outside that slate, but learned reranking returns only papers from the slate. The shuffled graph permutes neighbor lists without changing each node's in-degree or out-degree. We train and test a separate model on those edges and replay the trained semantic graph model with shuffled connections at inference. The fixed semantic graph arm uses a small neighbor score on the full indexed corpus, so it can introduce papers beyond the dense shortlist. BM25 and the prior lexical graph provide reference scores on the same filtered abstract corpus.

Primary metric is mean recall of published evidence in the first 20 results. Both known supporting and known contradicting papers count. Secondary metrics include nDCG and recall at 100. Compare the three-seed score ensemble per held-out claim. Paired intervals resample claims and describe variation within the benchmark. The graph earns a promotion candidate only if it improves on the frozen dense baseline, the trained text-only model, and the shuffled-graph control, with further independent validation before use in the product. Incomplete evidence labels limit all judgments about ranked papers.

As a descriptive diagnostic, report results for the half of claims whose annotated evidence shares the fewest query terms. Overlap is the mean across a claim's gold papers, using the same tokenizer and stopword list as BM25. This checks behavior under lower surface overlap and does not establish conceptual or causal reasoning.

## Results

| Method | Evidence recall at 20 | nDCG at 20 | Evidence recall at 100 |
| --- | ---: | ---: | ---: |
| BM25 | 74.74% | 0.575 | 94.27% |
| Lexical graph | 77.43% | 0.579 | 96.28% |
| Frozen semantic retrieval | 87.36% | 0.666 | 97.91% |
| Fixed semantic graph | 87.36% | 0.662 | 97.91% |
| Trained text-only ranker | 78.05% | 0.537 | 95.27% |
| Trained semantic graph attention | 73.03% | 0.477 | 93.83% |
| Trained attention on shuffled links | 69.40% | 0.440 | 93.96% |
| Trained semantic attention on shuffled links at inference | 68.85% | 0.423 | 92.65% |

The 200-paper dense candidate slate contained 99.30% of the known evidence on average. All learned models used that slate.

| Paired comparison | Recall difference at 20 | Query-bootstrap interval | Wins / losses / ties |
| --- | ---: | ---: | ---: |
| Frozen semantic retrieval minus BM25 | +12.62 pp | +7.78 to +18.30 pp | 55 / 15 / 136 |
| Fixed semantic graph minus Frozen semantic retrieval | +0.00 pp | +0.00 to +0.00 pp | 0 / 0 / 206 |
| Trained semantic graph attention minus Frozen semantic retrieval | -14.34 pp | -19.11 to -9.90 pp | 7 / 48 / 151 |
| Trained semantic graph attention minus Trained text-only ranker | -5.03 pp | -8.15 to -1.97 pp | 7 / 22 / 177 |
| Trained semantic graph attention minus Trained attention on shuffled links | +3.63 pp | -0.31 to +7.27 pp | 24 / 15 / 167 |
| Trained semantic graph attention minus Trained semantic attention on shuffled links at inference | +4.17 pp | -0.45 to +8.85 pp | 39 / 21 / 146 |

Among the 103 lower-overlap claims, mean evidence recall at 20 was 58.20% for BM25, 81.29% for frozen semantic retrieval, and 67.25% for graph attention.

All 23 existing repository tests passed. A separate receipt audit checked source and model hashes, the split, all 460 evidence judgments, common candidate membership, and each reported top-20 recall. [Measurement receipt](../ARCHIVE.md#access-to-working-materials)

## Decision

Advance frozen semantic retrieval as Biomed's experimental candidate generator. It recovered **87.36%** of known evidence in the top 20, gaining **12.62 percentage points** over BM25 with a descriptive paired interval of **7.78 to 18.30 points**. Its low-overlap gain was **23.09 points**. The fixed semantic graph recovered the same amount of evidence at both cutoffs and slightly reduced nDCG, so its measured contribution here was weak.

Keep this trained graph-attention ranker in research. It recovered **73.03%** in the top 20, **14.34 points below** frozen semantic retrieval and **5.03 points below** the trained text-only model. It won on seven claims and lost on 48 against the frozen retriever. Its **3.63-point** gain over the independently trained shuffled graph has a descriptive interval spanning zero. Both single-seed and ensemble results are available in the receipt. These results characterize this model on abstract-similarity edges. Learned attention on independently reviewed method or evidence relationships remains untested.

## Next experiment

1. Compare BGE with a scientific document encoder such as SPECTER2 and score evidence at passage level. This tests whether better text representations recover papers missed by the first dense shortlist. [SciRepEval and SPECTER2](https://aclanthology.org/2023.emnlp-main.338/)
2. Use the existing 100-question specialist ballot to label which passages provide a genuinely useful methodological connection. Include wrong-context examples such as a different evaluation population, benchmark release or metric. Keep question families and related studies together when splitting the annotations.
3. Test typed edges on those independent labels. A citations-only graph, an abstract-similarity graph, a passage-verified relationship graph, and a relation-preserving shuffled control allow separate tests of each source of information. Require gains on retrieval at the same paper budget and report whether the paths recover useful methods and contradictory evidence. Evaluate proposal quality separately through blinded review. The [specialist ballot](../ARCHIVE.md#access-to-working-materials) and [evaluation design](BIOMED_VERIFIER_CONTEXT_AND_GRAPH_ATTENTION.md) are ready for this phase.

## Reproduction

Use the published SciFact and SciFact-Open archives, the pinned ONNX model and tokenizer specified in `run_contextual_graph.py`, NumPy, scikit-learn, and CPU PyTorch. The scripts validate checksums and produce a numerical weight archive, scores by random seed, and per-claim top-20 paper IDs. The encoder cache can be regenerated and is not included in the project archive.

```sh
python3 -m research.encode_scifact_graph --original PATH_TO_ORIGINAL \
  --external PATH_TO_OPEN --reference research/scifact_open_external_round.json \
  --model PATH_TO_BGE --output scifact_semantic_embeddings.npz

python3 -m research.evaluate_graph_attention --original PATH_TO_ORIGINAL \
  --external PATH_TO_OPEN --reference research/scifact_open_external_round.json \
  --embeddings scifact_semantic_embeddings.npz --weights research/scifact_attention_weights.npz \
  --output research/scifact_graph_attention.json
```
