"""Build a self-contained Biomed demo from the committed benchmark receipts."""

import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path

MVP = Path(__file__).resolve().parent
RESEARCH = MVP.parent / "research"
sys.path.insert(0, str(MVP.parent))

from biomed import upstream
from biomed.evidence_expander import build_graph
from biomed.context_review import bind_reviews
from research.build_mvp_catalog import identifiers


def read(name):
    return json.loads((RESEARCH / f"{name}.json").read_text())


def score_scopes(runs, preparation, release):
    return {
        scope: {
            "bp": preparation["mask_sizes_bp"][scope],
            "mask_sha256": next(
                sha for path, sha in preparation["prepared_sha256"].items()
                if path.endswith(f"/{release}/{scope}.bed")
            ),
            "metrics": runs[scope]["metrics"],
            "output": {
                k: v for k, v in runs[scope].get("output_sha256", runs[scope].get("outputs_sha256", {})).items()
                if k in {"snp_roc.tsv.gz", "indel_roc.tsv.gz"}
            },
        }
        for scope in ("all", "shared", "shared-difficult")
        if scope in runs
    }


def hg002_preparation(primary, release):
    preparation = primary["preparation"]
    return {**preparation, "mask_sizes_bp": preparation["mask_sizes_bp"][release]}


def load_cases():
    old = read("hg002_release_manifest")
    primary = read("hg002_release_results")
    replicated = read("replication_results")
    manifest = read("replication_manifest")
    cases = [{
        "id": "HG002", "family": "Ashkenazim trio · son", "query": old["files"]["query.vcf.gz"],
        "sampleLabel": old["query_sample_label"], "caller": "DRAGEN 4.2.4 · 35× Illumina",
        "reference": old["phase2_files"]["reference"], "stratum": old["phase2_files"]["difficult"],
        "comparator": old["comparator"], "policy": old["score_policy"],
        "releases": [{
            "label": label,
            "truth": old["files"][truth],
            "bed": old["files"][bed],
            "scopes": score_scopes(primary["scores"][key], hg002_preparation(primary, key), key),
        } for label, key, truth, bed in (
            ("v4.2.1", "v4.2.1", "old.vcf.gz", "4.2.1.bed"),
            ("v5.0q draft", "v5.0q", "draft.vcf.gz", "5.0q.bed"),
        )],
    }]
    families = {"HG003": "Ashkenazim trio · father", "HG005": "Chinese trio · son",
                "HG007": "Chinese trio · mother"}
    for sample, label in families.items():
        item = manifest["samples"][sample]
        releases = []
        for version in ("3.3.2", "4.2.1"):
            run = replicated["samples"][sample][version]
            sources = item["releases"][version]
            releases.append({
                "label": f"v{version}", "truth": sources["truth"], "bed": sources["bed"],
                "scopes": score_scopes(run, run["preparation"], version),
            })
        cases.append({
            "id": sample, "family": label, "query": item["query"],
            "sampleLabel": item["query_label"], "caller": "Published DRAGEN callset",
            "reference": manifest["common_files"]["reference"], "stratum": manifest["common_files"]["difficult"],
            "comparator": manifest["comparator"],
            "policy": "Same query and GRCh38 FASTA. Genotype-aware RTG comparison on chr1–chr22. Final QUAL ROC endpoint.",
            "releases": releases,
        })
    for case in cases:
        first, second = case["releases"]
        for scope, value in first["scopes"].items():
            other = second["scopes"][scope]
            if scope.startswith("shared") and (value["bp"], value["mask_sha256"]) != (
                other["bp"], other["mask_sha256"]
            ):
                raise ValueError(f"{case['id']} has mismatched shared region masks")
            if set(value["metrics"]) != {"snp", "indel"} or set(other["metrics"]) != {"snp", "indel"}:
                raise ValueError(f"{case['id']} needs both measured classes")
    return cases


def load_papers():
    data = read("papers")
    return [{
        k: paper[k] for k in ("id", "title", "year", "field", "summary", "url", "concepts", "doi")
        if k in paper
    } for paper in data]


