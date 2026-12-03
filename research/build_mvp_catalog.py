"""Fetch an auditable metadata catalog of open-access articles from Europe PMC."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata
from urllib.parse import urlencode


SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
FILTERS = 'SRC:MED AND OPEN_ACCESS:Y AND FIRST_PDATE:[2000-01-01 TO 2026-11-30]'
FRAMES = {
    "Human sequencing and variant calling": (
        3900, '(TITLE_ABS:"genome sequencing" OR TITLE_ABS:"variant calling" OR TITLE_ABS:pangenome) '
              'AND (TITLE_ABS:human OR MESH:Humans)',
    ),
    "Analytical measurement and chemistry": (
        2900, '(TITLE_ABS:"mass spectrometry" OR TITLE_ABS:"analytical chemistry" OR TITLE_ABS:"reference material") '
              'AND (TITLE_ABS:validation OR TITLE_ABS:calibration OR TITLE_ABS:benchmark)',
    ),
    "Biomedical discovery and evidence retrieval": (
        2900, 'TITLE_ABS:("literature-based discovery" OR "information retrieval" OR "knowledge graph" '
              'OR "evidence synthesis" OR "systematic review automation" OR "hypothesis generation")',
    ),
    "Statistical evaluation and reproducibility": (
        2100, 'TITLE_ABS:("reproducibility" OR "method comparison" OR "diagnostic accuracy" '
              'OR "measurement agreement")',
    ),
}


def norm(value):
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", value).casefold()))


def identifiers(row):
    return (row["id"], row.get("doi", "").lower(), norm(row["title"]))


def fetch_frame(name, spec, originals):
    quota, expression = spec
    query = f"({expression}) AND {FILTERS}"
    cursor = "*"
    traces = []
    candidates = []
    seen = tuple(set(value for value in group if value) for group in originals)
    while len(candidates) < quota + 600:
        params = urlencode({"query": query, "resultType": "lite", "format": "json",
                            "pageSize": 1000, "cursorMark": cursor})
        archive = subprocess.check_output(
            ["curl", "--fail", "--silent", "--show-error", "--retry", "2", "--max-time", "70",
             f"{SEARCH}?{params}"],
        )
        response = json.loads(archive)
        batch = response.get("resultList", {}).get("result", [])
        traces.append({"cursor": cursor, "rows": len(batch), "sha256": hashlib.sha256(archive).hexdigest()})
        for row in batch:
            if (row.get("source") != "MED" or row.get("isOpenAccess") != "Y"
                    or not all(row.get(k) for k in ("pmid", "title", "journalTitle", "pubYear", "doi"))):
                continue
            if not row["pmid"].isdigit() or not row["pubYear"].isdigit():
                continue
            article = {
                "id": row["pmid"], "title": row["title"].strip(), "year": int(row["pubYear"]),
                "journal": row["journalTitle"], "doi": row["doi"], "field": name,
                "url": f"https://europepmc.org/article/MED/{row['pmid']}",
            }
            keys = identifiers(article)
            if any(not key or key in used for used, key in zip(seen, keys)):
                continue
            candidates.append(article)
            for used, key in zip(seen, keys):
                used.add(key)
        previous, cursor = cursor, response.get("nextCursorMark")
        if not batch or not cursor or cursor == previous:
            break
    print(f"{name}: {len(candidates)} candidate records from {len(traces)} pages", flush=True)
    return candidates, {"query": query, "hit_count": response["hitCount"], "pages": traces, "quota": quota}


def build(papers, output, manifest):
    curated = json.loads(papers.read_text())
    originals = tuple(zip(*(identifiers(row) for row in curated)))
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {name: pool.submit(fetch_frame, name, spec, originals) for name, spec in FRAMES.items()}
        used = tuple(set(value for value in group if value) for group in originals)
        selected = []
        frames = {}
        for name, job in jobs.items():
            records, receipt = job.result()
            new = 0
            for record in records:
                keys = identifiers(record)
                if any(key in known for known, key in zip(used, keys)):
                    continue
                selected.append(record)
                for known, key in zip(used, keys):
                    known.add(key)
                new += 1
                if new == receipt["quota"]:
                    break
            if new != receipt["quota"]:
                raise ValueError(f"{name} has only {new} eligible distinct titles")
            frames[name] = {**receipt, "accepted": new}
    output.write_text(json.dumps(selected, ensure_ascii=False, separators=(",", ":")) + "\n")
    manifest.write_text(json.dumps({
        "source": SEARCH, "fetched_utc": datetime.now(timezone.utc).isoformat(),
        "curated": len(curated), "new": len(selected), "total": len(curated) + len(selected),
        "policy": "Bibliographic metadata only. Europe PMC marks records as OA; reuse rights for article text vary.",
        "selection": "Source-ranked within each discovery frame, quota capped, with PMID, DOI and normalized-title deduplication.",
        "frames": frames, "catalog_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
    }, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parent
    parser.add_argument("--papers", type=Path, default=root / "papers.json")
    parser.add_argument("--output", type=Path, default=root / "mvp_open_catalog.json")
    parser.add_argument("--manifest", type=Path, default=root / "mvp_open_catalog_manifest.json")
    args = parser.parse_args()
    build(args.papers, args.output, args.manifest)
