# Biomed Phase 2 benchmark and retrieval pilot

**1 December 2026** · [Locked benchmark](phase2_benchmark_manifest.json) · [Phase 2 plan](PHASE_2_PLAN.md) · [Project log](PROJECT_LOG.md)

## Public human benchmark

The primary comparison used deposited human whole-genome callsets for HG003 and HG005. Difficult-region recall was lower than all-region recall in both samples. **HG005 reproduced the direction of the indel result outside the original precisionFDA V2 sample set.** This measures how a particular caller version scored on these two inputs. The originals used different callsets and scoring conditions, so comparing the drops does not estimate an improvement in the caller. [Original challenge cohort](https://precision.fda.gov/challenges/10) · [DRAGEN callsets](https://zenodo.org/records/8350256) · [DRAGEN study](https://doi.org/10.1038/s41587-024-02382-1)

| Sample | RTG variant class | Truth variants, all / difficult | Recall, all | Recall, difficult | Recall difference |
| --- | --- | ---: | ---: | ---: | ---: |
| HG003 | Indel | 504,418 / 16,400 | 99.77% | 97.59% | -2.18 pp |
| HG003 | SNV | 3,327,480 / 258,000 | 99.80% | 97.53% | -2.27 pp |
| HG005 | Indel | 416,653 / 16,303 | 99.80% | 97.73% | -2.07 pp |
| HG005 | SNV | 3,275,596 / 259,626 | 99.82% | 98.04% | -1.79 pp |

The primary indel recall gap was 0.11 percentage points smaller in HG005. Restricting both samples to identical confidently assessed intervals narrowed both gaps and reversed that small ordering. This makes the assessment mask an important part of comparing the two reported numbers.

| Recall contrast in percentage points | HG003 indel | HG005 indel | HG003 SNV | HG005 SNV |
| --- | ---: | ---: | ---: | ---: |
| Difficult vs all, sample-specific confidence | -2.18 | -2.07 | -2.27 | -1.79 |
| Difficult vs disjoint complement, sample-specific confidence | -2.25 | -2.16 | -2.46 | -1.94 |
| Difficult vs all, shared confidence | -1.33 | -1.39 | -1.26 | -1.05 |
| Difficult vs disjoint complement, shared confidence | -1.38 | -1.44 | -1.36 | -1.14 |

Both variant classes lost recall in both samples under every mask comparison. In the sample-specific difficult regions, indel precision was 99.42% for HG003 and 99.05% for HG005. A second RTG execution reproduced the HG005 difficult-region SNV and indel score endpoints exactly. The full counts, precision, recall, F1 and evaluation sizes are in the [structured run result](phase2_benchmark_results.json).

### Inputs and scoring

- The two query VCFs match the published deposit checksums and their headers both identify **DRAGEN 4.2.4** with the same `hg38-alt_masked.graph.cnv.hla.rna_v3` calling reference. The reported calling-command differences were read inputs, sample identifiers and output or log paths. HG003 uses the precisionFDA V2 Illumina reads. The HG005 header identifies a separate HG005 read set. These data cannot separate individual biology from sequencing input effects or establish unseen-by-caller training status. [DRAGEN graph reference](https://support.illumina.com/downloads/dragen-reference-genomes-hg38.html)
- We scored chr1–chr22 against each sample's GIAB v4.2.1 truth and confident BED. The difficult mask is the GIAB v3.6 union of low-mappability and segmental-duplication intervals intersected with confident regions. The shared confident mask contains 2,461,697,967 bases, including 129,283,739 difficult bases. The separate reference audit found **zero REF mismatches among 17,367,519 autosomal records** across both query and truth VCFs against the pinned NCBI GRCh38 no-ALT FASTA. This verifies the primary reference bases called in the VCFs. [GIAB data](https://www.nist.gov/programs-projects/genome-bottle) · [Stratification resources](https://github.com/usnistgov/giab-stratifications) · [Reference check](phase2_reference_check.json)
- We used RTG Tools `vcfeval` 3.12.1, genotype matching, default PASS filtering, QUAL ordering, and representation-aware matching within each evaluation mask with transboundary matches permitted. Metrics use the full scored endpoint. Precision uses query-side matches, and recall uses truth-side matches. We use RTG's SNP and INDEL classes for the deposited small-variant inputs, with no additional 49 bp filter. RTG logged the exclusion of some very long truth alleles above its 1,000-base allele limit. Because each mask is compared separately, boundary handling can change matches when regions change. [RTG reference](https://realtimegenomics.github.io/rtg-core/rtg_command_reference.html) · [GA4GH best practices](https://pubmed.ncbi.nlm.nih.gov/30858580/)
- The chemistry connection supplied the question about whether a benchmark drop transfers across samples. The analyst defined the experiment. Python, the input checks, and RTG produced the counts and metrics without an LLM. This is a two-sample, single-caller comparison. It leaves statistical equivalence, other callers, other cohorts and clinical performance open.

## Evidence gate and blinded retrieval

The gate checked the experiment card against the locked reference, truth release, stratum, comparator and sample IDs. It found all four quoted spans in the frozen PubMed snapshot and counted the two IFCC papers as one lineage. The input check validated checksums, VCF sample labels and matching autosomal contig lengths. These are deterministic checks. Expert review is still needed for source interpretation and prior-work overlap. [Experiment card](phase2_experiment_card.json) · [Evidence receipt](../ARCHIVE.md#access-to-working-materials)

The literature pilot froze the 200-paper corpus and ten questions and generated **30 evidence packets**, ten per method with six cited papers per packet. The graph arm retrieved two to four papers per question outside the BM25 shortlist. That confirms the graph changed retrieval. Whether those differences produce better experiments remains to be judged. On the two retrieval controls, all three arms returned the registered scoring-method paper for Q10, and none returned either of the two registered graph-reference papers for Q09 in the top six. Those are exact-paper retrieval checks with two controls and no claim about the relevance of other returned papers. [Review protocol](PHASE_2_REVIEW_PROTOCOL.md) · [Blinded evidence packets](../ARCHIVE.md#access-to-working-materials) · [Separate arm and path audit](../ARCHIVE.md#access-to-working-materials)

The packet generation reproduced byte for byte. All 16 repository tests passed, including the ROC denominator, source-lineage and sample-identity checks. The evidence packets intentionally contain source identifiers, links, and frozen text hashes. Keep the arm mapping, graph routes, and control answers out of the reviewer handoff. Give each packet the same proposal template and assess it with the blinded rubric. The primary comparison of usable proposals and the optional LLM drafter or critic ablation are pending.

## Reproduce

The [repository README](../README.md) lists the download, REF audit, scoring and summarization commands. See the [locked manifest](phase2_benchmark_manifest.json) and [structured results](phase2_benchmark_results.json) for source URLs, file checksums, masks, counts, precision, recall and F1. Raw public query and truth files are fetched from the manifest. The export contains code and the aggregate results.

The literature packet runner accepts the exact five PubMed XML batches from the full-pool run. Their hashes, the corpus hash and the question hash are in the arm audit. The paper pool pins PMID membership, and regenerated PubMed text can differ from the archived retrieval snapshot after editorial updates. A mismatched snapshot stops this pilot rather than silently changing its evidence.
