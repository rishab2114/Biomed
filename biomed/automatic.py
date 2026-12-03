"""Extract recurring terms from PubMed text and compare upstream graph rankers."""

import re
import sys
import time
import xml.etree.ElementTree as ET
from collections import Counter
from itertools import combinations
from urllib.parse import urlencode
from urllib.request import urlopen

from .engine import ROOT

PUBMED_FETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
MAX_TERMS_PER_PAPER = 24
FIELDS = ("chemistry", "discovery", "genomics")
BOILERPLATE = {
    "abstract", "approach", "article", "background", "based", "conclusions", "demonstrate",
    "described", "different", "findings", "including", "investigate", "methods", "objective",
    "paper", "present", "propose", "reported", "results", "studies", "study", "used", "using",
}


def _read_pubmed(data, *, abstract_only=False):
    documents = {}
    try:
        articles = ET.fromstring(data).findall("PubmedArticle")
    except ET.ParseError as error:
        raise ValueError(f"Invalid PubMed XML: {error}") from error
    for record in articles:
        medline = record.find("MedlineCitation")
        identifier = medline.findtext("PMID")
        article = medline.find("Article")
        title = "".join(article.find("ArticleTitle").itertext())
        abstract = " ".join("".join(part.itertext()) for part in article.findall("Abstract/AbstractText"))
        if abstract.strip():
            documents[identifier] = abstract if abstract_only else f"{title} {abstract}"
    return documents


def _documents(identifiers, xml_paths):
    documents = {}
    if xml_paths:
        for path in xml_paths:
            documents.update(_read_pubmed(path.read_bytes()))
    else:
        if not all(re.fullmatch(r"[0-9]+", pmid) for pmid in identifiers):
            raise ValueError("Automatic retrieval requires numeric PubMed IDs.")
        for offset in range(0, len(identifiers), 40):
            if offset:
                time.sleep(0.4)
            request = urlencode({"db": "pubmed", "retmode": "xml", "id": ",".join(identifiers[offset:offset + 40])})
            with urlopen(f"{PUBMED_FETCH}?{request}", timeout=35) as response:
                documents.update(_read_pubmed(response.read()))
    return documents


def _terms(rows, texts):
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2), min_df=2, max_df=0.65,
        token_pattern=r"(?u)\b[a-z][a-z0-9]+\b", stop_words=sorted(ENGLISH_STOP_WORDS | BOILERPLATE),
    )
    matrix = vectorizer.fit_transform(texts)
    terms = vectorizer.get_feature_names_out()
    documents = []
    for index, paper in enumerate(rows):
        weights = matrix.getrow(index)
        ranked = sorted(zip(weights.indices, weights.data), key=lambda value: (-value[1], terms[value[0]]))
        documents.append({
            "id": paper["id"], "field": paper.get("scope", "genomics"), "year": paper["year"],
            "concepts": sorted(terms[term] for term, _ in ranked[:MAX_TERMS_PER_PAPER]),
        })
    return documents


def _paper_view(paper):
    return {"pmid": paper["id"], "title": paper["title"], "url": paper["url"],
            "scope": paper.get("scope", "genomics")}


