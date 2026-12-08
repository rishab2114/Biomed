# Independent audit of the model-free read check (8 December 2026)

These scripts recheck `run_read_support.py` without using any of its functions. They are run from a scratch directory that holds the bcftools extracts and the rebuilt BEDs (see DISCUSSION.md, "Independent audit of the read check").

| Script | What it checks | Tools |
| --- | --- | --- |
| `sites_audit.py SAMPLE` | Newly asserted set, control pools and seeded control sample, rebuilt from `bcftools query` extracts and compared with the receipt | bcftools, bedtools, Python sets |
| `pick.py` | Audit sample (seed 777): every unsupported or not-evaluable site plus 150 random newly asserted and 150 random control sites per sample | Python |
| `recount.sh SAMPLE CRAM...` | Recount at the audit sample: MAPQ ≥ 20, base quality ≥ 10, BAQ off, secondary, supplementary, duplicate and QC-fail reads excluded | samtools view -M, mpileup |
| `compare_recount.py SAMPLE...` | Compares depth and ALT counts with the receipt, by site and by support class | Python |

Paths in the scripts point to the audit scratch directory used on 8 December and need adjusting to rerun them.
