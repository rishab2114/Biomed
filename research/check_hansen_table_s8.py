"""Compare Hansen et al. 2026 Table S8 (T2T-HG002 v1.1 against GIAB v4.2.1) with our HG002 sites. Exploratory.

  python3 -I research/check_hansen_table_s8.py TABLE_S8.xlsx SEGDUPS.bed.gz V332.bed V421.bed RECEIPT.json.gz OUT.json

Table S8 is NIHMS2189544-supplement-18.xlsx of PMC13456413 (CC BY). SEGDUPS is GIAB stratification v3.6
GRCh38_segdups.bed.gz. RECEIPT is benchmarks/receipts/assembly_check.json.gz. Needs openpyxl.
"""

import bisect
import collections
import gzip
import hashlib
import json
import sys


def intervals(path):
    opener = gzip.open if path.endswith(".gz") else open
    raw = collections.defaultdict(list)
    with opener(path, "rt") as handle:
        for line in handle:
            if line.strip() and not line.startswith("#"):
                chrom, start, end = line.split()[:3]
                raw[chrom].append((int(start), int(end)))
    merged = {}
    for chrom, spans in raw.items():
        out = []
        for start, end in sorted(spans):
            if out and start <= out[-1][1]:
                out[-1][1] = max(end, out[-1][1])
            else:
                out.append([start, end])
        merged[chrom] = out
    return merged


def inside(spans, chrom, pos):
    """True if the 1-based position is in the 0-based half-open intervals."""
    chosen = spans.get(chrom, [])
    index = bisect.bisect_right(chosen, [pos - 1, float("inf")]) - 1
    return index >= 0 and pos - 1 < chosen[index][1]


def summarize(rows, segdups, old, new, sites):
    listed = {(row[0], int(row[1])) for row in rows}
    labels = {}
    for label in ("NO", "YES"):
        group = [(r[0], int(r[1])) for r in rows if r[8] == label]
        labels[label] = {"rows": len(group), "in_giab_segdups": sum(inside(segdups, *p) for p in group),
                         "in_v4.2.1_bed": sum(inside(new, *p) for p in group),
                         "in_both_v3.3.2_and_v4.2.1_beds": sum(inside(new, *p) and inside(old, *p) for p in group)}
    return {"rows": len(rows), "by_in_segdup_label": labels,
            "our_newly_asserted_snvs": len(sites),
            "our_newly_asserted_snvs_in_giab_segdups": sum(inside(segdups, *p) for p in sites),
            "our_newly_asserted_snvs_listed_in_table_s8": sum(p in listed for p in sites)}


def main():
    import openpyxl
    table, segdups, old, new, receipt, out = sys.argv[1:]
    sheet = openpyxl.load_workbook(table, read_only=True).worksheets[0]
    rows = [r for r in sheet.iter_rows(min_row=3, values_only=True) if r[0]]
    with gzip.open(receipt, "rt") as handle:
        sites = [(s[0], s[1]) for s in json.load(handle)["HG002_newly_asserted"]]
    result = summarize(rows, intervals(segdups), intervals(old), intervals(new), sites)
    result["sha256"] = {}
    for name, path in (("table_s8", table), ("segdups", segdups), ("v3.3.2_bed", old), ("v4.2.1_bed", new)):
        with open(path, "rb") as handle:
            result["sha256"][name] = hashlib.sha256(handle.read()).hexdigest()
    with open(out, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
