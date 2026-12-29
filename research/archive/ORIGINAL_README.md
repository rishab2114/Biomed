# BioMed working snapshot instructions

> **Archived 29 Dec 2026.** The entry points are now the [README](../../README.md), the [archive index](../../ARCHIVE.md) and the [research index](../README.md). This file stays the command reference for the early experiments.

Run the commands from the repository root. See [the archive index](../../ARCHIVE.md) for the public snapshot scope and external prerequisites.

Biomed helps researchers ask where tools miss human small variants, inspect the papers behind a proposed explanation, and define an experiment that could check it. The first prototype connects a genome context, a possible source of error and a measurable benchmark outcome.


[Open the Biomed demo instructions](../../mvp/README.md) to build the offline comparison dashboard from the verified receipts.
## Research plan and history

[Graph supplement experiment](../GRAPH_SUPPLEMENT_PILOT.md) · [Graph evidence-source pilot](../GRAPH_REVIEW_PILOT.md) · [Three-sample benchmark replication](../THREE_SAMPLE_REPLICATION.md) · [HG002 fixed-callset release comparison](../HG002_RELEASE_COMPARISON.md) · [Biomed specialization and HG002 preflight](../BIOMED_SPECIALIZATION.md) · [Phase 2 plan](../PHASE_2_PLAN.md) · [Project log](../PROJECT_LOG.md) · [Full-pool results](FULL_POOL_RUN.md) · [Code audit and reverse evidence test](../PHASE_2_CODE_AUDIT.md)

## Run the Phase 2 public benchmark

The Phase 2 comparison scores the deposited HG003 and HG005 callsets with RTG Tools 3.12.1. Java and enough space for roughly 2 GB of compressed inputs plus a 1.1 GB reference index are required. The commands verify the pinned input checksums, audit the VCF REF alleles, and score both the primary and sensitivity comparisons.

```sh
python3 -m research.run_phase2 fetch --data local-data/phase2
python3 -m research.verify_phase2_reference --data local-data/phase2
python3 -m research.run_phase2 prepare --data local-data/phase2
python3 -m research.run_phase2 score --data local-data/phase2 --sample HG003
python3 -m research.run_phase2 score --data local-data/phase2 --sample HG005
python3 -m research.run_phase2 summarize --data local-data/phase2
```

[Phase 2 results](../PHASE_2_RESULTS.md) · [Locked input manifest](../phase2_benchmark_manifest.json) · [Blinded retrieval protocol](../PHASE_2_REVIEW_PROTOCOL.md) · [Optional 30-hop retrieval test](PHASE_2_HOP_TEST.md) · [130-hop and corpus-size sweep](../PHASE_2_SCALE.md)

## Run the pilot

Run from the repository root with Python 3.11 or newer. The literature prototype runs offline with the standard library and the included Cross Engine module.

```sh
python3 -m biomed concepts --as-of 2022
python3 -m biomed explore 'graph mapping' --as-of 2022 --top 3
python3 -m biomed evaluate --cutoff 2022 --through 2024 --top 3
python3 -m biomed --scope genomics evaluate --cutoff 2022 --through 2024
python3 -m research.evaluate_pool --cutoff 2022 --through 2024
python3 -m biomed datasets
python3 -m unittest discover -s tests -v
```

- `explore` lists pairs absent from the corpus through the cutoff. For each proposed bridge it shows the papers behind each hop. Use `--method lexical` or `--method popularity` to inspect the same candidate pool under a different ranker.
- `evaluate` compares rankings against concept pairs co-mentioned in later papers. The default has 200 papers across three scopes: 84 genomics, 46 discovery and AI, and 70 analytical chemistry. Use `--edition 100` or `--edition 120` for a prior corpus, or `--corpus research/seed_papers.json` for the 14-paper pilot. [200-paper results](../POOL_200.md) · [Original pilot](../PILOT.md)
- `research.evaluate_pool` compares indexes against identical genomics candidates and later genomics labels. Use `--extension chemistry --prior-extension-edition 120` to compare the original 20 chemistry papers and the expanded 70 on the same tasks.
- `challenge` reads the published per-genome precisionFDA TSV and summarizes paired recall and precision differences for the Illumina submissions. Pass the file path as the argument. The exact download URL and checksum are in the data manifest.
- `datasets` lists the authoritative sources, release constraints and required files for genomic validation. [Data manifest](../datasets.json)
- The 200 references include verified PMIDs and DOIs, short evidence summaries, a search record and a Zotero-compatible bibliography. [Papers](../papers.json) · [Search record](../search_manifest.json) · [Zotero import](../references.bib)

