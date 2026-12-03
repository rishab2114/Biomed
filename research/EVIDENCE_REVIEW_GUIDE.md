# BioMed passage review

Review the exact paper passage listed under `candidate_limitation_passage` in `blind_cards.json`. The PubMed Central link, section path, paragraph and sentence locator identify the passage. The CSV has two rows for every card. Each reviewer independently fills one row per card with their assigned reviewer ID, verdict, and reason. Preserve the proposal ID and digest and leave unavailable judgments blank.

Read the question and its stated metric, data, comparator, and fixed conditions. Decide whether the specified passage supports the limitation implied by the question. Judge the passage itself and use the surrounding paragraph to resolve references. A bare citation or a different sentence that appears to support the limitation needs its own recorded evidence anchor.

| Verdict | Use when |
| --- | --- |
| `supported` | The specified passage directly establishes the stated limitation under the relevant benchmark conditions. |
| `insufficient` | The passage is background, addresses a different scope, or leaves a necessary condition or result unspecified. |
| `contradicted` | The passage explicitly supplies incompatible evidence under the relevant conditions. |

Use the reason field to identify the exact result or the missing qualifier. Leave inaccessible anchors unscored and pass their IDs to the coordinator for source restoration. The reviewer packet excludes the ranking-arm mapping. Reviewers should complete their sheets independently before the coordinator combines their assigned rows.
