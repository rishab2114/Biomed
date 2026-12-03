"""Check the Phase 2 development card against the frozen PubMed abstracts."""

import argparse
import json
from datetime import date
from pathlib import Path

from biomed.automatic import _read_pubmed
from biomed.engine import CORPUS, load_papers
from biomed.evidence import check_card
from research.run_phase2 import MANIFEST


LINEAGES = {
    "29348164": "IFCC commutability guidance",
    "29348165": "IFCC commutability guidance",
    "35720974": "precisionFDA Truth Challenge V2",
    "30858580": "GA4GH germline benchmarking guidance",
}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("card", type=Path)
    cli.add_argument("abstracts", type=Path, nargs="+")
    args = cli.parse_args()
    card = json.loads(args.card.read_text())
    corpus = load_papers(CORPUS, 200)
    # Use the last possible date when the corpus records only the publication year.
    if card.get("source_cutoff") != "2026-12-01":
        cli.error("this audit expects the locked Phase 2 source cutoff")
    sources = {paper["id"]: (date(paper["year"], 12, 31), LINEAGES.get(paper["id"]))
               for paper in corpus}
    documents = {}
    for path in args.abstracts:
        documents.update(_read_pubmed(path.read_bytes()))
    result = check_card(card, sources, documents)
    manifest = json.loads(MANIFEST.read_text())
    for field in ("experiment_id", "reference_build", "truth_release", "stratum_release", "comparator"):
        if card.get(field) != manifest[field]:
            result["errors"].append(f"{field} disagrees with the locked benchmark")
    if card.get("samples") != list(manifest["samples"]):
        result["errors"].append("sample IDs or comparison order disagree with the locked benchmark")
    if result["errors"]:
        result["status"] = "rejected"
    print(json.dumps(result, indent=2))
    return int(result["status"] != "checks_passed")


if __name__ == "__main__":
    raise SystemExit(main())
