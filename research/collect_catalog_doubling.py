"""Double the published Biomed paper catalog using PubMed records from Europe PMC."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import time
from urllib.parse import urlencode
from urllib.request import urlopen

from mvp.build import RESEARCH, load_catalog, load_papers
from research.build_mvp_catalog import SEARCH, identifiers
from research.expand_mvp_catalog import unique_additions


FRAMES = {
    "Human genome sequencing": '(TITLE_ABS:("genome sequencing" OR "variant calling" OR "genome assembly" OR pangenome OR "sequencing coverage" OR "whole exome sequencing")) AND (TITLE_ABS:human OR MESH:Humans)',
    "Clinical genetics and rare disease": 'TITLE_ABS:("clinical genetics" OR "genetic diagnosis" OR "Mendelian disease" OR "rare disease")',
    "Analytical chemistry": 'TITLE_ABS:("analytical chemistry" OR "mass spectrometry" OR chromatography OR "molecular spectroscopy")',
    "Measurement and assay validation": 'TITLE_ABS:("method validation" OR "limits of agreement" OR "reference material" OR "measurement uncertainty" OR "assay validation" OR interlaboratory)',
    "Evidence retrieval and synthesis": 'TITLE_ABS:("information retrieval" OR "literature search" OR "evidence synthesis" OR "meta-analysis" OR "knowledge graph")',
    "Biomedical machine learning": 'TITLE_ABS:("machine learning" OR "deep learning" OR "graph neural network" OR "natural language processing")',
    "Biostatistics and reproducibility": 'TITLE_ABS:(reproducibility OR "sensitivity analysis" OR "missing data" OR "study design" OR "statistical power")',
    "Clinical diagnostic evaluation": 'TITLE_ABS:("diagnostic accuracy" OR "screening test" OR "diagnostic performance" OR "external validation")',
    "Imaging and signal measurement": 'TITLE_ABS:("medical imaging" OR "image segmentation" OR "signal processing" OR "image reconstruction")',
    "Cell biology and microscopy": 'TITLE_ABS:("cell atlas" OR "single-cell analysis" OR "fluorescence microscopy" OR "cell imaging" OR "spatial transcriptomics")',
}
FILTERS = 'SRC:MED AND HAS_ABSTRACT:Y AND PUB_TYPE:"journal article" AND FIRST_PDATE:[2000-01-01 TO 2026-11-30]'


def fetch_frame(name, expression, quota, original_ids, cache):
    query = f"({expression}) AND {FILTERS}"
    used = tuple(set(group) for group in original_ids)
    rows, pages = [], []
    cursor = "*"
    while len(rows) < quota:
        params = urlencode({"query": query, "resultType": "lite", "format": "json",
                            "cursorMark": cursor, "pageSize": 1000})
        page_path = cache / sha256(params.encode()).hexdigest()
        if not page_path.exists():
            for attempt in range(3):
                try:
                    with urlopen(f"{SEARCH}?{params}", timeout=55) as response:
                        data = response.read()
                    json.loads(data)["resultList"]
                    page_path.write_bytes(data)
                    break
                except (OSError, TimeoutError, ValueError, KeyError):
                    if attempt == 2:
                        raise
                    time.sleep(2 ** attempt)
        data = page_path.read_bytes()
        payload = json.loads(data)
        batch = payload["resultList"]["result"]
        pages.append({"cursor": cursor, "returned": len(batch), "sha256": sha256(data).hexdigest()})
        records = []
        for paper in batch:
            pmid = paper.get("pmid", "")
            year = paper.get("pubYear", "")
            title = paper.get("title", "").strip()
            journal = paper.get("journalTitle", "").strip()
            if (paper.get("source") == "MED" and pmid.isdigit() and year.isdigit()
                    and 2000 <= int(year) <= 2026 and title and journal):
                records.append({"id": pmid, "title": title, "year": int(year), "journal": journal,
                                "doi": paper.get("doi", "").strip(), "field": name})
        rows.extend(unique_additions(quota - len(rows), records, used))
        next_cursor = payload.get("nextCursorMark")
        if not batch or not next_cursor or next_cursor == cursor:
            break
        cursor = next_cursor
    print(f"{name}: {len(rows):,} candidates from {len(pages)} pages", flush=True)
    return rows, {"query": query, "pages": pages, "hit_count": payload["hitCount"]}


def collect(round_number, cache):
    if round_number < 2:
        raise ValueError("The doubling round must follow the initial catalog promotion")
    output = RESEARCH / f"geometric_catalog_{round_number}.jsonl"
    if output.exists() or output.with_suffix(".json").exists():
        raise FileExistsError(output)
    previous = RESEARCH / f"geometric_catalog_{round_number - 1}.jsonl"
    prior = load_papers() + load_catalog()
    previous_total = json.loads(previous.with_suffix(".json").read_bytes())["total"]
    if len(prior) != previous_total:
        raise ValueError("Choose the round immediately after the newest verified catalog")
    used = tuple(set(filter(None, group)) for group in zip(*(identifiers(row) for row in prior)))
    quota, remainder = divmod(len(prior), len(FRAMES))
    cache.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {name: pool.submit(fetch_frame, name, query, quota + 3500, used, cache)
                for name, query in FRAMES.items()}
        results = {name: job.result() for name, job in jobs.items()}
    selected = []
    for i, (records, _) in enumerate(results.values()):
        selected.extend(unique_additions(quota + (i < remainder), records, used))
    for records, _ in results.values():
        selected.extend(unique_additions(len(prior) - len(selected), records, used))
    if len(selected) != len(prior):
        raise ValueError(f"Only {len(selected):,} of {len(prior):,} distinct additions retrieved")
    counts = Counter(row["field"] for row in selected)
    raw = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in selected).encode()
    receipt = {
        "source": SEARCH, "round": round_number, "growth": [2, 1],
        "fetched_utc": datetime.now(timezone.utc).isoformat(),
        "previous_total": len(prior), "new": len(selected), "total": len(prior) + len(selected),
        "previous_catalog_sha256": sha256(previous.read_bytes()).hexdigest(),
        "catalog_sha256": sha256(raw).hexdigest(),
        "frames": {name: {**info, "accepted": counts[name]} for name, (_, info) in results.items()},
    }
    output.write_bytes(raw)
    output.with_suffix(".json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(f"Collected {len(selected):,} distinct records, new total {receipt['total']:,}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--round", type=int, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    args = parser.parse_args()
    collect(args.round, args.cache)
