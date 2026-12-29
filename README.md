# BioMed research preview

Start with the [handoff index](ARCHIVE.md) and the [living project discussion](DISCUSSION.md) for current decisions and next work. The [research index](research/README.md) lists every report with its status.

BioMed explores whether a literature graph can recover exact evidence for questions about published human-genomics benchmarks. The completed matched-budget experiment is shown below. The [project archive](ARCHIVE.md) links to the source, manuscript, benchmark receipts, research plans, audit and project log.

## Results

| Search method | Exact evidence in top 10, reworded questions | Exact evidence in top 10, masked-result checks |
| --- | ---: | ---: |
| Hybrid paper search | 6/15 | 78/107 |
| Hybrid with BioMed graph | 7/15 | 76/107 |
| Hybrid with rewired graph | 6/15 | 76/107 |
| Direct passage search across the panel | 7/15 | 107/107 |

The graph recovered one additional exact answer relative to ordinary hybrid search. The direct passage method also recovered it. The pilot leaves a general graph advantage and novel research discovery unproven.

- [Review the study and inspect the 15 reworded cases](docs/index.html)
- [Study protocol and evaluation setup](PROTOCOL.md)
- [Recorded per-question ranks and summary](benchmarks/results.json)
- [Reworded questions and source locators](benchmarks/reworded_cases.json)
- [Verify summary counts from the recorded ranks](verify.py)

Run `python3 verify.py` with Python 3.11 or later. Open `docs/index.html` to browse the study offline. For a hosted review page, GitHub Pages can serve the `docs` folder on the default branch.

The review includes source locators, computed ranks, aggregate metrics, and an offline replay of the summary. The retrieval experiment was run against 20,022 sentences from 179 PubMed Central articles. The replay checks the exported ranking receipt. Reproducing retrieval requires the full XML snapshot, model files, and research pipeline.

The three paper-shortlist methods use the same paper and passage output budgets. The rewired graph preserves incoming and outgoing degree. The direct passage comparison has access to the full panel. The two question groups are reported separately because masking values in source sentences preserves more of the answer's wording.

## Checking and developing the code

```sh
python3 verify.py                              # data checksums + published counts (standard library only)
python3 -m unittest discover -s tests -v       # tests that need the upstream projects skip cleanly
python3 -m pip install -e ".[discovery,dev]"   # optional: `biomed` command, discovery dependencies, lint and coverage
python3 -m pip install -e ".[research]"        # optional: numpy, ONNX Runtime, tokenizers, pyarrow, SciPy, torch for full-text experiments
```

`verify.py` first checks every committed receipt and data file in `benchmarks/` and `research/` against [MANIFEST.sha256](MANIFEST.sha256). The file also works with `sha256sum -c MANIFEST.sha256`. After an intentional data change, run `python3 verify.py --write-manifest` and commit the updated manifest with the change.

To run the full suite, clone the two pinned upstream projects as described in [ARCHIVE.md](ARCHIVE.md#running-the-public-checkout). The [CI workflow](.github/workflows/ci.yml) runs the public checkout on Python 3.11 and 3.13. It also runs the full setup with lint and a coverage floor.

To check whether a proposed concept link is new to all of PubMed, not only to the frozen corpus, run `biomed novelty "concept a" "concept b" --as-of 2022 --through 2025`. The command makes live NCBI requests and caches the counts, and `--offline` replays from the cache. To label every discovery proposal the same way, add `--novelty` to `biomed explore`. The [PubMed novelty report](research/BIOMED_PUBMED_NOVELTY.md) gives the historical replay. Graph proposals were studied later more often than random ones at both the 2020 and 2022 cutoffs, but almost all of them are links within one field.

## License and citation

- Code: [Apache License 2.0](LICENSE).
- Text, reports, the manuscript and BioMed-produced result files: [CC BY 4.0](LICENSE-docs.md).
- Third-party data and the upstream projects keep their own terms ([NOTICE](NOTICE)).
- How to cite: [CITATION.cff](CITATION.cff).
