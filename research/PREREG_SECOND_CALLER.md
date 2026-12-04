# Preregistration: does the reference-version decomposition hold for a second caller?

4 December 2026. Written and committed **before** the DeepVariant callset was scored against either GIAB release.

## Question

The [reference-version decomposition](BIOMED_REFERENCE_VERSION_UNCERTAINTY.md) used one caller family (DRAGEN). Is the pattern a property of the benchmark releases, or of that caller?

## Fixed inputs

| Item | Value |
| --- | --- |
| Second caller | DeepVariant 1.10.0 WGS model, Google's public case-study output `gs://deepvariant/case-study-outputs/1.10.0/wgs/wgs_HG003.deepvariant.vcf.gz` (published MD5 `cda1e3f8863069276b512ca971551b92`; SHA-256 pinned in [`replication_manifest_deepvariant.json`](replication_manifest_deepvariant.json) after download and before scoring) |
| Sample | HG003, 35x NovaSeq PCR-free, GRCh38 no-alt analysis set (the same FASTA as the DRAGEN runs) |
| Releases | GIAB v3.3.2 and v4.2.1, the same files and SHA-256 hashes as the DRAGEN HG003 run |
| Comparator and policy | RTG Tools 3.12.1 `vcfeval`, `--ref-overlap`, `QUAL` score, final ROC row, autosomes; same runner (`run_release_replication.py`) with only the manifest changed |
| Decomposition | Unchanged code: [`evaluate_reference_version_uncertainty.py`](evaluate_reference_version_uncertainty.py) |

## Known confound, stated in advance

DeepVariant's released WGS models are trained against GIAB v4.2.1 truth on other samples. The documentation says HG003 is held out of training, and this has not been verified here. A caller trained on v4.2.1 representations may agree with v4.2.1 more than with v3.3.2 for reasons that are about training, not about the truth sets. That pushes the truth term toward **positive** for DeepVariant. A sign flip against DRAGEN is therefore not, by itself, evidence that the DRAGEN finding is wrong.

## Predictions

These are for HG003, SNV and indel recall, in percentage points.

1. **Primary: scope dominates.** For both classes, |scope total| > |truth term|, as it was in 8 of 8 DRAGEN cases.
   - **Pass:** both classes.
   - **Fail:** either class.
2. **Secondary: the truth term is negative**, as for DRAGEN.
   - This is reported, not a pass condition.
   - If it is positive, the DRAGEN "newer truth is harsher" reading becomes caller-specific and must be reworded as such in the report and the manuscript.
3. **Sanity check, not a test.** RTG recall against v4.2.1 on the full v4.2.1 BED should be within 0.2 points of DeepVariant's own published hap.py summary (SNV 0.993756, indel 0.994238). The comparator, tool and contig set differ, so a small gap is expected.
   - A larger gap means the inputs or comparator need checking before any result is used.

## What would change the paper

- If prediction 1 fails, the note's main claim ("scope dominates") is caller-dependent and the manuscript is not ready.
- If prediction 2 flips, finding 3 of the note is reported as DRAGEN-specific.