def load_catalog():
    path = RESEARCH / "mvp_open_catalog.json"
    manifest = read("mvp_open_catalog_manifest")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != manifest["catalog_sha256"]:
        raise ValueError("Open catalog checksum differs from its manifest")
    catalog = json.loads(raw)
    curated = read("papers")
    if (len(catalog), len(curated), len(catalog) + len(curated)) != (
        manifest["new"], manifest["curated"], manifest["total"]
    ):
        raise ValueError("Catalog record counts differ from its manifest")
    parent_sha = manifest["catalog_sha256"]
    expansion_path = RESEARCH / "mvp_catalog_expansion.json"
    expansion_manifest = RESEARCH / "mvp_catalog_expansion_manifest.json"
    if expansion_path.exists() or expansion_manifest.exists():
        receipt = read("mvp_catalog_expansion_manifest")
        expansion = expansion_path.read_bytes()
        if (receipt["previous_total"], receipt["previous_catalog_sha256"]) != (
            manifest["total"], manifest["catalog_sha256"]
        ) or hashlib.sha256(expansion).hexdigest() != receipt["catalog_sha256"]:
            raise ValueError("Expansion checksum or parent snapshot differs from the manifest")
        additions = [json.loads(line) for line in expansion.splitlines()]
        if len(additions) != receipt["new"] or len(additions) + manifest["total"] != receipt["total"]:
            raise ValueError("Expansion record counts differ from its manifest")
        catalog.extend(additions)
        parent_sha = receipt["catalog_sha256"]
    manifests = sorted(RESEARCH.glob("geometric_catalog_*.json"), key=lambda path: int(path.stem.rsplit("_", 1)[1]))
    all_payloads = {p.stem for p in RESEARCH.glob("geometric_catalog_*.jsonl")}
    if all_payloads != {p.stem for p in manifests}:
        raise ValueError("Every geometric catalog requires both a manifest and payload")
    for round_number, path in enumerate(manifests, start=1):
        raw_receipt = path.read_bytes()
        receipt = json.loads(raw_receipt)
        round_record = read(f"catalog_round_{round_number}")
        evaluation_name = Path(round_record["evaluation"])
        if evaluation_name.name != str(evaluation_name) or (
            round_record["round"], round_record["growth_manifest"], round_record["growth_manifest_sha256"]
        ) != (round_number, path.name, hashlib.sha256(raw_receipt).hexdigest()):
            raise ValueError(f"Unregistered or changed evaluation round: {path.name}")
        evaluation = (RESEARCH / evaluation_name).read_bytes()
        if hashlib.sha256(evaluation).hexdigest() != round_record["evaluation_sha256"]:
            raise ValueError(f"Evaluation receipt differs for round {round_number}")
        payload = path.with_suffix(".jsonl").read_bytes()
        prior_total = len(catalog) + len(curated)
        numerator, denominator = receipt["growth"]
        if (numerator, denominator) not in {(5, 4), (2, 1)}:
            raise ValueError(f"Unsupported catalog growth factor: {path.name}")
        target = (numerator * prior_total + denominator - 1) // denominator
        additions = [json.loads(line) for line in payload.splitlines()]
        if (receipt["round"], receipt["previous_total"], receipt["total"],
            receipt["new"], receipt["previous_catalog_sha256"], receipt["catalog_sha256"]) != (
            round_number, prior_total, target, target - prior_total, parent_sha,
            hashlib.sha256(payload).hexdigest()
        ) or len(additions) != receipt["new"]:
            raise ValueError(f"Geometric catalog does not match its parent or manifest: {path.name}")
        parent_sha = receipt["catalog_sha256"]
        catalog.extend(additions)
    seen = tuple(set() for _ in range(3))
    for paper in [*curated, *catalog]:
        for values, key in zip(seen, identifiers(paper)):
            if key and key in values:
                raise ValueError(f"Duplicate catalog identity: {key}")
            if key:
                values.add(key)
    return [
        {key: value for key, value in paper.items() if key != "url"}
        if paper.get("url") == f"https://pubmed.ncbi.nlm.nih.gov/{paper['id']}/" else paper
        for paper in catalog
    ]


