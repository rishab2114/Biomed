# HG002 scorer sensitivity pilot

## Question and scope

Does the draft-minus-old difference in HG002 indel recall change when an independent comparator evaluates exactly the same calls and assessment regions? The starting observation was a **−0.685 percentage-point** indel recall difference over the complete shared difficult-region mask under RTG vcfeval 3.12.1. The new pilot uses **chr20 and chr22** to verify the paired method with a bounded runtime. Its old and draft benchmarks are GIAB v4.2.1 and v5.0q draft. It has two preselected strata: the intersection of both releases' eligible regions with the project's difficult-region annotation, and its disjoint complement on the same two chromosomes.

The original graph surfaced the vcfdist paper on phased variant representations. vcfdist explicitly requires local phase information. The published DRAGEN query is screened for phase coverage rather than having phase invented. The first paired comparison uses **RTG vcfeval** and **hap.py's xcmp engine** with a consistent phase-free genotype policy. xcmp is a separate comparison engine. Running hap.py backed by vcfeval would not produce an independent comparison. [vcfdist](https://github.com/TimD1/vcfdist) · [hap.py engines](https://github.com/Illumina/hap.py/blob/master/doc/happy.md)

## Controls and measured outcome

- Lock the public query and truth file identities by SHA-256 against the [release manifest](hg002_release_manifest.json). Use the common GRCh38 no-ALT FASTA and the previously pinned difficulty BED. Audit the selected VCF sample labels and reference alleles.
- Apply the same region and input rules to both scorers. Keep PASS or unfiltered, complete diploid genotypes fully contained in one selected BED interval. Remove local phase from both truth and caller records after recording coverage. Keep the denominator and the number of records each scorer classifies as unknown or excludes visible.
- Compute truth-side indel recall for both releases in each engine. The primary estimate is `draft recall − old recall` in difficult regions. The sensitivity contrast is `xcmp's change − RTG's change`. Report the same contrast on the disjoint complement and provide truth counts. SNV endpoints are secondary.
- Quotients describe exactly the scored public records. Small differences on this pilot support only local agreement between scorers under these policies. Differences in representation handling, scoring eligibility, or boundary treatment can all influence the metric. A scorer comparison alone cannot assign differences to one mechanism.

## Blinded proposal review

The [reviewer packet](../ARCHIVE.md#access-to-working-materials) contains two same-author drafts supported by different previously saved evidence lists. The separate coordinator key controls assignment and display order. Independent reviewers should grade source fidelity, controls, testability, denominators, feasibility and prior-art separation before seeing the key or scorer results. This one-question exercise checks the review workflow. It will not estimate how much Biomed improves proposal quality. Independent ballots and attribution across research questions remain pending.

## Reproduction

Obtain the original public inputs named in the pinned manifest. Use Python with pysam for preprocessing, Java with RTG Tools 3.12.1 for scoring, and a separate hap.py 0.3.15 installation for the xcmp engine. Prepare and digest the variant subsets and two common beds, then run the four cells for each comparator.

```bash
python3 -m research.run_scorer_sensitivity --data PATH_TO_HG002_DOWNLOADS \
  --reference PATH_TO_PINNED_FASTA_AND_DIFFICULT_BED --output PATH_TO_STAGED_PILOT

python3 -m research.compare_hg002_scorers --directory PATH_TO_STAGED_PILOT \
  --output PATH_TO_COMPARATOR_OUTPUTS --tool PATH_TO_RTG_JAR \
  --template PATH_TO_RTG_REFERENCE_SDF --happy PATH_TO_HAP_PY \
  --receipt research/hg002_scorer_sensitivity_pilot.json
```

## Pilot results

On the prespecified chromosomes, both tools found a roughly **0.253-point decline** in difficult-region indel recall. The easier complement showed a smaller decline in both tools. These are percentage-point changes for the same query run against the draft minus the older truth release.

| Pilot region | RTG change (pp) | xcmp change (pp) |
| --- | ---: | ---: |
| Shared difficult, chr20 and chr22 | −0.2533 | −0.2527 |
| Shared easier complement, chr20 and chr22 | −0.0362 | −0.0480 |

The masked difficult subset spans 3,453,301 bases. RTG counted 488 and 474 truth indels for the old and draft releases. xcmp counted 489 and 475. The pilot shows close agreement even with a small denominator difference. It provides a check of the study procedure and a localized result. [Pilot counts and hashes](hg002_scorer_sensitivity_pilot.json)

The original query had 768 phased heterozygotes among 4,286 in the difficult pilot. The older truth had zero among 4,312. The draft truth had 4,312 among 4,312. These inputs would be inappropriate for treating vcfdist as a direct, phase-aware replacement without obtaining and validating compatible phase information. The comparison used the same phase-free input projection for both scorers.

Both comparators passed three synthetic scoring controls. They assigned full indel recall to identical calls and to two equivalent positions for a deletion in a homopolymer. They assigned zero indel recall when a heterozygous truth indel was called homozygous. [Control output](hg002_scorer_control_results.json)

## All-autosome difficult-region check

After the two-chromosome pilot, rerun the difficult stratum across all 22 autosomes. The two scorers receive the same fixed HG002 query, the same versioned truth per cell, and the same shared difficult-region mask spanning 115,962,724 bases. The input projection uses a shared reference, PASS or unfiltered complete diploid genotypes, full REF-span containment, and the same removal of local phase. The easier complement remains a two-chromosome control.

| Scorer | v4.2.1 indel recall | v5.0q draft indel recall | Draft minus old (pp) | Truth indels, old / draft | Missed truth indels, old / draft |
| --- | ---: | ---: | ---: | ---: | ---: |
| RTG vcfeval | 98.1932% | 97.5013% | −0.6920 | 14,003 / 13,887 | 253 / 347 |
| hap.py xcmp | 98.1947% | 97.4888% | −0.7059 | 14,014 / 13,898 | 253 / 349 |

The measured gap was 0.014 percentage points larger in magnitude under xcmp. **The roughly 0.7-point decline persisted under both scoring engines in this HG002 comparison.** xcmp counted eleven more truth indels in each release than RTG, consistent with the engines applying their own internal representation and eligibility policies on identical staged inputs. The test therefore compares end-to-end scorer behavior. Its 0.692-point RTG result is close to the previous 0.685-point result from a run with a different input projection.

The change remains specific to this public query callset, these two truth releases, this difficult-region definition, and genotype-only scoring. The comparison limits the role of the scoring engine as a sole explanation. It leaves unresolved how much truth-set composition, individual locus representation, and release-specific changes contribute. It does not infer probabilities for other people or callers. The next scientific comparison is paired locus-level attribution with an independent public callset, with a prospectively frozen error-class rubric. [All-autosome counts, input hashes and outputs](hg002_scorer_sensitivity_autosomes.json)

Use `--all-difficult` on the preprocessing command to reproduce the all-autosome extension. The controls can be rerun with `python3 -m research.run_scorer_controls --directory NEW_CONTROL_DIR --rtg PATH_TO_RTG_JAR --hap PATH_TO_HAP_PY --receipt OUTPUT_JSON`.
