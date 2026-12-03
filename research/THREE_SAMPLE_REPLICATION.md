# Three-sample benchmark-release replication

## Design

Repeat the HG002 comparison on three other public human samples, HG003, HG005 and HG007. These sample pairs are GRCh38 GIAB **v3.3.2 and v4.2.1**, whereas the HG002 comparison was v4.2.1 versus v5.0q draft. HG005 and HG007 are child and mother in the Chinese trio, and HG003 is the father in the Ashkenazim trio. This gives three checks across two families. HG003 and HG005 were covered by a previous cross-sample DRAGEN experiment in this repository. This experiment gives each sample its own fixed-callset release contrast.

For each sample, use the same deposited DRAGEN query VCF with both releases. Score each older and newer truth VCF within its own released autosomal BED, then score both within that sample's shared BED. Keep checked query/reference bytes, RTG version, genotype-aware matching and QUAL endpoint policy identical within each sample. Apply the same RTG input BED and evaluation BED per run, as in the HG002 comparison. Report SNVs and indels separately and take newer minus older recall in percentage points. Compare the magnitude of the headline gap with the magnitude of the shared-coordinate gap. This is a sensitivity check on an evaluation design. Changes in labels, variant representation and comparator exclusions remain possible within the overlap.

The sample-specific callset labels are assigned from the published deposit and checked against the VCF headers. The HG007 older truth VCF uses the genotype column name `INTEGRATION`. Its origin is the official HG007 sample and release directory and the pinned filename and hash identify that file.

| Sample | Old assessable autosomal bases | New assessable autosomal bases | Shared bases |
| --- | ---: | ---: | ---: |
| HG003 | 2,261,821,224 | 2,528,531,102 | 2,216,207,125 |
| HG005 | 2,289,962,500 | 2,503,728,811 | 2,232,199,907 |
| HG007 | 2,344,731,076 | 2,517,124,728 | 2,290,552,572 |

[Locked input manifest](replication_manifest.json) · [NIST releases](https://www.nist.gov/programs-projects/genome-bottle) · [Public query VCFs](https://zenodo.org/records/8350256) · [Original HG002 results](HG002_RELEASE_COMPARISON.md)

## Measured results

Changes are v4.2.1 minus v3.3.2, in percentage points of recall. Precision, counts, and complexity exclusions for every endpoint are in the [structured results](replication_results.json).

| Sample | SNV, release-specific | SNV, shared | Indel, release-specific | Indel, shared |
| --- | ---: | ---: | ---: | ---: |
| HG003 | -0.160 | -0.011 | +0.017 | -0.006 |
| HG005 | -0.143 | -0.003 | +0.003 | -0.006 |
| HG007 | -0.171 | -0.006 | -0.094 | -0.013 |

Across all three samples, using shared coordinates reduced the SNV recall gap. The indel gap shrank in two samples and increased slightly in HG005. In HG003 and HG005, using shared coordinates also reversed the sign of the small indel change. All three full-region indel changes were smaller than the −3.296-point decline seen in HG002 v4.2.1 versus the v5.0q draft. Reporting both scopes makes these comparisons interpretable. The size and direction of the effect depend on the sample, variant class and release pair.

The input audit checked **36,259,187** autosomal VCF records across nine source files with zero REF mismatches. The shared BEDs were byte-identical within each sample. An independent parse of the 24 raw ROC endpoints reproduced all four counts and both metrics.

## Next phase and audit check

Use the replication to move from a single-case demonstration to testing the audit workflow. The first next-phase test passes the same eight synthetic input configurations to bare RTG and to RTG guarded by Biomed's pinned-input verification. The two valid cases use matched query, truth, BED and scoring reference. The six invalid cases swap the query sample, swap the reference at the same contig length, swap the BED release, swap the truth release, omit the BED, or change the BED. Record whether the scorer returned a usable run and whether the guard rejected the inputs before scoring. This controlled fixture suite tests file identity enforcement when the intended inputs are known. Real workflow error rates and review time remain to be measured.

Both valid configurations scored with the guard. The guard blocked all six invalid configurations before scoring. Bare RTG produced an output score for five of the six invalid configurations. It also rejected the missing BED. [Fixture runner](run_audit_fixtures.py) · [Fixture results](replication_audit_fixtures.json)

The independent literature comparison remains a separate experiment. The 48 blinded evidence packets and the [reviewer ballots](../ARCHIVE.md#access-to-working-materials) are ready for the 24-task paired review. Follow the [review protocol](HG002_WORKFLOW_REVIEW.md), and record time and judgment before joining the arm key.

## Reproduce

Use Python 3.11+, Java, and scratch space for the nine input VCFs and a shared reference index. Run from the repository root.

```sh
data=local-data/replication
common=local-data/replication-common
python3 -m research.run_release_replication fetch --data "$data" --common "$common"
python3 -m research.run_release_replication prepare --data "$data" --common "$common"
python3 -m research.run_release_replication score --data "$data" --common "$common"
python3 -m research.run_release_replication summarize --data "$data" --common "$common"
python3 -m research.run_audit_fixtures --common "$common"
```