def load_public_catalog(curated):
    seen = tuple(set(keys) for keys in zip(*(identifiers(paper) for paper in curated)))
    curated_by_pmid = {paper["id"]: paper for paper in curated}
    catalog = []
    with gzip.open(RESEARCH / "fulltext_corpus_10000.jsonl.gz", "rt", encoding="utf-8") as rows:
        for line in rows:
            row = json.loads(line)
            paper = {"id": row["pmid"] or row["pmcid"], "doi": row["doi"], "title": row["title"],
                     "pmcid": row["pmcid"], "field": "Human genomics", "journal": "PubMed Central",
                     "url": f"https://pmc.ncbi.nlm.nih.gov/articles/{row['pmcid']}/"}
            if row["pmid"] in curated_by_pmid:
                curated_by_pmid[row["pmid"]]["pmcid"] = row["pmcid"]
            keys = identifiers(paper)
            if any(key and key in values for values, key in zip(seen, keys)):
                continue
            for values, key in zip(seen, keys):
                if key:
                    values.add(key)
            catalog.append(paper)
    return catalog


def load_related():
    packets = {p["packet_id"]: p for p in read("graph_supplement_packets")}
    rows = {p["id"]: p for p in read("graph_supplement_tasks")}
    examples = []
    for record in read("graph_supplement_key")["records"]:
        if record["arm"] != "graph_extra":
            continue
        packet = packets[record["packet_id"]]
        if record["ordered_pmids"] != [s["pmid"] for s in packet["sources"]]:
            raise ValueError("graph packet citations differ from the recorded key")
        references = record["sources_selected_by_graph"]
        if references:
            examples.append({
                "id": record["question_id"], "question": rows[record["question_id"]]["question"],
                "destination": references,
            })
    return examples


def load_expanded_context():
    path = RESEARCH / "contextual_graph_500.json"
    if path.exists():
        raw = path.read_bytes()
        receipt = read("contextual_neighbors_500")
        if hashlib.sha256(raw).hexdigest() != receipt["graph_sha256"]:
            raise ValueError("Expanded contextual graph differs from its receipt")
        return bind_reviews(json.loads(raw), [])
    if (RESEARCH / "contextual_graph_250.json").exists():
        return bind_reviews(read("contextual_graph_250"), [])
    return None


# Inputs each build reads beyond the benchmark receipts. The full build also needs working-archive
# files that the public checkout does not redistribute (see ARCHIVE.md).
PUBLIC_INPUTS = ("fulltext_corpus_10000.jsonl.gz", "contextual_graph.json", "contextual_edge_review_examples.json")
WORKING_INPUTS = ("mvp_open_catalog.json", "graph_supplement_packets.json", "graph_supplement_tasks.json",
                  "graph_supplement_key.json")


def missing_inputs(public=False):
    needed = PUBLIC_INPUTS if public else (*PUBLIC_INPUTS[1:], *WORKING_INPUTS)
    return [name for name in needed if not (RESEARCH / name).is_file()]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--public", action="store_true", help="Build from the public repository artifacts")
    cli.add_argument("--output", type=Path, default=MVP / "biomed-mvp.html")
    args = cli.parse_args()
    missing = missing_inputs(args.public)
    if missing:
        sys.exit(
            "The demonstrator build is missing these inputs:\n  "
            + "\n  ".join(f"research/{name}" for name in missing)
            + ("" if args.public else
               "\nThe full build needs working-archive files; run `python3 mvp/build.py --public` instead,"
               " or see 'Access to working materials' in ARCHIVE.md.")
        )
    try:
        upstream.require()
    except upstream.UpstreamMissing as missing_upstream:
        sys.exit(f"The graph expander needs the pinned Cross Engine import. {missing_upstream}")
    cases, papers = load_cases(), load_papers()
    catalog = load_public_catalog(papers) if args.public else load_catalog()
    data = json.dumps({"cases": cases, "papers": papers + catalog, "curatedCount": len(papers),
                       "related": [] if args.public else load_related(),
                       "context": bind_reviews(read("contextual_graph"), read("contextual_edge_review_examples")["checks"]),
                       "expandedContext": load_expanded_context(),
                       "expander": build_graph(cases, papers)},
                      ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    html = (MVP / "index.html").read_text()
    for name, content in (("CSS", (MVP / "app.css").read_text()), ("DATA", data),
                          ("EXPANDER", (MVP / "expander.js").read_text()),
                          ("JS", (MVP / "app.js").read_text()),
                          ("CONTEXT", (MVP / "context.js").read_text())):
        html = html.replace(f"<!-- {name} -->", content, 1)
    args.output.write_text(html)


if __name__ == "__main__":
    main()
