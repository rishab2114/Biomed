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

### 2026-12-04 · Repository hygiene, data manifest and CI

- Tests that need the pinned upstream projects now skip with setup instructions on a plain clone. With the ARCHIVE.md setup, all tests pass. `MANIFEST.sha256` records the 111 committed receipts and data files. `verify.py` rejects changed, missing or unlisted files before recomputing the published counts, and `sha256sum -c MANIFEST.sha256` gives the same check. After an intentional data change, run `python3 verify.py --write-manifest`. [Pull request](https://github.com/rishab2114/Biomed/pull/1)
- New tests cover the receipt verifier on the committed HG002 autosomal receipt (recomputed −0.692 pp indel gap), review binding, reachability of all 36 measured score nodes, the public demo build, the command line and `verify.py`. Line coverage of `biomed` and `verify.py` rose from 69% to about 83%. A CI workflow runs the plain checkout on Python 3.11 and 3.13 and the full upstream setup with lint and a coverage floor.
- `mvp/build.py` checks inputs separately for each mode. `--public` builds from GitHub artifacts. The full build names the working-archive files it lacks and points to `--public`. Both builds stop with setup instructions when the pinned upstream projects are absent. A headless Chromium smoke test on desktop and mobile showed no script errors and no network requests. It confirmed the HG002 indel acceptance values of −3.296, −0.013 and −0.685 pp, PMCID and PMID lookup, graph navigation, and both contextual snapshots.
- Open decision: the repository still has no license. The release audit asks for a rights check on the imported upstream code first. Next action for discovery claims: add a PubMed-wide co-occurrence novelty check for proposed concept links, so "unexplored" refers to all of PubMed rather than the frozen corpus.
- Full debug sweep: every `biomed` subcommand ran. Of 69 research scripts, 60 start. The other nine need torch, pyarrow or tokenizers, which were not declared anywhere. They are now listed as the optional `research` extra, without versions because the original runs did not record them. The review page passed desktop and mobile Chromium checks with no errors or network requests. CI passed for both the push and the pull-request merge.
