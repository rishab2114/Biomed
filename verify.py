"""Check committed data against MANIFEST.sha256, then recompute the pilot's top-10 and top-20 counts.

Run `python3 verify.py --write-manifest` after an intentional change to a receipt or data file.
"""

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARMS = ("hybrid", "nested", "rewired", "all_passage_search")
MANIFEST = ROOT / "MANIFEST.sha256"
DATA_DIRS = ("benchmarks", "research")
DATA_SUFFIXES = {".json", ".jsonl", ".gz", ".npz", ".docx", ".bib"}
# ARCHIVE.md asks readers to extract these two from their committed .gz files.
LOCAL_EXTRACTS = {"research/fulltext_corpus_10000.jsonl", "research/fulltext_graph_nodes.jsonl"}


def data_files():
    return sorted(
        path for folder in DATA_DIRS for path in (ROOT / folder).rglob("*")
        if path.is_file() and path.suffix in DATA_SUFFIXES
        and path.relative_to(ROOT).as_posix() not in LOCAL_EXTRACTS
    )


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def write_manifest():
    lines = [f"{sha256(path)}  {path.relative_to(ROOT).as_posix()}" for path in data_files()]
    MANIFEST.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {len(lines)} checksums to {MANIFEST.name}")


def check_manifest():
    """Fail on any changed, missing or unlisted data file. Same format as `sha256sum -c`."""
    expected = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        expected[name] = digest
    present = {path.relative_to(ROOT).as_posix(): path for path in data_files()}
    problems = [f"missing: {name}" for name in sorted(expected.keys() - present.keys())]
    problems += [f"not in manifest: {name}" for name in sorted(present.keys() - expected.keys())]
    problems += [
        f"changed: {name}" for name in sorted(expected.keys() & present.keys())
        if sha256(present[name]) != expected[name]
    ]
    if problems:
        raise ValueError("Data files differ from MANIFEST.sha256:\n  " + "\n  ".join(problems))
    print(f"MANIFEST.sha256: {len(expected)} data files match")


def verify(receipt, report=print):
    rows = receipt["rows"]
    ids = {row["id"] for row in rows}
    if len(ids) != len(rows):
        raise ValueError("Duplicate experiment case ID")
    if set(row["type"] for row in rows) != set(receipt["summary"]):
        raise ValueError("Recorded question groups and summary groups differ")
    for row in rows:
        if set(row["arms"]) != set(ARMS):
            raise ValueError(f"{row['id']} has an incorrect set of methods")
        for arm, observed in row["arms"].items():
            rank = observed["rank"]
            if rank is not None and (type(rank) is not int or not 1 <= rank <= receipt["returned_passage_budget"]):
                raise ValueError(f"{row['id']} {arm} has an invalid passage rank")
    for name, expected in receipt["summary"].items():
        group = [row for row in rows if row["type"] == name]
        if len(group) != expected["questions"]:
            raise ValueError(f"Question count differs for {name}")
        for arm in ARMS:
            ranks = [row["arms"][arm]["rank"] for row in group]
            at_10 = sum(rank is not None and rank <= 10 for rank in ranks)
            at_20 = sum(rank is not None and rank <= 20 for rank in ranks)
            method = expected["arms"][arm]
            if (at_10, at_20) != (method["hit_at_10"], method["hit_at_20"]):
                raise ValueError(f"Published totals differ for {name} and {arm}")
            report(f"{name:15} {arm:19} top 10 {at_10:3}/{len(group):3}   top 20 {at_20:3}/{len(group):3}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--write-manifest", action="store_true", help="Record current data checksums")
    if cli.parse_args().write_manifest:
        write_manifest()
    else:
        check_manifest()
        verify(json.loads((ROOT / "benchmarks" / "results.json").read_text(encoding="utf-8")))
