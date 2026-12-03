# BioMed discovery benchmark pilot

**Known-citation recovery remains a retrieval check.** This pilot evaluates a different outcome. Given a documented limitation and a dated menu of source-backed methods, can BioMed rank the method family later used in a published computational human-genomics study?

## Retrospective results

| Method | First | Top three | Mean reciprocal rank |
| --- | ---: | ---: | ---: |
| BM25 keyword | 4/7 | 6/7 | 0.719 |
| Dense semantic | 2/7 | 6/7 | 0.544 |
| Hybrid keyword and semantic | 2/7 | 6/7 | 0.571 |
| Hybrid plus nested graph | 1/7 | 5/7 | 0.488 |
| Hybrid plus shuffled graph | 4/7 | 7/7 | 0.762 |

Uniform random ordering was expected to hit 0.78 cases in first place and 2.35 in the top three, accounting for the different case sizes.

The nested graph failed to improve on hybrid or BM25 in this pilot. The matched shuffle control also ranked more historical methods in the top three. The change from the exploratory implementation to the final run restricts the evidence cards to the dated candidate set before encoding each case. No settings were tuned to recover the historical labels after that restriction.

| Case | Later published design | Candidate methods | Nested rank |
| --- | --- | ---: | ---: |
| R01 | Alignment-based partial credit rewards closer representation of the same local change. [Publication](https://doi.org/10.1038/s41467-023-43876-x) | 8 | 2 |
| R02 | The later study extends local alignment-based evaluation across small and structural variant classes. [Publication](https://doi.org/10.1186/s13059-024-03394-5) | 10 | 2 |
| R03 | StratoMod uses interpretable machine learning to predict variant-calling errors. [Publication](https://pubmed.ncbi.nlm.nih.gov/39397114/) | 10 | 6 |
| R04 | Later GIAB stratifications define difficult contexts for GRCh references and for T2T-CHM13. [Publication](https://doi.org/10.1038/s41467-024-53260-y) | 10 | 2 |
| R05 | The later study makes and actively evaluates an HG002 X/Y assembly-derived benchmark. [Publication](https://doi.org/10.1038/s41467-024-55710-z) | 11 | 4 |
| R06 | The published challenge design made difficult regions a designated comparison target. [Publication](https://precision.fda.gov/challenges/10/view) | 7 | 1 |
| R07 | Truvari evaluates refined, sequence-aware structural-variant comparison and reports less over-merging. [Publication](https://doi.org/10.1186/s13059-022-02840-6) | 8 | 2 |

### What the pilot establishes

Each case had a cutoff, a stated limitation, a comparator, fixed conditions, and an intended outcome. The scorer reused the same eligible source-backed methods across all five arms. The nested arm fused the hybrid ranking with an outer paper-route score and a separate method-to-limitation passage score. The shuffle arm used the same fusion and permuted the graph ranking. Predictions were written and hashed before a separate command read the outcome key.

The cases were author-curated with hindsight. The study evaluates choosing a known design family from a small catalog of 11 methods, using 7 cases in 5 families and 7–11 eligible candidates per case. Alternatives may also be scientifically useful. The pilot leaves open-ended retrieval across the 10,000 papers, design validity, expert agreement, and any BGE pretraining overlap unmeasured. A pre-cutoff source card is dated evidence for its method or limitation. It does not establish that the combination had never been considered before. [Evaluation methodology for literature-based discovery](https://academic.oup.com/bioinformatics/article/39/2/btad090/7036333)

## Blinded proposal evaluation

The ranker produced 11 distinct proposals from six public-data tasks. Hybrid, nested, and shuffled-graph arms each contributed one candidate per task. Identical selections within a task were deduplicated, and the arm key is retained separately. Each card includes two source locators, the method change, comparator, fixed conditions, outcome, and a proposed falsifier.

The input-availability screen flagged three distinct proposals. Two of the six nested selections and one of the six hybrid selections require a declared input that their respective task did not provide. The shuffled arm selected one flagged proposal. A card that clears this screen still needs an assessment of scientific fit and feasibility.

Two independently submitted, blinded reviews per card are pending. The score sheet records source support, whether the transfer addresses the gap, public-data feasibility, what result would falsify the proposal, and whether prior work has already demonstrated the same design. A no-match search outcome describes the search performed and leaves the question of novelty open.

## Verification

All 41 software tests passed. A repeat rank run reproduced all predictions, cards, and the coordinator key byte for byte. The historic outcome score uses the saved SHA-256 of the prediction receipt.
