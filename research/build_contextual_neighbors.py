"""Build a 500-paper semantic graph with reciprocal document neighbors and passage anchors."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import time
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np

from biomed.automatic import PUBMED_FETCH, _read_pubmed
from research.run_contextual_graph import Encoder, MODEL, MODEL_HASHES, ROLES, build_graph, passage_rows


def fetch_abstracts(ids, cache):
    cache.mkdir(parents=True, exist_ok=True)
    documents, receipts = {}, []
    for start in range(0, len(ids), 80):
        params = urlencode({"db": "pubmed", "retmode": "xml", "id": ",".join(ids[start:start + 80])})
        local = cache / sha256(params.encode()).hexdigest()
        if not local.exists():
            time.sleep(.4)
            for attempt in range(3):
                try:
                    with urlopen(f"{PUBMED_FETCH}?{params}", timeout=65) as response:
                        raw = response.read()
                    _read_pubmed(raw, abstract_only=True)
                    break
                except (OSError, TimeoutError, ValueError):
                    if attempt == 2:
                        raise
                    time.sleep(2 ** attempt)
            local.write_bytes(raw)
        raw = local.read_bytes()
        documents.update(_read_pubmed(raw, abstract_only=True))
        receipts.append(sha256(raw).hexdigest())
    return documents, receipts


def select_papers(previous, additions, cache):
    old = [
        {"id": key.removeprefix("paper:"), "title": node["title"], "url": node["source_url"]}
        for key, node in previous["nodes"].items() if node["type"] == "Paper"
    ]
    groups = defaultdict(list)
    old_ids = {row["id"] for row in old}
    for line in additions.splitlines():
        row = json.loads(line)
        if row["id"] not in old_ids:
            groups[row["field"]].append(row)
    if len(old_ids) != 250 or len(groups) != 10:
        raise ValueError("Expected the prior 250 papers and additions from ten catalog categories")
    sampled = {
        group: sorted(papers, key=lambda row: sha256(("context500-v1:" + row["id"]).encode()).digest())[:40]
        for group, papers in sorted(groups.items())
    }
    documents, source_hashes = fetch_abstracts(sorted(old_ids), cache)
    if missing := sorted(old_ids - documents.keys()):
        raise ValueError(f"Previous paper abstracts unavailable: {missing}")
    new_ids = sorted({row["id"] for papers in sampled.values() for row in papers})
    new_docs, new_hashes = fetch_abstracts(new_ids, cache)
    documents.update(new_docs)
    source_hashes.extend(new_hashes)
    new = []
    for group, papers in sampled.items():
        usable = [p for p in papers if len(documents.get(p["id"], "").split()) >= 50]
        if len(usable) < 25:
            raise ValueError(f"Too few usable abstracts for {group}")
        new.extend({**row, "url": f"https://pubmed.ncbi.nlm.nih.gov/{row['id']}/"} for row in usable[:25])
    papers = sorted(old + new, key=lambda row: row["id"])
    if len({row["id"] for row in papers}) != 500:
        raise ValueError("Expected 500 distinct papers")
    return papers, documents, source_hashes, new


def connect_neighbors(papers, passages, vectors, passage_vectors, graph):
    by_paper = defaultdict(list)
    for offset, (pmid, _, _) in enumerate(passages):
        by_paper[pmid].append(offset)
    similarity = vectors @ vectors.T
    np.fill_diagonal(similarity, -np.inf)
    neighbors = [set(row) for row in np.argsort(-similarity, axis=1, kind="stable")[:, :5]]
    for i, near in enumerate(neighbors):
        left = papers[i]["id"]
        for j in sorted(near):
            if j <= i or i not in neighbors[j]:
                continue
            right = papers[j]["id"]
            left_passages, right_passages = by_paper[left], by_paper[right]
            if not left_passages or not right_passages:
                continue
            matches = passage_vectors[left_passages] @ passage_vectors[right_passages].T
            row, column = np.unravel_index(matches.argmax(), matches.shape)
            anchors = []
            for offset in (left_passages[row], right_passages[column]):
                pmid, number, text = passages[offset]
                key = f"passage:{pmid}:{number}"
                if key not in graph["nodes"]:
                    graph["nodes"][key] = {"type": "Abstract passage", "pmid": pmid, "index": number,
                                           "sha256": sha256(text.encode()).hexdigest()}
                    graph["edges"].append({"from": f"paper:{pmid}", "relation": "contains_passage", "to": key})
                anchors.append(key)
            graph["edges"].append({
                "from": f"paper:{left}", "to": f"paper:{right}", "relation": "semantic_neighbor",
                "status": "unreviewed_similarity", "similarity": round(float(similarity[i, j]), 6),
                "passage_anchors": anchors, "passage_similarity": round(float(matches[row, column]), 6),
            })


def run(args):
    previous, additions = args.previous.read_bytes(), args.additions.read_bytes()
    papers, documents, fetch_hashes, new = select_papers(json.loads(previous), additions, args.cache)
    print(f"Fetched {len(papers)} abstracts for the new snapshot", flush=True)
    passages = passage_rows(papers, documents)
    encoder = Encoder(args.model)
    passage_vectors = encoder.encode([text for _, _, text in passages])
    role_vectors = encoder.encode([description for _, description in ROLES.values()])
    graph, roles = build_graph(papers, passages, passage_vectors @ role_vectors.T)
    # Fixed token cap and matched preprocessing for every graph node.
    paper_vectors = encoder.encode([
        row["title"] + ". " + documents[row["id"]] for row in papers
    ])
    connect_neighbors(papers, passages, paper_vectors, passage_vectors, graph)
    neighbor_edges = [edge for edge in graph["edges"] if edge["relation"] == "semantic_neighbor"]
    raw = (json.dumps(graph, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    args.output.write_bytes(raw)
    args.receipt.write_text(json.dumps({
        "model": MODEL, "model_sha256": MODEL_HASHES,
        "previous_graph_sha256": sha256(previous).hexdigest(), "catalog_additions_sha256": sha256(additions).hexdigest(),
        "catalog_sample_selector": "25 per category, ordered by salted PMID hash after abstract length filter",
        "source_fetch_sha256": fetch_hashes, "graph_sha256": sha256(raw).hexdigest(),
        "previous_documents": 250, "paper_count": len(papers), "abstract_passages": len(passages),
        "abstracts": {row["id"]: sha256(documents[row["id"]].encode()).hexdigest() for row in papers},
        "new_papers": {row["id"]: row["field"] for row in new},
        "proposed_typed_links": sum(map(len, roles.values())), "semantic_neighbor_edges": len(neighbor_edges),
        "papers_with_neighbors": len({edge[side] for edge in neighbor_edges for side in ("from", "to")}),
        "evaluation_status": "Construction run. Semantic similarity and candidate role links await independent review.",
    }, indent=2) + "\n")
    print(f"{len(papers)} papers, {len(passages)} passages, {len(neighbor_edges)} semantic neighbor links", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("previous", "additions", "cache", "model", "output", "receipt"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    run(parser.parse_args())
