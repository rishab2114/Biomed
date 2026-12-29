"""Exploratory, after the results: is the learned ranker's lead an artefact of newly created MeSH headings?

A new heading for an old topic shares no articles with most concepts at first, so any later article looks like a new link.
This recomputes hit rates using only proposals in which both headings were established at least five years before the cutoff.

  python3 -m research.explore_new_labels --work DIR
"""

import argparse
import gzip
import json
import re
from pathlib import Path

import numpy as np

from research.run_graph_vs_similarity import CUTOFFS, load

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "benchmarks" / "aggregate" / "new_label_check.json"
AGE, ARMS = 5, ("learned", "graph", "combined", "modern", "uniform")


def established(work, years=CUTOFFS):
    """{descriptor number: earliest year established}, over the MeSH files of these years."""
    out = {}
    for year in years:
        with gzip.open(work / f"desc{year}.gz", "rt", encoding="utf-8", errors="replace") as stream:
            for block in stream.read().split("<DescriptorRecord ")[1:]:
                number = int(re.search(r"<DescriptorUI>D(\d+)</DescriptorUI>", block).group(1))
                found = re.search(r"<DateEstablished>\s*<Year>(\d{4})</Year>", block)
                if found:
                    out[number] = min(int(found.group(1)), out.get(number, 9999))
    return out


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--work", type=Path, required=True)
    born, data = established(cli.parse_args().work.resolve()), load()[0]
    out = {"status": "exploratory, after results", "minimum_heading_age_years": AGE, "windows": {}}
    for cutoff in CUTOFFS[1:]:
        rows = {}
        for arm in ARMS:
            pairs, later = data[cutoff][arm]
            year = np.array([[born.get(d, 0) for d in p] for p in pairs.tolist()])
            old = (year <= cutoff - AGE).all(axis=1)
            rows[arm] = {"pairs": len(pairs), "hit_rate": round(float((later > 0).mean()), 6),
                         "share_with_a_new_heading": round(float((~old).mean()), 6),
                         "hit_rate_established_only": round(float((later[old] > 0).mean()), 6),
                         "hit_rate_with_a_new_heading": round(float((later[~old] > 0).mean()), 6)}
        out["windows"][str(cutoff)] = rows
        print(cutoff, {a: tuple(round(100 * v, 1) for k, v in r.items() if k != "pairs") for a, r in rows.items()})
    OUTPUT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
