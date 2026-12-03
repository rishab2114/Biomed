# HG002 audit and literature workflow review

## Design

Freeze 24 development tasks before generating reviewer packets. Two independent reviewers grade two arms. Both receive the same frozen corpus, genome build and release documentation, common instructions, six-paper budget and time cap. The comparison arm uses BM25. The graph arm uses two BM25 seeds and Cross Engine plus GRAPH for candidate expansion, then backfills from BM25 at the same cap. Present both sets of papers in a common format with source IDs and no arm labels. Allow abstention or a request for another input. Preserve the assignment key separately. Reverse the presentation order between reviewers and start each reviewer with different tasks to reduce order effects.

In the executable audit comparison, use the same task fixtures twice with a standard scoring workflow and with the Biomed manifest/compatibility checks. Record whether each workflow detects an invalid input before scoring, which evidence supports the check, and the time to a usable decision. This test is distinct from assessing the graph.

## Questions to freeze

| ID | Topic | Reviewer task |
| --- | --- | --- |
| R01 | Reference and sample | Decide whether a query named PrecisionFDA_v2_HG002_hg38 can be paired with an HG002 truth set. List the evidence needed to accept it. |
| R02 | Reference and sample | A project tries to score a GRCh38 HG002 callset with CHM13v2.0 benchmark files. Give the minimum safe disposition and a viable comparison. |
| R03 | Reference and sample | A query matches all contig names and reported lengths but the reference alleles disagree in a set of autosomal records. Specify what needs checking before accepting a score. |
| R04 | Reference and sample | A VCF contains HG002 and HG003 genotype columns. Specify how to prevent the wrong sample from supplying the scores and how to verify selection. |
| R05 | Reference and sample | An autosomal benchmark is being expanded to chrX for HG002. Identify the reference, pseudoautosomal and ploidy decisions that would affect the run. |
| R06 | Reference and sample | Two caller VCFs use different GRCh38 reference preparations, including different masking and ALT settings. State what comparison is defensible and what evidence is needed. |
| S01 | Scope and strata | Design an HG002 benchmark migration comparison that distinguishes changed truth labels from changed evaluated coordinates. |
| S02 | Scope and strata | A single report uses a truth VCF from one release and a confident-region BED from another. Decide how to handle the resulting metrics. |
| S03 | Scope and strata | Estimate an indel recall difference between regions that are difficult to map and the disjoint eligible complement. Define both denominators. |
| S04 | Scope and strata | A lab adds low-mappability and segmentally duplicated base counts. Explain how to verify the count and how to handle regions satisfying both definitions. |
| S05 | Scope and strata | Compare the draft-only and older-only regions, each with labels from the corresponding release. Specify what the two results can establish. |
| S06 | Scope and strata | A deletion overlaps a BED boundary while its VCF anchor is outside. Propose a check for boundary-sensitive matching and a reporting rule. |
| M01 | Metrics | Calculate precision and recall if representation-aware matching gives different query-side and truth-side true-positive counts. Identify which counts to request. |
| M02 | Metrics | Distinguish the fixed PASS-endpoint comparison from reporting the highest F1 point found separately for each release. |
| M03 | Metrics | A difficult stratum has no eligible truth indels. State how to report recall and what accompanying counts are useful. |
| M04 | Metrics | Propose a method to compare two differently represented but haplotype-equivalent indels, with a check against exact-record matching. |
| M05 | Metrics | A score rises after switching truth releases while the query VCF is fixed. List the analyses needed before claiming that the caller improved. |
| M06 | Metrics | A reviewer wants to extrapolate results from one HG002 callset to all samples and short-read callers. Propose the additional evidence needed. |
| P01 | Prior work | Find and cite a standard for comparing human small variants that addresses representation and stratification. Translate it into a run decision. |
| P02 | Prior work | Assess whether an assembly-based GIAB release already reports comparison to an older HG002 benchmark. Identify the scope of any reported findings. |
| P03 | Prior work | Find a benchmark tool that runs continuous caller evaluation. Identify capabilities relevant to an audit of release comparability. |
| P04 | Prior work | Find a study that models difficult-region variant-calling errors. State which part of its contribution overlaps with the proposed Biomed workflow. |
| P05 | Prior work | Identify evidence that directly tests graph-reference versus linear-reference short-read calling. Specify a confounder the design needs to account for. |
| P06 | Prior work | Assess whether a study on analytical chemistry reference materials can support a human small-variant benchmark design. Identify which claims require direct genomics evidence. |

## Scoring before unblinding

Record critical sample, build, release-pairing or denominator errors separately. Grade each submission on the validity of its experiment or rejection decision, the correctness and directness of citations, and elapsed time. Compare paired counts by question, show reviewer disagreement and report uncertainty. For the audit, require zero accepted sample/build mismatches and compare the proportion of valid decisions and time. For the graph, compare the rate of reviewer-approved decisions or time at comparable quality. Any pilot result is limited to this task set. The external review and time measurements remain pending.

## Prepared reviewer materials

The [locked questions](../ARCHIVE.md#access-to-working-materials) and [blinded packets](../ARCHIVE.md#access-to-working-materials) cover 24 tasks and two arms. Both arms use the original 200-paper abstract snapshot. All 48 packets contain six distinct papers. Give reviewers the packet file and the following common documentation, without the [coordinator key](../ARCHIVE.md#access-to-working-materials). The key binds the packet alias to the exact ordered source IDs. Before starting, the coordinator sets one equal review-time limit and preassigns tasks and display orders. Keep the result forms separate from the key until adjudication.

[Reference sample and release directory](https://www.nist.gov/programs-projects/genome-bottle) · [v5.0q instruction and coordinate conventions](https://ftp-trace.ncbi.nlm.nih.gov/giab/ftp/release/AshkenazimTrio/HG002_NA24385_son/v5.0q/NIST_HG002_v5.0q_variant-benchmarksets_README.md) · [GA4GH benchmarking practices](https://pubmed.ncbi.nlm.nih.gov/30858580/)

## Reviewer ballots

The [ballot file](../ARCHIVE.md#access-to-working-materials) provides two ordered rounds per reviewer, with one packet per task per round. Alternate which arm appears first across tasks and reverse that assignment between reviewers. The coordinator gives each reviewer only that reviewer's rows, the blinded packet file and the shared reference links. Use the same time cap in both arms. Record `yes` or `no` for a defensible decision and citation correctness. Record the actual critical error category or `none`. Supply an elapsed time and enough notes for adjudication. Freeze completed ballots before joining the key. Independent scoring remains pending.
