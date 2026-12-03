"""Collect the next nested PubMed catalog for a completed evaluation round."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from research.build_mvp_catalog import identifiers
from research.expand_mvp_catalog import SEARCH, fetch_frame, unique_additions


ROOT = Path(__file__).resolve().parent
GROWTH = (5, 4)
FRAMES = {
    "Human sequencing evaluation": (("variant calling", "genome in a bottle", "pangenome", "genome sequencing"), True),
    "Human diagnostics and reproducibility": (("genetic diagnosis", "interlaboratory", "diagnostic accuracy", "reproducibility"), True),
    "Measurement and study design": (("measurement uncertainty", "reference material", "sensitivity analysis", "method comparison"), False),
    "Evidence search and research synthesis": (("literature based discovery", "literature search", "systematic review", "information retrieval"), False),
    "Biomedical methods and machine learning": (("benchmarking", "machine learning", "external validation", "uncertainty quantification"), False),
}


def read_rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def collect(prior):
    used = tuple(set(key for key in group if key) for group in zip(*(identifiers(row) for row in prior)))
    target = (len(prior) * GROWTH[0] + GROWTH[1] - 1) // GROWTH[1]
    remaining = target - len(prior)
    quota = min(4500, (remaining + len(FRAMES) - 1) // len(FRAMES))
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {name: pool.submit(fetch_frame, name, min(8000, quota + 2900), query, used)
                for name, query in FRAMES.items()}
        batches = {name: job.result() for name, job in jobs.items()}
    selection = []
    for records, _ in batches.values():
        selection.extend(unique_additions(min(quota, remaining - len(selection)), records, used))
    for records, _ in batches.values():
        selection.extend(unique_additions(remaining - len(selection), records, used))
    receipts = {name: meta for name, (_, meta) in batches.items()}
    # PubMed bounds a single search. Older publication shards supply further distinct records.
    for window in (("2000/01/01", "2009/12/31"), ("2010/01/01", "2019/12/31"),
                   ("2020/01/01", "2026/11/30")):
        for name, query in FRAMES.items():
            missing = remaining - len(selection)
            if not missing:
                break
            records, receipt = fetch_frame(name, min(missing + 500, 8000), query, used, date_bounds=window)
            selection.extend(unique_additions(missing, records, used))
            receipts[name].setdefault("backfill_windows", []).append(receipt)
        if len(selection) == remaining:
            break
    if len(selection) != remaining:
        raise ValueError(f"Only {len(selection)} distinct records available for {remaining} required")
    counts = Counter(row["field"] for row in selection)
    return selection, {name: {**meta, "accepted": counts[name]} for name, meta in receipts.items()}


def main(round_number):
    if round_number < 1:
        raise ValueError("Round must be positive")
    base = ROOT / "mvp_catalog_expansion.json"
    previous = base if round_number == 1 else ROOT / f"geometric_catalog_{round_number-1}.jsonl"
    prior = json.loads((ROOT / "papers.json").read_bytes()) + json.loads((ROOT / "mvp_open_catalog.json").read_bytes())
    for path in [base, *(ROOT / f"geometric_catalog_{n}.jsonl" for n in range(1, round_number))]:
        prior.extend(read_rows(path))
    already = ROOT / f"geometric_catalog_{round_number}.jsonl"
    if already.exists():
        raise FileExistsError(already)
    selected, frames = collect(prior)
    raw = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in selected).encode()
    already.write_bytes(raw)
    manifest = {
        "round": round_number, "source": SEARCH, "growth": list(GROWTH),
        "fetched_utc": datetime.now(timezone.utc).isoformat(),
        "previous_total": len(prior), "total": len(prior) + len(selected), "new": len(selected),
        "previous_catalog_sha256": hashlib.sha256(previous.read_bytes()).hexdigest(),
        "catalog_sha256": hashlib.sha256(raw).hexdigest(), "frames": frames,
    }
    already.with_suffix(".json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Collected {len(selected)} records. New total: {manifest['total']}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--round", type=int, default=1)
    main(parser.parse_args().round)
