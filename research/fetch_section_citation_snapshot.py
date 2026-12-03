"""Retrieve the PMC source files pinned by the citation benchmark manifest."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from time import sleep
from urllib.parse import urlencode
from urllib.request import urlopen
from xml.etree import ElementTree as ET


def download(url):
    with urlopen(url, timeout=60) as response:
        return response.read()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    args.output.mkdir(parents=True, exist_ok=True)

    def wanted(paper):
        path = args.output / f"{paper}.xml"
        return not path.exists() or sha256(path.read_bytes()).hexdigest() != manifest["sources"][paper]

    def save(paper, raw):
        if sha256(raw).hexdigest() == manifest["sources"][paper]:
            path = args.output / f"{paper}.xml"
            stage = path.with_suffix(".tmp")
            stage.write_bytes(raw)
            stage.replace(path)

    def fetch_europe_pmc(paper):
        base = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{paper}/fullTextXML"
        for url in (base + "?format=xml", base):
            try:
                save(paper, download(url))
            except OSError:
                continue
            if not wanted(paper):
                return

    def fetch_ncbi_batch(batch):
        params = urlencode({"db": "pmc", "id": ",".join(batch["request_ids"]), "retmode": "xml"})
        endpoint = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?{params}"
        requested = set(batch["keep_ids"])
        try:
            articles = ET.fromstring(download(endpoint)).findall("article")
        except (OSError, ET.ParseError):
            return
        for article in articles:
            paper = article.findtext('./front/article-meta/article-id[@pub-id-type="pmcid"]')
            if paper in requested:
                save(paper, ET.tostring(article, encoding="utf-8"))

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(fetch_europe_pmc, filter(wanted, manifest["europe_pmc"])))
    for batch in manifest["ncbi_efetch_batches"]:
        if any(wanted(paper) for paper in batch["keep_ids"]):
            fetch_ncbi_batch(batch)
            sleep(.4)
    missing = [paper for paper in manifest["sources"] if wanted(paper)]
    if missing:
        parser.exit(1, "Unavailable or changed snapshot files: " + ", ".join(missing) + "\n")
    print(f"Verified {len(manifest['sources'])} XML files in {args.output}")


if __name__ == "__main__":
    main()
