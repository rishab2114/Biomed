"""Trace external established findings back to candidate papers in frozen corpora."""

import argparse
import json
import math
import re
from collections import defaultdict
from pathlib import Path

from biomed.automatic import _read_pubmed, _terms
from biomed.benchmark import digest
from biomed.engine import CORPUS, load_papers
from research.run_phase2_retrieval import ABSTRACT_SHA256, CORPUS_SHA256


CONTROLS = Path(__file__).with_name("reverse_controls.json")


def trace(case, atoms, vocab, by_id, minimum, year_cap=None, exclude_landmarks=False):
    allowed = {pmid for pmid, row in by_id.items() if year_cap is None or row["year"] <= year_cap}
    if exclude_landmarks:
        allowed.difference_update(case["landmark_pmids"])
    left, right = (atoms[name] & allowed for name in case["endpoints"])
    direct = left & right
    left_only, right_only = left - direct, right - direct
    bridges = []
    indirect = set()
    for term, papers in vocab.items():
        start, end = left_only & papers, right_only & papers
        if len(start) < minimum or len(end) < minimum:
            continue
        indirect.update(start | end)
        association = math.sqrt(len(start) * len(end)) / len(papers & allowed)
        bridges.append({"term": term, "association": association,
                        "left_pmids": sorted(start), "right_pmids": sorted(end)})
    bridges.sort(key=lambda b: (-b["association"], -(len(b["left_pmids"]) + len(b["right_pmids"])), b["term"]))
    return {
        "eligible_papers": len(allowed), "left_pmids": sorted(left), "right_pmids": sorted(right),
        "direct_pmids": sorted(direct), "indirect_pmids": sorted(indirect),
        "unique_direct_or_indirect": len(direct | indirect),
        "landmarks_in_direct": sorted(direct & set(case["landmark_pmids"])),
        "bridges": bridges,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("abstracts", nargs="+", type=Path)
    parser.add_argument("--snapshot", type=Path)
    args = parser.parse_args()
    corpus, corpus_hash, expected = CORPUS, CORPUS_SHA256, ABSTRACT_SHA256
    if args.snapshot:
        snapshot = json.loads(args.snapshot.read_text())
        corpus = args.snapshot.parent / snapshot["corpus"]
        corpus_hash, expected = snapshot["corpus_sha256"], set(snapshot["abstract_sha256"])
    if digest(corpus) != corpus_hash or {digest(path) for path in args.abstracts} != expected:
        parser.error("input does not match the registered corpus snapshot")
    papers = load_papers(corpus)
    by_id = {p["id"]: p for p in papers}
    docs = {}
    for path in sorted(args.abstracts):
        docs.update(_read_pubmed(path.read_bytes()))
    controls = json.loads(CONTROLS.read_text())
    atoms = {name: {pmid for pmid in by_id if all(re.search(pattern, docs[pmid], re.IGNORECASE)
                                                for pattern in patterns)}
             for name, patterns in controls["atoms"].items()}
    def vocabulary(rows):
        terms = defaultdict(set)
        if len(rows) < 4:
            return terms
        for row in _terms(rows, [docs[p["id"]] for p in rows]):
            for term in row["concepts"]:
                terms[term].add(row["id"])
        return terms

    full_index = vocabulary(papers)
    results = {}
    for case in controls["controls"]:
        minimum = controls["minimum_distinct_papers_per_bridge_side"]
        result = {"full": trace(case, atoms, full_index, by_id, minimum)}
        if case["landmark_pmids"]:
            earlier = case["conservative_year_cap"]
            without = [p for p in papers if p["id"] not in case["landmark_pmids"]]
            pre = [p for p in without if p["year"] <= earlier]
            result["landmarks_removed"] = trace(case, atoms, vocabulary(without),
                                                 by_id, minimum, exclude_landmarks=True)
            if pre:
                result["conservative_year_cap"] = trace(case, atoms, vocabulary(pre),
                                                         by_id, minimum, earlier, True)
        results[case["id"]] = result
    print(json.dumps({"corpus_sha256": corpus_hash, "controls_sha256": digest(CONTROLS),
                      "results": results}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
