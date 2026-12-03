# Evidence context and graph attention in Biomed

## Distinct jobs

The verifier checks whether given text supports a proposed claim. The structured checker rejects mismatched regions, truth releases, scorers and metrics for receipt-backed measurements. A Graph Attention Network (GAT) learns to weight neighboring nodes when scoring a graph task. A Generative Adversarial Network (GAN) uses a generator–discriminator training formulation and is a different model family. A GAT could learn to rank useful papers or paths using the evidence graph once reviewed relationships and evaluation labels exist. Its learned attention weights do not establish scientific support.

Biomed's graph connects papers, passages, experiment context and measurements through relationships with different meanings. A relation-aware attention model can distinguish a citation, a contains-passage link and a verified methods relationship. Unreviewed edges can remain proposed, and training should never collapse review status into an inferred truth label. Use a query-conditioned score for evidence ranking and retrieve evidence with source identifiers. [Graph Attention Networks](https://arxiv.org/abs/1710.10903) · [Heterogeneous Graph Transformer](https://www.microsoft.com/en-us/research/publication/heterogeneous-graph-transformer/)

## Context comparison design

The replay reuses the previous SciFact archive, the same 594 training and 322 evaluation pairs and the exact-source-disjoint split. Each arm fits the same logistic head on frozen BGE vectors. The arms differ only in the supplied evidence text.

- **Lexical window.** Use the original query-term overlap rule to select up to three consecutive sentences.
- **Hybrid window.** Combine semantic similarity to a pooled three-sentence candidate with IDF-weighted overlap. Fit IDF only on training documents.
- **Abstract context.** Use the cited abstract from its start, with the encoder's 384-token limit. This is an abstract-level baseline. MultiVerS is a separate published approach to full-document context and rationale prediction. [MultiVerS](https://aclanthology.org/2022.findings-naacl.6/)

Count complete annotated rationales present in the supplied evidence for the 209 support or contradiction pairs. For longer abstracts, only sentences wholly visible before truncation count. This is oracle-cited-pair verification on a reused public development split. It leaves independent genomics validation, end-to-end evidence retrieval and threshold calibration open.

## Results

| Input | Complete rationale visible | Verdict macro-F1 |
| --- | ---: | ---: |
| Lexical window | 129 / 209 | **0.514** |
| Hybrid window | 151 / 209 | 0.492 |
| Abstract context | **181 / 209** | 0.491 |

The hybrid selector surfaced complete rationales in 22 additional cases. The abstract input included 52 additional complete rationales. Neither variant improved three-way verdict quality using this specific frozen encoder and logistic head. All arms accepted zero claims as supported at the preset 0.85 threshold. The result reveals a limitation of the tested verifier configurations. It does not measure whether a stronger cross-encoder or full-document rationale model can use the additional evidence effectively.

Retain the lexical window as the current verifier baseline and use the wider context choices as sources of candidate passages. The next model comparison should jointly read the claim and candidate passage, evaluate reasoning as well as rationale coverage, and avoid promoting any context variant based only on how much evidence it saw. [Measured results](scifact_context_comparison.json)

## The first fair GAT experiment

1. **Label the specialist set.** Use the [100-question evidence ballot](../ARCHIVE.md#access-to-working-materials). Each reviewer gets a clean copy. Duplicate a question row for multiple evidence candidates. Record the claim, evidence role, source PMID or DOI, passage location, and one of `supported`, `contradicted`, `insufficient`, or `wrong_context`. For context mismatch, identify the qualifier that differs. Mark related papers and preprints with one research-family ID. Adjudicate disagreements before exposing method identities. Group families across training, calibration and holdout.
2. **Compare ranking arms at equal budget.** Freeze the corpus and candidate pool, document and passage budgets, and encoders. Compare a semantic ranker, the same ranker with a verifier, typed-graph traversal without learned attention, and a relation-aware GAT. Use the same GAT on a degree- and relation-preserving shuffled graph to distinguish structure from increased capacity. Exclude held-out supervision edges from the training graph and prevent citation or near-duplicate paths from revealing gold answers.
3. **Judge what matters.** Report primary passage-level evidence-role recall at the fixed budget and wrong-context false-positive rate. Show paired differences by held-out question family. The support decision should remain traceable to the source passage. Assess proposal quality separately using masked proposals held to the same evidence budget. Proposal criteria include controls, falsifiability, source fidelity, and novelty.

No new review labels or blinded proposal judgments are assumed. The GAT experiment depends on measured relevance and review quality. The ballot is prepared. Independent scoring, proposal review, and GAT training are pending.
