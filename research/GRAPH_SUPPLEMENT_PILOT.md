# Graph expansion after a protected keyword shortlist

## Design

We previously found that replacing much of the keyword shortlist with graph-selected papers cost some known sources. This experiment asks whether two graph-selected supplements add more evidence than the next two keyword results when both receive an identical six-paper BM25 base.

Freeze 12 new development questions and 18 preselected source roles before retrieval. Six questions need one role and six need two roles. All target sources are present in the same frozen 200-paper corpus. Choose one or more acceptable PMID controls for each role. These controls test known-item retrieval. They give a reproducible way to check that sources were delivered, while separate reviewers judge whether a source is applicable and whether a proposed experiment is sound.

Both arms use the same query, input abstract files, study corpus and six protected BM25 results. One arm adds keyword ranks 7 and 8. The other adds graph-selected papers while excluding those six, using the original Cross Engine and GRAPH scoring, and backfills with BM25 if graph candidates run out. Both final packets hold eight papers. The packet identifiers mask the arm labels. The same configuration was used for all 12 questions. This is an additional set of development questions against a reused corpus.

## Results

| Method | Papers per task | Specified source roles covered | Complete tasks | Newly completed tasks |
| --- | ---: | ---: | ---: | ---: |
| Six keyword papers | 6 | 11/18 | 6/12 | — |
| Six keyword papers plus two keyword additions | 8 | 13/18 | 8/12 | 2 |
| Six keyword papers plus two graph-assisted additions | 8 | 13/18 | 7/12 | 1 |

Every original keyword paper remained in its original position. Additions differed on 10 of 12 questions. Both arms completed the complete-reference/sex-chromosome task, with the same qualifying added source. The keyword arm alone completed the pangenome design task by adding the draft human pangenome study. The graph arm alone added relevant repeat-aware benchmarking evidence for the difficult-locus task. That task still lacked the specified paralog-aware method in both packets. Four tasks remained incomplete under both eight-paper policies.

The head-to-head result supports keeping **keyword retrieval as the default**. Graph expansion is a candidate optional exploration feature because it can supply a useful different paper without displacing core evidence. This small test leaves downstream decision quality and time open. The original independent 24-question review protocol and blinded packets remain separate and byte-identical. Any changes to corpus coverage, ranking or graph filters should be tested on further fresh tasks before judging improvement.

[Draft human pangenome study](https://pubmed.ncbi.nlm.nih.gov/37165242/) · [Repeat-aware benchmark](https://pubmed.ncbi.nlm.nih.gov/38671154/) · [Paralog-aware method](https://pubmed.ncbi.nlm.nih.gov/33035301/) · [Full results](../ARCHIVE.md#access-to-working-materials)

## Reproduce

Provide the same five frozen abstract XML files used by the original 200-paper pilot. The runner validates all five hashes and the paper manifest. The task file contains the source-role targets. The packet file contains the masked materials and the method key supplies the assignments for scoring. Run from the repository root:

```sh
python3 -m research.run_graph_supplement prepare --abstracts /path/to/working-{0,1,2,3,4}.xml \
  --packets research/graph_supplement_packets.json --key research/graph_supplement_key.json
python3 -m research.run_graph_supplement assess \
  --packets research/graph_supplement_packets.json --key research/graph_supplement_key.json
```

The experimental packets and key were byte-identical across two Python hash seeds. All 23 repository tests passed. The original graph configuration retains its previous evidence budget and seed count.
