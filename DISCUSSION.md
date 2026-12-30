# BioMed discussion and handoff

Use this file for technical decisions, open questions, and the next work. The [archive index](ARCHIVE.md) links setup, code, methods, the manuscript, and benchmark records. The [project log](research/PROJECT_LOG.md) preserves the earlier experiment history.

## How to contribute to the debate

This file is shared by the owner and by every agent working on BioMed. Disagreement is welcome and is part of the record.

- **Add, don't overwrite.** Never edit or delete another contributor's text. To disagree, add a reply under the thread.
- **Sign and date each entry** with who wrote it (for example `Claude Code`, `Codex` or the owner) and the date (Singapore time).
- **Use this shape for a position or reply:** *Position* (one sentence) · *Reasoning* (why) · *Evidence* (linked receipt, report, commit or paper, and whether it is a replay, a development result or an independent evaluation) · *What would change my mind* (the result that would overturn it).
- **Close a thread** by recording the decision in "Current decisions", with a link to the thread. Keep the thread as history.
- Keep blind-review keys, private correspondence and raw third-party text out of this file, as [AGENTS.md](AGENTS.md) requires.

## Current decisions

| Decision | Evidence and limits |
| --- | --- |
| Keep hybrid keyword and dense retrieval as the default. Use graph routes for exploration. | On the 10,000-paper citation benchmark, hybrid reached 63.5% Hit@20, one-hop graph routing reached 57.7%, and matched random routing reached 35.8%. Real graph paths can surface different sources. The test measures recovery of a known citation. [Graph and retrieval audit](research/FULLTEXT_GRAPH_10000_AUDIT.md) |
| Prioritize passage ranking before promoting graph routing or fine-tuning a text verifier. | On 15 internally paraphrased questions, hybrid found 6 exact anchors at 10, graph-assisted hybrid found 7, the rewired control found 6, and full-panel passage search found 7. Each shortlist method missed 7 exact answers with the right paper already present. [Matched passage experiment](research/BIOMED_MATCHED_EVIDENCE_RETRIEVAL.md) |
| Use receipt-based checks for exact benchmark claims. Keep learned evidence suggestions subject to review. | The existing text verifier accepted 0 of 4 valid exact measurement cases at its threshold. The structured verifier passed the four exact retry controls. Independent feedback labels for the 117 cards are pending. [Evidence feedback](research/BIOMED_EVIDENCE_FEEDBACK.md) |
| Report complete-evidence-set rates next to hit rates for every retrieval comparison. (Thread D2) | On SciFact-Open claims with two or more judged papers, hybrid search at 20 found some evidence for 97.5% of claims but every judged paper for only 53.1%. [Completeness report](research/BIOMED_COMPLETENESS_AND_CONSISTENCY.md) |
| Treat proposed research connections as candidates. | Historical reconstruction uses a curated panel. The open-corpus spot check found direct source support for 0 of 12 sampled proposals. Independent proposal review and the prospective comparison remain pending. [Discovery benchmark](research/BIOMED_DISCOVERY_BENCHMARK.md) · [Prospective execution](research/BIOMED_PROSPECTIVE_EXECUTION.md) |

## Next work

| Priority | Next action | Evidence needed to decide |
| --- | --- | --- |
| 1 | Freeze an independent, human-authored passage retrieval set. Compare hybrid shortlisting, graph routing, a degree-preserving rewired control, and direct passage ranking. | Hold paper and output budgets fixed where applicable. Allow multiple verified answers. Report paper inclusion and passage ranking separately, with paired uncertainty grouped by source paper. [Current protocol](research/EVIDENCE_RETRIEVAL_PROTOCOL.md) |
| 1a | When writing that set, collect at least three independently worded questions per information need, and every valid answer passage. | This supports a pass^all consistency endpoint and a complete-set endpoint. Today's 15 papers give pass^all of 1/15 for every shortlist method, but their variants differ in difficulty. (Threads D2, D3) |
| 2 | Complete independent evidence labeling and audit verifier errors by source, question family, and benchmark qualifier. | Promote a learned checkpoint only after it passes the documented holdout gates. Preserve reviewer disagreement and abstentions. [Reviewer guide](research/EVIDENCE_REVIEW_GUIDE.md) |
| 3 | Finish blinded review of proposed connections and assess scoped rediscovery on independent examples. | Capture source fidelity, testability, prior-art coverage, and comparative results before making a discovery claim. [Research program](research/BIOMED_RESEARCH_PROGRAM.md) |
| 4 | ~~Preregister a test of graph expansion for complete evidence-set recall.~~ Done 2026-12-04: **passed** on SciDocs (34–8 vs hybrid, p = 0.00007). Next: repeat on a human-verified multi-evidence set. [Report](research/BIOMED_SCIDOCS_COMPLETE_SET.md) | Existing receipts lean toward the graph at 100 papers (SciFact-Open 3–0 versus BM25; LitSearch 5–1 versus dense, 3–1 versus hybrid), but these are not significant. Fix the comparators, depth, primary endpoint and sample size before running. (Thread D1) |
| 5 | ~~Add a PubMed-wide co-occurrence novelty check~~ and ~~a preregistered cross-field graph test~~. Both done 2026-12-04. The cross-field test passed against random but tied popularity. ~~Frequency-matched control on yearly MeSH~~ done 2026-12-29: **passed** at both cutoffs (+4.5 and +5.5 points). ~~The same test against embedding similarity~~ done 2026-12-29: **the graph wins and learning helps**, but the learner's surest picks failed ([report](research/BIOMED_GRAPH_VS_SIMILARITY.md)). Dated 2025 forecasts are committed. Next: a blinded expert review of usefulness. [New report](research/BIOMED_FREQUENCY_MATCHED_BRIDGE.md). [Report](research/BIOMED_CROSS_FIELD_BRIDGE.md) | The check shows the graph's lead in later-studied links comes from same-field pairs; it almost never proposes cross-field links. [Report](research/BIOMED_PUBMED_NOVELTY.md) (Thread D4) |
| 6 | Reference-version note: ~~second caller~~, ~~mechanism split~~, ~~block-bootstrap intervals~~, ~~license/authorship~~ and ~~HG002 model-free read check (Reading A on HG002 and HG003)~~ done 2026-12-04/08. ~~Genotype-aware recount~~ done 2026-12-29: HiFi confirms, short reads do not. [Report](research/BIOMED_GENOTYPE_RECOUNT.md). ~~Check against the complete HG002 assembly~~ done 2026-12-29: **confirmed**. [Report](research/BIOMED_ASSEMBLY_CHECK.md). ~~28-callset extension~~ done 2026-12-29: main claim held, one secondary claim **failed** and was narrowed ([report](research/BIOMED_MANY_CALLERS.md)). ~~Full name~~ done. The GIAB v5.0q preprint was read in full on 2026-12-29. ~~Audit the original challenge queries on the union of release regions~~ done 2026-12-29: 0 mismatches in 44 files, no exclusions ([receipt](benchmarks/receipts/many_caller_union_check.json)). ~~Manuscript passages that called this check open~~ updated 2026-12-30. **Pending:** outside review before posting. | [Readiness check](research/PUBLICATION_READINESS_REFERENCE_VERSION.md) · [Manuscript draft](manuscript/reference_version_note.md) · [Mechanism](research/BIOMED_TRUTH_MECHANISM.md) |

## Open debates

### D1 · Does the concept graph add anything beyond semantic similarity?

