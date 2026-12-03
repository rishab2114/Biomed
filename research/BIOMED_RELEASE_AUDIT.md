# BioMed release audit

**Audited snapshot** `a8a2da8b0ff4a2a0ff92fb7d01798efb096f49d8` · archive version 49 · 4 December 2026 Singapore time

The BioMed software and offline demonstrator pass their checks. The evidence supports publishing a research preview for review. The full archive contains unrelated upstream history, blinded-study keys, and literature passages whose publication terms require separate review.

## Checks performed

| Area | Observed result |
| --- | --- |
| Git and archive integrity | `git fsck --full --no-reflogs` and ZIP integrity verification passed. The bundle contains the BioMed head, seven upstream branch or PR refs, and a HEAD alias. |
| Python software | 55 tests passed with the optional retrieval dependencies active. Bytecode compilation completed for BioMed, research scripts, and tests. CLI smoke runs covered dataset listing, graph exploration, and chronological evaluation. |
| Full offline demonstrator | Built a 43,974,082-byte HTML file. Chromium exercised the 155,000-record catalog, exact PMID lookup, keyword search, the 500-abstract snapshot, and graph exploration. A stale smoke assertion expected PubMed-only links. The updated audit assertion accepted the equivalent Europe PMC link for the same PMID. |
| Original evidence inputs | Re-fetched all 179 PubMed Central XML files. Each matched its frozen checksum. The 15 paraphrase prompts, 107 masked-result prompts, and answer keys reproduced. |
| End-to-end evidence rerun | Rebuilt paper and passage rankings from all 179 checksum-verified source XML files and the pinned BGE-small model. The complete 122-query scored output matches the committed receipt byte for byte. SHA-256 `bdb47af1d122635963ed9b0e85c99a993f802603ffbf8818de69cd54eb268e48`. |
| Public review package | Verified the two groups' top-10 and top-20 counts from the 122 published rank rows. Desktop and mobile Chromium checks passed for the review page. The package contains six allowlisted files and passed ZIP integrity and credential-pattern scanning. |
| Credential checks | Targeted pattern scan of tracked content found an accidental string match inside an upstream note's ordinary text. This was a release screen for common token formats. Git histories, arbitrary encoded content, and the dependency supply chain remain outside the credential clearance for the complete working archive. |

## Scientific findings

| Finding | What the data support |
| --- | --- |
| Exact evidence recovery | On the 15 paraphrases, BioMed graph routing recovered 7 exact anchors in the top 10, hybrid search recovered 6, the degree-preserving rewired control recovered 6, and direct passage search recovered 7. The graph's gain over hybrid is one question, with a paper-clustered interval of 0 to 20 percentage points. |
| Passage ranking | Each paper-shortlist method missed seven exact paraphrased answers even when it had the right paper. This is an observed bottleneck within the shortlist. The benchmark recognizes one exact anchor per question, so it can miss alternative valid evidence. |
| Masked-result comparisons | Graph routing recovered 76/107, hybrid 78/107, rewired 76/107, and direct passage search 107/107. These questions reuse source wording and mainly check whether the correct paper survives shortlisting. |
| Novel discovery | The open-corpus spot-check identified direct support for 0 of 12 sampled proposals. The independent reviews and a prospective comparison of idea usefulness are pending. Neither study measures the rate of genuinely novel ideas. |
| Verifier and learning | The existing text verifier admitted 0 of 4 valid exact measurement cases at the 0.85 cutoff. The structured verifier passed its four exact scorer controls. The 117 feedback cards are awaiting independent labels, and 108 question-and-method combinations abstained as designed. The biological result and model deployment states should be kept distinct. |
| Data scope and leakage | The retrieval pilot uses a deliberately selected 179-paper subpool of the 10,000-record graph. The anchor questions and labels were built together internally. The graph receives no outcome keys during ranking. Upstream encoder-training overlap and performance on independent reviewer-authored questions remain unresolved. |

## Release findings and disposition

| Priority | Finding | Disposition |
| --- | --- | --- |
| High | The archive tracks 1,536 files under the two imported upstream trees and exports upstream refs. The upstream repositories are currently visible publicly. Visibility is separate from redistribution terms, and the audited checkout has no license file that covers the complete bundle. | Publish a clean review snapshot. Confirm rights and a license before a wider code or history release. |
| High | Pending blind-study judging keys share the internal working tree with proposals. Public access would reveal ranking arms and compromise the remaining blind review. | The public package contains only completed pilot records. |
| High | The working repository and demonstrator hold cached text or passage material in addition to citation identifiers and aggregate results. A local full-text fetch verifies access and integrity, while redistribution terms are article-specific. | The public package contains authored paraphrases, source links, locators, metrics, and recorded ranks. |
| Medium | The complete rerun needs a local ONNX encoder, tokenizer, and working optional dependency stack. The generic optional requirements cover part of this setup. New source versions can also break checksum reproduction. | The public snapshot provides a Python standard-library summary check. Full retrieval setup is a separate reproducibility task requiring source artifacts and a pinned environment. |
| Medium | The benchmark scorer validates exact anchors and output budgets. The ranked receipt records model checksums and results, while the frozen inputs live in a separate snapshot. A more portable rerun would record a single manifest binding all source, graph, query, model and receipt hashes. | Keep current results tied to this audited snapshot. |
| Medium | The 42 MiB offline MVP is unnecessarily large for a first mobile visit. | The public page uses an 11 KB standalone HTML page and no third-party client code. |

## Publication history

The six-file review snapshot was published separately. See [the public archive index](../ARCHIVE.md) for the current contents.
