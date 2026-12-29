# Preregistration: does the scope/truth split hold across many callers and technologies?

Committed on 29 December 2026, **before any of these callsets was scored** against any release. The callsets were downloaded and checksum-verified first, and the scorer was timed on one callset whose result was already published here (DeepVariant HG003; it reproduced exactly).

## Why

The note rests on two caller families, both on Illumina reads. That is too few to say the pattern belongs to the benchmark releases rather than to those callers.

## Data

Public submissions to precisionFDA Truth Challenge V2 (Olson et al. 2022), NIST dataset [mds2-2336](https://doi.org/10.18434/mds2-2336), checked against NIST's MD5 list. Benchmarks, reference and comparator are the ones already used.

**Round A: 28 callsets, HG003, v3.3.2 → v4.2.1.** The archive has 64 submissions, many of them variants from the same team. To avoid counting near-duplicates, take the **first listed submission per team per technology class** in NIST's methods file. Submissions without methods are left out, and so is C6JUX, whose read type is not stated.

| Technology | Submissions |
| --- | --- |
| Illumina (12) | TZMTX, S7K7S, R9CXN, ISKOS, H9OJ3, 4HL0B, KFA0T, W607K, 60Z59, PGXA4, KXBR8, SEX9X |
| PacBio HiFi (7) | 7NJ5C, KPXT2, TG5TE, YJN61, 9DGOR, Y8QR8, EIUT6 |
| Nanopore (2) | RU88N, XV7ZN |
| Combined (7) | CN36L, K4GT3, YGOTK, JBBK0, 13678, W91C1, 23O09 |

TZMTX, ISKOS, KFA0T and PGXA4 do not state their read type. They are classed as Illumina because they use BWA-MEM alone with a short-read caller. 13678 combines Winnowmap and BWA-MEM and is classed as combined.

**Round B: a new person.** HG004, v3.3.2 → v4.2.1, with 8 submissions chosen for different callers: S7K7S, 4HL0B, W607K (Illumina), KPXT2, EIUT6 (PacBio), RU88N, XV7ZN (Nanopore), JBBK0 (combined).

**Round C: the current benchmark.** HG002, v4.2.1 → v5.0q, with the same 8 submissions.

## Method

- Same `vcfeval` command, autosomes, masks and three-term split as before. One run per release and scope.
- Each callset is scored as submitted: PASS or unfiltered records only.
- If a callset has no usable QUAL, QUAL is set to a constant in a copy. This cannot change which calls match.
- REF alleles inside the assessed regions are checked against the FASTA. More than 0.01% mismatches excludes a callset, with the reason reported.
- Failed callsets are reported, not replaced.

## Predictions and decision rules

1. **Primary (Round A): scope dominates.** |scope total| > |truth term| in at least 90% of scored callsets, for SNVs **and** for indels. If either class fails, the title and main claim must be narrowed to what holds.
2. **Technology (Round A, SNV).** The newly asserted SNVs are visible to long reads and mostly not to short reads (§3.6–3.8). So the SNV truth term should be more negative for Illumina-only than for long-read-only callsets. Test: one-sided exact rank-sum, p < 0.05.
3. **Direction (Round A).** The truth term is negative in at least 90% of callsets per class. Prediction 2 makes this uncertain for long reads. If it fails, "the newer truth lowers recall" must be limited to short-read callsets.
4. **New person (Round B).** |scope| > |truth| in at least 7 of 8, each class.
5. **v5.0q (Round C).** |scope| > |truth| in at least 7 of 8, each class.

Also reported, whatever they show: the precision truth term by technology, and how far recall against v4.2.1 is from NIST's own published hap.py result for the same submission (scored against v4.2).

## Limits known in advance

- Submissions share callers (many use DeepVariant), aligners and the same reads, so they are not independent. Counts are descriptive of this set, and no p-value is attached to predictions 1 and 3–5.
- All are 2020 pipelines. HG002 was the open training sample of the challenge. HG003 and HG004 were blinded.
- Many callers were trained on GIAB truth.
- HG002 is the child of HG003 and HG004.

## Deviations

None. All 44 scorings finished (29 December 2026). Rule 3 failed and the claims were narrowed as planned. [Report](BIOMED_MANY_CALLERS.md)
