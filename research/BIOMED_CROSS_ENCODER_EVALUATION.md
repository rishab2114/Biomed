# Biomed cross-encoder evaluation

## Comparison

The prior verifier encodes the claim and evidence separately, then classifies their vector features. This experiment uses a pretrained DeBERTa natural language inference cross-encoder to process the claim and evidence together. It consumes evidence as the premise, the claim as the hypothesis, and maps entailment, neutral and contradiction onto supported, insufficient and contradicted. It uses quantized ONNX weights and no SciFact fine-tuning. The model card reports SNLI and MultiNLI training. [Model card](https://huggingface.co/cross-encoder/nli-deberta-v3-small) · [Quantized files](https://huggingface.co/Xenova/nli-deberta-v3-small)

The run uses the same 322 cited SciFact development pairs as the previous verifier experiment. One arm receives the same keyword-selected passage of up to three consecutive sentences, while the other receives the abstract from its start. Both arms reserve the claim and truncate the evidence to fit the total 384-token limit. Complete rationale coverage counts only whole annotated sentences visible after tokenization. Scores at the preset 0.85 operating point are reported descriptively. They are neither calibrated confidence estimates nor authorization to accept a link automatically.

This is a practical comparison of alternative model configurations. The encoder, training datasets and architecture differ between BGE and DeBERTa. The replay measures classification given a cited document, with document-level reference labels, and does not measure evidence retrieval or performance on independently judged genomics questions.

## Results

| Model and evidence | Macro-F1 | Cases marked supported at 0.85 | Correct among those cases |
| --- | ---: | ---: | ---: |
| Previous BGE head, keyword passage | 0.514 | 0 | — |
| Cross-encoder, keyword passage | **0.523** | 61 | 54 of 61 |
| Cross-encoder, abstract context | 0.488 | 51 | 35 of 51 |

The keyword-passage cross-encoder improved macro-F1 by 0.009 on the reused development cases. Short-passage precision at the cutoff was 88.5%, covering 61 of 322 cases. Seven cases labeled as supported by the model had a different reference label. Abstract-context precision was 68.6% at that cutoff. Complete rationale coverage was 129 of 209 for the passage arm and 182 of 209 for the abstract arm. Seeing more annotated evidence did not improve this verifier's judgments.

Retain the short-passage cross-encoder as a review-only comparison model. Review the false support cases and calibrate the threshold on a separate validation set before testing acceptance on held-out specialist families. A threshold selected from this result would reuse the evaluation labels.

## Reproduction

Fetch the SciFact archive checked by the previous receipt and the checksum-pinned cross-encoder tokenizer, configuration and quantized ONNX model. Place the quantized ONNX file at `PATH_TO_ENCODER/model.onnx`. Dependencies are NumPy, ONNX Runtime, scikit-learn and Tokenizers.

```sh
python3 -m research.evaluate_cross_encoder --archive PATH_TO_SCIFACT_ARCHIVE \
  --expected research/scifact_verifier_results.json --model PATH_TO_ENCODER \
  --output research/scifact_cross_encoder.json
```

A Graph Attention Network remains an evidence-ranking experiment. Use a fixed source budget, adjudicated specialist labels and a relation-preserving shuffled-graph control. Test whether it finds more useful evidence than text retrieval and reranking at the same budget. [Graph Attention Networks](https://arxiv.org/abs/1710.10903) · [Biomed GAT design](BIOMED_VERIFIER_CONTEXT_AND_GRAPH_ATTENTION.md)
