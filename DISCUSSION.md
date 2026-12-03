# BioMed discussion and handoff

Use this file for technical decisions, open questions, and the next work. The [archive index](ARCHIVE.md) links setup, code, methods, the manuscript, and benchmark records. The [project log](research/PROJECT_LOG.md) preserves the earlier experiment history.

## Current decisions

| Decision | Evidence and limits |
| --- | --- |
| Keep hybrid keyword and dense retrieval as the default. Use graph routes for exploration. | On the 10,000-paper citation benchmark, hybrid reached 63.5% Hit@20, one-hop graph routing reached 57.7%, and matched random routing reached 35.8%. Real graph paths can surface different sources. The test measures recovery of a known citation. [Graph and retrieval audit](research/FULLTEXT_GRAPH_10000_AUDIT.md) |
| Prioritize passage ranking before promoting graph routing or fine-tuning a text verifier. | On 15 internally paraphrased questions, hybrid found 6 exact anchors at 10, graph-assisted hybrid found 7, the rewired control found 6, and full-panel passage search found 7. Each shortlist method missed 7 exact answers with the right paper already present. [Matched passage experiment](research/BIOMED_MATCHED_EVIDENCE_RETRIEVAL.md) |
| Use receipt-based checks for exact benchmark claims. Keep learned evidence suggestions subject to review. | The existing text verifier accepted 0 of 4 valid exact measurement cases at its threshold. The structured verifier passed the four exact retry controls. Independent feedback labels for the 117 cards are pending. [Evidence feedback](research/BIOMED_EVIDENCE_FEEDBACK.md) |
| Treat proposed research connections as candidates. | Historical reconstruction uses a curated panel. The open-corpus spot check found direct source support for 0 of 12 sampled proposals. Independent proposal review and the prospective comparison remain pending. [Discovery benchmark](research/BIOMED_DISCOVERY_BENCHMARK.md) · [Prospective execution](research/BIOMED_PROSPECTIVE_EXECUTION.md) |

## Next work

| Priority | Next action | Evidence needed to decide |
| --- | --- | --- |
| 1 | Freeze an independent, human-authored passage retrieval set. Compare hybrid shortlisting, graph routing, a degree-preserving rewired control, and direct passage ranking. | Hold paper and output budgets fixed where applicable. Allow multiple verified answers. Report paper inclusion and passage ranking separately, with paired uncertainty grouped by source paper. [Current protocol](research/EVIDENCE_RETRIEVAL_PROTOCOL.md) |
| 2 | Complete independent evidence labeling and audit verifier errors by source, question family, and benchmark qualifier. | Promote a learned checkpoint only after it passes the documented holdout gates. Preserve reviewer disagreement and abstentions. [Reviewer guide](research/EVIDENCE_REVIEW_GUIDE.md) |
| 3 | Finish blinded review of proposed connections and assess scoped rediscovery on independent examples. | Capture source fidelity, testability, prior-art coverage, and comparative results before making a discovery claim. [Research program](research/BIOMED_RESEARCH_PROGRAM.md) |

## Updates

### 2026-12-04 · Public handoff and contributor workflow

- Published the public source, manuscript, benchmark receipts, project log, graph artifacts and research plans. Verified the initial archive from a fresh clone with 55 passing tests, a benchmark receipt replay, and a graph CLI run. [Archive commit](https://github.com/rishab2114/Biomed/commit/07ddf81fc4e73bd0f9e55eba917d89d2e60aaf46)
- Added a public build of the offline demonstrator. It uses the four benchmark cases, the public 10,000-paper manifest, curated literature and contextual graph snapshots. All 55 Python tests passed. Desktop and mobile browser checks covered the HG002 scores, exact paper lookup and graph navigation. [Build and smoke check](mvp/README.md)
- Contributors update this file alongside substantive work. Record what changed, the evidence or verification, the recommendation or open decision, and the next action. Add a source link so other contributors can check the entry. [Contributor instructions](AGENTS.md)