## Run the full-pool abstract experiment

Install the optional requirements into your environment. `auto-discover` fetches PubMed abstracts for the papers in the index and ranks text-derived candidates with functions from both upstream repos. Use `--all-field-pairs` to let chemistry, genomics, and discovery all be candidate endpoints. Use `--abstracts` with local PubMed XML to reproduce a particular snapshot. [Full-pool run](FULL_POOL_RUN.md) · [200-paper expansion](../POOL_200.md)

```sh
python3 -m pip install -r requirements-discovery.txt
PYTHONHASHSEED=0 python3 -m biomed --edition 200 auto-discover --all-field-pairs --top 10
PYTHONHASHSEED=0 python3 -m biomed --edition 200 auto-discover --all-field-pairs --minimum-edge-papers 2 --top 10
python3 -m research.evaluate_pool --extension chemistry --cutoff 2022 --through 2024
python3 -m biomed challenge-stability local-data/anonymized_results_by_genome.tsv
```

Adjacent tags in the literature graph are co-mentions. Each hypothesis and each claimed performance effect requires independent review. The project works on public human benchmarking evidence.

## Source history

| Source | Imported tree | Branch and revision |
| --- | --- | --- |
| [Cross Engine](https://github.com/rishab2114/cross-engine) | `upstream/cross-engine/` | `claude/sweet-rubin-x904zm` at `576e1b5bb44ec7552d6a97f80632052b3f54a3ae` |
| [GRAPH](https://github.com/rishab2114/GRAPH) | `upstream/graph/` | `main` at `090e599c74d83b9a6f0370890db5ae9bbbf8e34c` |

Both source trees were initially imported exactly as tracked. The Biomed copy later made a targeted tie-breaking fix in Cross Engine; the original source branch and commit are still available. All fetched source branches retain their original commits under `upstream/cross-engine/*` and `upstream/graph/*`. The two advertised GRAPH pull-request heads are preserved under `upstream/graph/pull/*`. The sources exposed no tags. GitHub issues, comments, and repository settings live separately from Git's tracked files and history. The imported projects keep their existing setup, research logs and dependencies.

The biomedical prototype reuses Cross Engine's `ConceptGraph` for co-occurrence counts and citations. It applies GRAPH's endpoint-frequency baseline to the same candidate pool and replays predictions chronologically. See [research brief and experiment design](../PILOT.md).

## Compare full-text sections

`compare-sections` is a command-line pilot for public human benchmark scoring. Supply a shortlist as local PMC JATS XML articles with full-text bodies. Use the pinned BGE-small model and tokenizer from the contextual graph build with NumPy, ONNX Runtime, and tokenizers installed.

```sh
python3 -m biomed compare-sections 'How does scorer choice affect recall in shared hard-to-map human benchmark regions?' \
  PMC10710436.xml PMC11489684.xml PMC9706577.xml --dimension scorer --model PATH_TO_BGE_FILES
```

The pilot extracts Methods, Results, and Discussion passages, screens for the selected measurement dimension, and ranks cross-paper pairs by their semantic similarity and relevance to the question. It reports the best pair per ordered pair of papers, including the source text, section, locator, and source XML checksum. Its measurement questions are fixed prompts for review. Candidate pairs require review for applicability and novelty. The supplied XML files and any output that quotes them should be handled under the articles' applicable terms.

Add `--expand-with OTHER_ARTICLE.xml ANOTHER_ARTICLE.xml --hops 2` to follow each candidate limitation into a separate pool. Each hop compares the current passage to passages from unused papers while retaining the original question in the score. Expansion can cross to a passage without a matching measurement keyword. It keeps up to three paths per depth and uses an exploratory minimum cosine similarity of 0.55 for each hop. Edges indicate a candidate method-to-limitation match or a candidate related method, limitation, or finding. These are semantic suggestions for review.

Add `--route-papers 5 --graph` to use and export the nested graph. The outer layer uses each paper's title and abstract to shortlist related papers. The inner layer holds sections and passages. Once a path is inside a paper, the current passage can steer the outer shortlist toward another paper. The new paper's passages must then meet the passage similarity cutoff. The export includes separate identifiers for papers, sections, and passages, with containment edges and distinct scores for paper routing and passage matching. [Five-paper graph example](../../ARCHIVE.md#access-to-working-materials)

For a paired HyDE-style comparison, repeat the same command with `--hypothetical hypothetical.txt`, supplying a hypothetical answer as retrieval input. The question remains in the ranking signal. Only passages from the XML corpus are returned as sources. The command accepts hypothetical text and does not generate it.

The [five-paper pilot record](../../ARCHIVE.md#access-to-working-materials) records both runs, including source checksums and passage locators. The two runs used 900 passages and returned two starting pairs and six two-hop paths each. They use the same papers and parameters and differ only in the optional hypothetical text. This is a one-question smoke test. It provides no estimate of ranking quality, novelty, or improvement from hypothetical text.

The [scale snapshot](../section_scale_manifest.json) pins 35 full-text articles. It is separate from the production demo catalog. The following run compares global passage search, outer and inner routing, and the same routing with hypothetical-answer text. Obtain the listed PMC XML files from Europe PMC and save them as `PMC<number>.xml`. The evaluator verifies every file against the pinned snapshot before ranking.

The [scale results](../../ARCHIVE.md#access-to-working-materials) cover 6,346 passages and 108 prompts from 18 authored question families crossed with six contexts. Each arm returned 648 paths with two additional hops. The outer and inner graph reached 131 distinct destination passages, including 88 with none of the seed-screening measurement keywords. Global passage search reached 106 distinct destinations and the hypothetical-text arm reached 126. These counts measure reach under the same output budget. Relevance and novelty still need independent labels. The test suite also exercises 108 controlled path scenarios with known expected routes and up to four hops.

```sh
python3 -m research.run_section_scale --xml-dir PATH_TO_XML \
  --manifest research/section_scale_manifest.json --model PATH_TO_BGE_FILES \
  --output section_scale_results.json
```

## Citation recovery benchmark

The [citation snapshot](../section_citation_manifest.json) extends the full-text collection to 145 usable public human genome benchmarking and adjacent analysis papers, including all 35 from the previous round. Fifteen of the 160 downloaded XML files had no eligible passages. The usable collection has 23,388 passages. The evaluator sampled 6,100, with at most 16 per section type per paper. The 137 scored contexts span 68 citing papers and 41 cited papers.

Each query is an actual sentence from a paper that cites one source in the snapshot. The evaluator removes citation markers, drops explicit citation identifiers, target titles, author surnames detected in the reference, and exact matches to passages in other papers. It excludes the citing article from all retrieval arms. A cited paper is a known target. Other papers in the shortlist can still be useful. Candidate text contains paper titles, abstracts, and Methods, Results, or Discussion passages. The graph only uses text similarity and receives no citation edges or relevance labels. Background passages may supply queries.

The benchmark compares BM25, dense title and abstract search, hybrid search, global full-text passage search, an abstract shortlist reranked by full text, nested graph routing with one or two hops, and a random-route control. The routed arms start from the same four seed papers. All methods return 20 unique papers. Metrics are Hit@5/10/20 and MRR@20 for the known cited paper. Confidence intervals resample citing papers so related queries from the same paper stay together.

Use the [per-query receipt](../section_citation_results.json) to inspect source identifiers, locations, target ranks, and shortlists. Citation recovery is a proxy for finding known evidence. It leaves the relevance of other papers, the validity of typed scientific relationships, novelty, and possible encoder pretraining overlap open.

| Method | Hit@10 | Hit@20 | MRR@20 |
| --- | ---: | ---: | ---: |
| BM25 | 55.5% | 66.4% | 0.386 |
| Dense title and abstract | 59.1% | 67.2% | 0.402 |
| Hybrid | 60.6% | 73.0% | 0.443 |
| Global full-text passage search | 43.1% | 59.1% | 0.235 |
| Abstract shortlist reranked by full text | 59.1% | 67.2% | 0.374 |
| Nested graph, one hop | 59.9% | 70.8% | 0.379 |
| Nested graph, two hops | 60.6% | 72.3% | 0.380 |
| Random routes reranked by full text | 51.8% | 52.6% | 0.355 |

Hybrid and two-hop routing each found 83 cited papers within the top 10, with nine unique hits per method. Hybrid placed the cited paper higher on average. The one-hop graph's Hit@10 gain over the random-route control was 8.0 percentage points with a 95% source-cluster interval of 1.6 to 14.4. Its gain over abstract shortlisting with the same full-text reranker was 0.7 points with an interval of −3.3 to 4.4. The snapshot supports using nested routing to explore different connections. Hybrid remains the default for ranked search.

```sh
python3 -m research.fetch_section_citation_snapshot \
  --manifest research/section_citation_manifest.json --output PATH_TO_XML
python3 -m research.run_section_citation_benchmark \
  --manifest research/section_citation_manifest.json --xml-dir PATH_TO_XML \
  --model PATH_TO_BGE_FILES --output section_citation_results.json
```

## 10,000-paper full-text corpus

The [frozen corpus manifest](../fulltext_corpus_10000.jsonl.gz) identifies the JATS XML used for each paper. Every record has a unique PMC identifier, title, XML checksum, acquisition group, and counts of paragraphs with eligible passages by Methods, Results, or Discussion. Nonempty DOI and PubMed identifiers and normalized titles are also unique. The original 145 citation-benchmark articles remain in the corpus. The remaining papers are broader human genomics literature, including variant analysis, sequencing, reference cohorts, population genetics, and association studies. The [acquisition record](../fulltext_corpus_10000_acquisition.json) records the search queries. The [summary](../fulltext_corpus_10000_summary.json) reports coverage by section and acquisition group.

The archive includes the manifest and fetcher. The full-text XML is retrieved from the source when restoring the collection. Extract the two JSONL files with the commands in the [archive index](../../ARCHIVE.md#benchmark-files), then restore the citation snapshot and use the expanded manifest to materialize the full text. Existing matching files can be reused. If a source version changes, the fetcher reports the checksum mismatch.

```sh
python3 -m research.fetch_section_citation_snapshot \
  --manifest research/section_citation_manifest.json --output PATH_TO_PRIOR_XML
python3 -m research.build_fulltext_corpus \
  --restore research/fulltext_corpus_10000.jsonl --prior-xml PATH_TO_PRIOR_XML \
  --output PATH_TO_CORPUS
```

The [10,000-paper graph and benchmark audit](../FULLTEXT_GRAPH_10000_AUDIT.md) records the complete structural counts, the sampled semantic graph, the 14 retrieval comparisons, and a matched-settings 145-paper size control. The benchmark reused the 137 frozen citation queries. The graph edge file uses positional indices into the [graph node manifest](../fulltext_graph_nodes.jsonl.gz), with passage positions assigned by flattening each paper's `representatives` list in order.

Run the audit after restoring the XML snapshots. Use the pinned BGE-small model and tokenizer. The following commands use one worker. To distribute indexing and overlap checks, run each stage with `--workers 3` and `--worker` set to 0, 1, and 2 in separate processes. Pass `--overlap-shards 3` to the benchmark in that case.

```sh
index_args=(--manifest research/fulltext_corpus_10000.jsonl --xml-dir PATH_TO_CORPUS/xml
  --prior-receipt research/section_citation_results.json --prior-xml PATH_TO_PRIOR_XML
  --model PATH_TO_BGE_FILES --output GRAPH_INDEX)
python3 -m research.index_fulltext_graph "${index_args[@]}" --queries-only
python3 -m research.index_fulltext_graph "${index_args[@]}"
python3 -m research.index_fulltext_graph "${index_args[@]}" --leakage
python3 -m research.run_fulltext_graph_audit --manifest research/fulltext_corpus_10000.jsonl \
  --cache GRAPH_INDEX --model PATH_TO_BGE_FILES --output GRAPH_RESULTS
python3 -m research.verify_fulltext_graph_audit --manifest research/fulltext_corpus_10000.jsonl \
  --cache GRAPH_INDEX --xml-dir PATH_TO_CORPUS/xml --prior-receipt research/section_citation_results.json \
  --output GRAPH_RESULTS
```

## Discovery benchmark pilot

The public panel contains the completed historical cases. The review command requires the separately distributed prospective materials.

The [discovery benchmark](../BIOMED_DISCOVERY_BENCHMARK.md) tests whether a dated, source-backed method can be linked to a documented limitation and recovered as a historical research design. It also generates blinded proposals for independent review. This benchmark complements known-citation retrieval. The historical pilot uses a curated candidate panel and leaves open-ended discovery over the full index for later validation.

Use the pinned BGE-small model and tokenizer. Rank and score historical cases in separate invocations so the outcome key is unavailable to the ranking command. The prospective review score requires two completed blinded reviews per proposal. The coordinator key is separate from the review cards and blank score sheet.

```sh
python3 -m research.run_discovery_benchmark rank \
  --panel research/discovery_panel.json --model PATH_TO_BGE_FILES --output DISCOVERY_RESULTS
python3 -m research.run_discovery_benchmark historical \
  --panel research/discovery_panel.json --predictions DISCOVERY_RESULTS/discovery_predictions.json \
  --outcomes research/discovery_outcomes.json --output DISCOVERY_RESULTS/discovery_historical_results.json
python3 -m research.run_discovery_benchmark review \
  --cards DISCOVERY_RESULTS/discovery_blind_cards.json --key DISCOVERY_RESULTS/discovery_review_key.json \
  --judgments COMPLETED_SCORES.csv --output DISCOVERY_RESULTS/discovery_prospective_scores.json
```

## Public-data execution and open-corpus evidence review

The [execution report](../BIOMED_PROSPECTIVE_EXECUTION.md) records the 11-card triage, three public-data reanalyses, structured qualifier controls, and 36-question retrieval run. The full-corpus candidate run preserves separate paper and passage steps. It stores source locations and checksums so reviewers can inspect why a proposal was surfaced.

The public precisionFDA TSV is pinned in [the data manifest](../datasets.json). Supply the published file to rerun the outcome analyses. The open-corpus runner uses the existing BGE encoder, 10,000 titles, and stored graph. It fetches only the shortlisted full texts. The output directory separates the reviewer cards from the coordinator's ranking-arm key.

```sh
python3 -m research.run_prospective_execution --challenge PATH_TO_CHALLENGE_TSV --output prospective_execution.json
python3 -m research.run_open_discovery --questions research/open_discovery_questions_36.json \
  --model PATH_TO_BGE_FILES --output OPEN_RESULTS --xml-cache OPEN_XML
```

For the passage ablation, copy the initial `open_discovery_shortlists.json` to a second output directory. Repeat the command with that directory, `--reuse-ranking`, and `--sample-per-role 12`. Use the same cached XML. The ablation holds the paper shortlists fixed while comparing broader within-paper passage selection.

## Evidence feedback

The [feedback report](../BIOMED_EVIDENCE_FEEDBACK.md) covers blinded passage review, evidence retries, and training a verifier candidate from reviewer judgments. Append `--evidence-feedback COMPLETED_REVIEWS.csv` to the discovery command to apply feedback to the exact card snapshot. The runner writes a per-question, per-ranking-arm evidence decision with a record of the sources tried.

```sh
python3 -m research.run_evidence_feedback queue \
  --cards research/open_discovery_blind_cards.json --output evidence_feedback.csv
python3 -m research.run_evidence_feedback fit \
  --cards research/open_discovery_blind_cards.json --feedback COMPLETED_REVIEWS.csv \
  --xml OPEN_XML --split research/evidence_feedback_split.json --model PATH_TO_BGE_FILES \
  --incumbent research/scifact_verifier_head.npz --weights CANDIDATE.npz \
  --output fit_status.json
```

Use the [review instructions](../EVIDENCE_REVIEW_GUIDE.md) to prepare the judgments. The supplied partition file is for the first review batch. A checkpoint needs at least 100 held-out pairs with agreed labels, plus the reported precision and improvement criteria.

## Exact-passage retrieval

The [matched-budget comparison](../BIOMED_MATCHED_EVIDENCE_RETRIEVAL.md) tests whether the stored graph helps retrieve exact evidence from published human-genomics benchmarks. It keeps the paper shortlist and passage output depth the same across the three main arms. [Protocol](../EVIDENCE_RETRIEVAL_PROTOCOL.md)

```sh
python3 -m research.run_evidence_retrieval fetch --xml MATCHED_XML --output MATCHED_RESULTS
python3 -m research.run_evidence_retrieval freeze --xml MATCHED_XML --output MATCHED_RESULTS
python3 -m research.run_evidence_retrieval rank --xml MATCHED_XML --model PATH_TO_BGE_FILES --output MATCHED_RESULTS
python3 -m research.run_evidence_retrieval score --output MATCHED_RESULTS
```

The freeze command creates separate query and answer-key files. Compare the generated snapshot checksums to [the experiment snapshot](../evidence_retrieval_snapshot.json) to check that you are scoring the same inputs.
