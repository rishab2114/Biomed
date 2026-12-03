"""Expand the contextual document graph from 200 to 250 screened abstracts."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import urlopen

from biomed.automatic import PUBMED_FETCH, _read_pubmed
from biomed.engine import load_papers
from research.run_contextual_graph import Encoder, MODEL, ROLES, build_graph, passage_rows
from research.run_phase2_retrieval import ABSTRACT_SHA256


SELECT = {
    "Human sequencing evaluation": r"variant calling|variant benchmark|pangenome|genome sequencing|genome in a bottle",
    "Human diagnostics and reproducibility": r"diagnostic accuracy|reproducib|interlaboratory|genetic diagnos",
    "Measurement and study design": r"method comparison|measurement uncertaint|limits of agreement|reference material",
    "Evidence search and research synthesis": r"information retrieval|literature search|search strateg|evidence synthesis",
    "Biomedical methods and machine learning": r"uncertainty quantif|external validation|benchmark|retrieval",
}


def hash_file(path):
    return sha256(path.read_bytes()).hexdigest()


def read_additions(path, download):
    grouped = defaultdict(list)
    for line in path.read_bytes().splitlines():
        row = json.loads(line)
        if re.search(SELECT.get(row["field"], "(?!)"), row["title"], re.I):
            grouped[row["field"]].append(row)
    candidate_papers = [
        row for field in SELECT
        for row in sorted(grouped[field], key=lambda item: sha256(("context250-v1:" + item["id"]).encode()).hexdigest())[:32]
    ]
    if not download.exists():
        url = PUBMED_FETCH + "?" + urlencode({"db": "pubmed", "retmode": "xml",
                                             "id": ",".join(row["id"] for row in candidate_papers)})
        with urlopen(url, timeout=90) as response:
            download.write_bytes(response.read())
    documents = _read_pubmed(download.read_bytes(), abstract_only=True)
    groups = defaultdict(list)
    for row in candidate_papers:
        if row["id"] in documents and len(documents[row["id"]].split()) >= 50:
            groups[row["field"]].append(row)
    missing = [field for field in SELECT if len(groups[field]) < 10]
    if missing:
        raise ValueError(f"Insufficient title-screened abstracts: {missing}")
    return [row for field in SELECT for row in groups[field][:10]], documents


def run(abstracts, catalog, download, model_path, output, graph_path):
    if {hash_file(path) for path in abstracts} != ABSTRACT_SHA256:
        raise ValueError("Use the five frozen original abstract XML files")
    old = load_papers(edition=200)
    new, documents = read_additions(catalog, download)
    for path in abstracts:
        documents.update(_read_pubmed(path.read_bytes(), abstract_only=True))
    papers = sorted([*old, *new], key=lambda row: row["id"])
    if len({row["id"] for row in papers}) != 250:
        raise ValueError("Expected 250 distinct identifiers")
    passages = passage_rows(papers, documents)
    encoder = Encoder(model_path)
    # Graph construction depends only on papers and role descriptions.
    vectors = encoder.encode([sentence for _, _, sentence in passages])
    roles = encoder.encode([description for _, description in ROLES.values()])
    graph, links = build_graph(papers, passages, vectors @ roles.T)
    graph_path.write_text(json.dumps(graph, separators=(",", ":")) + "\n")
    receipt = {
        "model": MODEL, "previous_documents": len(old), "new_documents": len(new), "documents": len(papers),
        "abstract_passage_count": len(passages), "catalog_sha256": hash_file(catalog),
        "new_source_xml_sha256": hash_file(download),
        "added": {row["id"]: {"source": row["url"], "field": row["field"],
                             "abstract_sha256": sha256(documents[row["id"]].encode()).hexdigest()}
                  for row in new},
        "candidate_relationship_counts": {role: len(ids) for role, ids in links.items()},
        "evaluation_status": "Extended passage graph construction check. Edge reviews and retrieval evaluation are separate.",
    }
    output.write_text(json.dumps(receipt, indent=2) + "\n")
    print(f"{len(papers)} abstracts, {len(passages)} passages, {sum(len(ids) for ids in links.values())} candidate edges",
          flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("abstracts", nargs="+", type=Path)
    for name in ("catalog", "download", "model", "output", "graph"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    run(args.abstracts, args.catalog, args.download, args.model, args.output, args.graph)
