"""Record-level audit of the truth mechanism (9 Dec 2026, after an external audit; not preregistered).

1. Paired transitions: for every truth record identical in v3.3.2 and v4.2.1 on the shared BED, its TP/FN status
   under each release. Equal FN counts alone do not show that the same records were missed.
2. Overlap rule: each FN is reclassified with span overlap (+-10 bp) instead of the preregistered start-within-10-bp
   rule, so an earlier deletion that starts further upstream but spans the site is no longer missed.

  python3 -m research.audit_truth_mechanism DATA_DIR OUTPUT_JSON
"""
import bisect, json, sys
from collections import Counter, defaultdict
from pathlib import Path
from research import run_truth_mechanism as m

data = Path(sys.argv[1])
sample = m.manifests()["dragen"]
bed = m.read_bed(data / "work" / "HG003" / m.RELEASES[0] / "shared.bed")
BED_ENDS = {c: [e for _, e in iv] for c, iv in bed.items()}
def inbed(c, p):
    ends = BED_ENDS.get(c, [])
    i = bisect.bisect_right(ends, p - 1)
    return i < len(bed[c]) and bed[c][i][0] <= p - 1 < bed[c][i][1]
truth = {}
for rel in m.RELEASES:
    recs = defaultdict(list)
    for r in m.records(data / sample["releases"][rel]["truth"]["path"]):
        if inbed(r[0], r[1]): recs[r[0]].append(r)
    truth[rel] = recs
    print(rel, "truth records in shared BED", sum(map(len, recs.values())), flush=True)
out = {}
for caller in m.manifests():
    status = {}
    for rel in m.RELEASES:
        d = m.output_dir(data, caller, rel, "shared"); s = {}
        for name, lab in (("tp-baseline.vcf.gz", "TP"), ("fn.vcf.gz", "FN")):
            for r in m.records(d / name):
                cls = m.variant_class(r[2], r[3])
                if cls != "other": s[r] = (lab, cls)
        status[rel] = s
    a, b = m.RELEASES
    trans = {"snp": Counter(), "indel": Counter()}
    for k, (la, cls) in status[a].items():
        if k in status[b]:
            trans[cls][f"{la}->{status[b][k][0]}"] += 1
    # Finding 3: FNs labelled absent (start-window rule) that overlap any other-release record by span (+-10 bp)
    over = {}
    for rel in m.RELEASES:
        other = m.RELEASES[1 - m.RELEASES.index(rel)]
        idx = {c: sorted(v, key=lambda r: r[1]) for c, v in truth[other].items()}
        starts = {c: [r[1] for r in v] for c, v in idx.items()}
        cnt = {"snp": Counter(), "indel": Counter()}
        for k, (lab, cls) in status[rel].items():
            if lab != "FN": continue
            c, pos, ref = k[0], k[1], k[2]
            st, en = m.span(pos, ref)
            lo = bisect.bisect_left(starts.get(c, []), st - m.WINDOW - 1000)
            hi = bisect.bisect_right(starts.get(c, []), en + m.WINDOW)
            cand = idx.get(c, [])[lo:hi]
            win = [r for r in cand if st - m.WINDOW <= r[1] <= en + m.WINDOW]
            ovl = [r for r in cand if r[1] <= en + m.WINDOW and m.span(r[1], r[2])[1] >= st - m.WINDOW]
            old = m.classify((c, pos, ref, k[3], k[4]), win)
            new = m.classify((c, pos, ref, k[3], k[4]), ovl)
            cnt[cls][f"{old}->{new}"] += 1
        over[rel] = {c: dict(v) for c, v in cnt.items()}
    out[caller] = {"paired_identical_records": {c: dict(v) for c, v in trans.items()}, "fn_reclassified_by_overlap": over}
    print(caller, json.dumps(out[caller], indent=1), flush=True)
Path(sys.argv[2]).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
