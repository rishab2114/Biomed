"""Add 50,000 deduplicated PubMed records to the frozen 12,000-record catalog."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import re
from threading import Lock
import time
from urllib.parse import urlencode
from urllib.request import urlopen
import xml.etree.ElementTree as ET
import json
from pathlib import Path
from datetime import datetime, timezone

from research.build_mvp_catalog import identifiers


SEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
REQUEST_LOCK = Lock()
LAST_REQUEST = 0.0


ROOT = Path(__file__).resolve().parent
FRAMES = {
    "Human genome sequencing": (("whole genome sequencing", "genome sequencing", "genomic sequencing"), True),
    "Human genetic variation": (("genetic variation", "structural variation", "genome-wide association", "variant calling"), True),
    "Human sequencing analysis": (("genome assembly", "read alignment", "long-read sequencing", "next generation sequencing"), True),
    "Clinical genetics and rare disease": (("rare disease", "clinical genetics", "Mendelian disease", "genetic diagnosis"), True),
    "Analytical chemistry and measurement": (("mass spectrometry", "chromatography", "analytical chemistry"), False),
    "Reference materials and metrology": (("reference material", "measurement uncertainty", "method comparison", "interlaboratory", "quality control"), False),
    "Scientific retrieval and evidence synthesis": (("literature search", "systematic review", "information retrieval", "evidence synthesis"), False),
    "Biomedical machine learning": (("deep learning", "machine learning", "knowledge graph"), False),
    "Benchmark evaluation and reproducibility": (("reproducibility", "benchmarking", "external validation", "diagnostic accuracy"), False),
    "Statistical methods and study design": (("sensitivity analysis", "experimental design", "simulation study", "uncertainty quantification"), False),
}


def request(endpoint, parameters):
    global LAST_REQUEST
    url = f"{SEARCH}/{endpoint}.fcgi?" + urlencode({"db": "pubmed", "retmode": "json", **parameters})
    for attempt in range(4):
        with REQUEST_LOCK:
            time.sleep(max(0, 0.38 - (time.monotonic() - LAST_REQUEST)))
            LAST_REQUEST = time.monotonic()
        try:
            with urlopen(url, timeout=65) as response:
                return response.read()
        except (OSError, TimeoutError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def fetch_frame(name, quota, frame, originals, *, date_bounds=("2000/01/01", "2026/11/30")):
    phrases, human = frame
    query = "(" + " OR ".join(f'"{phrase}"[Title/Abstract]' for phrase in phrases) + ")"
    if human:
        query += ' AND (Humans[MeSH Terms] OR human[Title/Abstract])'
    start_date, end_date = date_bounds
    query += f' AND ("{start_date}"[Date - Publication] : "{end_date}"[Date - Publication])'
    result = json.loads(request("esearch", {"term": query, "usehistory": "y", "retmax": 0, "sort": "relevance"}))["esearchresult"]
    seen = tuple(set(key for key in keys if key) for keys in originals)
    all_records, pages = [], []
    for start in range(0, min(9800, int(result["count"])), 1400):
        raw = request("esummary", {"query_key": result["querykey"], "WebEnv": result["webenv"],
                                   "retstart": start, "retmax": 1400, "retmode": "xml"})
        root = ET.fromstring(raw)
        if root.find("ERROR") is not None:
            raise ValueError(f"{name}: {root.findtext('ERROR')}")
        rows = root.findall("DocSum")
        pages.append({"retstart": start, "sha256": hashlib.sha256(raw).hexdigest(), "returned": len(rows)})
        records = []
        for row in rows:
            pmid = row.findtext("Id", "")
            title = row.findtext("./Item[@Name='Title']", "").strip()
            journal = row.findtext("./Item[@Name='FullJournalName']", "").strip()
            year = re.match(r"(20[0-9]{2})", row.findtext("./Item[@Name='PubDate']", ""))
            doi = row.findtext("./Item[@Name='ArticleIds']/Item[@Name='doi']", "")
            kind = row.findall("./Item[@Name='PubTypeList']/Item")
            if (pmid.isdigit() and title and journal and year and 2000 <= int(year[0]) <= 2026
                    and any(el.text == "Journal Article" for el in kind)):
                records.append({
                    "id": pmid, "doi": doi, "title": title, "journal": journal, "year": int(year[0]),
                    "field": name, "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                })
        all_records.extend(unique_additions(quota - len(all_records), records, seen))
        if len(all_records) >= quota or len(rows) < 1400:
            break
    print(f"{name}: {len(all_records)} candidates in {len(pages)} pages", flush=True)
    return all_records, {"query": query, "pages": pages, "hit_count": int(result["count"])}


def unique_additions(quota, records, used):
    selected = []
    for record in records:
        if len(selected) == quota:
            break
        keys = identifiers(record)
        if any(key and key in group for group, key in zip(used, keys)):
            continue
        for group, key in zip(used, keys):
            if key:
                group.add(key)
        selected.append(record)
    return selected


def main():
    prior_path = ROOT / "mvp_open_catalog.json"
    prior = json.loads(prior_path.read_text())
    curated = json.loads((ROOT / "papers.json").read_text())
    previous_manifest = json.loads((ROOT / "mvp_open_catalog_manifest.json").read_text())
    prior_sha = hashlib.sha256(prior_path.read_bytes()).hexdigest()
    if prior_sha != previous_manifest["catalog_sha256"] or len(prior) + len(curated) != 12000:
        raise ValueError("The verified 12,000-record snapshot is required")
    originals = tuple(zip(*(identifiers(row) for row in [*curated, *prior])))
    quota = 5000
    # Pull additional candidates to absorb overlaps between discovery frames.
    fetch_quota = quota + 3000
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {name: pool.submit(fetch_frame, name, fetch_quota, query, originals)
                for name, query in FRAMES.items()}
        batches = {name: job.result() for name, job in jobs.items()}
    used = tuple(set(key for key in keys if key) for keys in originals)
    selected = []
    receipts = {}
    for name, (records, receipt) in batches.items():
        accepted = unique_additions(quota, records, used)
        selected.extend(accepted)
        receipts[name] = {**receipt, "quota": quota, "accepted": len(accepted)}
    for name, (records, _) in batches.items():
        remaining = 50000 - len(selected)
        if not remaining:
            break
        extras = unique_additions(remaining, records, used)
        selected.extend(extras)
        receipts[name]["accepted"] += len(extras)
    if len(selected) != 50000:
        raise ValueError(f"Only {len(selected)} distinct eligible records were retrieved")
    save_snapshot(selected, receipts, prior_sha)


def save_snapshot(selected, receipts, prior_sha):
    output = ROOT / "mvp_catalog_expansion.json"
    output.write_text("".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
                              for row in selected))
    filename = ROOT / "mvp_catalog_expansion_manifest.json"
    filename.write_text(json.dumps({
        "source": SEARCH, "fetched_utc": datetime.now(timezone.utc).isoformat(),
        "previous_total": 12000, "previous_catalog_sha256": prior_sha,
        "new": len(selected), "total": 12000 + len(selected),
        "catalog_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "frames": receipts, "format": "bibliographic metadata JSON Lines",
        "selection": "PubMed title/abstract queries and metadata. Open-access status and individual topical fit not adjudicated.",
    }, indent=2) + "\n")
    print(f"Verified {len(selected)} additions and 62,000 records overall", flush=True)


def repair_publication_years():
    """Fill gaps when an earlier snapshot includes ahead-of-print issue years."""
    from collections import Counter

    path = ROOT / "mvp_catalog_expansion.json"
    current = [json.loads(line) for line in path.read_bytes().splitlines()]
    kept = [record for record in current if 2000 <= record["year"] <= 2026]
    if len(kept) == len(current):
        print("All issue years already pass the cutoff")
        return
    prior_path = ROOT / "mvp_open_catalog.json"
    prior = json.loads(prior_path.read_text()) + json.loads((ROOT / "papers.json").read_text())
    manifest = json.loads((ROOT / "mvp_catalog_expansion_manifest.json").read_text())
    if (hashlib.sha256(path.read_bytes()).hexdigest() != manifest["catalog_sha256"]
            or hashlib.sha256(prior_path.read_bytes()).hexdigest() != manifest["previous_catalog_sha256"]):
        raise ValueError("Repair inputs differ from their snapshot checksums")
    originals = tuple(zip(*(identifiers(row) for row in [*prior, *kept])))
    used = tuple(set(key for key in keys if key) for keys in originals)
    name = "Human sequencing and benchmark methods"
    size = len(current) - len(kept)
    candidates, receipt = fetch_frame(name, size + 350, (
        ("human genome reference", "genome in a bottle", "human whole genome", "human genome assembly",
         "sequencing accuracy", "variant detection"), True
    ), originals)
    additions = unique_additions(size, candidates, used)
    if len(additions) != size:
        raise ValueError(f"Needed {size} replacements but retrieved {len(additions)}")
    frames = manifest["frames"]
    counts = Counter(row["field"] for row in kept)
    for label, existing in frames.items():
        existing["excluded_ahead_of_issue_year_cutoff"] = existing["accepted"] - counts[label]
        existing["accepted"] = counts[label]
    frames[name] = {**receipt, "quota": size, "accepted": len(additions)}
    save_snapshot(kept + additions, frames, manifest["previous_catalog_sha256"])


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repair-issue-years", action="store_true")
    if parser.parse_args().repair_issue_years:
        repair_publication_years()
    else:
        main()
