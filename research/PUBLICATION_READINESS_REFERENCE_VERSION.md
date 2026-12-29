# Publication readiness: reference-version decomposition note

4 December 2026. An honest gate check for [the decomposition note](BIOMED_REFERENCE_VERSION_UNCERTAINTY.md) and its [manuscript draft](../manuscript/reference_version_note.md). Each gate is **pass**, **partial** or **open**, with the evidence behind it.

## Verdict

**29 December, later: author items 1 and 2 are done.** The author confirmed the name (Mishra Rishab), independent status, no funding and no competing interests. The 28-callset extension is finished ([report](BIOMED_MANY_CALLERS.md)) and is in the note. Remaining author steps: merge the pull request, tag a release and put the tag in the note, add the AI tool version (NTU policy asks for it), check bioRxiv's own rules, and post. Outside expert feedback first is strongly advised.

**29 December update, final check before bioRxiv: the text is ready except for three author items.** (1) Full name and affiliation. (2) Funding and competing-interest confirmation. (3) Merge the pull request and tag a release, because the default branch does not yet hold the manuscript or its evidence. *Closed the same day:* Olson et al. 2026, the GIAB v5.0q preprint, was read in full (main text and methods, not the supplement). It contains no scope/truth split, so the main claim stands. Every main-table number was recomputed and matches.

**9 December update:** an external adversarial audit found real wording and inference problems (overstated evidence in §4, an unsupported matching-context inference, ALT support described as if it were genotype support) and some code-robustness gaps. All are now fixed or measured; no preregistered decision or headline number changed (DISCUSSION.md, 9 December). The verdict below stands.

**8 December update: ready for a bioRxiv preprint once the author's full name is filled in and the GIAB/NIST reply (or a reasonable wait) is in.** The analytical gates for HG003 are closed. Original verdict, 4 December: not ready to submit; it could be ready as a bioRxiv preprint or short application note once the open gates are closed. The analysis is correct and reproducible. Novelty is narrow, and two owner decisions are open (license, authorship). A preprint is realistic. A high-impact journal is not.

## Gates

| # | Gate | Status | Evidence and what is missing |
| --- | --- | --- | --- |
| 1 | **Novelty against prior work** | Partial | The version-vector framing is Lin (2026); this note only adds an empirical germline decomposition. The search was a short check (OpenAlex, PubMed, web), not a systematic review. **Missing:** a direct question to GIAB/NIST on whether internal release notes already report the scope/truth split. *29 Dec:* the v4.2.1 paper's supplement was checked. Its Table S8 already reports the first of our three terms for one callset per sample, and the manuscript says so. |
| 2 | **Correctness of the arithmetic** | Pass | The three terms sum exactly to the headline (checked in code, tolerance 1e-12). `--check` rerun matches the committed output. HG002 values match the earlier independently written report (−3.296, −0.013). Tests: `tests/test_public_checkout.py::ReferenceVersionDecomposition`. |
| 3 | **Input integrity ("source of truth")** | Pass, for inputs; *8 Dec:* partly for truth | *8 Dec:* independent ONT reads confirm 98.2% of the SNVs v4.2.1 newly asserted on HG003 ([report](BIOMED_ORTHOGONAL_SUPPORT.md)). Model-free read counts replicate this as ALT-allele support on HG002 (100% of 2,508) and HG003 (99.6%), and allele fractions fit the asserted genotypes at almost every site ([report](BIOMED_HG002_READ_SUPPORT.md)). This is the first check here of truth *correctness*, not just integrity. *29 Dec:* a genotype-aware recount agrees with HiFi (99.9%) but not with Element short reads (6%); see the [report](BIOMED_GENOTYPE_RECOUNT.md). Claims must say "supported by long reads". The complete HG002 assembly then agreed at 2,486 of 2,487 sites ([report](BIOMED_ASSEMBLY_CHECK.md)), so "supported by long reads and the HG002 assembly" is now accurate. Every input is pinned by SHA-256 in a committed manifest, and publisher MD5s were matched. REF alleles were checked against one common FASTA, and sample labels against VCF headers. See "How the source of truth is verified" below. This verifies we used the files we claim. It does **not** verify that GIAB's truth is correct. |
| 4 | **More than one caller** | Pass (narrow) | Preregistered DeepVariant 1.10.0 on HG003 ([result](BIOMED_SECOND_CALLER.md)). Scope dominated (84%, 82%) and the truth term was negative again, and larger. The RTG figures matched Google's hap.py within 0.008 points. Still only one sample for the second caller. |
| 5 | **Mechanism of the truth term** | Pass (HG003) | *8 Dec:* [mechanism split](BIOMED_TRUTH_MECHANISM.md), with rules fixed in advance. 99–104% of the extra shared-coordinate misses are variants newly asserted by v4.2.1 where v3.3.2 asserted the reference genotype. Representation effects are negligible. *9 Dec:* a record-level audit confirms both claims directly: span-overlap reclassification changes one FN per release (one DeepVariant indel, net effect on the absent difference zero), and no record identical in both releases changes outcome. The denominator part of the recall change is at most 0.8% of the truth term. Which release is right at those sites is not settled here; see gate 3. |
| 6 | **Statistics and independence** | Partial | The 8 sample-class cases are not independent: one release pair, one caller family, and SNV/indel from the same callsets. The sign-test p-value is reported only with that warning. *8 Dec:* 1 Mb block-bootstrap intervals for HG003 (both callers) exclude zero for every term ([report](BIOMED_TRUTH_MECHANISM.md)). Not yet done for HG002/HG005/HG007. |
| 7 | **Draft release** | Partial | HG002 uses v5.0q, a *draft* release. Its numbers can change. The HG003/5/7 pair (v3.3.2 → v4.2.1) uses final releases and carries the main claim on its own. |
| 8 | **Data and code availability** | Pass | All inputs are public, with URLs and hashes. Code and receipts are in the repository and rerun offline. *8 Dec:* licensed Apache-2.0 (code) and CC BY 4.0 (text and results); third-party data keep their own terms (`NOTICE`). The two imported upstream projects belong to the owner and are not redistributed here. |
| 9 | **Authorship, AI disclosure, competing interests** | Partial | *8 Dec:* sole author is the owner (rishab2114). AI use is disclosed, and AI is not an author. The author's **full name** and confirmation of the "no funding / no competing interests" statements are still needed. |
| 10 | **Venue fit** | Partial | Fits bioRxiv (Genomics or Bioinformatics), then a short-format venue such as *Bioinformatics* (Application/Discovery note), *BMC Bioinformatics* (Short report) or *GigaScience*. Not a fit for high-impact journals: the effect is modest and the framing is prior work. |

