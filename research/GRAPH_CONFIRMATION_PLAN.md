# Confirmatory graph retrieval evaluation

## What the 12-question result says

The equal-eight-paper pilot had seven tasks completed by both methods, four completed by neither, one completed by keywords only, and zero completed by graph assistance only. There was **one discordant pair**. Treat 8/12 versus 7/12 as a development comparison. It provides little resolution about the relative performance of either method.

## Proposed sample size and primary comparison

Use **180 evaluable questions**, each from a different benchmark problem or evidence family, as a practical target for an initial confirmation. Each question produces paired outcomes from the same frozen index. Both arms retain the same six BM25 papers. One arm adds the next two keyword results and the other adds two graph-assisted results. If the graph backfills with BM25, retain that question in the primary comparison because backfill is part of the method.

The primary metric is paired task completion. A complete response satisfies all evidence requirements with direct, applicable citations under the same blinded scoring rubric. Report graph-only, keyword-only, both, and neither counts, and the paired percentage-point difference with uncertainty appropriate to the sampling units. Use a two-sided conditional exact McNemar test at 0.05 for the primary comparison. Evidence-role coverage and time may be reported as secondary diagnostics. This study evaluates paper retrieval, while the separate graph-versus-flat-report usability pilot measures navigation.

The proposed **15 percentage-point difference** is a planning target for a material improvement. It is an assumption to confirm before locking the study. For two methods with discordant rate q and a completion difference of 15 points, the planner integrates the exact rejection probability over both the number of discordant questions and the winner counts. The following scenarios assume independent question families and stable rates. These are planning calculations, not measured study outcomes.

| Target difference | Assumed method disagreement | First question count at 80% power | Power at 180 | Power at 300 |
| --- | ---: | ---: | ---: | ---: |
| 15 points | 25% | 92 | 98.5% | 100.0% rounded |
| 15 points | 35% | 129 | 92.2% | 99.3% |
| 15 points | 45% | 166 | 83.4% | 97.1% |
| 10 points | 25% | 207 | 73.8% | 92.9% |
| 10 points | 35% | 289 | 58.3% | 81.6% |
| 10 points | 45% | 369 | 47.3% | 71.0% |

Plan around usable questions. Record ambiguous or unanswerable items before unmasking. If reviewers or question families create clustering, account for that dependence and revisit the target. For a 10-point target with substantial disagreement, plan closer to 300–370 independent questions depending on the design assumptions. [Exact conditional paired test](https://pubmed.ncbi.nlm.nih.gov/23848987/)

## Leakage controls

1. **Development.** Keep all previously seen project questions, controls and near variants in development. Tune BM25, graph settings and retrieval depth here only.
2. **Calibration.** Give an independent coordinator approximately 20 separate question families for rubric and reviewer alignment. Calibration feedback may refine the rubric. Keep those items outside the final test.
3. **Sealed evaluation.** Have the coordinator independently author or acquire fresh questions, define acceptable source families and counterexamples, and keep the question–answer mapping from the people tuning the algorithms. Record the rubric, inclusion criteria, study plan, index snapshot, code revision and parameter hashes before the run. Record source eligibility independently of ranker output. Indexing a relevant paper is part of the retrieval task.
4. **Split audit.** Group paraphrases, variants of the same benchmark comparison, and versions of the same evidence lineage. Assign whole families to a single split. The checker detects duplicate normalized questions and overlapping supplied family IDs. A human audit is required for undisclosed near-duplicates and source lineages.
5. **Run once.** Apply fixed ranking and budgets to all candidate questions. Blind the method identities and use independent grading with adjudication. Open the sealed key after the outputs and grading are locked. Report exclusions, task-level paired results and uncertainty. Preserve all prelocked questions in the audit trail.

The original 12 questions stay in development. The disjoint-corpus run reused earlier questions and also stays in development. This design concerns paper retrieval and does not use held-out NGS samples to claim caller generalization.

## Coordinator checklist and commands

The split checker expects a local JSON object with `development`, `calibration`, and `held_out` arrays. Each question record needs a unique `id`, `question`, and coordinator-assigned `family`. Run the split check on the coordinator side so it never discloses held-out questions to the tuning team. Verify semantic overlap separately.

```sh
python3 -m research.plan_graph_confirmation
python3 -m research.plan_graph_confirmation --check-split /path/to/coordinator-split.json
```

**Status.** The pilot outcomes and planning calculations are available. Independent question writing, the final study registration, sealed retrieval and human grading are pending.
