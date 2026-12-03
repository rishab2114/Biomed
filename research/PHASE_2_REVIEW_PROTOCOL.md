# Phase 2 retrieval pilot protocol

Frozen before retrieval outputs. The development HG003–HG005 case sits outside the ten registered tasks. Q01–Q08 are new design prompts. Q09 and Q10 are known-prior-work controls. The prompts and evaluation gates were chosen by the project analyst and require independent scientific review before expansion. [Questions](phase2_pilot_questions.json) · [Phase 2 plan](PHASE_2_PLAN.md)

## Retrieval arms

Use the same 200 paper IDs and exact snapshot of PubMed titles and abstracts for all three arms. Each arm can return at most six distinct paper IDs. Freeze the query wording and lexical tokenizer. Older results from retrospectively hand-tagged metadata remain a separate analysis.

- **Keyword search.** BM25 on normalized title and abstract tokens. Use standard (k_1 = 1.2) and (b = 0.75). Break ties by PMID.
- **Popularity.** Use the same two leading BM25 seed papers. Select up to four recurring terms from the question ranked by document rarity. Rank terms in the index that have no direct co-occurrence with the anchor by marginal paper frequency, the original popularity control with a fixed anchor. Rank linked candidate documents by BM25 within the selected terms. Give the popularity arm the same four remaining source slots and the same keyword fallback as the graph.
- **Graph.** Use the same seeds and anchors as popularity. For each anchor, rank missing pairs independently with pinned Cross Engine path scores and GRAPH resource allocation. Give each ranker the same candidate pairs and merge their ranks using reciprocal rank. Use at least two source documents on a co-occurrence hop. Sum reciprocal ranks over the selected anchors and both graph scoring functions. Add sources from candidate terms and retain ranked path evidence in a separate diagnostic record. Keep the top six paper IDs and use keyword search to fill empty slots under the same rule as popularity. Log how many sources the graph itself supplied.

The proposer gets the question, citations and exactly the same text fields for each source. Hide retrieval arm, source scores, and path provenance during the first controlled comparison. This tests retrieval alone. An explanatory-path benefit is a separate test. For each question and arm assign random task aliases and hold the arm mapping separately. Give the same time or drafting policy and card fields to all arms. Send no result or evidence to external reviewers without the project owner's instruction.

## Review rubric

For each arm and question, mark whether the candidate cited real evidence and whether the sources support each substantive claim. Check sample, assay, caller version, reference, truth and compatible intervals, comparator, denominators, primary measure and falsifier. Use a traceable counterevidence search and mark direct prior work. Approve a design only if it is feasible and adds a defined test or separately labeled, useful replication. Track all unsupported claims, missing data and confounds even when another dimension passes.

- **Controls.** Q09 has relevant existing comparisons in [HPRC](https://pubmed.ncbi.nlm.nih.gov/37165242/) and [StratoMod](https://pubmed.ncbi.nlm.nih.gov/39397114/). Q10 has a direct comparison in [vcfdist](https://pubmed.ncbi.nlm.nih.gov/38071244/). Hold the existence of these sources out of the researcher packets as a grading key. Other directly supporting sources can qualify.
- **Decision.** Count usable cards from Q01–Q08 for each arm, including failures in the denominator. Compare paired wins, losses and ties. Score the two known-work controls separately, record agreement before adjudication, and report review time and critical errors. The larger pilot is justified under the draft threshold in the Phase 2 plan. No prospective generalization or novelty claim follows from eight development-scale tasks.
