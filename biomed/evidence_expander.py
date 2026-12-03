"""Build a typed graph from benchmark receipts and curated literature tags."""

import re

from biomed.engine import concept_graph


REGIONS = {
    "all": "Release-specific regions",
    "shared": "Shared regions",
    "shared-difficult": "Shared hard-to-map regions",
}
METHOD_PAPERS = {
    "30858580": "Small-variant benchmarking guidance",
    "39424793": "Reference genome stratifications",
}
RELEASE_PAPERS = {
    "36452119": "Published v3.3.2 and v4.2.1 comparison",
    "30936564": "GIAB small-variant benchmark background",
}
DRAFT_REPORT = "https://www.biorxiv.org/content/10.64898/2026.09.23.752440v1"
NIST = "https://www.nist.gov/programs-projects/genome-bottle"
REPORTS = {"HG002": "research/HG002_RELEASE_COMPARISON.md",
           "replicated": "research/THREE_SAMPLE_REPLICATION.md"}


def build_graph(cases, papers):
    graph = concept_graph(papers)
    nodes = {}
    edges = []

    def add_node(key, kind, title, note="", url=None):
        nodes[key] = {"type": kind, "title": title, "note": note, "url": url}
        return key

    def connect(start, end, relation, source, url=None):
        if start not in nodes or end not in nodes:
            raise ValueError(f"Cannot connect missing nodes: {start}, {end}")
        edges.append({"from": start, "to": end, "relation": relation, "source": source, "url": url})

    for paper in papers:
        add_node(f"paper:{paper['id']}", "Paper", paper["title"], paper.get("summary", ""), paper["url"])
    for concept, pmids in sorted(graph.concept_papers.items()):
        key = add_node(f"topic:{concept}", "Topic", concept, "Curated topic in the frozen Biomed corpus.")
        for pmid in sorted(pmids):
            paper = f"paper:{pmid}"
            connect(paper, key, "Tagged with topic", f"Biomed paper index · PMID {pmid}", nodes[paper]["url"])

    for case in cases:
        sample_id = case["id"]
        report = REPORTS.get(sample_id, REPORTS["replicated"])
        sample = add_node(f"sample:{sample_id}", "Sample", sample_id, case["family"], NIST)
        query = add_node(f"callset:{sample_id}", "Callset", case["caller"], case["sampleLabel"], case["query"]["url"])
        connect(sample, query, "Has fixed callset", "Deposited DRAGEN query VCF", case["query"]["url"])
        method = add_node(f"method:{sample_id}", "Method", "GRCh38 benchmark comparison", case["policy"])
        connect(query, method, "Evaluated with", report)
        ref = case["reference"]
        reference = add_node(f"reference:{ref['sha256']}", "Reference", "GRCh38 autosomes",
                             f"Pinned reference FASTA SHA-256 {ref['sha256']}", ref["url"])
        connect(method, reference, "Uses reference build", "Pinned scoring FASTA", ref["url"])
        for pmid, note in METHOD_PAPERS.items():
            paper = f"paper:{pmid}"
            connect(method, paper, "Method background", note, nodes[paper]["url"])
        for index, release in enumerate(case["releases"]):
            version = re.sub(r"\s+", "-", release["label"])
            prefix = f"{sample_id}:{version}"
            benchmark = add_node(f"release:{prefix}", "Release", release["label"],
                                 f"{sample_id} GIAB truth callset and assessment BED.", release["truth"]["url"])
            connect(query, benchmark, "Scored against", "Official GIAB benchmark truth VCF", release["truth"]["url"])
            if version == "v5.0q-draft":
                paper = add_node("paper:giab-v5", "Paper", "HG002 assembly-based GIAB benchmark",
                                 "GIAB draft release comparison.", DRAFT_REPORT)
                connect(benchmark, paper, "Release background", "GIAB draft benchmark paper", DRAFT_REPORT)
            else:
                for pmid, note in RELEASE_PAPERS.items():
                    paper = f"paper:{pmid}"
                    connect(benchmark, paper, "Release background", note, nodes[paper]["url"])
            for scope, run in release["scopes"].items():
                mask = add_node(f"mask:{prefix}:{scope}", "Region", REGIONS[scope],
                                f"{run['bp']:,} bases; BED SHA-256 {run['mask_sha256']}")
                connect(benchmark, mask, "Assessed over", "Released BED and documented scope operation",
                        release["bed"]["url"])
                if scope == "shared-difficult":
                    paper = "paper:39424793"
                    connect(mask, paper, "Stratum background", "GIAB region stratification methods",
                            nodes[paper]["url"])
                for variant, result in run["metrics"].items():
                    label = "SNV" if variant == "snp" else "Indel"
                    digest = run["output"][f"{variant}_roc.tsv.gz"]
                    score = add_node(f"score:{prefix}:{scope}:{variant}", "Score",
                                     f"{label} recall {result['recall']:.3%}",
                                     f"Precision {result['precision']:.3%}; truth variants {result['truth_total']:,.0f}. "
                                     f"ROC SHA-256 {digest}.")
                    nodes[score]["audit"] = {"caseId": sample_id, "scope": scope, "variant": variant,
                                             "node": f"score-{index}"}
                    connect(mask, score, "Yielded measured score", report)
    return {"nodes": nodes, "edges": edges}
