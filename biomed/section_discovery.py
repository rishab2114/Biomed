"""Compare source passages for questions about public human benchmark scoring."""

from collections import defaultdict
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product
import re
from urllib.parse import quote
from xml.etree import ElementTree as ET


SECTIONS = {
    "materials": "methods", "methods": "methods", "materials and methods": "methods",
    "methodology": "methods", "experimental procedures": "methods", "star methods": "methods",
    "results": "results", "findings": "results", "results and discussion": "results",
    "discussion": "discussion", "conclusions": "discussion", "limitations": "discussion",
}
DIMENSIONS = {
    "scorer": re.compile(r"\b(?:scorers?|vcfdist|vcfeval|hap\.py|matching rules?)\b", re.I),
    "region": re.compile(r"\b(?:stratif\w*|mappability|repetitive regions?|difficult regions?)\b", re.I),
    "metric": re.compile(r"\b(?:recall|precision|false negatives?|F1)\b", re.I),
}
LIMITATION = re.compile(
    r"\b(?:however|limitations?|limited|cannot|could not|does not|did not|do not|"
    r"underestimat\w*|overestimat\w*|substantial differences|discrepanc\w*)\b", re.I,
)
PARAGRAPH_BLOCKS = {"fig", "table-wrap", "boxed-text", "supplementary-material", "list"}
MEASUREMENT_QUESTIONS = {
    "scorer": "How much does the reported recall difference change when only the scorer changes?",
    "region": "How much does the recall difference vary across shared benchmark region strata?",
    "metric": "How do the matched and total truth counts contribute to the reported recall difference?",
}


@dataclass(frozen=True)
class Passage:
    paper_id: str
    paper_title: str
    source_url: str
    xml_sha256: str
    section: str
    section_path: tuple[str, ...]
    locator: str
    text: str


def _text(element):
    return " ".join("".join(element.itertext()).split()) if element is not None else ""


def _inline_text(element):
    parts = [element.text or ""]
    for child in element:
        if child.tag not in PARAGRAPH_BLOCKS:
            parts.append(_inline_text(child))
        parts.append(child.tail or "")
    return "".join(parts)


def _read_article(path):
    raw = path.read_bytes()
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as error:
        raise ValueError(f"{path.name}: invalid JATS XML: {error}") from error
    for element in root.iter():
        element.tag = element.tag.rsplit("}", 1)[-1]
    articles = [root] if root.tag == "article" else root.findall("article")
    if len(articles) != 1:
        raise ValueError(f"{path.name}: expected one JATS article")
    article, = articles
    metadata = article.find("front/article-meta")
    body = article.find("body")
    if metadata is None or body is None:
        raise ValueError(f"{path.name}: JATS article metadata and full-text body are required")
    ids = {element.get("pub-id-type"): _text(element) for element in metadata.findall("article-id")}
    pmc = ids.get("pmc") or ids.get("pmcid") or ""
    pmc = pmc.upper().removeprefix("PMC")
    title = _text(metadata.find("title-group/article-title"))
    if not re.fullmatch(r"[0-9]+", pmc) or not title:
        raise ValueError(f"{path.name}: PMC identifier and article title are required")
    abstract = " ".join(_text(element) for element in metadata.findall("abstract"))
    return f"PMC{pmc}", title, sha256(raw).hexdigest(), body, abstract


def _paragraphs(section, locator, inherited=None, headings=(), anchor=None):
    title = _text(section.find("title"))
    kind = SECTIONS.get(section.get("sec-type", "").casefold().replace("-", " "))
    kind = kind or SECTIONS.get(title.casefold()) or inherited
    headings = (*headings, title) if title else headings
    anchor = section.get("id") or anchor
    for index, child in enumerate(section, start=1):
        child_locator = f"{locator}/{child.tag}[{index}]"
        if child.tag == "sec":
            yield from _paragraphs(child, child_locator, kind, headings, anchor)
        elif child.tag == "p" and kind:
            yield child, kind, headings, child_locator, child.get("id") or anchor


def load_passages(paths, paper_context=None):
    papers, passages = set(), []
    for path in paths:
        paper, title, digest, body, abstract = _read_article(path)
        if paper in papers:
            raise ValueError(f"Duplicate full-text article: {paper}")
        papers.add(paper)
        if paper_context is not None:
            paper_context[paper] = f"{title}. {abstract}" if abstract else title
        for paragraph, kind, headings, locator, anchor in _paragraphs(body, "body"):
            # Split on common sentence boundaries. Keep the ordinal relative to the paragraph.
            sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", " ".join(_inline_text(paragraph).split()))
            for number, sentence in enumerate(sentences, start=1):
                if 8 <= len(sentence.split()) <= 160:
                    url = f"https://pmc.ncbi.nlm.nih.gov/articles/{paper}/"
                    if anchor:
                        url += "#" + quote(anchor, safe="")
                    passages.append(Passage(paper, title, url, digest, kind, headings,
                                             f"{locator} sentence {number}", sentence))
    return sorted(papers), passages


