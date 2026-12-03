"""Select a disjoint, scope-matched development corpus from PubMed."""

import argparse
import itertools
import json
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from biomed.benchmark import digest
from biomed.engine import CORPUS, load_papers


BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
CUTOFF = ' AND ("2000/01/01"[dp] : "2026/12/01"[dp]) AND hasabstract'
QUERIES = {
    "genomics": [
        '("genome in a bottle"[tiab] OR precisionFDA[tiab]) AND (benchmark*[tiab] OR "variant calling"[tiab])',
        '("short reads"[tiab] OR "long reads"[tiab] OR pangenome*[tiab]) AND ("germline"[tiab] OR "human genome"[tiab]) AND ("variant calling"[tiab] OR "variant detection"[tiab])',
        '(human[tiab] OR Humans[mh]) AND ("variant calling"[tiab] OR "variant callers"[tiab]) AND (benchmark*[tiab] OR mappability[tiab] OR "segmental duplications"[tiab])',
    ],
    "chemistry": [
        '(commutability[tiab] OR "certified reference materials"[tiab]) AND (calibration[tiab] OR measurement[tiab] OR validation[tiab])',
        '("matrix effect"[tiab] OR "matrix effects"[tiab]) AND ("analytical method"[tiab] OR quantification[tiab]) AND (calibration[tiab] OR validation[tiab])',
        '("measurement uncertainty"[tiab] OR "analytical quality control"[tiab]) AND (metrology[tiab] OR "analytical methods"[tiab] OR "mass spectrometry"[tiab])',
    ],
    "discovery": [
        '("literature-based discovery"[tiab] OR "literature based discovery"[tiab]) AND (biomedical[tiab] OR MEDLINE[tiab] OR PubMed[tiab])',
        '("biomedical knowledge graph"[tiab] OR "biomedical knowledge graphs"[tiab]) AND (retrieval[tiab] OR mining[tiab] OR evaluation[tiab] OR discovery[tiab])',
        '("hypothesis generation"[tiab] OR "evidence retrieval"[tiab]) AND ("large language model"[tiab] OR "large language models"[tiab] OR "knowledge graph"[tiab])',
    ],
}
QUOTAS = {"genomics": 84, "chemistry": 70, "discovery": 46}


def request(endpoint, **params):
    url = f"{BASE}/{endpoint}.fcgi?" + urlencode({"db": "pubmed", **params})
    for attempt in range(3):
        try:
            with urlopen(url, timeout=30) as response:
                content = response.read()
            time.sleep(0.4)
            return content
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def search(query):
    return json.loads(request("esearch", term=query + CUTOFF, retmode="json",
                              retmax=90, sort="relevance"))["esearchresult"]["idlist"]


def records_from_xml(content):
    return {node.findtext("MedlineCitation/PMID"): node
            for node in ET.fromstring(content).findall("PubmedArticle")}


def record(node, scope):
    article = node.find("MedlineCitation/Article")
    title = "".join(article.find("ArticleTitle").itertext())
    abstract = " ".join("".join(p.itertext()) for p in article.findall("Abstract/AbstractText"))
    identifier = node.findtext("MedlineCitation/PMID")
    doi = node.findtext("PubmedData/ArticleIdList/ArticleId[@IdType='doi']")
    year = article.findtext("ArticleDate/Year") or article.findtext("Journal/JournalIssue/PubDate/Year")
    types = {p.text for p in article.findall("PublicationTypeList/PublicationType")}
    if (not title or not abstract.strip() or not doi or not year or not year.isdigit()
            or types & {"Retracted Publication", "Retraction of Publication", "Editorial", "Comment", "Preprint", "Published Erratum"}):
        return None
    return {"id": identifier, "doi": doi, "title": title, "year": int(year),
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{identifier}/", "scope": scope,
            "concepts": [scope]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", required=True, type=Path)
    cli.add_argument("--abstract-dir", required=True, type=Path)
    args = cli.parse_args()
    existing = load_papers(CORPUS, 200)
    seen_ids = {p["id"] for p in existing}
    seen_dois = {p["doi"].lower() for p in existing if p.get("doi")}
    args.abstract_dir.mkdir(parents=True, exist_ok=True)
    selected, xml_paths, parents = [], [], []
    for scope, queries in QUERIES.items():
        candidates = [search(q) for q in queries]
        order = dict.fromkeys(pmid for row in itertools.zip_longest(*candidates) for pmid in row
                              if pmid is not None and pmid not in seen_ids)
        pool, count = list(order), 0
        source = ET.Element("PubmedArticleSet")
        for offset in range(0, len(pool), 40):
            batch = pool[offset:offset+40]
            nodes = records_from_xml(request("efetch", id=",".join(batch), retmode="xml"))
            for pmid in batch:
                if pmid not in nodes or pmid in seen_ids:
                    continue
                entry = record(nodes[pmid], scope)
                if not entry or entry["doi"].lower() in seen_dois:
                    continue
                selected.append(entry)
                source.append(nodes[pmid])
                seen_ids.add(pmid)
                seen_dois.add(entry["doi"].lower())
                count += 1
                if count == QUOTAS[scope]:
                    break
            if count == QUOTAS[scope]:
                break
        if count != QUOTAS[scope]:
            raise ValueError(f"{scope}: selected {count} of {QUOTAS[scope]}")
        path = args.abstract_dir / f"{scope}.xml"
        ET.ElementTree(source).write(path, encoding="utf-8", xml_declaration=True)
        xml_paths.append(path)
        parents.append({"scope":scope,"quotas":count,"queries":[q+CUTOFF for q in queries],
                        "candidate_ids":candidates})
        print(f"{scope}: {count} records", flush=True)
    corpus = args.output.with_name("alternate_200_papers.json")
    corpus.write_text(json.dumps(selected, indent=2, ensure_ascii=False) + "\n")
    args.output.write_text(json.dumps({
        "corpus": corpus.name, "corpus_sha256": digest(corpus),
        "abstract_sha256": sorted(digest(path) for path in xml_paths),
        "selection": "PubMed relevance rank, round-robin through three topic queries per scope. "
                     "Excluded existing corpus PMIDs and DOIs, missing abstracts or identifiers, and specified publication types. "
                     "Query-selected scope labels, no manual concept annotation. Scope placeholder satisfies the shared corpus loader.",
        "searches": parents,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
