# Biomed demonstrator

## Build from the public checkout

Follow the [handoff index](../ARCHIVE.md) to install the pinned Cross Engine dependency. From the repository root run:

```sh
python3 mvp/build.py --public
```

Open `mvp/biomed-mvp.html` in a browser. This edition includes the four benchmark audits, searchable metadata from the 10,000-paper human-genomics corpus and curated set, the benchmark graph expander, and the contextual graph's 200- and 500-abstract snapshots. It uses the publication identifiers and passage hashes in GitHub. Search by title, PMID, PMCID, or DOI. To smoke-test the result, check the three HG002 indel recall comparisons below and open a paper from either graph view.

## Full working build

With the full working catalog snapshots and supplement experiment materials installed, `python3 mvp/build.py` builds the 155,000-record version. The descriptions of catalog scale and saved graph supplements below apply to that build.

Open `biomed-mvp.html` in a desktop or mobile browser. The demonstration loads the recorded results for HG002, HG003, HG005 and HG007 from the project receipts. Start at HG002, compare each release's regions to the shared and shared hard-to-map regions, and inspect a chart row or graph node. The audit export contains input sources, checksums, counts and scores for the selected region comparison.

Switch to Evidence library to search 155,000 publication records by keyword, PMID, or DOI. The catalog includes 77,500 new PubMed-indexed records retrieved through Europe PMC. Explore related evidence opens saved results from the supplement experiment. [Catalog expansion and methods](../research/BIOMED_CATALOG_AND_CONTEXTUAL_GRAPH_DOUBLING.md)

Open Graph expander from the sidebar, click Expand case in an audit, or use Expand connections on a paper. The explorer follows graph links offline. Use the node-type filter to find a release, region, score, reference, topic, or paper. A measured score links back to the exact benchmark view. Source links and relationship labels distinguish a measured run from background reading and curated topic tags.

Open Contextual graph to browse candidate links between abstract passages and explicit evidence roles. Switch between the original 200 abstracts and the expanded 500-abstract snapshot. Choose Similar abstracts to explore paper-to-paper links induced by a pretrained model from titles and abstract text. Each result links to the source and can become a starting point for another hop. Rejected links from the original snapshot only appear when explicitly requested. [Contextual graph and its limits](../research/BIOMED_CATALOG_AND_CONTEXTUAL_GRAPH_DOUBLING.md)

For the independent graph-versus-flat-report pilot, see the [reviewer study and coordinator instructions](validation/README.md).

To build the standalone HTML from the repository root:

```sh
python3 mvp/build.py
```

The app runs offline and uses existing benchmark receipts. External sources open only when a reader follows a link. The demonstrator uses prior benchmark runs and an embedded graph. The optional saved recommendations and the interactive one-link-at-a-time expander serve different workflows. Shared hard-to-map results are available for HG002, where that comparison was run.

Useful acceptance check: on HG002 with indels and recall selected, the release-specific change reads −3.296 pp, the shared change reads −0.013 pp and the shared hard-to-map change reads −0.685 pp. The graph should expose the two releases, fixed query, scored region counts, and selected ROC checksum.