def _score(left, right, embeddings, relevance):
    similarity = float(embeddings[left] @ embeddings[right])
    return 0.5 * similarity + 0.25 * (relevance[left] + relevance[right])


def _passage_node(passage):
    return {**asdict(passage), "node_id": f"passage:{passage.paper_id}:{passage.locator}",
            "section_node_id": f"section:{passage.paper_id}:{passage.locator.rsplit('/p[', 1)[0]}",
            "paper_node_id": f"paper:{passage.paper_id}"}


def graph_from_comparison(result):
    """Build an explicit two-layer graph from the traversed evidence and paper routes."""
    nodes, edges = {}, {}

    def edge(start, end, relation, **details):
        edges[start, end, relation] = {"from": start, "to": end, "edge": relation, **details}

    def passage_node(passage):
        paper, section, node = (passage[key] for key in ("paper_node_id", "section_node_id", "node_id"))
        nodes[paper] = {"type": "paper", "title": passage["paper_title"], "paper_id": passage["paper_id"]}
        nodes[section] = {"type": "section", "role": passage["section"], "headings": passage["section_path"]}
        nodes[node] = {"type": "passage", **passage}
        edge(paper, section, "has_section")
        edge(section, node, "contains_passage")
        return node

    def follow(start, item, target):
        edge(start, target, item["edge"], score=item["score"])
        if route := item["via_paper"]:
            # Multiple passages can traverse the same paper pair with different scores.
            prior = edges.get((route["from"], route["to"], route["edge"]))
            if not prior or route["score"] > prior["score"]:
                edge(route["from"], route["to"], route["edge"], score=route["score"],
                     paper_similarity=route["paper_similarity"],
                     passage_to_paper_similarity=route["passage_to_paper_similarity"])

    for candidate in result["candidates"]:
        start = passage_node(candidate["method"])
        limitation = passage_node(candidate["possible_limitation"])
        follow(start, candidate, limitation)
        for path in candidate["expansion"]:
            previous = limitation
            for hop in path["hops"]:
                destination = passage_node(hop["target"])
                follow(previous, hop, destination)
                previous = destination
    return {"question": result["question"], "nodes": nodes, "edges": list(edges.values())}


def _outer_routes(source_vector, source_paper, remaining, paper_embeddings, query, width, *, from_passage):
    scores = []
    for paper in remaining:
        paper_vector = paper_embeddings[paper]
        paper_similarity = float(paper_embeddings[source_paper] @ paper_vector)
        source_similarity = float(source_vector @ paper_vector)
        question_relevance = float(query @ paper_vector)
        score = 0.4 * paper_similarity + 0.4 * source_similarity + 0.2 * question_relevance
        scores.append((score, paper, paper_similarity, source_similarity))
    return {paper: {"edge": "semantic_paper_route", "from": f"paper:{source_paper}", "to": f"paper:{paper}",
                    "paper_similarity": round(paper_similarity, 6),
                    "passage_to_paper_similarity": round(source_similarity, 6) if from_passage else None,
                    "score": round(score, 6)}
            for score, paper, paper_similarity, source_similarity in sorted(scores, key=lambda row: (-row[0], row[1]))[:width]}


def _expansion_paths(start, visited, pool, passages, embeddings, relevance, hops, *,
                     paper_embeddings, query, route_width):
    # Carry the current endpoint and extend from it, while keeping the original query in every score.
    by_paper = defaultdict(list)
    for right in pool:
        by_paper[passages[right].paper_id].append(right)
    frontier = [(0.0, (), visited)]
    results = []
    for _ in range(hops):
        extended = []
        for total, trail, used in frontier:
            left = trail[-1][1] if trail else start
            scores = []
            remaining = by_paper.keys() - used
            routes = (_outer_routes(embeddings[left], passages[left].paper_id, remaining, paper_embeddings,
                                    query, route_width, from_passage=True) if route_width else {})
            for paper in routes if route_width else sorted(remaining):
                for right in by_paper[paper]:
                    local_similarity = float(embeddings[left] @ embeddings[right])
                    if local_similarity >= 0.55:
                        score = 0.5 * local_similarity + 0.25 * (relevance[left] + relevance[right])
                        scores.append((score, right, local_similarity))
            scores.sort(key=lambda item: (-item[0], item[1]))
            seen = set()
            for score, right, similarity in scores:
                paper = passages[right].paper_id
                if paper in seen:
                    continue
                seen.add(paper)
                extended.append((total + score, (*trail, (score, right, similarity, routes.get(paper))), used | {paper}))
                if len(seen) == 3:
                    break
        frontier = sorted(extended, key=lambda item: (-item[0], tuple(hop[1] for hop in item[1])))[:3]
        results.extend(frontier)
        if not frontier:
            break
    return [{"hops": [
        {"edge": _candidate_role(passages[right]), "score": round(score, 6),
         "local_similarity": round(similarity, 6), "question_relevance": round(relevance[right], 6),
         "matched_dimensions": [name for name, pattern in DIMENSIONS.items() if pattern.search(passages[right].text)],
         "target": _passage_node(passages[right]), "via_paper": route}
        for score, right, similarity, route in trail
    ]} for _, trail, _ in results]