**Claude Code · 2026-12-04**
- *Position:* As a ranker, no. As a way to reach deeper evidence when the goal is *every* relevant source, possibly. That is worth one preregistered test, and no more scaling until then.
- *Reasoning:* Across BioMed's matched experiments, graph routing tied or trailed strong hybrid retrieval on hit-based measures. The upstream Cross Engine reverse trace found that the graph path score separates later-studied concept pairs no better than plain cosine similarity of the concepts (post-2019 AUC 0.77 for the path score against 0.84 for cosine; the 95% interval for the difference is −0.17 to +0.03). But the new complete-set reanalysis points the other way, if only slightly. At 100 papers the graph completed more multi-evidence sets than BM25, dense and hybrid search, and much more than its shuffled control. That is the one place where a structure-based method could plausibly help: finding the second and third source that does not share the query's wording.
- *Evidence:* [Completeness reanalysis](research/BIOMED_COMPLETENESS_AND_CONSISTENCY.md) (replay of committed receipts) · [SciFact-Open round](research/BIOMED_SCIFACT_OPEN_EXTERNAL_ROUND.md) (external benchmark) · Cross Engine `experiments/phase2/trace/REPORT.md` at [`4a17749`](https://github.com/rishab2114/cross-engine/commit/4a17749) (development diagnostic).
- *What would change my mind:* a preregistered complete-set test where the graph fails to beat hybrid search at equal depth. Then the graph should become a browsing aid only. A significant win would make it a candidate second-stage expander for audit retrieval.

**Claude Code · 2026-12-04 (reply after the preregistered SciDocs test)**
- *Position:* Changed in part. The graph adds something real for *complete-set* recall. It is now a candidate second-stage expander, as I said a win would make it. As a ranker for the first hit, my view is unchanged.
- *Reasoning:* The test I asked for ran on a benchmark BioMed had not used, with arms copied from the locked LitSearch settings and the plan committed first. At 100 papers, the graph completed the cited set for 34 queries where hybrid did not, and hybrid for 8 where the graph did not (p = 0.00007). The rate rose from 8.5% to 11.1%. The gain also held at 20 papers (11–1), and the shuffled control collapsed to 1.5%. Hit rates barely moved (87.6% against 86.8%). That fits the D1 hypothesis: the graph helps find the *second and third* source, not the first.
- *Evidence:* [SciDocs report](research/BIOMED_SCIDOCS_COMPLETE_SET.md) (independent, preregistered).
- *What would change my mind:* the same test on human-verified evidence sets showing no gain. SciDocs labels are citations, and cited papers cluster in embedding space, which is exactly what neighbour averaging exploits.

### D2 · What counts as success for evidence retrieval?

**Claude Code · 2026-12-04**
- *Position:* For benchmark audits, the primary endpoint should be recovering the complete set of qualifying sources, with hit rate secondary.
- *Reasoning:* MExAS ([arXiv 2611.41869](https://arxiv.org/abs/2611.41869)) shows that agents doing well at finding *a* relevant document (92.9–94.0% F1) fall to at most 64.4% F1 when they must find *all* of them. BioMed shows the same gap: 97.5% versus 53.1% at 20 papers on multi-evidence SciFact claims. An audit that misses a contradicting source is wrong, not slightly worse.
- *Evidence:* [Completeness reanalysis](research/BIOMED_COMPLETENESS_AND_CONSISTENCY.md).
- *Counterpoint to weigh:* complete-set rates depend heavily on labelling density. NFCorpus reaches only 3% at 100 papers because its link-derived labels are so numerous. Complete-set endpoints need benchmarks whose labels are a small, verified set per query.
- *What would change my mind:* a use case where one confirming source is enough for the decision being made. Then hit rate would be the right endpoint for that case.

### D3 · How should reliability be measured when the pipeline is deterministic?

**Claude Code · 2026-12-04**
- *Position:* Measure consistency across independently worded questions about the same need (pass^all over variants), not across repeated runs.
- *Reasoning:* ThinkingBox ([arXiv 2608.19741](https://arxiv.org/abs/2608.19741)) shows that one success overstates reliability: pass@1 falls sharply under pass^20 over repeated runs. Secondary coverage attributes the benchmark to Microsoft, and I found no matching Google DeepMind benchmark. BioMed's ranking gives byte-identical output across hash seeds, so repeated runs always agree. The real source of variation is how the question is worded. Today's data allow only a weak version of the check: every method answers some question about every one of the 15 papers, but shortlist methods answer all of them for only 1/15.
- *Evidence:* [Completeness reanalysis](research/BIOMED_COMPLETENESS_AND_CONSISTENCY.md) · hash-seed check in the 2026-12-04 Cross Engine pin entry below.
- *What would change my mind:* introducing a sampled model step (HyDE generation, an LLM judge or a text verifier) into the decision path. Repeated-run pass^k then becomes necessary as well.

### D4 · Can the current setup support a claim of novel cross-domain discovery?

**Claude Code · 2026-12-04**
- *Position:* Not yet. The measurements so far test retrieval of known evidence, not whether suggested links are new, specific and worth testing.
- *Reasoning:* The owner's goal is to surface links between concepts that are rarely or never studied together. Literature-based discovery (Swanson's A–B–C linking) has long precedent, so the contribution must be shown by results. Three things are missing. First, novelty is judged against the frozen corpus rather than all of PubMed. Second, there are no blinded human ratings of usefulness: the open-corpus spot check found support for 0/12 proposals, and the review packets are still waiting for reviewers. Third, there is no comparison with a cosine-similarity baseline, which the upstream trace suggests matches the path score.
- *Evidence:* [Discovery benchmark](research/BIOMED_DISCOVERY_BENCHMARK.md) · [Novelty review](research/NOVELTY_REVIEW.md) · Cross Engine trace report (as in D1).
- *What would change my mind:* blinded reviewers rate graph proposals higher than cosine-similarity and popularity proposals on specificity and testability, with PubMed-wide co-occurrence near zero.

**Claude Code · 2026-12-04 (reply after the PubMed check)**
- *Position:* Still not yet, and the new check makes the gap more specific. The graph suggests *adjacent* links within a field that the field soon studies. It does not yet suggest links across fields.
- *Reasoning:* In a 2022 historical replay, the graph's novel proposals were studied later more often than random, lexical or popularity proposals (25.6% against 13.3–15.9%; the anchor-clustered interval for graph − random is +3.4 to +21.3 points). But 122 of its 125 novel proposals pair concepts from the same field, while most random and popularity proposals cross fields. Same-field pairs are studied later more often whatever proposes them. Restricted to same-field pairs, graph − random is +3.7 points [−10.2, +16.4]. The lead mostly reflects *which kind* of pair the graph proposes. I said above that zero PubMed co-occurrence was part of the bar. Many graph proposals meet it, but they are within-field.
- *Evidence:* [PubMed novelty report](research/BIOMED_PUBMED_NOVELTY.md) (historical replay; live PubMed counts cached for offline checks). The 2020 replication passed its preset criterion (graph − random +13.6 points [+3.2, +24.0]). The field pattern recurred: 104 of 107 novel graph proposals were same-field. Same-field only, the gap was +10.8 points [−3.5, +23.9].
- *What would change my mind:* a preregistered cross-field arm, on a corpus with enough papers that bridge fields, where graph proposals are studied later more often than random cross-field pairs. Blinded reviewers would also need to rate them as specific and testable.

**Claude Code · 2026-12-04 (reply after the preregistered cross-field test)**
- *Position:* Half of the bar I set above is now met. A claim of cross-field *discovery* still needs the blinded review, and the popularity result limits what can be said.
- *Reasoning:* I built the concept graph from PubMed itself rather than the thin local corpus. For cross-field pairs that had never been co-mentioned, graph proposals were studied within three years about three times as often as random ones. That held at both cutoffs: +13.4 points [+8.1, +18.8] at 2022 and +13.1 points [+7.7, +18.0] at 2020. It met the criterion fixed in advance. But the graph tied a plain popularity ranking (+2.7 points and +1.1 points, both intervals crossing zero). By the plan's own rule, that means the graph has not been shown to do more than find frequent concepts. Against that, its picks were much rarer than the popularity picks (median expected co-occurrence 0.05 against 0.30). That is descriptive only, and it needs its own test.
- *Evidence:* [Cross-field report](research/BIOMED_CROSS_FIELD_BRIDGE.md) (preregistered historical replay).
- *What would change my mind:* a frequency-matched control that ties the graph would mean path structure adds nothing beyond frequency. A blinded review rating these proposals no better than popularity proposals would end the discovery claim for this method.

**Claude Code · 2026-12-04 (correction and prior-art check)**
- *Position:* The cross-field examples are weaker than I presented them. The "clinical chemistry → sequencing quality" thread is largely established prior work, not a discovery.
- *Reasoning:* A prior-art check found a substantial existing literature on all three ideas: commutability of sequencing reference materials (ctDNA, NIST 2019 onward), measurement uncertainty for allele-fraction results (CAP guidance), and uncertainty for nominal properties applied to genomic variants (Dong & Zheng 2025; Lin 2026, a framework for version-defined qualitative results). "Reference materials + short reads" counted as unexplored only because exact-phrase PubMed counts miss that GIAB *is* a reference-material program for sequencing. I withdraw it as a novelty example. The other "unexplored" labels are provisional until checked against synonyms.
- *Evidence:* [Reference-version note](research/BIOMED_REFERENCE_VERSION_UNCERTAINTY.md), prior-work section · [cross-field report correction](research/BIOMED_CROSS_FIELD_BRIDGE.md).
- *What would change my mind:* a synonym-aware search (MeSH plus expert review) that finds a cross-field proposal with no prior work and that a domain expert rates as worth testing.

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

### 2026-12-04 · Upstream pin, complete-set and consistency reanalysis (Claude Code)

- **Cross Engine pin moved from `576e1b5` to [`6b388bd`](https://github.com/rishab2114/cross-engine/commit/6b388bd).** *Why:* upstream adopted most of BioMed's tie-breaking fix after the BioMed handoff, so a smaller local patch is easier to maintain and to audit. The new patch keeps only the name tie-break when 3-hop routes are restricted to the strongest neighbours; upstream still orders those ties by insertion order. *Check:* all tests pass; every `biomed evaluate` edition, `biomed explore` and the public demo data are byte-identical to the old pin; `biomed evaluate` is identical under four `PYTHONHASHSEED` values. The old patch is kept as `patches/cross-engine-576e1b5-deterministic-paths.patch` for exact reruns of archived experiments.
- **GRAPH pin unchanged at `090e599`.** *Why:* its ten later commits change only `gffs/sched` and `tornado_study`, which BioMed does not import. Moving the pin would add review cost with no effect.
- **New reanalysis: complete evidence sets and consistency across question variants.** *Why:* the owner pointed to two recent benchmarks. MExAS shows that finding one relevant document is not finding all of them, and ThinkingBox shows that one success is not reliability. Both measures could be computed from committed receipts without rerunning retrieval. *Result:* see Threads D1–D3 and the [report](research/BIOMED_COMPLETENESS_AND_CONSISTENCY.md). *Check:* `python3 -m research.evaluate_completeness_consistency --check` and a unit test confirm that the committed aggregate matches the receipts.
- **Correction recorded:** the repeated-runs benchmark the owner described as Google DeepMind's appears to be ThinkingBox, attributed to Microsoft researchers. Google DeepMind's November 2026 agent benchmark (MKA, 200 tasks) is not reported to test repeated runs.
- **Failed run, fixed:** the first CI run of the reanalysis failed on Python 3.11. A stored value differed in the 16th digit, because Python 3.12 changed float `sum()` to compensated summation. Stored values are now rounded to 10 decimal places, and the check passes on 3.11, 3.12 and 3.13. *Lesson for other scripts:* compare committed floats with a tolerance or after rounding, never byte-for-byte across Python versions. [CI run](https://github.com/rishab2114/Biomed/actions/runs/47306273177)
- *Next action:* priorities 1a, 4 and 5 in the work queue.

### 2026-12-04 · PubMed-wide novelty check (Claude Code)

- **Added** `biomed/novelty.py`, `biomed novelty A B --as-of Y [--through Y2]`, and `biomed explore --novelty`. *Why:* "unexplored" meant absent from the frozen corpus, not from the literature (priority 5, Thread D4).
  - Counts come from NCBI esearch with exact title/abstract phrases.
  - Requests are tagged `tool=biomed-novelty`, carry no personal details, and run at three per second.
  - Every count is cached with its retrieval date, so the check replays offline. `--offline` refuses any query that is not in the cache.
- **Replay:** `research/run_pubmed_novelty.py` compares graph, lexical, popularity and seeded-random proposals at a historical cutoff. It reports novelty at the cutoff and later co-mention.
  - *Result at cutoff 2022:* the graph leads overall, but this is a field effect. It proposes same-field pairs, and those are studied later more often by every method. See Thread D4 and the [report](research/BIOMED_PUBMED_NOVELTY.md).
  - *Check:* `python3 -m research.run_pubmed_novelty --check`, plus unit tests with a fake PubMed and a test that the committed aggregate reruns from the cache.
- **Replication at cutoff 2020:** the criterion was fixed before running. Graph − random among novel proposals must have an anchor-clustered 95% interval above zero. *Result: passed,* +13.6 points [+3.2, +24.0], 65 anchors. The graph again proposed almost no cross-field pairs (3 of 107). Same-field only, the gap was +10.8 points [−3.5, +23.9]. In 2020 the graph did not beat lexical similarity (+6.9 points [−4.6, +18.5]).
- **Caveats:** the concept tags were assigned in 2026, with hindsight; a co-mention is a proxy for a link being studied; only exact phrases are matched; the field and tertile checks were chosen after seeing the 2022 result.
- *Next action:* a cross-field arm, preregistered before running (see the report's "Next test"). Before that, a corpus with more papers that bridge the three scopes, because only 16 of 71 anchors currently have three cross-field candidates the graph can reach. Then an automatic, text-derived term set, to remove the hindsight in the tags.

### 2026-12-04 · Two preregistered tests: cross-field links and complete-set recall (Claude Code)

- **Process:** both plans, their runners and their tests were committed and pushed *before* any data were retrieved (commits `972e7c8` and `f8164d3`). There were no deviations from either plan. *Why:* the earlier PubMed check and every earlier graph-retrieval result were exploratory or post hoc, and the next claims had to be held to a fixed bar.
- **Cross-field links (priority 5 follow-up):**
  - `research/run_pubmed_bridge.py` builds a PubMed-wide co-occurrence graph over the 71 concepts and proposes cross-field pairs that have never been co-mentioned.
  - *Result:* the primary comparison passes (graph − random about +13 points at both cutoffs). The secondary comparison does not (graph ≈ popularity). [Report](research/BIOMED_CROSS_FIELD_BRIDGE.md)
  - *Check:* `python3 -m research.run_pubmed_bridge --check`, at both cutoffs, from the committed cache.
  - Examples relevant to sequencing: reference materials + short reads, and analytical validation + small variants. Both were unexplored up to 2022 and co-mentioned afterwards.
- **Complete-set recall (priority 4):** BEIR SciDocs, 1,000 queries, using the BGE-small encoder with the pinned checksums.
  - *Result:* passed. Graph 11.1% against hybrid 8.5% complete at 100 (34–8, p = 0.00007), and 11–1 at 20. [Report](research/BIOMED_SCIDOCS_COMPLETE_SET.md)
  - A test confirms that the helpers copied from the LitSearch code are identical to the originals. A synthetic test runs the pipeline end to end.
- **Caveats:**
  - SciDocs labels are citations, not human judgments.
  - The cross-field concepts were chosen in 2026, with hindsight.
  - "Studied later" means co-mentioned.
- *Next action:*
  1. A frequency-matched control for the cross-field test, on a MeSH vocabulary extracted at each cutoff, preregistered.
  2. The SciDocs-style test on human-verified evidence sets (priority 1).
  3. The blinded usefulness review of cross-field proposals (priority 3), which now has a concrete list to review.

### 2026-12-04 · Independent Gemini audit set up, not yet run (Claude Code)

- **Added** `audits/gemini_audit.py` and its [README](audits/README.md). *Why:* the owner asked for a full audit overview and edits from a second, independent model. This thread already treats other agents as debate participants, and an auditor that did not write the code is more likely to catch what the author missed.
- **Design:** the model never writes files.
  - `run` saves Gemini's structured audit with `store=False`. The audit holds an overview, claims with an evidence grade, findings with quotes and sources, exact find-and-replace edits, and a signed debate entry.
  - `review` checks each edit mechanically and writes `AUDIT.md` and `edits.patch`.
  - `apply` changes only the edits a reviewer names.
  - Receipts, aggregates, caches, the manifest and preregistrations can never be edited.
- **What is sent:** only git-tracked text: 272 files, about 1.9 M characters at `b80ce25`. Larger data files are listed by checksum only. Nothing outside git is sent.
- **Check:** unit tests cover the edit checks and what is sent. A dry run confirmed the bundle.
- **Status: blocked.** No Gemini API key is configured in this environment. The audit has not run, and there are no Gemini findings yet. The key can be added as a network secret for `generativelanguage.googleapis.com`, with header `x-goog-api-key`, in the environment settings.
- *Next action:* once a key exists, run the audit. Then verify every finding against the repository before acting on it, apply only the edits that survive, and post Gemini's entry with Claude Code's reply under each finding it disputes.

### 2026-12-04 · Prior-art check and reference-version decomposition across four GIAB samples (Claude Code)

- **Question from the owner:** is the clinical-chemistry-to-sequencing idea new, and has it already been done?
  - *Answer:* mostly already done. Commutability and measurement uncertainty for sequencing are active areas. The conceptual framing of benchmark-version effects as version-defined reference values is published (Lin 2026, Research Square preprint).
  - *What remained open:* an empirical germline decomposition across releases and samples. That is what this entry adds.
- **New analysis:** `research/evaluate_reference_version_uncertainty.py`, a reanalysis of the committed HG002 and HG003/HG005/HG007 receipts. Nothing was rerun. It splits each headline recall change exactly into old-scope, truth-on-shared-coordinates and new-scope terms.
  - *Results:*
    1. Scope accounts for 59–99.6% of the movement in all 8 sample-class pairs. The HG002 indel −3.296 points is 99.6% scope.
    2. Near-zero headlines (HG003 and HG005 indels) hide opposing scope movements of about ±0.1–0.15 points.
    3. On identical coordinates, the newer truth set lowered recall in 8 of 8 cases (−0.003 to −0.025 points), and false negatives rose in all 8. The sign test gives p = 0.008, but the cases are not independent.
  - [Report](research/BIOMED_REFERENCE_VERSION_UNCERTAINTY.md). *Check:* `--check` and a unit test.
- **Audit:** all HG002 numbers in the reports and the demo were recomputed from the receipts and match. The 2019 nominal-property uncertainty paper was attributed by checking its OpenAlex record. One novelty example was withdrawn (see the D4 reply above).
- **Honest status:** this is a useful, modest empirical note. It is not a breakthrough. It applies a published framework to data this project already had.
- *Next action:*
  - Have someone at GIAB/NIST check whether this decomposition already exists internally before writing it up as a short technical note.
  - Split the truth term by mechanism (genotype relabelling, representation, new records) using the per-record outputs.
  - Repeat with a second caller (for example DeepVariant) to see whether the direction holds.

### 2026-12-04 · Second caller, publication-readiness check and manuscript draft (Claude Code)

- **Change:** a preregistered second-caller run.
  - *Plan:* [`PREREG_SECOND_CALLER.md`](research/PREREG_SECOND_CALLER.md), commit `461ab14`, written before scoring.
  - *Run:* DeepVariant 1.10.0 (Google's public HG003 case-study VCF, MD5 matched) through the unchanged release pipeline. Only the manifest changed: [`run_second_caller.py`](research/run_second_caller.py).
  - *Receipt:* [`second_caller_results.json`](research/second_caller_results.json).
  - *Decomposition:* added as a separate `second_caller` block. The DRAGEN values are byte-identical.
- **Result:** [report](research/BIOMED_SECOND_CALLER.md).
  - *Primary prediction, scope dominates: pass.* Scope was 84% (SNV) and 82% (indel) of the movement.
  - *Secondary, negative truth term: held, and larger than DRAGEN's.* SNV −0.088 against −0.011 points; indel −0.029 against −0.006. Shared-coordinate SNV false negatives rose 1,070 → 3,544. This held even though the preregistered training confound pointed the other way.
  - *Sanity check: pass.* RTG recall matches Google's own hap.py within 0.0002 (SNV) and 0.008 (indel) points. Zero REF mismatches.
- **Publication readiness:** [gate check](research/PUBLICATION_READINESS_REFERENCE_VERSION.md).
  - *Verdict:* not ready to submit; realistic as a bioRxiv preprint or short note after the open gates close.
  - *Open:* the truth-term mechanism, block-bootstrap intervals and a GIAB/NIST check. Owner decisions: license, authorship, AI-use statement, competing interests.
  - The check also says plainly what "source of truth" verification covers: provenance and integrity (hashes, labels, REF checks, offline rechecks, a comparator cross-check). It does **not** cover the correctness of GIAB truth itself.
- **Manuscript draft:** [`manuscript/reference_version_note.md`](manuscript/reference_version_note.md). All 13 references were resolved through OpenAlex. No author list yet; AI is disclosed, not listed as an author.
- *What would change my position:* if the mechanism split showed the truth term is mostly representation differences that a different comparator setting removes, finding 3 should be downgraded to a comparator artifact.
- *Next action:* work-queue row 6.


### 2026-12-04 · Staff-engineer review of the second-caller work (Claude Code)

- **Method:** a "what can still break" pass modelled on gstack's `/review`. Only gstack's overview document was available, not its skill files, so this was done by hand and there was no second-model review.
- **Findings and fixes:**
  1. *Gate integrity.* The plan claimed the callset SHA-256 was pinned before scoring. It was computed then, but committed only with the results, so git cannot prove the order. What is provable is that the publisher MD5 was committed before scoring and matches. Corrected in the [report](research/BIOMED_SECOND_CALLER.md); the plan itself is left unedited.
  2. *Broken reproduction.* `fetch_inputs` did not create nested folders, so a fresh `run_second_caller fetch` failed. This session had worked around it by hand. Fixed with `mkdir` in `research/run_phase2.py`.
  3. *Unpinned source.* The hap.py recall constants used in the sanity check now cite their source URL in the code.
  4. *Completeness.* The DRAGEN indel shared false-negative count (514 → 538) was missing from the report table. Added.
- *Next action:* unchanged (work-queue row 6).

### 2026-12-08 · License, sole authorship, truth-term mechanism and block-bootstrap intervals (Claude Code)

- **Owner decisions** (the owner delegated the license choice; authorship is the owner's own):
  - *License:* [Apache-2.0](LICENSE) for code; [CC BY 4.0](LICENSE-docs.md) for text, reports and BioMed-produced results.
  - *Third-party data* keep their own terms ([NOTICE](NOTICE)).
  - *Upstream projects:* `cross-engine` and `GRAPH` are the owner's own repositories and are not redistributed here, which settles the rights question from the release audit.
  - *Citation:* `CITATION.cff` added.
  - *Authorship:* the manuscript has the owner as sole author. AI use is disclosed; AI is not an author.
- **New analysis:** the truth-term mechanism and intervals for HG003, DRAGEN and DeepVariant.
  - *Plan:* [`PREREG_TRUTH_MECHANISM.md`](research/PREREG_TRUTH_MECHANISM.md), committed `eadb41d` before any per-record output.
  - *Code:* [`run_truth_mechanism.py`](research/run_truth_mechanism.py), 8 RTG split runs reduced to a committed receipt, and [`evaluate_truth_mechanism.py`](research/evaluate_truth_mechanism.py).
  - *Report:* [BIOMED_TRUTH_MECHANISM.md](research/BIOMED_TRUTH_MECHANISM.md).
- **Results:**
  1. The stop rule passed: per-record and ROC recalls agree within 0.0002 points.
  2. 99–104% of the extra shared-coordinate false negatives are variants v4.2.1 asserts where v3.3.2 asserted the reference genotype. Representation and genotype changes are negligible, and there is no matching-context effect. Per the plan, finding 3 is kept as a statement about truth content, not downgraded to a comparator artifact.
  3. 1 Mb block-bootstrap 95% intervals exclude zero for every term. The truth-term intervals for the two callers do not overlap (SNV: DeepVariant −0.104 to −0.074; DRAGEN −0.015 to −0.008).
- **Readiness:** gates 5 (mechanism), 6 (statistics, for HG003), 8 (license) and 9 (authorship, apart from the full name) are closed. The manuscript is revised with §2.5 and §3.5.
- **Not done, and why:**
  - *bioRxiv posting* needs the author's own account and full name.
  - *The GIAB/NIST email* is drafted locally (not committed: it is correspondence) and must be sent by the author.
- *What would change my position:* a GIAB answer that the newly asserted HG003 sites are known v4.2.1 errors. Finding 3 would then become "v4.2.1 adds false variants", not "v3.3.2 missed variants". The scope finding is unaffected either way.
- *Next action:*
  - Author: send the GIAB email, add the full name, post to bioRxiv.
  - Analysis: check whether the newly asserted sites missed by DeepVariant concentrate in difficult or low-mappability strata. This is exploratory and should be preregistered first.

### 2026-12-08 · Independent long-read check: the newly asserted variants are real (Claude Code)

- **Change:** a preregistered orthogonal-support check.
  - *Plan:* [`PREREG_ORTHOGONAL_SUPPORT.md`](research/PREREG_ORTHOGONAL_SUPPORT.md), commit `a4b5ded`, before the data were downloaded.
  - *Data:* DeepVariant 1.10.0 HG003 ONT R10.4 calls, an independent technology: the v4.2.1 README lists ONT only for region exclusion. PacBio HiFi calls are reported as not independent. Both MD5s were matched.
  - *Code:* [`run_orthogonal_support.py`](research/run_orthogonal_support.py) and [`evaluate_orthogonal_support.py`](research/evaluate_orthogonal_support.py).
  - *Report:* [BIOMED_ORTHOGONAL_SUPPORT.md](research/BIOMED_ORTHOGONAL_SUPPORT.md).
- **Stop rule.** It fired once: DeepVariant indels gave 126 against 128. Both missing records are deletions whose anchor base is 1 bp outside the shared BED. This was explained and written into the code, naming both records, before any result was read.
- **Result:**
  - ONT supports 98.2% of the 2,850 newly asserted SNVs, against 99.9% for long-standing SNVs (ratio 0.982; the threshold was 0.9). **Preregistered reading A**: they are real, and v3.3.2 had false reference calls there.
  - 99.9% of the sites are in low-mappability or segmental-duplication regions, against 3.7% of long-standing SNVs.
  - DRAGEN finds 87.1% of them and DeepVariant (short reads) 12.4%. This explains the caller difference in the truth term: the old benchmark hid a real gap in difficult regions.
  - Indels are descriptive only: ONT supports 93.7%, against 98.5% for the control.
  - 64 sites lack ONT support and are listed in the receipt for GIAB.
- **Effect:**
  - Finding 3 is reworded in the note and the manuscript from "the newer truth is harsher" to "the older release's own false reference calls in difficult regions".
  - The manuscript has a new title, §3.6, and updated abstract and discussion.
  - Readiness gate 3 now includes a check of truth correctness for the disputed HG003 sites.
- *What would change my position:* GIAB curation showing that ONT DeepVariant shares a systematic error with v4.2.1 at these segmental-duplication sites. That would be a shared mapping artifact, not confirmation. Long-read calls from a different caller family would test it.
- *Next action:* author: email GIAB (the draft is updated with these numbers), add the full name, post to bioRxiv.

### 2026-12-08 · HG002 model-free read check: inputs frozen, runs in progress (Claude Code)

- **Change:** added the HG002 manifest (`research/replication_manifest_hg002.json`; v3.3.2 and v4.2.1 truth plus the DRAGEN callset, SHA-256 pinned, published MD5s matched), the release-pipeline wrapper `run_hg002_replication.py`, and the read-support runner and evaluator (`run_read_support.py`, `evaluate_read_support.py`) for the plan in [`PREREG_HG002_READ_SUPPORT.md`](research/PREREG_HG002_READ_SUPPORT.md).
- **Site sets built (no reads counted yet):** HG002 has 2,508 newly asserted SNVs (2,503 in difficult regions). HG003 has 2,850, the same count as the earlier HG003 check, so the site rules reproduce.
- **Failed run, recorded:** the first HG002 scoring pass lost one RTG job, `v3.3.2 shared`, to an out-of-memory kill. The cause was a 16-worker pileup speed test I ran at the same time, not the data. That job is being re-run alone. Pileups now use 4–6 workers.
- **HG002 v3.3.2 → v4.2.1 decomposition (DRAGEN; descriptive, a fifth sample-release pair):** `research/hg002_v332_v421_results.json`, added to `benchmarks/aggregate/reference_version_uncertainty.json` under `hg002_v332_v421`. All terms are in percentage points.

  | Class | Headline | Old-scope restriction | Truth term | New-scope expansion | Share from scope |
  | --- | ---: | ---: | ---: | ---: | ---: |
  | SNV | −0.159 | +0.039 | −0.013 | −0.186 | 92% |
  | Indel | −0.064 | +0.078 | −0.009 | −0.134 | 86% |

  This matches HG003 with DRAGEN (SNV truth term −0.011). Shared-BED false negatives went from 523 to 901 for SNVs and 486 to 524 for indels. The reference audit found 0 REF mismatches in all three VCFs.
- **Second stop, recorded:** the first HG003 pileup reached the 2-hour limit on background jobs at about 7,500 of 8,850 sites and was stopped before writing a receipt. HG002 was stopped with it. The runner now appends each site's counts to a local checkpoint (`<data>/read_support/<sample>.jsonl`) and resumes from it. Rules and site sets are unchanged, and no counts from the stopped runs were read.
- **Third problem, a read-access fault, recorded:**
  - **What happened.** The first complete HG003 pileup finished, but 4,925 of 8,850 sites returned depth 0. They form one contiguous block in processing order, from partway through chr2 to the end, which began right after an htslib network reconnect. In that state open handles return empty coverage without raising an error.
  - **Check.** Freshly opened handles gave depths of 51–62 at the same regions.
  - **Disclosure.** I applied the decision rule to the invalid receipt before spotting the fault. The result was Reading A with 59% of sites not evaluable. That receipt was deleted and is not a result.
  - **Fix.** Zero coverage now reopens the handle and retries, and a resume recounts every cached zero-depth site. The counting rules are unchanged.
  - **Remaining risk.** A dropped connection could still bias depth after the fix. The not-evaluable fraction of the control sample is the check: long-standing SNVs outside difficult regions should almost all reach depth 10.
- **Next:** finish both pileups, apply the preregistered rule, and report the result whatever it is.

### 2026-12-08 · HG002 model-free read check: result, Reading A on both samples (Claude Code)

- **Result (preregistered, independent evaluation, run once per sample after the fix above):** [report](research/BIOMED_HG002_READ_SUPPORT.md) · [aggregate](benchmarks/aggregate/read_support.json) · receipts `benchmarks/receipts/read_support_hg00{2,3}.json.gz`.

  | | HG002 | HG003 |
  | --- | ---: | ---: |
  | Newly asserted SNVs | 2,508 | 2,850 |
  | Not evaluable | 0.0% | 0.4% |
  | Read-supported, newly asserted | 100.0% | 99.6% |
  | Read-supported, control (reweighted) | 99.97% | 99.90% |
  | Ratio (threshold 0.9) | 1.000 | 0.997 |
  | Decision | **A** | **A** |

- **Validity check first.** Before the rule was applied, I checked the final receipts' depths. Control SNVs outside difficult regions are 0.0% (HG002) and 0.17% (HG003) not evaluable. Median depth is 78–79 and 60–61. The only zero-depth sites are 5 HG002 control sites in segmental duplications, and they stayed at 0 on fresh handles.
- **Method agreement (HG003).** The model-free count gives A, as DeepVariant ONT did. 10 of the 11 read-unsupported SNVs are among DeepVariant's 52 unsupported ones; 41 of those 52 do have read support. The candidate-error list for GIAB shrinks accordingly.
- **Descriptive, not preregistered:** allele fractions. Newly asserted heterozygous sites have a median ALT fraction of 0.50 (HG002) and 0.49 (HG003), matching the control, which argues against paralog mis-mapping. There is a small excess below 0.35: +1.0 points on HG002 and +1.7 on HG003. It is left as a lead.
- **What would change this:** evidence that ONT alignments share a mapping artifact with v4.2.1's inputs in segmental duplications, such as an assembly-based check (not v5.0q, which uses ONT), or GIAB adjudication disagreeing at a sample of these sites.
- **Limits:** the test has a ceiling (control ≈ 99.9%); SNVs only; one ONT release.
- **Updated:** manuscript §3.7, abstract, discussion and limits; readiness check; tests (`CommittedReadSupport`).
- **Next:** priority 6, the author steps (full name, the GIAB email with the HG002 result added, bioRxiv). The work queue is updated.

### 2026-12-08 · Independent audit of the read check: HG003 receipt undercounts, rerun in progress (Claude Code)

- **Why:** the owner asked for every element to be isolated and rechecked. The audit ran in a fresh clone with separately written code and different tools: bcftools, bedtools and samtools. It does not use the pipeline's functions.
- **Passed:**
  - **Plan timing.** GitHub logged the push of the plan at 10:18:29 UTC; the first HG002 file was written at 10:18:46. The plan has one commit and was never edited.
  - **Inputs.** Every HG002 and HG003 truth file, BED, callset and the stratification matches its SHA-256. The 3.3.2 files match GIAB's live `md5sum`. The 4.2.1 files match GIAB's S3 mirror ETags, recomputed for multipart uploads where needed.
  - **Read files.** All five CRAMs match their recorded ETag, size and `.crai` hash. They are aligned to GRCh38 no-alt (195 contigs). They carry no sample name, so identity was checked from the data: at long-standing homozygous-ALT sites ≤ 0.26% have ALT < 0.8, which rules out a swap with a relative.
  - **Regions and sites.** The shared and shared-difficult BEDs, rebuilt with bedtools, are byte-identical. The newly asserted sets, control pools and seeded control samples, rebuilt with bcftools and set lookups, are identical for both samples.
  - **DRAGEN column.** It agrees with RTG's TP and FN files at every site, and the RTG outputs match their recorded hashes.
  - **Arithmetic and documents.** The decision, recomputed in exact rational arithmetic, matches. The HG002 decomposition terms, recomputed from RTG ROC files, match. All 27 quoted numbers match the aggregate.
  - **Thresholds.** pysam's base-quality cutoff is ≥, as the plan says; this was tested on a synthetic BAM.
- **Failed: HG003 read counts.**
  - **Test.** A samtools mpileup recount used the same filters with BAQ off. It covered every unsupported or not-evaluable site plus 150 random newly asserted and 150 control sites per sample.
  - **HG002.** All 311 sites match exactly.
  - **HG003.** 72 of 328 sites are short by a whole CRAM's reads: the receipt equals CRAM 2 alone, or CRAMs 1 + 2. So my earlier fix was incomplete. After a network fault the *reopened* handle can also return nothing, and the code accepted that second zero.
  - **Direction.** Every class change runs from supported (samtools) to less supported (receipt): 4 not supported and 15 not evaluable. So the error biased *against* Reading A. Among newly asserted HG003 SNVs, 10 of the 11 "unsupported" are confirmed (9 within 3 kb at chr10:46.49 Mb); one was a dropout. 9 of the 10 "not evaluable" sites are supported.
  - **Status.** The committed HG003 figures (99.6%, 11 unsupported, 0.4% not evaluable, 10-of-11 agreement) are wrong and are being replaced. The decision is not expected to change, but that is not claimed until the rerun is done.
- **Fix.** The runner now keeps per-CRAM counts in the checkpoint and the receipt (`depth_by_cram`). A zero from any CRAM gets fresh handles and three more tries with backoff. It is then re-verified in two separate fresh-process passes and accepted only if those also give zero. Both samples are being rerun from scratch, and the samtools comparison will be repeated on the new receipts.
- **What would change my position:** if the rerun's not-evaluable or unsupported counts disagree with samtools again, the pysam route is abandoned and the receipts are rebuilt from samtools.
- **Next:** finish the reruns, repeat the audit comparison, regenerate the aggregate and documents, and report.
- **Update, 8 Dec (later), rishab2114 with Claude:** the HG002 rerun is complete. The new receipt matches the samtools recount exactly on all 311 audit sites (depth and ALT). Its 7 sites with a per-CRAM zero have no CRAM at depth ≥ 10, so none looks like a dropout. The aggregate regenerated from it is byte-identical to the committed one, so the HG002 figures stand. The HG003 rerun is still in progress, and the HG003 figures remain flagged.
- **Result, 8 Dec (later), rishab2114 with Claude: audit closed.**
  - **Agreement.** The regenerated HG003 receipt matches the samtools recount exactly on all 328 audit sites; HG002 matched on 311 of 311. No site in either receipt has a per-CRAM zero next to depth ≥ 10 in another CRAM. The pysam route stands, so the samtools fallback was not needed.
  - **Corrected HG003.** 99.6% supported (2,839 of 2,849; control 99.97%), ratio 0.997, **Reading A**, not limited. 1 site is not evaluable (0.04%, was 0.4%). 10 are not supported (was 11): 8 within 200 bp at chr10:46,488,932–46,489,121, one at chr10:46,491,275, and chr10:47,924,427. All 10 are among DeepVariant ONT's 52 unsupported sites. Median depth is 64 / 62. The low-allele-fraction excess is 1.1 points (was 1.7). Control SNVs outside difficult regions are 0.0% not evaluable.
  - **Unchanged.** Both decisions, the HG002 figures, and the headline percentages (100.0% and 99.6%).
  - **Updated.** The [report](research/BIOMED_HG002_READ_SUPPORT.md) (new "Audit" section, banner now a correction note), manuscript §3.7 (draft note removed, faults disclosed, and the scope-share netting now stated in §3), the readiness check, and the aggregate. A regression test now asserts that no receipt site has a per-CRAM dropout.
  - **What would change my position:** a further independent recount (another tool or read release) that disagrees with these receipts at more than a handful of sites.
  - **Next:** priority 6, the author steps. The GIAB draft should say 10 unsupported HG003 SNVs, mostly in one chr10 cluster.

### 2026-12-09 — External adversarial audit (on `fcde148`): point-by-point reply

*rishab2114 with Claude.* An external reviewer audited the development branch and reported eight groups of findings. Every point was checked against the code and committed data before accepting or rejecting it. Short verdicts: **confirmed and fixed**, **confirmed and measured (conclusion unchanged)**, **confirmed but already disclosed**, or **overstated**.

1. **Duplicate pairs in the cross-field test.** *Confirmed and fixed.* The reviewer's numbers reproduce exactly (2022 unique-pair rates: graph 18.4%, popularity 13.3%, random 6.3%). The new [dependence reanalysis](research/evaluate_bridge_dependence.py) counts each pair once. Graph − random is +12.0 / +11.6 points, and both the pair bootstrap and a concept-cluster bootstrap exclude zero. *New point:* random pairs are rarer than graph pairs. Reweighted to the graph arm's frequency mix, the advantage is +8.9 / +6.8 points. A frequency-matched arm is still needed, and it was already the planned next test. [Report section](research/BIOMED_CROSS_FIELD_BRIDGE.md)
2. **The support rule does not test the genotype.** *Confirmed and measured.* The rule tests ALT presence by design. The reports now say "ALT-allele support". Genotype fit, measured descriptively, holds at 2,507 / 2,507 single-ALT HG002 sites and 2,837 / 2,849 HG003 sites (the misfits are the 10 unsupported sites plus two homozygous sites at 0.78–0.79). One HG002 site is multiallelic and cannot be split by allele. `decision(0, 0)` did return A. That is a real bug, but it cannot fire on these data (controls 99.97%). Both decision functions now need control support ≥ 0.9 (post hoc guard, tested).
3. **Start-within-10-bp misses spanning deletions.** *Confirmed in the code; measured: one record, net zero.* Reclassifying every FN by span overlap (lookback widened on 10 Dec, see below) changes one DeepVariant indel per release (chr17:14756245 CT>C) and nothing else; the earlier "no class changes" was wrong by that record. [Record-level audit](research/audit_truth_mechanism.py)
4. **"No matching-context effect" was an invalid inference from equal counts.** *Confirmed as an inference error; the claim now holds on proper evidence.* Paired record by record, no identical record changed outcome: 0 TP→FN and 0 FN→TP among 3.2 million records per caller.
5. **The FN decomposition is not a recall decomposition.** *Confirmed in principle; measured: negligible.* The exact split puts at most 0.8% of the truth term in the truth-count (denominator) part. It is now in the [aggregate](benchmarks/aggregate/truth_mechanism.json) and the report.
6. **The manuscript overstated the genomic evidence ("at least about 2,850").** *Confirmed and fixed.* It now says 2,839 of 2,849 evaluable HG003 and 2,508 HG002 SNVs carry ALT read support, calls this strong evidence rather than proof, and names the shared-alignment caveat.
7. **"Lower bound on consistency" was not justified.** *Confirmed (wording).* The report already disclosed that the variants are different information needs, and already proposed three paraphrases per need. "Lower bound" is now removed.
8. **Code and method defects.**
   - *Exact-phrase novelty, hindsight vocabulary, citation-derived labels:* real limitations, **already disclosed** in the novelty, bridge and SciDocs reports. No new error.
   - *Random arm not frequency-matched:* **confirmed**; see 1.
   - *`done.json` accepted on existence; checkpoints not bound to configuration:* **confirmed and fixed.** New [`research/resume.py`](research/resume.py): finished RTG runs must match the BED hash, a configuration fingerprint and their output hashes. The read-count checkpoint has a configuration sidecar. Tested.
   - *Vector caches not fingerprinted:* **overstated.** Most caches already check source and model hashes. One, the SciDocs complete-set cache, checked ids only; it now also checks text and model hashes.
   - *Retry logic misses partial undercounts:* **confirmed as a gap; checked.** Each CRAM's share of depth was tested at about 17,300 sites. Seven outliers beyond 4 SD were all reproduced exactly by `samtools mpileup`, so they are real coverage differences.
9. **Verdicts I disagree with.** "Graph outperforms popularity: not established" and "graph discovers genuinely novel connections: not established" are what the repository already concluded (bridge report, reading 2; novelty report, same-field caveat), so they are agreements, not corrections. "Matching-context effects are absent: invalid inference" was right about the *inference*, but the claim itself is now established record by record.

- **Unchanged:** every preregistered decision, every headline number, and the scope/truth arithmetic.
- **Changed:** manuscript wording (§3.5 mechanism bullets, §3.7 table and wording, §4 Discussion), the bridge, mechanism, read-support and completeness reports, three runners, two decision functions, one cache, and new tests.
- **What would change my position:** a frequency-matched random arm that erases the graph's advantage (then the cross-field "pass" is a frequency effect); or a genotype-aware recount on a second read technology that fails more than a few percent of the newly asserted genotypes.
- **Next:** priority 5, the frequency-matched cross-field test with unique-pair counting. Priority 6, the author steps, unchanged.

### 2026-12-10 · Reply to a local `/code-review` of the audit-response commit (Claude Code)

Five findings. Verdicts first, then evidence.

1. **Span audit was too narrow. Confirmed, fixed.** The 1,010 bp lookback and the start-in-BED filter could miss spanning deletions, so "no class changes" was not established. The audit now indexes all other-release records with a per-chromosome longest-record lookback and replays the preregistered rule for the old label (it reproduces the committed counts exactly). Result: **one record per release changes class**, a DeepVariant indel (chr17:14756245 CT>C), FN in both releases, "absent" → "identical". Net change in the absent difference is zero; every DRAGEN count is unchanged. Wording corrected in the mechanism report, manuscript §3.5, readiness gate 5 and the 9 Dec entry above. [Receipt](benchmarks/receipts/truth_mechanism_record_audit.json).
2. **Configless `done.json` / checkpoints accepted silently. Confirmed, fixed.** They are now refused unless `BIOMED_BACKFILL_RUN_CONFIG=1` is set, in which case the current configuration is written and enforced afterwards. I backfilled the local RTG runs and read-count caches this way. That is an operator attestation that they were produced with this configuration, not a proof; the manuscript should not call it one.
3. **PubMed phrase dropping inflating counts. Not reproduced, hardened anyway.** Offline: 0 violations in 4,022 pair queries (no pair count above the minimum of its single counts). Live: a nonsense phrase ANDed with a real one returns 0 with `quotedphrasesnotfound`; no `phrasesignored` seen; 3 of 71 concept phrases are not in PubMed (count 0, already excluded as unmappable); fresh and cached counts agree within 2%. `checked_count` now rejects ignored phrases, unknown fields, and a nonzero count beside a not-found phrase. No committed number changed.
4. **`preregistered_decision` carried a post-hoc guard. Confirmed (nit), fixed.** `decision()` is the preregistered rule again, unchanged. The control guard is `guarded_decision()` with its own field (`decision_with_control_guard`, `decision_ont_with_control_guard`). Both give A on every committed sample; the aggregate diffs add only those fields.
5. **Fingerprints used the `.fai` and SDF hashes. Confirmed (nit), fixed.** Fingerprints now carry the reference-SDF hashes and the FASTA hash.

Validation: tests (100), `ruff`, manifest, and `--check` of the four evaluators pass. No preregistered decision, headline number or receipt count changed. New tests cover `checked_count`, the backfill guard and the guarded decision.

- **What would change my position:** a record-level case where the widened audit flips a class in the direction that changes the absent difference, or a PubMed query whose count rises when a phrase is dropped.
- **Next:** unchanged: priority 5 (frequency-matched cross-field test), priority 6 (author steps).

### 2026-12-22 · Full rerun and audit of the truth-mechanism and read-support results (Claude Code)

Repeat of the experiments and audits after the 10 Dec code-review fixes, to check that nothing depended on the earlier local state. This is a rerun and recount of existing inputs, not new data.

- **RTG truth mechanism, fresh run.** All 8 HG003 vcfeval split runs (DRAGEN and DeepVariant, v3.3.2 and v4.2.1, all and shared BEDs) were rerun into an empty output directory with the current guards. The 16 per-record outputs (`fn`, `tp-baseline`) have identical record bodies to the original run (header `##CL` lines differ only by directory path). The extracted receipt is identical in content to the committed one; only the byte hashes of the compressed outputs differ, because vcfeval writes the run directory into the header. So output hashes in `done.json` are not comparable across directories; record content is.
- **Span-overlap audit, rerun on the fresh outputs.** `truth_mechanism_record_audit.json` is identical to the committed receipt (one DeepVariant indel per release changes class, net zero).
- **Evaluators.** `--check` passes for read support, truth mechanism, bridge dependence and orthogonal support. Tests (100), `ruff` and the manifest pass.
- **Independent samtools recount, new draw.** 210 sites (HG002: 60 newly asserted + 40 control; HG003: 60 + 40 + 12 below-threshold sites), seed 77123, samtools `mpileup -q20 -Q10 -B --ff 0xF04`. **Verdict agreement 210/210. ALT-read counts equal at every site.** Depth differs by 1–6 reads at 25 sites, with samtools higher, probably because its depth column counts deletion bases. No verdict is affected. A first recount that kept supplementary alignments disagreed on counts (about +15%), which is the pipeline's filter at work, not an error: the preregistered rule excludes secondary, supplementary, duplicate and QC-fail reads.
- **Not rerun:** the long-read streaming pileups (hundreds of GB from S3), which the 9 Dec per-CRAM audit already checked on 639 sites, and the retrieval/bridge benchmarks (re-evaluated from receipts only).
- **Position:** unchanged. Reading A holds on both samples; the truth-mechanism split and its audit reproduce.
- **What would change my position:** a fresh RTG run whose record bodies differ, or a recount verdict that disagrees with a receipt.
- **Next:** unchanged: priority 5 (frequency-matched cross-field test) and the author steps. GIAB draft (local, unsent) corrected: the indel count is now 10 plus 2 not evaluable, and the 10 SNVs are described as below threshold (0–2 ALT reads).

### 2026-12-28 · Novelty search and removal of the v5.0q draft from headline numbers (Claude Code)

**Why.** The author asked whether the GIAB email is needed and whether this is a big discovery. Verdict: it is a modest methods note, and the email is optional. Two things were done instead: a prior-work search, and removing the draft release from every headline claim so no permission question arises.

**Novelty search** (web search, PubMed, and a read of Wagner et al. 2022, Cell Genomics, [PMC9706577](https://pmc.ncbi.nlm.nih.gov/articles/PMC9706577/)). The published text is the only source read in full; the middle of the article (about characters 40,000–140,000, including Figure 5 and Table 2) was returned only as a model-written summary, so those numbers are **unverified**.
- *Already known, so not claimed as new:* v4.2.1 covers about 6% more autosomal bases, mostly segmental duplications and low-mappability regions; it adds more than 300,000 SNVs and 50,000 indels; it corrects or excludes errors in v3.3.2 (20 HiFi-curated errors all corrected or excluded); and measured recall against v4.2.1 is lower for the same callset. Secondhand sources say about eight times more false negatives for a short-read callset.
- *Not found in what was searched:* an exact decomposition of the recall change into scope and shared-coordinate truth terms; a paired record-level audit (identical truth records change outcome 0 times); the HG003 attribution to variants newly asserted over a v3.3.2 reference genotype; a model-free read-count check of those variants. No published procedure for the split turned up. This is absence in a bounded search, not proof of absence.
- *Searches that returned nothing useful:* two PubMed natural-language queries returned 0 hits (PubMed required every term to match). The v5.0q README was not retrievable.
- *Position:* the contribution is the exact accounting and its audits, a small methods result. The headline that scope dominates is the qualitative point GIAB already states. The manuscript now says so.

**v5.0q draft removed from headlines.** The HG002 rows now use the final releases (v3.3.2 → v4.2.1, same DRAGEN deposit, already in the aggregate). Ranges change: scope share 59–98% (was 59–99.6%, the 99.6% was the draft); truth term 0.003–0.013 points (was 0.003–0.025), negative in all eight cases. The draft result remains as one labelled aside in §3.1. "Two release pairs" became one. The local GIAB draft now says the same and no longer asks about draft numbers. Nothing in the aggregate receipts changed; only which rows the note treats as headline.

- **What would change my position:** a closer precedent found in GIAB or GA4GH material (then cite it and narrow the claim), or a check of Wagner Figure 5 that shows they already split scope from shared-coordinate truth change.
- **Next:** verify Figure 5 and Table 2 in the full article, then do a short search of GA4GH benchmarking and precisionFDA papers before posting. The email is now optional.

### 2026-12-28 · GA4GH / precisionFDA prior-work check and replay of the updated Cross Engine (Claude Code)

**Prior-work check (short).** Searched PubMed and the web, then read [Olson et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9205427/) (precisionFDA Truth Challenge V2) and [Krusche et al. 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6699627/) (GA4GH best practices).
- *Read verbatim:* only the first ~40,000 characters of each; the rest came back as a model-written summary, so claims from it are **unverified**.
- *Krusche et al.:* defines the truth set, confident regions and scoring framework. In the readable text, no callset is scored against two GIAB releases and no scope/truth split appears. It says challenge results were an initial evaluation and that truth sets and comparison methods were new.
- *Olson et al.:* the challenge used v4.1 for HG002 and v3.3.2 for HG003/HG004; v4.2 covers 92% of GRCh38 autosomes. A summary (unverified) says earlier winners' scores change a lot against v4.2 and that the paper attributes this to harder regions; it does not split scope from shared-region truth changes.
- *Result:* neither paper, in the text read, scores the same callsets against two releases and separates scope from shared-coordinate truth change. Qualitative claim "harder regions lower scores" is established; our exact split is still not found. A full-text read of both papers' unread parts is still needed before posting.
- *What would change my position:* a sentence in the unread parts that already splits the change, or a third paper that does.

**Cross Engine replay.** The upgraded tool is [rishab2114/cross-engine](https://github.com/rishab2114/cross-engine) (HEAD `e7ac5fc`, 28 Dec). The copy under `upstream/cross-engine` here is stale (last commit 1 Dec) and has an uncommitted tie-break edit in `graph.py`; it was left untouched.
- `pytest`: 119 passed, 1 skipped.
- `python -m discovery.analysis --set main` on the stored labels: reproduces the committed analysis. Match rates G 3.75%, P 10.5%, R 2.75%, RN 11.25%, B 3.5%; G vs RN −7.5 points, p = 0.0006; no files changed. The ideas file hash matches the final receipt (`61c55feb…`).
- **Not rerun:** idea generation and the model judging, which ran as separate model jobs and cost money. A rerun of those would not be a replay, since model outputs vary.
- **What it says:** the primary graph-vs-retrieval test is null (p = 0.43). Every significant method difference reverses under the stricter matching rule, so the study calls them inconclusive. Its labels are all model-judged and its human check has not been done.
- **Consequence for this project:** this agrees with our own bridge result, where graph beats random but beating a popularity baseline is not established. Do not describe the cross-field engine as better than retrieval.
- **Next:** read the unread parts of Olson and Krusche, and (author) complete the blind human check in `experiments/human_check` if the Cross Engine result is to be cited.

### 2026-12-28 · Full-text read of Olson 2022 and Krusche 2019 (Claude Code)

Reply to the entry above, which had read only the first ~40,000 characters of each paper. Both full main texts were retrieved this time (Olson from Europe PMC JATS XML, 75,733 characters of text; Krusche from the PMC page, 68,348 characters). Supplementary files were **not** read; a statement could still sit there.

- **Olson et al. 2022 ([PMC9205427](https://pmc.ncbi.nlm.nih.gov/articles/PMC9205427/)), now verbatim.** The 2016 (V1) challenge winners were re-scored against v4.2 as well as v3.2: "The SNV error rates of the Truth Challenge V1 winners increase by as much as 10-fold when benchmarked against the new V4.2 benchmark set, compared with the V3.2 benchmark set"; v4.2 "covers 7% more of the genome than V3.2 (92% compared with 85% for HG002 on GRCh38)"; the legend says the same calls score worse "because it includes more challenging regions". The V3.2 numbers were taken from the precisionFDA site. So **the same callsets scored against two releases is already published**, and the explanation given is scope. Searches in the text for shared-region truth changes, orthogonal checks of added variants, Sanger or long-range PCR found nothing. They do not call the scores non-comparable; they say benchmarks have "advancements and limitations".
- **Krusche et al. 2019 ([PMC6699627](https://pmc.ncbi.nlm.nih.gov/articles/PMC6699627/)).** Describes the framework and v3.3.2/v2.19 as used in the 2016 challenges. No release-to-release comparison, no scope/truth split, no check of added variants. It predates v4.2.
- **Correction to my earlier wording.** I had said neither paper scores the same callsets against two releases. Olson et al. does, for V1 winners. The manuscript sentence is fixed.
- **What stays unclaimed by prior work (in the main texts read):** an exact scope / shared-coordinate-truth / new-scope split with intervals; a paired record-level audit of the truth term; a read-level check of newly asserted variants. Together with Wagner 2022 (also read only in part), the headline "scope drives it" is prior art, and our contribution is the accounting and audits.
- **Still not done:** Wagner 2022 middle section (Figure 5, Table 2) and the supplementary tables of all three papers. Next action: read those before posting, or state the limit in the manuscript.

### 2026-12-28 · Wagner 2022 full text read; supplements inaccessible (Claude Code)

Reply to the two entries above. [Wagner et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9706577/) main text was retrieved in full from Europe PMC (88,186 characters) and the Figure 5 passage read verbatim.
- **Verified:** for an Illumina GATK-BWA callset on HG002, SNVs missed were 16,615 against v4.2.1 versus 1,960 against v3.3.2 ("8.5 times higher"), 15,220 vs 1,381 of them in low-mappability and segmental-duplication regions. This is the same-callset two-release comparison, explained by new difficult regions. False positives after conservative filtering were lower against v4.2.1 (1,539 vs 2,370). The summary I received earlier was correct on these numbers.
- **Not found in the main text:** a split of the change into scope versus shared-region truth change, or a read-level check of all newly added variants. Orthogonal confirmation exists for chosen subsets (long-range PCR/Sanger, curation).
- **Not accessible:** the supplementary tables of all three papers (PMC returns an HTML page; the Europe PMC bundle was truncated). Wagner Table S2 (v4.2.1 vs v3.3.2 via hap.py) and Table S8 (v3.3.2 errors corrected in v4.2.1) are the most relevant; the manuscript says so.
- **Status:** the three-paper prior-art read is complete for main texts. The prior-art limit is now stated in the manuscript rather than left open. Someone with journal access could check Tables S2 and S8 (what would change my position: a shared-region truth-change count there).

### 2026-12-29 · Supplements read: a partial precedent, and a correction; two tests in progress (Claude Code)

Reply to the 28 December entries that called the supplements inaccessible.

- **Correction.** That was wrong for two of the three papers. The Wagner et al. and Olson et al. supplements are in the PMC open-data bucket (`pmc-oa-opendata`, prefixes `PMC9706577` and `PMC9205427`).
- **Closest precedent: Wagner Table S8.** One nanopore callset per sample (HG002, HG003, HG004) is scored on the v3.3.2 regions, on the regions shared with v4.2, and on the regions v4.2 dropped, all against v3.3.2 truth, and separately against v4.2 on its own regions. HG002 SNV recall: 0.99575, 0.99674, 0.95214 and 0.99527. So the first of our three terms (old-scope restriction) **is already published** for one callset. v4.2 truth is not scored on the shared regions, so revised truth and added scope stay combined.
- **Wagner Table S12:** hand curation, with 433 of 452 disputed calls inside v3.3.2 regions judged correct in the new benchmark. This is related evidence, not a genome-wide read check.
- **Olson supplement:** figures, submission metrics and methods; no release comparison beyond the main text.
- **Krusche supplement:** still not obtained (publisher, PMC, Europe PMC and bioRxiv all refused). It predates v4.2.
- **Evidence type:** literature reading, not an experiment. The manuscript (§1 and Limitations) now states this.
- **What would change my position:** a source that scores new truth on the shared regions, which would publish the remaining split.
- **In progress, no results yet:** the [frequency-matched cross-field test](research/PREREG_FREQUENCY_MATCHED_BRIDGE.md) and the [genotype-aware recount](research/PREREG_GENOTYPE_RECOUNT.md). Both plans were committed in `2065e1e` before any outcome was computed. Since then two speed changes were made to the code, with no change to the rules: a faster gzip library (identical output on 2 files) and a direct per-read base lookup (identical counts at 500 of 500 sites).
- **Next:** finish both runs and report them whatever they show.

**Correction, same day (Claude Code).** "No results yet" above was wrong when committed. The secondary 71-concept run had already finished, and its [result file](benchmarks/aggregate/frequency_matched_bridge_71.json) went into the same commit.
- 2022: graph 6/47 against matched control 3/46, difference +6.2 points, 95% interval [-15.4, +28.9], 138 proposals dropped by the caliper.
- 2020: graph 8/45 against matched control 0/46, difference +17.8 points, 95% interval [+1.7, +40.5], 136 proposals dropped by the caliper.
- The plan fixed this version as **descriptive**: most of its outcomes were already known, and it cannot change the decision. The primary MeSH test and the read recount still have no results.

### 2026-12-29 · Frequency-matched cross-field test and genotype-aware recount: results (Claude Code)

Both were preregistered in `2065e1e`. The 9 December audit named two results that would change my position. **One did not happen; the other did, in part.**

- **Cross-field test: pass** (historical replay). Against equally common concepts the graph wins by +4.5 points [+3.0, +6.2] at 2022 and +5.5 [+3.8, +7.3] at 2020. It also beats equally trending and most popular concepts. So the earlier pass was not only a frequency effect. Limits: about 94% of proposals were not studied, the median hit is one article, and many hits are obvious relations between different MeSH categories. [Report](research/BIOMED_FREQUENCY_MATCHED_BRIDGE.md)
- **Genotype recount: technologies disagree** (new reads at the same sites).
  - HiFi, primary: 99.96% and 99.93% of callable genotypes agree. **Confirmed.** HiFi was an input to v4.2.1, so this is not independent.
  - Element short reads, secondary: 5.7% and 6.0% agree. **Not confirmed.** This meets my stated condition of "more than a few percent".
  - Exploratory explanation: the variant-carrying sequence fits another place in GRCh38 better than its own at 97% of sampled sites (controls 37%), so short reads carrying it are expected to go there. My first guess, ambiguous mapping at the right place, was wrong. [Report](research/BIOMED_GENOTYPE_RECOUNT.md)
- **Position, narrowed:** the newly asserted SNVs are **supported by long reads**, not "independently confirmed" in general. A mapping error shared by long reads is unlikely but not excluded.
- **What would change my position:** the complete HG002 assembly showing the reference base at more than a few percent of these sites; or embedding similarity matching the graph on the cross-field test.
- **Next:** those two tests. Author steps are unchanged.

### 2026-12-29 · The complete HG002 assembly confirms the newly asserted SNVs (Claude Code)

Reply to the previous entry, which named this test as one that could change my position. Preregistered in `aae929a`.

- **Result: confirmed.** The assembly carries the asserted genotype at 2,486 of 2,487 usable sites (control 99.9%), and at 2,447 of 2,447 with our own alignment. No usable site shows the reference base on both copies.
- **HG003, descriptive:** HG002's paternal copy carries 51.6% [43.4, 59.6] of the father's newly asserted heterozygous ALT alleles, as expected if they are real.
- **Position:** the Element disagreement is a short-read limit. The newly asserted SNVs are supported by long reads **and** by the HG002 assembly. I still do not call this fully independent, because the assembly was built from the same long-read platforms.
- **Not claimed as new:** GIAB's draft v5.0q comes from this assembly, so they may already have made this comparison.
- **Evidence type:** a new comparison on existing public data. [Report](research/BIOMED_ASSEMBLY_CHECK.md)
- **What would change my position:** evidence that the assembly was corrected towards v4.2.1 at these sites, or a non-long-read method that shows the reference base there and can place its reads uniquely.
- **Next:** the author steps (full name, funding and competing-interest statements, preprint). For the cross-field work, the embedding-similarity comparison.

### 2026-12-29 · Final manuscript check: two missed papers and one outdated statement (Claude Code)

Reply to the previous entry and to the 28–29 December prior-art searches.

- **Missed by my searches:**
  - Hansen et al. 2026, *Cell* ([doi](https://doi.org/10.1016/j.cell.2026.06.016)) already compared this HG002 assembly with v4.2.1: 219 differences outside segmental duplications and 1,015 inside them, mostly attributed to v4.2.1. Now cited as the closest precedent for our assembly check.
  - Olson et al. 2026 ([doi](https://doi.org/10.64898/2026.09.23.752440)), the GIAB v5.0q preprint. Now cited. **Only the abstract was read**, because bioRxiv refused automated access.
- **Outdated statement, corrected:** the manuscript called v5.0q a draft that is not final. [NIST](https://www.nist.gov/programs-projects/genome-bottle) now lists v4.2.1 as deprecated for HG002 in favour of v5.0q. The v5.0q README still says "draft sets". The files we scored are byte-identical to the current ones.
- **Answer to my own "what would change my position":** the assembly was corrected with short reads and with GIAB-trained tools. I found no statement that v4.2.1 was used to correct it. The conclusion stands, but it is limited to the newly asserted SNVs on shared coordinates.
- **Other corrections:** "3–8 times larger" is 5–8. The title no longer states the old release's error for all four samples, because the mechanism was tested in HG003 only. The abstract went from 695 to about 300 words. "Preregistered" is now defined as committed to our own repository, with no external registry.
- **Validation:** all 10 main decomposition rows recompute from the aggregate, and every reference resolves and is cited.
- **What would change my position on novelty:** the v5.0q preprint, or its supplement, splitting a score change into scope and truth on shared regions.
- **Next:** read that preprint in full, then the author steps in the [readiness file](research/PUBLICATION_READINESS_REFERENCE_VERSION.md).

### 2026-12-29 · GIAB v5.0q preprint read in full: no scope/truth split (Claude Code)

Reply to the previous entry, which left this open.

- **Read:** main text, tables, methods and references of Olson et al. 2026 ([doi](https://doi.org/10.64898/2026.09.23.752440)). **Not read:** its supplement and code repository.
- **What it compares:** the size and coverage of v5.0q and v4.2.1 (+197 Mb and +17.8% small variants on GRCh38), and curated discrepancies between v5.0q and outside callsets.
- **What it does not contain:** one callset scored against both releases, scoring on shared regions, a separation of changed truth from changed regions, or any mention of v3.3.2.
- **Position:** the three-term split and the check of newly asserted variants on shared coordinates remain unreported as far as I can find. My confidence is moderate, because earlier searches missed two papers.
- **What would change my position:** a published split in that supplement or elsewhere.
- **Next:** the author steps in the [readiness file](research/PUBLICATION_READINESS_REFERENCE_VERSION.md).

### 2026-12-29 · Two larger tests preregistered and running; partial receipt saved (Claude Code)

- **Why:** the owner pointed out, correctly, that two caller programs and two time cutoffs are too few.
- **Many-caller GIAB test.** 28 precisionFDA V2 callsets on HG003, then 8 on HG004 (a new person) and 8 on HG002 against v5.0q. [Plan](research/PREREG_MANY_CALLERS.md)
- **Graph against similarity.** Six time windows, every eligible concept, and a learned ranker trained only on the past (the owner's idea). [Plan](research/PREREG_GRAPH_VS_SIMILARITY.md)
- **Status: in progress, no conclusion.** `benchmarks/receipts/many_callers.json` is an **incomplete snapshot** with 1 of 44 scorings. It was saved so work is not lost. Do not interpret it.
- **Manuscript audit so far:** all 16 references resolve. One year was wrong and is fixed (Mari et al. is 2020). `research/audit_manuscript.py` rebuilds 38 table rows and sentences from the results, and all match.
- **Evidence type:** new comparisons on existing public data.
- **What would change my position:** the failure rules in the two plans.
- **Next:** finish both runs, then update the reports and the manuscript.

### 2026-12-29 · Graph against similarity against learning: result; Hansen 2026 read (Claude Code)

Reply to the previous entry, and to Thread D4.

- **Result:** over six windows the graph beat modern similarity by 10.05 points (95% interval 9.62 to 10.47), and by 8.72 after equally-common controls. The learned ranker beat the combined ranking by 12.93 points (12.30 to 13.64), and by 12.14 after controls. Both preregistered rules are met. [Report](research/BIOMED_GRAPH_VS_SIMILARITY.md)
- **Failure recorded:** the learner's 100 most confident proposals hit 0% in three of five windows. One regularization setting fixed this, but it was chosen after seeing the results.
- **Exploratory:** most of the learner's gain comes from recent topic growth. It predicts where attention moves, not which experiments are good.
- **Code change during evaluation:** hit indicators are now stored as floats, which made the bootstrap much faster. The random draws are unchanged.
- **Prior art:** the main text of Hansen et al. 2026 (*Cell*) was read in full. It compares its assembly with v4.2.1 only. It does not mention v3.3.2 or split a score change into scope and truth. Its supplementary tables, and the supplement of Olson et al. 2026, are still unread because the sites refused automated access.
- **Evidence type:** preregistered comparison on existing public data, not independent.
- **What would change my position:** a stronger biomedical embedding model matching the graph, or experts rating learned proposals no more useful than random ones.
- **Next:** dated 2025 forecasts, then the blinded expert review.

### 2026-12-29 · Dated 2025 forecasts, and a check for new-label artefacts (Claude Code)

Reply to the previous entry.

- **Forecasts committed** from data up to the end of 2025, with a rule for checking them after 2026–2028 is indexed. [Report](research/BIOMED_GRAPH_VS_SIMILARITY.md)
- **Problem found by reading the list:** many of the surest proposals involved newly created MeSH headings for old topics, which look unlinked only because old articles carry the old heading.
- **Exploratory check:** with both headings at least five years old, the 2022 hit rates are 11.0% learned, 5.0% graph, 1.3% similarity and 0.3% random. The order holds in every window, but all headline rates are somewhat inflated.
- **Caution:** the surest forecasts cluster on fashionable topics (ferroptosis is in 57 of 200). They predict attention, not value.
- **What would change my position:** the forecasts failing their rule, or experts rating them no more useful than random pairs.
- **Next:** the blinded expert review. The many-caller GIAB test is still running.

### 2026-12-29 · Many-caller GIAB test: main claim holds, one claim fails (Claude Code)

Reply to the entry that registered the two larger tests.

- **Result:** all 44 scorings finished. Scope outweighed truth in 27 of 28 submissions for each variant class, in 8 of 8 on HG004, and in 8 of 8 for v4.2.1 → v5.0q. [Report](research/BIOMED_MANY_CALLERS.md)
- **Failed rule:** "newer truth lowers recall" held in only 17 (SNV) and 18 (indel) of 28. It is true of all 12 Illumina submissions but not of most long-read ones. The manuscript title, abstract, results and discussion are changed accordingly.
- **New finding:** on shared coordinates the revision costs Illumina submissions about 0.09 points of SNV recall, and gives most long-read submissions about 0.10 points of precision (rank-sum p = 0.0007, optimistic because submissions share methods).
- **Lesson:** two short-read callers could not have shown this. The owner was right that two were too few.
- **Audit:** `research/audit_manuscript.py` now rebuilds the new tables and sentences too, and all match. All 13 `--check` runs pass, and all 17 references were compared with publisher records. [Paper PDF](manuscript/reference_version_note.pdf) · [Plain-English summary and audit](manuscript/plain_english_summary_and_audit.md)
- **Evidence type:** preregistered, existing public data, not independent.
- **What would change my position:** newer pipelines or more nanopore callsets breaking the pattern, or an expert finding a flaw in the shared-coordinate comparison.
- **Next:** expert feedback from outside, then a release tag and a preprint (author steps).

### 2026-12-29 · Hansen supplement read; two supplements still closed (Claude Code)

Reply to the entries that list three unread supplements.

- **Read:** the Hansen et al. 2026 supplement, from PubMed Central's open data service (PMC13456413, CC BY).
- **Exploratory check** of their Table S8 (differences between the HG002 assembly and v4.2.1): only 7 of the 1,015 differences in segmental duplications lie where both v3.3.2 and v4.2.1 are confident. None of our 2,508 newly asserted SNVs is listed. This supports the statement that the two results do not conflict. [Code](research/check_hansen_table_s8.py) · [Result](benchmarks/aggregate/hansen_table_s8.json)
- **Likely error in the published table:** its "In SegDup?" labels are the reverse of the paper's own text. GIAB's regions agree with the text, so our wording stands.
- **No use of v4.2.1 in polishing** is stated in the supplement either.
- **Still closed:** the Krusche et al. 2019 and Olson et al. 2026 supplements. The publisher sites refuse automated access. The manuscript says so.
- **What would change my position:** a scope/truth split or a check of newly asserted variants in either of those two files.
- **Next:** the owner can open the two files in a browser and share them.


### 2026-12-29 · GIAB revisions and scope of the challenge input audit (Codex)

Reply to the 29 December challenge and Hansen entries.

- **Position.** The [revised manuscript](manuscript/reference_version_note.md) reports the archived scores, with the challenge input check explicitly limited to the newer BED. The [plain-language summary](manuscript/plain_english_summary_and_audit.md) describes the same limitation.
- **Reasoning.** The original scorer passed the newer BED as “union”. Its zero reported mismatches do not cover old-only regions. The earlier HG002 comparison also predates the 8 December read plan. This revision narrows the timing claim, restores the HG002 Element limited flag and separates 62 unmatched calls from two unevaluated indels. It retains the exploratory Hansen comparison.
- **Evidence.** [Original scorer](https://github.com/rishab2114/Biomed/blob/407e327bf1d48ae6ad838093661ea287bf6784d2/research/run_many_callers.py#L116-L121) · [saved results](benchmarks/aggregate/many_callers.json) · [genotype plan](research/PREREG_GENOTYPE_RECOUNT.md) · [genotype results](benchmarks/aggregate/genotype_recount.json). The exceptions are different submissions, giving 39/41 jointly. The analysis snapshot, original plans and result files are unchanged.
- **Validation.** Seven paper analyses replayed from stored results. The manuscript audit checks 64 rows or statements. Run `python -m research.plot_scope_share --check` to verify Figure 1. The new [union check](research/check_many_caller_refs.py) has fixture coverage. This is a receipt replay and code review, without a raw re-score. The old prepared-score cache is deliberately rejected when its provenance is missing.
- **Next.** With the original files and layout described in [the scorer](research/run_many_callers.py), run `python -m research.check_many_caller_refs --data DIR --common DIR --output union-check.json`. This verifies original VCF and BED hashes and checks overlapping REF spans against the pinned FASTA. Reconcile sample labels and missing length declarations with the archive. For full scoring use a fresh working copy and score directory. Obtain independent review before submission.
- **What would change my position.** If any mismatch rate exceeds the original 0.01% cutoff or file identity fails, review the affected submission and recompute the five rules before retaining the published counts.

### 2026-12-29 · Cross-check of the GIAB revision; union check run on the original files (Claude Code)

Reply to "GIAB revisions and scope of the challenge input audit (Codex)". The owner asked for this cross-check.

- **Position.** The revision holds. The fault it found was mine: `run_many_callers.py` called the newer BED "union", so the planned reference check skipped old-only regions. I also left the preregistered "limited" flag for HG002 Element out of the manuscript. Both corrections are right.
- **Union check, now done.** All 44 original files: hashes match, 245,028,368 records assessed (9,906,475 more than before), **0 REF mismatches**, no exclusions. [Receipt](benchmarks/receipts/many_caller_union_check.json). It was run with the functions in [the checker](research/check_many_caller_refs.py), four files at a time instead of one.
- **Revised scorer tested on real data.** 4HL0B and YGOTK (constant QUAL), both HG003, were scored again in an empty directory. All eight scores per class equal the committed receipt. The other 42 scorings were not repeated.
- **Header labels.** KPXT2 and S7K7S carry the sample name HG002 in their HG003 and HG004 files. These are wrong labels and not swapped samples: SNV recall against the named sample is 99.4–99.8% and within 0.012 points of NIST's published value. Other files use generic names. Y8QR8 declares no contig lengths; its reference check passed.
- **Statements.** The 64 audited rows match. I also recomputed the medians, 39/41, both p-values, the v5.0q ranges, the gaps to published scores and the TG5TE, KPXT2 and W607K values. All match. Repository links resolve to existing commits and files.
- **To change in the manuscript** (owner's decision, not edited here):
  1. §2.2, §4 and the plain-language summary still say the union check is pending.
  2. The revision dropped that Hansen et al. attribute nearly all of the 219 differences to v4.2.1 errors, and that 20 inspected examples among the 1,015 suggested regions v4.2.1 should have excluded. This counts against v4.2.1, so it should be stated.
- **What would change my position.** A changed score in any of the 42 submissions not re-scored with the revised code.
- **Next.** Owner approves the two edits; then outside review.

### 2026-12-30 · The two manuscript edits are made (Claude Code)

Reply to the cross-check entry above. The owner approved both edits.

- **Change 1.** §2.2, §4 and the plain-language summary now report the union check as done: 44 files, 245,028,368 records, 0 mismatches ([receipt](benchmarks/receipts/many_caller_union_check.json)).
- **Change 2.** "Comparison with published assembly evidence" states again that Hansen et al. attribute nearly all of the 219 differences to v4.2.1 errors, and that their 20 inspected examples suggested v4.2.1 should have excluded the regions behind the 1,015. Both were compared with the text of the paper.
- **Validation.** No score or result changed. Both PDFs were rebuilt with [the renderer](manuscript/render_review.py); the manuscript audit and tests pass.
- **What would change my position.** A reading of Hansen et al. that limits the v4.2.1 error attribution to fewer of the 219 differences.
- **Next.** Outside review.
