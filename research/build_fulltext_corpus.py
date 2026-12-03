"""Materialize a deduplicated human-genomics corpus from PMC full-text records."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
from hashlib import sha256
import html
from itertools import islice
import json
from pathlib import Path
import re
from threading import Lock
from time import monotonic, sleep
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from biomed.section_discovery import _inline_text, _paragraphs, _text


EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
PMCID = re.compile(r"PMC[0-9]+")
WORDS = re.compile(r"[a-z0-9]+")
SENTENCES = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")
UNSUITABLE_TITLE = re.compile(
    r"\b(?:correction to|author correction|erratum|retraction|retracted|non[- ]human|mouse|mice|murine|"
    r"rat|zebrafish|drosophila|cattle|bovine|canine|equine|yeast|arabidopsis|maize|rice|"
    r"virus\w*|viral|virology|bacteri\w*|fungal|microb\w*|pathogen\w*|parasite\w*|"
    r"metagenom\w*|vaccine\w*|crispr|gene editing|gain.of.function|engineered strain\w*)\b", re.I
)
UNSUITABLE_SCOPE = re.compile(
    r"\b(?:viral genome|virus isolation|viral engineering|virus engineering|infectious clone|"
    r"pathogen engineering|viral vector production|gain.of.function|synthetic virology|"
    r"pathogen genome|bacterial genome|microbial genome|viral evolution|virus surveillance|"
    r"CRISPR screen|gene drive|bacteriophage|live virus)\b", re.I
)
HUMAN_SCOPE = re.compile(
    r"\b(?:human|humans|anthropogenic|patients?|participants?|proband\w*|biobank\w*|"
    r"genome in a bottle|hg00[1-7]|NA12878|germline|1000 genomes)\b", re.I
)


def paper_key(title):
    return " ".join(WORDS.findall(title.casefold()))


def inspect_article(raw, requested, *, prior=False):
    root = ET.fromstring(raw)
    for element in root.iter():
        element.tag = element.tag.rsplit("}", 1)[-1]
    article = root if root.tag == "article" else root.find("article")
    if article is None:
        return None
    metadata = article.find("front/article-meta")
    body = article.find("body")
    if metadata is None or body is None or article.get("article-type") in {"correction", "retraction"}:
        return None
    ids = {node.get("pub-id-type"): _text(node) for node in metadata.findall("article-id")}
    pmc = "PMC" + (ids.get("pmc") or ids.get("pmcid") or "").upper().removeprefix("PMC")
    title = _text(metadata.find("title-group/article-title"))
    if pmc != requested or not title or (not prior and UNSUITABLE_TITLE.search(title)):
        return None
    abstract = " ".join(_text(node) for node in metadata.findall("abstract"))
    if not prior and (not abstract or not HUMAN_SCOPE.search(f"{title} {abstract}")
                      or UNSUITABLE_SCOPE.search(f"{title} {abstract}")):
        return None
    sections = Counter()
    for paragraph, kind, _, _, _ in _paragraphs(body, "body"):
        if any(8 <= len(sentence.split()) <= 160 for sentence in SENTENCES.split(" ".join(_inline_text(paragraph).split()))):
            sections[kind] += 1
    if not sections:
        return None
    return {"pmcid": pmc, "pmid": ids.get("pmid", ""), "doi": ids.get("doi", "").casefold(),
            "title": title, "xml_sha256": sha256(raw).hexdigest(), "sections": dict(sections),
            "has_abstract": bool(abstract)}


def candidate_pool(metadata):
    families = {}
    for family in sorted(path for path in metadata.iterdir() if path.is_dir()):
        related = []
        for page in sorted(family.glob("*.json")):
            for row in json.loads(page.read_bytes())["resultList"]["result"]:
                pmc = row.get("pmcid", "")
                title = html.unescape(row.get("title", ""))
                if PMCID.fullmatch(pmc) and title and not UNSUITABLE_TITLE.search(title):
                    related.append((pmc, family.name))
        families[family.name] = iter(related)
    chosen = {}
    while families:
        for family, pending in list(families.items()):
            row = next(pending, None)
            if row is None:
                del families[family]
            else:
                pmc, group = row
                chosen.setdefault(pmc, group)
    return chosen


class PubMedCentral:
    def __init__(self):
        self.lock = Lock()
        self.last = 0.0

    def fetch(self, ids):
        url = efetch_url(ids)
        for attempt in range(3):
            try:
                with self.lock:
                    sleep(max(0.0, .38 - (monotonic() - self.last)))
                    self.last = monotonic()
                with urlopen(Request(url, headers={"Accept-Encoding": "gzip"}), timeout=75) as response:
                    raw = response.read()
                    if response.headers.get("Content-Encoding") == "gzip":
                        raw = gzip.decompress(raw)
                return ET.fromstring(raw).findall("article")
            except (OSError, ET.ParseError):
                if attempt < 2:
                    sleep(1 + attempt)
        if len(ids) == 1:
            return []
        midpoint = len(ids) // 2
        return self.fetch(ids[:midpoint]) + self.fetch(ids[midpoint:])


def efetch_url(ids):
    return EFETCH + "?" + urlencode({"db": "pmc", "id": ",".join(ids), "retmode": "xml"})


def fetch_xml(source, requested):
    ids = set(requested)
    for article in source.fetch(requested) if requested else ():
        pmc = article.findtext('./front/article-meta/article-id[@pub-id-type="pmcid"]')
        if pmc in ids:
            yield pmc, ET.tostring(article, encoding="utf-8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    inputs = cli.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--metadata", type=Path, help="Directory of Europe PMC result pages by acquisition group.")
    inputs.add_argument("--restore", type=Path, help="Restore the exact collection from a frozen JSONL manifest.")
    cli.add_argument("--prior-xml", type=Path, required=True)
    cli.add_argument("--prior-benchmark", type=Path)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--target", type=int, default=10_000)
    cli.add_argument("--batch-size", type=int, default=160)
    args = cli.parse_args()
    if not 1 <= args.batch_size <= 180 or args.target < 1:
        cli.error("Use a batch size of 1–180 and a positive corpus target")
    xml = args.output / "xml"
    xml.mkdir(parents=True, exist_ok=True)
    if args.restore:
        restore_snapshot(args.restore, args.prior_xml, xml, args.batch_size)
        return
    if not args.prior_benchmark:
        cli.error("--metadata requires --prior-benchmark")
    prior = json.loads(args.prior_benchmark.read_text())["xml_sha256"]
    if args.target < len(prior):
        cli.error("The target must include every prior benchmark paper")
    all_candidates = candidate_pool(args.metadata)
    print(f"Search yielded {len(all_candidates):,} distinct candidate IDs before XML screening", flush=True)
    source = PubMedCentral()
    records, known = {}, set()
    skipped = Counter()

    def keep(record, raw, family):
        pmc = record["pmcid"]
        keys = {("pmcid", pmc), ("title", paper_key(record["title"]))}
        keys |= {(key, record[key]) for key in ("pmid", "doi") if record[key]}
        if known & keys:
            skipped["duplicate"] += 1
            return
        if not (xml / f"{pmc}.xml").exists():
            (xml / f"{pmc}.xml").write_bytes(raw)
        known.update(keys)
        records[pmc] = {**record, "acquisition_group": family}

    for pmc, digest in prior.items():
        raw = (args.prior_xml / f"{pmc}.xml").read_bytes()
        if sha256(raw).hexdigest() != digest or not (record := inspect_article(raw, pmc, prior=True)):
            raise ValueError(f"Missing or changed prior benchmark source {pmc}")
        keep(record, raw, "citation_benchmark")

    def process_batch(batch):
        fresh = [pmc for pmc in batch if not (xml / f"{pmc}.xml").exists()]
        downloaded = dict(fetch_xml(source, fresh))
        for pmc in batch:
            raw = downloaded.get(pmc)
            if raw is None and (path := xml / f"{pmc}.xml").exists():
                raw = path.read_bytes()
            record = inspect_article(raw, pmc) if raw else None
            yield pmc, record, raw

    def checkpoint():
        temporary = args.output / "fulltext_corpus.jsonl.tmp"
        with temporary.open("w", encoding="utf-8") as output:
            for record in records.values():
                output.write(json.dumps(record, ensure_ascii=False) + "\n")
        temporary.replace(args.output / "fulltext_corpus.jsonl")
        print(f"Validated {len(records):,}/{args.target:,} papers | {dict(skipped)}", flush=True)

    remaining = (pmc for pmc in all_candidates if pmc not in prior)
    with ThreadPoolExecutor(max_workers=6) as pool:
        while len(records) < args.target:
            batch_window = [list(islice(remaining, args.batch_size)) for _ in range(6)]
            if not batch_window[0]:
                break
            for results in pool.map(lambda batch: list(process_batch(batch)), batch_window):
                for pmc, record, raw in results:
                    if len(records) == args.target:
                        break
                    if record:
                        keep(record, raw, all_candidates[pmc])
                    else:
                        skipped["unavailable" if raw is None else "outside_scope_or_no_sections"] += 1
            checkpoint()
    summary = {"target": args.target, "papers": len(records), "prior_papers": len(prior),
               "search_candidate_pmcids": len(all_candidates), "excluded": dict(skipped),
               "groups": dict(Counter(r["acquisition_group"] for r in records.values())),
               "papers_by_section": dict(Counter(s for r in records.values() for s in r["sections"])),
               "papers_with_methods_and_results": sum({"methods", "results"} <= r["sections"].keys()
                                                      for r in records.values())}
    (args.output / "fulltext_corpus_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    if len(records) != args.target:
        cli.exit(2, f"Collected {len(records):,} of {args.target:,} unique full-text papers\n")


def restore_snapshot(manifest_path, prior_xml, destination, batch_size):
    rows = [json.loads(line) for line in manifest_path.read_text(encoding="utf-8").splitlines()]
    manifest = {row["pmcid"]: row for row in rows}
    if not rows or len(manifest) != len(rows) or any(not PMCID.fullmatch(paper) for paper in manifest):
        raise ValueError("The corpus manifest must contain distinct, valid PMC article IDs")

    def verified(pmc, raw):
        if sha256(raw).hexdigest() == manifest[pmc]["xml_sha256"]:
            (destination / f"{pmc}.xml").write_bytes(raw)
            return True
        return False

    pending = []
    for pmc, row in manifest.items():
        path = destination / f"{pmc}.xml"
        if path.exists() and sha256(path.read_bytes()).hexdigest() == row["xml_sha256"]:
            continue
        if row["acquisition_group"] == "citation_benchmark":
            path = prior_xml / f"{pmc}.xml"
            if not path.exists() or not verified(pmc, path.read_bytes()):
                raise ValueError(f"Missing or changed prior benchmark XML {pmc}")
        else:
            pending.append(pmc)
    source = PubMedCentral()
    missing = set(pending)

    def batch_download(batch):
        return [pmc for pmc, raw in fetch_xml(source, batch) if verified(pmc, raw)]

    batches = (pending[i:i + batch_size] for i in range(0, len(pending), batch_size))
    with ThreadPoolExecutor(max_workers=6) as pool:
        for batch in pool.map(batch_download, batches):
            missing.difference_update(batch)
    if missing:
        raise SystemExit(f"{len(missing)} PMC files are unavailable or differ from the frozen checksums")
    print(f"Verified {len(manifest):,} XML files in {destination}")


if __name__ == "__main__":
    main()