def _candidate_role(passage):
    if passage.section == "methods":
        return "candidate_related_method"
    if LIMITATION.search(passage.text):
        return "candidate_related_limitation"
    return "candidate_related_finding_or_context"


@dataclass(frozen=True)
class SectionCorpus:
    papers: list[str]
    seed_passages: list[Passage]
    expansion_papers: list[str]
    expansion_passages: list[Passage]
    paper_context: dict[str, str]


def prepare_sections(paths, expansion_paths=()):
    paper_context = {}
    papers, passages = load_passages(paths, paper_context)
    expansion_papers, extra_passages = load_passages(expansion_paths, paper_context)
    if set(papers) & set(expansion_papers):
        raise ValueError("Seed and expansion pools must contain different articles")
    return SectionCorpus(papers, passages, expansion_papers, extra_passages, paper_context)


def compare_sections(paths, question, dimension, encoder, *, top=5, expansion_paths=(), hops=2, hypothetical="",
                     route_width=0):
    """Rank cross-paper Methods × Results/Discussion passage pairs for manual review."""
    corpus = prepare_sections(paths, expansion_paths)
    return compare_in_corpus(corpus, question, dimension, encoder, top=top, hops=hops, hypothetical=hypothetical,
                             route_width=route_width)


def compare_in_corpus(corpus, question, dimension, encoder, *, top=5, hops=2, hypothetical="", route_width=0):
    if len(corpus.papers) < 2 or not question.strip() or top < 1 or not 1 <= hops <= 4 or route_width < 0:
        raise ValueError("Use at least two full-text papers, a benchmark question, a positive limit, and 1–4 hops")
    pattern = DIMENSIONS[dimension]
    methods, limitations = defaultdict(list), defaultdict(list)
    for index, passage in enumerate(corpus.seed_passages):
        if not pattern.search(passage.text):
            continue
        if passage.section == "methods":
            methods[passage.paper_id].append(index)
        elif LIMITATION.search(passage.text):
            limitations[passage.paper_id].append(index)
    passages = corpus.seed_passages + corpus.expansion_passages
    pool = range(len(corpus.seed_passages), len(passages))

    candidates, embeddings, relevance, paper_embeddings, query = [], {}, {}, {}, None
    hypothetical = hypothetical.strip()
    if methods and limitations:
        offsets = sorted({i for groups in (methods, limitations) for group in groups.values() for i in group} | set(pool))
        queries = [question, hypothetical] if hypothetical else [question]
        inputs = [f"{' / '.join(passages[i].section_path)}. {passages[i].text}" for i in offsets]
        documents = sorted(corpus.paper_context) if route_width else []
        vectors = encoder.encode([*queries, *inputs, *(corpus.paper_context[paper] for paper in documents)])
        query = vectors[0]
        if hypothetical:
            query = 0.75 * query + 0.25 * vectors[1]
        embeddings = dict(zip(offsets, vectors[len(queries):len(queries) + len(offsets)], strict=True))
        paper_embeddings = dict(zip(documents, vectors[len(queries) + len(offsets):], strict=True))
        relevance = {i: float(query @ vector) for i, vector in embeddings.items()}
        for method_paper, left in methods.items():
            targets = limitations.keys() - {method_paper}
            routes = (_outer_routes(paper_embeddings[method_paper], method_paper, targets, paper_embeddings,
                                    query, route_width, from_passage=False) if route_width else {})
            left = sorted(left, key=lambda i: (-relevance[i], i))[:8]
            for limitation_paper in routes if route_width else sorted(targets):
                right = sorted(limitations[limitation_paper], key=lambda i: (-relevance[i], i))[:8]
                scored = [(_score(i, j, embeddings, relevance), i, j) for i, j in product(left, right)]
                score, i, j = min(scored, key=lambda match: (-match[0], match[1], match[2]))
                candidates.append((score, i, j, routes.get(limitation_paper)))

    return {
        "question": question,
        "dimension": dimension,
        "papers": corpus.papers,
        "expansion_papers": corpus.expansion_papers,
        "retrieval_mode": "question_plus_hypothetical" if hypothetical else "question_only",
        "outer_route_width": route_width,
        "section_passages": len(passages),
        "status": "unreviewed_passage_pairs",
        "candidates": [
            {"edge": "candidate_method_for_limitation", "score": round(score, 6), "via_paper": route,
             "method": _passage_node(passages[i]), "possible_limitation": _passage_node(passages[j]),
             "benchmark_question_to_review": MEASUREMENT_QUESTIONS[dimension],
             "expansion": _expansion_paths(j, {passages[i].paper_id, passages[j].paper_id},
                                           pool, passages, embeddings, relevance, hops,
                                           paper_embeddings=paper_embeddings, query=query, route_width=route_width)}
            for score, i, j, route in sorted(candidates, key=lambda match: (-match[0], match[1], match[2]))[:top]
        ],
    }
