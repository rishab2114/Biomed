# Reverse reconstruction of established studies

## What this tests

Start from a published finding and walk backward through the outcome, metric, comparison, inputs, and minimum evidence required to ask a neutral question. Then replay retrieval with the answer papers hidden and only earlier sources available. The machine receives the reconstructed question, but not the later outcome or the separate precursor answer key. This extends the earlier reverse graph exercise, which counted links between supplied endpoints.

## Outcome back to question

| Established study | Published result and how it was measured | Earlier question reconstructed for the replay |
| --- | --- | --- |
| Human pangenome reference | The reported short-read small-variant discovery error rate fell relative to the study's GRCh38 workflows. The comparison required a reference representation, short-read calling, and an accuracy assessment. | How could we test whether representing human reference diversity changes short-read small-variant calling accuracy against an ordinary linear reference? |
| vcfdist | Reported that evaluation could favor particular variant representations and introduced phased comparison. The design distinguished equivalent haplotypes from real disagreement and kept evaluation and truth definitions explicit. | How could we test whether two equivalent descriptions of a diploid small variant receive different benchmark scores? |
| Challenging medically relevant genes | Curated an assembly-based HG002 benchmark for 273 difficult autosomal genes and traced some missed variants to false duplications in the reference. The design drew on assembled haplotypes, difficult-locus mapping, and benchmark truth scope. | How could we assess loci with sparse truth sets and potentially duplicated reference sequence? |

[Human pangenome reference](https://pubmed.ncbi.nlm.nih.gov/37165242/) · [vcfdist](https://pubmed.ncbi.nlm.nih.gov/38071244/) · [Challenging medically relevant gene benchmark](https://pubmed.ncbi.nlm.nih.gov/35132260/)

## Held-back replay

The three cases used the same pinned 200-abstract development snapshot, restricted to calendar years through 2021, 2022 and 2020 respectively. The target publications were explicitly excluded. The graph vocabulary and BM25 statistics were rebuilt per cutoff. Each method returned eight distinct papers. The graph arm held the top six BM25 papers fixed and used two graph suggestions. The frozen semantic encoder used the same eligible papers. Corpus and prompt preparation used titles and abstracts with no future publication citation edges.

The role keys are small lists of acceptable earlier sources identified by the author of this replay. They are not claimed to be exhaustive or independent. A role counts when at least one of its designated sources appears in the top eight.

| Target study | Earlier eligible papers | BM25 roles | Semantic roles | BM25 + graph roles |
| --- | ---: | ---: | ---: | ---: |
| Human pangenome | 67 | 3/3 | 2/3 | 3/3 |
| vcfdist | 89 | 3/3 | 3/3 | 3/3 |
| Difficult genes | 54 | 3/3 | 1/3 | 3/3 |
| **Total** | | **9/9** | **6/9** | **9/9** |

None of the six graph additions filled a predefined role beyond the six protected BM25 papers. In the separate unmasked diagnostic, the direct target paper for difficult genes ranked first under semantic search, even though the cutoff version covered only one precursor role. Finding an answer after publication and assembling a plausible earlier evidence base are distinct tasks.

The retrospective role coverage does not estimate whether Biomed invents the original question, chooses the exact experiment or predicts the reported result. The questions were written with hindsight, the study cases were selected from a curated corpus, and the evidence roles were author-labelled. Neither the pretrained encoder's full training history nor all related paper families were audited. A stronger test requires questions and reference roles set by different people, more independent case families, and blinded judgments of reconstructed designs.

## Exact end-to-start trace for a Biomed result

The executable HG002 receipt trace starts at the RTG all-autosome difficult-region decline of **0.692 percentage points**. It returns each numerator and truth denominator, the scoring engine, sample, callset digest, reference, region mask, truth release and run receipt. It verifies that the staged comparison fixes every recorded measurement qualifier except the truth release. A negative control gives the newer-release claim the older-release evidence. The checker returns **wrong context**, identifying the differing release. This tests exact reconstruction of a documented result. It gives a concrete standard for interpreting any future graph-suggested source.

[Historical replay output](historical_reconstruction_results.json) · [Exact HG002 trace](hg002_measurement_reverse_trace.json)

## Reproduction

Run `research.run_historical_reconstruction` with the five checksum-pinned XML files and the previously pinned BGE model directory. The separate question and role-key files are hashed in the result. The output identifies retrieved papers, role matches and the unmasked target diagnostic ranks. Run `research.trace_hg002_result` against `research/hg002_scorer_sensitivity_autosomes.json` for the deterministic end-to-start trace.

## What this says about false support

The exact receipt check rejects a plausible source when a mandatory benchmark qualifier is wrong. Text-only predictions on unstructured abstracts remain review-only.

I also set up a check for whether requiring support predictions from both the short-passage and abstract views reduces false support. The execution review stopped the paired replay after detecting an unexpected attempt to contact Microsoft telemetry. The published aggregate counts cannot identify which individual predictions overlapped. They bound the duplicate false support count from zero to seven and the duplicate correct support count from zero to 35. These are logical bounds rather than observed outcomes. No change in precision can be inferred from them, so agreement was not adopted as an acceptance rule. The [aggregate bounds](scifact_agreement_bounds.json) and the paired replay implementation are included separately.