def discover(papers, xml_paths=None, top=10, minimum_edge_papers=1, all_field_pairs=False):
    """Use source text and broad corpus membership, ignoring human concept tags and summaries."""
    if not papers:
        raise ValueError("No papers are available at this cutoff.")
    # Import original library functions from the two pinned repository copies.
    sys.path[:0] = [str(ROOT / "upstream" / name / "src") for name in ("cross-engine", "graph")]
    from discovery.graph import ConceptGraph
    from gffs.graph import build_graph

    texts = _documents([paper["id"] for paper in papers], xml_paths)
    usable = [paper for paper in papers if paper["id"] in texts]
    scopes = Counter(paper.get("scope", "genomics") for paper in usable)
    field_pairs = list(combinations(FIELDS, 2)) if all_field_pairs else [("chemistry", "genomics")]
    required_fields = sorted({field for pair in field_pairs for field in pair})
    if any(scopes[field] < 2 for field in required_fields):
        raise ValueError(f"Need at least two papers with source abstracts per field: {', '.join(required_fields)}.")
    by_id = {paper["id"]: paper for paper in usable}
    documents = _terms(usable, [texts[paper["id"]] for paper in usable])
    cross_engine_graph = ConceptGraph(documents, max_doc_share=0.65, min_doc_freq=2)
    graph = build_graph({paper["id"]: frozenset(paper["concepts"]) & cross_engine_graph.vocab
                         for paper in documents})
    for left, right, count in list(graph.edges.data("weight")):
        if count < minimum_edge_papers:
            graph.remove_edge(left, right)
            del cross_engine_graph.adj[left][right]
            del cross_engine_graph.adj[right][left]
    vocabularies = {field: [term for term in sorted(cross_engine_graph.vocab)
                            if cross_engine_graph.field_counts[term][field] == cross_engine_graph.df[term]]
                    for field in required_fields}
    output = {
        "papers_with_abstracts": dict(sorted(scopes.items())),
        "minimum_edge_papers": minimum_edge_papers,
        "missing_abstracts": [paper["id"] for paper in papers if paper["id"] not in texts],
        "automatic_terms": len(cross_engine_graph.vocab),
    }
    results = {f"{left}-{right}": _rank_fields(cross_engine_graph, graph, by_id, left, right,
                                             vocabularies[left], vocabularies[right], top)
               for left, right in field_pairs}
    if all_field_pairs:
        return {**output, "field_pairs": results}
    original = results["chemistry-genomics"]
    if not original["eligible_pairs"]:
        raise ValueError("The source text did not supply any eligible cross-field pairs.")
    return {**output, **original}


def _rank_fields(cross_engine_graph, graph, by_id, left, right, left_terms, right_terms, top):
    from gffs.baselines import frequency_scores
    from gffs.features import pair_features

    pairs = [(a, b) for a in left_terms for b in right_terms if cross_engine_graph.is_novel_pair(a, b)]
    if not pairs:
        return {"eligible_pairs": 0, "pairs_with_cross_engine_path": 0, "pairs_with_graph_shared_neighbours": 0,
                "top_pairs": {"cross_engine_paths": [], "graph_shared_neighbours": [], "popularity": []}}

    graph_pairs = [tuple(sorted(pair)) for pair in pairs]
    graph_scores = pair_features(graph, graph_pairs)["resource_allocation"].to_list()
    popularity = frequency_scores(graph, graph_pairs).tolist()
    paths = {pair: cross_engine_graph.path_score(*pair) for pair in pairs}
    methods = {
        "cross_engine_paths": [paths[pair][0] for pair in pairs],
        "graph_shared_neighbours": graph_scores,
        "popularity": popularity,
    }
    results = {}
    for method, scores in methods.items():
        ranked = sorted(zip(pairs, scores), key=lambda item: (-round(item[1], 12), item[0]))
        results[method] = []
        for (source, target), score in [item for item in ranked if item[1] > 0][:top]:
            evidence_paths = []
            if method == "graph_shared_neighbours":
                neighbours = graph[source].keys() & graph[target].keys()
                bridges = sorted(neighbours, key=lambda term: (graph.degree(term), term))[:3]
                selected_paths = [(source, bridge, target) for bridge in bridges]
            else:
                selected_paths = paths[source, target][1]
            for path in selected_paths:
                evidence_paths.append([
                    {"terms": [a, b], "papers": [_paper_view(by_id[pmid]) for pmid in
                     sorted(cross_engine_graph.edge_papers[cross_engine_graph.key(a, b)])[:3]],
                     "support_paper_count": len(cross_engine_graph.edge_papers[cross_engine_graph.key(a, b)])}
                    for a, b in zip(path, path[1:])
                ])
            results[method].append({
                f"{left}_term": source, f"{right}_term": target, "score": round(score, 12),
                "paths": evidence_paths,
            })
    return {
        "eligible_pairs": len(pairs),
        "pairs_with_cross_engine_path": sum(score > 0 for score in methods["cross_engine_paths"]),
        "pairs_with_graph_shared_neighbours": sum(score > 0 for score in graph_scores),
        "top_pairs": results,
    }
