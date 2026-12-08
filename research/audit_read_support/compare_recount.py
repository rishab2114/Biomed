"""Compare the samtools mpileup recount with the receipt depth/ALT counts (audit, independent of run_read_support)."""
import glob
import json
import re
import sys


def parse(bases, ref):
    counts = {b: 0 for b in "ACGT"}
    i = 0
    while i < len(bases):
        c = bases[i]
        if c == "^":
            i += 2
            continue
        if c in "+-":
            m = re.match(r"[+-](\d+)", bases[i:])
            i += len(m.group(0)) + int(m.group(1))
            continue
        if c in ".,":
            counts[ref.upper()] += 1
        elif c.upper() in counts:
            counts[c.upper()] += 1
        i += 1  # '$', '*', '#', '>' '<' are not base observations
    return counts


def classify(d, a):
    if d < 10:
        return "not_evaluable"
    return "supported" if a >= 3 and a / d >= 0.2 else "not_supported"


for sample in sys.argv[1:]:
    rows = json.load(open(f"{sample}.pick.json"))
    totals = {}
    for path in sorted(glob.glob(f"{sample}.[0-9].pileup")):
        for line in open(path):
            f = line.rstrip("\n").split("\t")
            c = parse(f[4] if len(f) > 4 else "", f[2])
            t = totals.setdefault((f[0], int(f[1])), {b: 0 for b in "ACGT"})
            for b in c:
                t[b] += c[b]
    exact = same_class = 0
    diffs = []
    for r in rows:
        t = totals.get((r[0], r[1]), {b: 0 for b in "ACGT"})
        depth = sum(t.values())
        alt = sum(t[a] for a in r[3].split(",") if a in t)
        exact += (depth, alt) == (r[6], r[7])
        ok = classify(depth, alt) == classify(r[6], r[7])
        same_class += ok
        if (depth, alt) != (r[6], r[7]):
            diffs.append((r[0], r[1], r[5], (r[6], r[7]), (depth, alt), ok))
    print(f"{sample}: {len(rows)} sites; exact depth+ALT match {exact}; same support class {same_class}")
    big = [d for d in diffs if abs(d[3][0] - d[4][0]) > 2 or abs(d[3][1] - d[4][1]) > 2]
    print(f"  differing sites {len(diffs)}; differing by more than 2 reads {len(big)}; class changes "
          f"{sum(1 for d in diffs if not d[5])}")
    for d in diffs[:12]:
        print("   ", d)
