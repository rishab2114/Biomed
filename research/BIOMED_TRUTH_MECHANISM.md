# What the truth term is made of, and how uncertain the three terms are (HG003, two callers)

8 December 2026. A **descriptive analysis with rules fixed in advance**, run once.

| Item | Location |
| --- | --- |
| Plan, committed before any per-record output existed | [`PREREG_TRUTH_MECHANISM.md`](PREREG_TRUTH_MECHANISM.md), commit `eadb41d` |
| Runner (8 RTG runs with `--output-mode split`, reduced to a receipt) | [`run_truth_mechanism.py`](run_truth_mechanism.py) |
| Receipt: per-1 Mb-block TP/FN counts and per-record mechanism counts, with examples | [`truth_mechanism.json.gz`](../benchmarks/receipts/truth_mechanism.json.gz) |
| Analysis and bootstrap | [`evaluate_truth_mechanism.py`](evaluate_truth_mechanism.py) → [`truth_mechanism.json`](../benchmarks/aggregate/truth_mechanism.json) |

Check it with `python3 -m research.evaluate_truth_mechanism --check`.

## Stop rule

The plan required per-record recall to agree with the committed ROC recall within 0.05 points in every run. The largest gap was 0.0002 points, so the analysis went ahead.

## 1. Mechanism: where do the extra misses on shared coordinates come from?

The table counts false negatives on the coordinates both releases assess, v3.3.2 → v4.2.1. Each change is split by how the record relates to the other release's truth.

| Caller | Class | FN change | Identical record | Genotype differs | Allele or representation differs | **Absent in the other release** |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| DeepVariant | SNV | +2,474 | 0 | +2 | +15 | **+2,457** |
| DeepVariant | Indel | +121 | 0 | +1 | −1 | **+121** |
| DRAGEN | SNV | +318 | 0 | −9 | +8 | **+319** |
| DRAGEN | Indel | +24 | 0 | +1 | −2 | **+25** |

**Reading, per the plan:**

1. **Almost the entire truth term is "newly asserted" variants:** 99–104% of the change in each case. These are variants that v4.2.1 asserts inside coordinates that v3.3.2 *also* called confident, with no v3.3.2 record within 10 bp. In other words, v3.3.2 asserted the reference genotype there, and v4.2.1 says there is a variant.
2. **Representation effects are negligible:** +15 at most, against thousands.
   - So the plan's downgrade condition, "mostly representation, so a comparator artifact", **did not occur**.
   - Finding 3 of the note stands. It is a statement about truth *content*.
3. **There is no matching-context effect.** Records that are identical in both releases were missed equally often under both (for example 1,026 against 1,026 DeepVariant SNVs).
   - *Correction, 9 December (audit):* equal counts do not show that the *same* records were missed. A record-level check now does: see "Record-level audit" below. Every identical record has the same outcome under both releases.
4. **Who is right is not settled here.** Either v3.3.2 had false reference calls in its confident regions, which is what a later, better-supported release would fix, or v4.2.1 added false variants.
   - Both callers miss many of these sites, and DeepVariant misses about 8 times as many SNVs as DRAGEN.
   - Settling it needs orthogonal evidence such as long reads or trio consistency. The receipt lists example sites for that review.

### Record-level audit (9 December, not preregistered)

An external audit raised three points about section 1. Each was checked on the RTG per-record output with [`audit_truth_mechanism.py`](audit_truth_mechanism.py) → [`truth_mechanism_record_audit.json`](../benchmarks/receipts/truth_mechanism_record_audit.json).

| Check | DRAGEN | DeepVariant |
| --- | --- | --- |
| Identical records, SNV: TP→TP / FN→FN / any transition | 2,807,123 / 356 / **0** | 2,806,453 / 1,026 / **0** |
| Identical records, indel: TP→TP / FN→FN / any transition | 416,723 / 503 / **0** | 416,342 / 884 / **0** |
| FNs whose class changes under span overlap instead of start-within-10-bp | **0** | **1 per release** (indel chr17:14756245 CT>C: absent → identical) |

| Recall split of the truth term (points) | Δ recall | From FN change | From truth-count change |
| --- | ---: | ---: | ---: |
| DRAGEN SNV | −0.0113 | −0.0113 | +0.00001 |
| DRAGEN indel | −0.0057 | −0.0057 | +0.00005 |
| DeepVariant SNV | −0.0880 | −0.0880 | +0.00004 |
| DeepVariant indel | −0.0289 | −0.0290 | +0.00008 |

- **Matching context.** Paired record by record, no identical record changed outcome. This, not the equal counts, is the evidence for item 3.
- **Representation.** The preregistered rule looks only at records that *start* within 10 bp, so it could miss an earlier deletion that spans the site. Under span overlap no FN changes class, so item 2 holds.
- **Recall, not only FN counts.** Recall = 1 − FN/N, so the truth term also moves with N. The exact split shows that the denominator part is at most 0.8% of the term. The FN-based attribution in item 1 carries over to recall.

## 2. Block-bootstrap intervals (1 Mb blocks, 2,000 resamples, paired across runs)

Values are recall in percentage points, with 95% intervals.

| Caller | Class | Truth term | Scope total | Headline |
| --- | --- | --- | --- | --- |
| DeepVariant | SNV | −0.088 [−0.104, −0.074] | −0.467 [−0.532, −0.405] | −0.555 |
| DeepVariant | Indel | −0.029 [−0.035, −0.023] | −0.132 [−0.169, −0.095] | −0.161 |
| DRAGEN | SNV | −0.011 [−0.015, −0.008] | −0.148 [−0.190, −0.109] | −0.160 |
| DRAGEN | Indel | −0.006 [−0.009, −0.003] | +0.023 [+0.002, +0.044] | +0.017 |

- **No interval includes zero.** At genome-block resolution, every truth term and every scope total is distinguishable from zero.
- **The two callers' truth terms do not overlap** (SNV: −0.104 to −0.074 against −0.015 to −0.008). So the release revision penalised DeepVariant more than DRAGEN on HG003.
- **Blocks are not fully independent:** neighbouring blocks share mappability and segmental duplications. The intervals are honest about genome-wide clustering at 1 Mb, not about every dependence.

## Limits

- **The window rule.** "Absent" means no other-release record *starting* within 10 bp. A long old-release deletion that starts further upstream and spans the site would be counted as absent, not as a representation change. With representation-class counts this small, it is unlikely to change the picture, but it was not measured.
- **One sample** (HG003) and **one release pair**.
- **Why DeepVariant misses more** of the newly asserted SNVs was not analysed. A natural next step, not preregistered here, is a stratification check: are these sites concentrated in difficult or low-mappability regions?

## Effect on the publication-readiness gates

- **Gate 5 (mechanism):** closed. The truth term is newly asserted variants, not representation.
- **Gate 6 (statistics):** closed for HG003, with block-bootstrap intervals for all three terms.
