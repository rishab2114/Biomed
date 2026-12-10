# Complete evidence sets and consistency across question variants

4 December 2026. This is a **reanalysis of committed receipts**: no retrieval was rerun, and no new labels were collected. Script: [`evaluate_completeness_consistency.py`](evaluate_completeness_consistency.py). Output: [`completeness_consistency.json`](../benchmarks/aggregate/completeness_consistency.json). Rebuild or check it with `python3 -m research.evaluate_completeness_consistency [--check]`.

## Why these two views

- **MExAS** ([arXiv 2611.41869](https://arxiv.org/abs/2611.41869)) measures *exhaustive* agentic search, where the agent must find every relevant document. Its best agent reached 64.4% F1, compared with 92.9–94.0% in ordinary corpus search. BioMed's evidence use case is closer to the exhaustive setting. A benchmark audit needs every qualifying source, and a single good hit is not enough. Earlier BioMed reports gave hit and macro recall. Neither shows how often the *whole* known evidence set was found.
- **ThinkingBox** ([arXiv 2608.19741](https://arxiv.org/abs/2608.19741)) runs each business-workflow task 20 times. It reports pass^k, success on all k attempts, next to pass@1. Secondary coverage attributes it to Microsoft researchers. I found no Google DeepMind benchmark matching that description. BioMed's ranking is deterministic: identical inputs give byte-identical outputs across `PYTHONHASHSEED` values. So repeated runs cannot differ. The applicable form is **consistency across differently worded questions about the same source**.

## Complete evidence sets

"Any" is the share of queries with at least one judged document retrieved. "Complete" is the share with every judged document retrieved. The table shows queries with at least two judged documents, where the two can differ.

| Benchmark (queries with ≥ 2 judged) | Method @ budget | Any | Complete |
| --- | --- | ---: | ---: |
| SciFact-Open, hybrid round (81) | BM25 @20 | 92.6% | 35.8% |
| | Dense @20 | 97.5% | 50.6% |
| | Hybrid @20 | 97.5% | 53.1% |
| | Hybrid @100 | 98.8% | 95.1% |
| SciFact-Open, graph round (81) | BM25 @100 | 100% | 80.2% |
| | Graph @100 | 100% | 84.0% |
| | Shuffled graph @100 | 100% | 81.5% |
| LitSearch (34) | Dense @100 | 85.3% | 47.1% |
| | Hybrid @100 | 85.3% | 52.9% |
| | Graph @100 | 85.3% | 58.8% |
| | Shuffled graph @100 | 47.1% | 14.7% |
| NFCorpus holdout (206) | Hybrid @100 | 90.3% | 3.4% |

Paired, on queries with ≥ 2 judged documents, counting queries where only one method found the complete set (exact sign test):

| Comparison | Graph only | Other only | p |
| --- | ---: | ---: | ---: |
| SciFact-Open graph vs BM25 @100 | 3 | 0 | 0.25 |
| SciFact-Open graph vs shuffled @100 | 2 | 0 | 0.50 |
| LitSearch graph vs dense @100 | 5 | 1 | 0.22 |
| LitSearch graph vs hybrid @100 | 3 | 1 | 0.63 |
| LitSearch graph vs hybrid @20 | 3 | 4 | 1.00 |
| LitSearch graph vs shuffled @100 | 15 | 0 | 0.00006 |

**Reading.**

1. At a 20-paper budget, "found some evidence" overstates "found the evidence" by roughly 40 to 60 points on multi-evidence SciFact claims. Reports should quote complete-set rates next to hit rates.
2. NFCorpus's link-derived judgments are too numerous for complete-set recovery at these budgets: 3% at 100. On this benchmark the measure tests labelling density, not retrieval.
3. At the 100-paper budget, graph expansion completed more multi-evidence sets than its comparators on both SciFact-Open and LitSearch. Every discordant split favours the graph except hybrid at 20. Only the comparison with the shuffled graph is significant. The other effects are small and the samples are small (81 and 34 queries). This is a hypothesis for a preregistered test, not a finding.

## Consistency across question variants

The 15 source papers in the matched passage experiment carry 3 to 9 questions each: one paraphrase plus masked-result questions about other sentences in the same paper. pass^all counts papers where every question found its exact anchor in the top 10.

| Method | Questions hit@10 | Papers with any hit | Papers with all hit (pass^all) |
| --- | ---: | ---: | ---: |
| Hybrid paper shortlist | 68.9% | 15/15 | 1/15 |
| Graph-assisted shortlist | 68.0% | 15/15 | 1/15 |
| Rewired control | 67.2% | 15/15 | 1/15 |
| Direct passage search | 93.4% | 15/15 | 7/15 |

**Reading.** Every method found something for every paper. No paper-shortlist method answered every question about a paper more than once in 15. The variants are not equally hard: masked questions reuse source wording, and the paraphrase does not. So this measures *coverage of different questions about the same paper*, not robustness to paraphrase, and it is no bound on paraphrase consistency either way. (An earlier version called it a lower bound; an audit on 9 December showed that this was not justified, because the questions target different information.) A proper test needs several *independent paraphrases of the same information need*. The planned human-authored retrieval set (DISCUSSION priority 1) should collect at least three per need.

## Limits

- All numbers are recomputed from committed receipts and inherit their corpora, judgments and budgets. Missing judgments count as non-relevant, so "complete" means complete with respect to the known labels.
- Set F1, as MExAS reports it, needs a method that decides when to stop. BioMed returns fixed-size lists, so precision depends on the budget, and this report gives recall-side measures only.
- The repeated-run form of pass^k is not informative for BioMed's deterministic code. It becomes relevant once a model-generated step (HyDE, a text verifier or an LLM judge) runs with sampling.
