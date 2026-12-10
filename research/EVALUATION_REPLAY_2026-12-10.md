# Evaluation receipt replay — 2026-12-10

Evaluated revision: `d23c7ec8df6677df255d13e684e14ccb184f5aad`. This is an independent recalculation from committed per-case outputs, not a fresh model inference or retrieval run.

## Results

- Exact passage receipt: 122 cases, 4 arms. All published Hit@10, Hit@20, MRR@20, eligible-paper inclusion and within-paper miss counts reproduced. No duplicate IDs, invalid ranks, inconsistent hit flags or hits with a missing target paper were found.
- Paraphrases (15): hybrid 6/15, nested 7/15, rewired 6/15, direct passage 7/15 at top 10. At top 20: 8/15, 9/15, 8/15, 8/15 respectively. Nested gained one case and lost none relative to hybrid; versus direct passage it gained one and lost one. Each shortlist method missed seven exact anchors despite recalling the target paper.
- Masked results (107): hybrid 78/107, nested 76/107, rewired 76/107, direct passage 107/107. Nested vs hybrid: 3 wins and 5 losses; vs rewired: 3 wins and 3 losses.
- Section citation receipt: 137 cases across 8 arms. Reconstructed gold rank directly from each stored top-20 list (zero denotes absence), checked duplicates, and reproduced all Hit@20 and MRR@20 values. Zero rank/list or aggregate discrepancies. BM25 91/137; dense 92/137; hybrid 100/137; global passage 81/137; abstract shortlist 92/137; nested one-hop 97/137; nested two-hop 99/137; random routing 72/137.
- Historical rediscovery receipt: 7 curated cases. All Hit@1, Hit@3 and MRR values reproduced. Hit@3: BM25 6/7, dense 6/7, hybrid 6/7, nested 5/7, shuffled nested 7/7.

## Interpretation and limitations

No arithmetic or rank-receipt regression detected in the three checked receipts (266 rows total; these are not independent samples of one endpoint). Graph superiority and novel discovery remain unproven. The primary passage set has only 15 internally authored paraphrases; masked questions reuse source wording. Historical replay uses curated candidates. Full-panel direct passage search has a different candidate access budget. A checksum-verified raw XML/model retrieval rerun was documented on 2026-12-04; it was not repeated here because the execution environment cannot clone the repo or download raw corpus/model files, and no push, pull-request, or manual-dispatch workflow run was returned for the evaluated commit. Unit tests and live retrieval were not rerun. No model or code changes.

Next: obtain independent human-authored questions and adjudicated anchors, freeze a source-disjoint split and pinned manifest, then test passage rankers on identical shortlists before re-evaluating graph routing.

Sources: [exact passage receipt](../benchmarks/results.json), [citation receipt](section_citation_results.json), [historical receipt](discovery_historical_results.json), [protocol](../PROTOCOL.md), [previous end-to-end audit](BIOMED_RELEASE_AUDIT.md).
