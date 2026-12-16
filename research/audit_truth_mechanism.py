"""Record-level audit of the truth mechanism (9-10 Dec 2026, after an external audit; not preregistered).

1. Paired transitions: for every truth record identical in v3.3.2 and v4.2.1 on the shared BED, its TP/FN status
   under each release. Equal FN counts alone do not show that the same records were missed.
2. Overlap rule: each FN is reclassified with span overlap (+-10 bp) instead of the preregistered rule.
   - The preregistered rule ("start") uses other-release records that start inside the shared BED and within
     10 bp of the FN's span.
   - The overlap rule ("overlap") uses *every* other-release record, wherever it starts. A record counts if its
     span comes within 10 bp of the FN's span. The lookback is the chromosome's longest record, so no record
     length is out of reach. (A first version of this audit looked back only 1,010 bp and only at records that
     start in the BED; a code review on 10 Dec caught that.)

  python3 -m research.audit_truth_mechanism DATA_DIR OUTPUT_JSON
"""

import bisect
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from research import run_truth_mechanism as m


def bed_test(bed):
    ends = {c: [e for _, e in iv] for c, iv in bed.items()}

    def inside(chrom, pos):
        if chrom not in bed:
            return False
        i = bisect.bisect_right(ends[chrom], pos - 1)
        return i < len(bed[chrom]) and bed[chrom][i][0] <= pos - 1 < bed[chrom][i][1]
    return inside


class SpanIndex:
    """All records of one release, sorted by start, with the longest span per chromosome as lookback."""

    def __init__(self, records):
        by_chrom = defaultdict(list)
        for r in records:
            by_chrom[r[0]].append(r)
        self.recs = {c: sorted(v, key=lambda r: r[1]) for c, v in by_chrom.items()}
        self.starts = {c: [r[1] for r in v] for c, v in self.recs.items()}
        self.longest = {c: max(len(r[2]) for r in v) for c, v in self.recs.items()}

    def overlapping(self, chrom, start, end):
        """Records whose span [pos, pos+len(ref)-1] intersects [start, end]."""
        starts = self.starts.get(chrom, [])
        lo = bisect.bisect_left(starts, start - self.longest.get(chrom, 1))
        hi = bisect.bisect_right(starts, end)
        return [r for r in self.recs.get(chrom, [])[lo:hi] if m.span(r[1], r[2])[1] >= start]


def statuses(data, caller, release):
    out = {}
    d = m.output_dir(data, caller, release, "shared")
    for name, label in (("tp-baseline.vcf.gz", "TP"), ("fn.vcf.gz", "FN")):
        for r in m.records(d / name):
            cls = m.variant_class(r[2], r[3])
            if cls != "other":
                out[r] = (label, cls)
    return out


def main():
    data, output = Path(sys.argv[1]), Path(sys.argv[2])
    sample = m.manifests()["dragen"]
    inside = bed_test(m.read_bed(data / "work" / "HG003" / m.RELEASES[0] / "shared.bed"))
    index = {}
    for release in m.RELEASES:
        index[release] = SpanIndex(m.records(data / sample["releases"][release]["truth"]["path"]))
        print(release, "longest record per chromosome, max", max(index[release].longest.values()), flush=True)
    out = {}
    for caller in m.manifests():
        status = {release: statuses(data, caller, release) for release in m.RELEASES}
        a, b = m.RELEASES
        transitions = {"snp": Counter(), "indel": Counter()}
        for key, (label, cls) in status[a].items():
            if key in status[b]:
                transitions[cls][f"{label}->{status[b][key][0]}"] += 1
        reclassified = {}
        for release in m.RELEASES:
            other = index[m.RELEASES[1 - m.RELEASES.index(release)]]
            counts = {"snp": Counter(), "indel": Counter()}
            changed = []
            for key, (label, cls) in status[release].items():
                if label != "FN":
                    continue
                chrom, pos, ref, alts, gt = key
                start, end = m.span(pos, ref)
                nearby = other.overlapping(chrom, start - m.WINDOW, end + m.WINDOW)
                preregistered = [r for r in nearby if start - m.WINDOW <= r[1] <= end + m.WINDOW and inside(r[0], r[1])]
                old = m.classify(key, preregistered)
                new = m.classify(key, nearby)
                counts[cls][f"{old}->{new}"] += 1
                if old != new and len(changed) < 20:
                    changed.append(f"{chrom}:{pos} {ref}>{','.join(alts)} {old}->{new}")
            reclassified[release] = {"counts": {c: dict(sorted(v.items())) for c, v in counts.items()},
                                     "examples_of_changes": changed}
        out[caller] = {"paired_identical_records": {c: dict(sorted(v.items())) for c, v in transitions.items()},
                       "fn_reclassified_by_overlap": reclassified}
        print(caller, json.dumps(out[caller], indent=1), flush=True)
    out["overlap_rule"] = "all other-release records; lookback = longest record on the chromosome"
    output.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