## How the source of truth is verified, and where it stops

**What is verified:**

1. **The files are the published files.**
   - Each truth VCF, BED, query VCF, reference FASTA and comparator archive is pinned by SHA-256 in a committed manifest before scoring.
   - Where the publisher posts MD5s (Zenodo, Google Cloud Storage, GIAB FTP), they were matched.
   - `fetch` refuses any download whose hash differs.
2. **They are the right samples on the right reference.**
   - VCF sample columns are checked: for example `HG003` and `PrecisionFDA_v2_HG003_hg38`.
   - Autosomal contig lengths are compared between query and truth.
   - REF alleles of every record are checked against one GRCh38 FASTA. Mismatches are allowed only outside the assessed BED, and they are counted.
3. **The comparator is the stated version.** The RTG 3.12.1 JAR is checked by SHA-256 before every run.
4. **The outputs are the outputs of those inputs.**
   - Each score directory carries a provenance file hashing its preparation receipt and ROC outputs.
   - `MANIFEST.sha256` and `verify.py` pin the committed receipts.
   - Each analysis has a `--check` mode that recomputes from receipts and fails on any difference. CI runs the tests.
5. **A second comparator agrees.**
   - Earlier, on the HG002 shared-difficult indel recall change, RTG gave −0.692 points and hap.py's xcmp engine gave −0.706 points: a 0.014-point difference ([prospective execution report](BIOMED_PROSPECTIVE_EXECUTION.md)).
   - For DeepVariant, RTG recall against v4.2.1 is compared with Google's own hap.py summary (see the second-caller report).

**What is not verified, and cannot be by us:**

- **Whether GIAB's truth is right.**
  - GIAB truth is a multi-technology consensus, and it has its own errors. The truth term between releases is direct evidence of that: on the same coordinates, the two releases disagree.
  - *Update, 8 December:* for HG003 there is now one independent check. Nanopore reads, which v4.2.1 did not use as a variant source, confirm 98.2% of the 2,850 SNVs where the two releases disagree ([report](BIOMED_ORTHOGONAL_SUPPORT.md)). This is strong evidence that the newer release is right at those sites and the older one was wrong. It is not proof: the reads were aligned to the same reference.
  - *Update, 8 December (later):* a second preregistered check, with no calling model, counted raw nanopore reads ([report](BIOMED_HG002_READ_SUPPORT.md)). It supports 100% of the 2,508 newly asserted HG002 SNVs and 99.6% of HG003's, giving Reading A on both.
  - Nothing here genotypes HG005 or HG007 independently, and HG002 only at the newly asserted SNVs.
  - 10 HG003 SNVs lack read support and are not adjudicated (9 in one 3-kb chr10 cluster). All 10 were also unsupported by DeepVariant ONT.
- **Whether the public callsets were produced as described.** We rely on Illumina's and Google's deposits for the pipeline details.

So "source of truth" here means **provenance and integrity**, plus, for the disputed HG002 and HG003 SNVs only, **independent long-read confirmation**. It does not mean ground truth in general. The note's whole point is that the reference itself moves, so it should not claim more.

## Before submission, in order

1. Owner: choose a license (for example MIT or Apache-2.0 for the code, and CC-BY-4.0 for text), after the rights check on imported upstream code.
2. Owner: decide authorship and the AI-use statement; fill in funding and competing interests.
3. Email GIAB/NIST (via the GIAB contact listed on their site) with the two-paragraph summary, and ask whether this split is already known or published.
4. Split the truth term by mechanism (gate 5) on HG003 for both callers.
5. Add block-bootstrap intervals for the three terms (gate 6).
6. Post to bioRxiv only after 1–3.
