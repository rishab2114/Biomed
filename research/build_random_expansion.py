"""Add 25 randomly selected PubMed records from each registered safe topic pool."""

import argparse
import json
import random
import xml.etree.ElementTree as ET
from pathlib import Path

from biomed.benchmark import digest
from biomed.engine import CORPUS, load_papers
from research.build_alternate_corpus import CUTOFF, record, records_from_xml, request
from research.run_phase2_retrieval import ABSTRACT_SHA256


SEED = 40217
COUNT_PER_FIELD = 25
FRAME_SIZE = 160
QUERIES = {
    "random_chemistry": '("analytical chemistry"[tiab] OR chromatography[tiab] OR spectroscopy[tiab]) AND (measurement[tiab] OR calibration[tiab] OR validation[tiab])',
    "random_biotech": '("bioprocess monitoring"[tiab] OR "biomanufacturing"[tiab] OR "bioreactor monitoring"[tiab]) AND (measurement[tiab] OR sensor*[tiab] OR analytics[tiab])',
    "random_biomed": '("clinical chemistry"[tiab] OR "diagnostic accuracy"[tiab] OR "laboratory medicine"[tiab]) AND (Humans[mh] OR human[tiab]) AND (reproducibility[tiab] OR "analytical validation"[tiab] OR "method comparison"[tiab])',
    "random_biology": '("human cell cycle"[tiab] OR "human cell biology"[tiab] OR "human cell morphology"[tiab] OR "cell cycle"[tiab]) AND (Humans[mh] OR human[tiab]) AND (microscopy[tiab] OR imaging[tiab] OR quantification[tiab])',
}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--abstract-dir", type=Path, required=True)
    args = cli.parse_args()
    args.abstract_dir.mkdir(parents=True, exist_ok=True)
    original = load_papers(CORPUS, 200)
    alternate = load_papers(CORPUS.with_name("alternate_200_papers.json"), 200)
    seen = {p["id"] for p in original + alternate}
    dois = {p["doi"].casefold() for p in original + alternate if p.get("doi")}
    randomizer = random.Random(SEED)
    selected, xml_paths, frames = [], [], {}
    for field, query in QUERIES.items():
        term = query + CUTOFF + ' NOT (virus[tiab] OR viral[tiab] OR pathogen*[tiab] OR vaccine*[tiab])'
        response = json.loads(request("esearch", term=term, retmode="json",
                                      retmax=FRAME_SIZE, sort="relevance"))["esearchresult"]
        frame = response["idlist"]
        frames[field] = {"query": term, "ranked_frame_pmids": frame}
        order = sorted(set(frame) - seen)
        randomizer.shuffle(order)
        root = ET.Element("PubmedArticleSet")
        n = 0
        for offset in range(0, len(order), 40):
            batch = order[offset:offset+40]
            nodes = records_from_xml(request("efetch", id=",".join(batch), retmode="xml"))
            for pmid in batch:
                item = record(nodes[pmid], field) if pmid in nodes else None
                if not item or item["doi"].casefold() in dois:
                    continue
                root.append(nodes[pmid])
                selected.append(item)
                seen.add(pmid)
                dois.add(item["doi"].casefold())
                n += 1
                if n == COUNT_PER_FIELD:
                    break
            if n == COUNT_PER_FIELD:
                break
        if n != COUNT_PER_FIELD:
            raise ValueError(f"{field}: selected {n} of {COUNT_PER_FIELD}")
        path = args.abstract_dir / f"{field}.xml"
        ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
        frames[field]["selected_pmids"] = [p["id"] for p in selected if p["scope"] == field]
        xml_paths.append(path)
        print(f"{field}: {n} papers", flush=True)
    corpus = args.output.with_name("random_expanded_papers.json")
    corpus.write_text(json.dumps(original + selected, indent=2, ensure_ascii=False) + "\n")
    args.output.write_text(json.dumps({
        "corpus": corpus.name, "paper_count": len(original + selected),
        "corpus_sha256": digest(corpus),
        "abstract_sha256": sorted(ABSTRACT_SHA256 | {digest(p) for p in xml_paths}),
        "selection_seed": SEED, "frame_size": FRAME_SIZE, "frames": frames,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
