"""Sample nested 600- and 1,200-paper PubMed snapshots from the 300-paper base."""

import argparse
import json
import random
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from biomed.benchmark import digest
from biomed.engine import load_papers
from research.build_alternate_corpus import CUTOFF, record, records_from_xml, request


RESEARCH = Path(__file__).parent
SEED = 14631
FRAME_SIZE = 600
QUERIES = {
    "scale_ai": '''("information retrieval"[tiab] OR "literature-based discovery"[tiab] OR "retrieval-augmented generation"[tiab] OR "hypothesis generation"[tiab] OR "knowledge graph"[tiab]) AND (evaluation[tiab] OR benchmark*[tiab] OR "biomedical literature"[tiab]) AND (biomedical[tiab] OR PubMed[tiab] OR genomics[tiab])''',
    "scale_biology": '''("cell morphology"[tiab] OR "cell cycle"[tiab] OR "gene expression"[tiab]) AND (human[tiab] OR Humans[mh]) AND (imaging[tiab] OR reproducibility[tiab] OR variability[tiab] OR quantification[tiab])''',
    "scale_medicine": '''("diagnostic accuracy"[tiab] OR "clinical laboratory"[tiab] OR "laboratory medicine"[tiab]) AND (human[tiab] OR Humans[mh]) AND (measurement[tiab] OR reproducibility[tiab] OR "method comparison"[tiab])''',
    "scale_biomed": '''("human genomics"[tiab] OR "human genome"[tiab] OR "whole genome sequencing"[tiab] OR "molecular diagnostics"[tiab]) AND (benchmark*[tiab] OR validation[tiab] OR reproducibility[tiab] OR "small variant"[tiab])''',
    "scale_chemistry": '''(chromatography[tiab] OR spectroscopy[tiab] OR "analytical chemistry"[tiab] OR "reference material"[tiab]) AND (calibration[tiab] OR "measurement uncertainty"[tiab] OR "method validation"[tiab])''',
    "scale_biotech": '''("bioprocess monitoring"[tiab] OR biomanufacturing[tiab] OR "process analytical technology"[tiab] OR "bioreactor monitoring"[tiab]) AND (measurement[tiab] OR sensor*[tiab] OR monitoring[tiab])''',
}
EXCLUDED = ' NOT (virus[tiab] OR viral[tiab] OR pathogen*[tiab] OR vaccine*[tiab] OR virulence[tiab])'


def normalized_title(paper):
    return " ".join(re.findall(r"\w+", paper["title"].casefold()))


def write_xml(items, path):
    root = ET.Element("PubmedArticleSet")
    root.extend(node for _, node in items)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    base = load_papers(RESEARCH / "random_expanded_papers.json")
    base_manifest = json.loads((RESEARCH / "random_snapshot.json").read_text())
    excluded = base + load_papers(RESEARCH / "alternate_200_papers.json")
    used = {"id": {p["id"] for p in excluded},
            "doi": {p["doi"].casefold() for p in excluded if p.get("doi")},
            "title": {normalized_title(p) for p in excluded}}
    selected, frames = {}, {}
    for topic, query in QUERIES.items():
        full_query = query + CUTOFF + EXCLUDED
        response = json.loads(request("esearch", term=full_query, retmode="json",
                                      retmax=FRAME_SIZE, sort="relevance"))["esearchresult"]
        frame = response["idlist"]
        pool = sorted(set(frame) - used["id"])
        random.Random(f"{SEED}:{topic}").shuffle(pool)
        picks = []
        for start in range(0, len(pool), 100):
            batch = pool[start:start+100]
            records = records_from_xml(request("efetch", id=",".join(batch), retmode="xml"))
            for pmid in batch:
                item = record(records[pmid], topic) if pmid in records else None
                if not item:
                    continue
                keys = {"id": pmid, "doi": item["doi"].casefold(), "title": normalized_title(item)}
                if any(value in used[key] for key, value in keys.items()):
                    continue
                for key, value in keys.items():
                    used[key].add(value)
                picks.append((item, records[pmid]))
                if len(picks) == 150:
                    break
            if len(picks) == 150:
                break
        if len(picks) != 150:
            raise ValueError(f"{topic}: selected only {len(picks)} eligible papers")
        selected[topic] = picks
        frames[topic] = {"query": full_query, "frame_pmids": frame,
                         "selected_pmids": [p["id"] for p,_ in picks]}
        print(f"{topic}: {len(picks)} of {len(frame)} candidates", flush=True)
    (out / "sampling_frames.json").write_text(json.dumps(frames, indent=2) + "\n")
    for size, per_topic in ((600, 50), (1200, 150)):
        data = list(base)
        hashes = set(base_manifest["abstract_sha256"])
        for topic, picks in selected.items():
            for tier, group in [(600, picks[:50]), (1200, picks[50:per_topic])]:
                if not group:
                    continue
                path = out / f"{topic}-{tier}.xml"
                write_xml(group, path)
                hashes.add(digest(path))
                data.extend(item for item, _ in group)
        path = out / f"papers_{size}.json"
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        (out / f"snapshot_{size}.json").write_text(json.dumps({
            "corpus": path.name, "paper_count": size, "corpus_sha256": digest(path),
            "abstract_sha256": sorted(hashes), "base_papers": 300, "added_per_topic": per_topic,
            "frames_file": "sampling_frames.json", "seed": SEED,
            "selected_new_pmids": {topic: [item["id"] for item,_ in picks[:per_topic]]
                                   for topic, picks in selected.items()},
        }, indent=2) + "\n")


if __name__ == "__main__":
    main()
