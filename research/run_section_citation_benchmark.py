"""Recover known cited sources from masked human-genomics literature contexts."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

import numpy as np

from biomed.section_discovery import PARAGRAPH_BLOCKS, _paragraphs, _outer_routes, _text, load_passages
from research.evaluate_open_verifier import make_index
from research.run_contextual_graph import Encoder, MODEL, QUERY_PREFIX


SENTENCES = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")
WORDS = re.compile(r"[a-z0-9]+")
MARK = re.compile(r"⟦([^⟧]*)⟧")
REFERENCE_TYPES = {"doi", "pmid", "pmc", "pmcid"}
BUDGET, SEEDS, ROUTES, PER_SECTION = 20, 4, 4, 16


@dataclass(frozen=True)
class Article:
    pmc: str
    title: str
    aliases: frozenset
    body: ET.Element
    references: dict


def aliases(elements):
    ids = set()
    for element in elements:
        kind = element.get("pub-id-type", "").casefold()
        value = _text(element).casefold()
        if kind in REFERENCE_TYPES and value:
            if kind in {"pmc", "pmcid"}:
                kind, value = "pmc", value.removeprefix("pmc")
            ids.add((kind, value))
    return frozenset(ids)


def read_article(path):
    raw = path.read_bytes()
    root = ET.fromstring(raw)
    for node in root.iter():
        node.tag = node.tag.rsplit("}", 1)[-1]
    article = root if root.tag == "article" else root.find("article")
    if article is None:
        raise ValueError(f"No article in {path.name}")
    metadata = article.find("front/article-meta")
    body = article.find("body")
    ids = aliases(metadata.findall("article-id")) if metadata is not None else frozenset()
    if body is None or ("pmc", path.stem.removeprefix("PMC")) not in ids:
        raise ValueError(f"Body or identity missing from {path.name}")
    refs = {}
    for ref in article.findall("./back//ref"):
        if ref.get("id"):
            refs[ref.get("id")] = (aliases(ref.iter("pub-id")), {_text(n).casefold() for n in ref.iter("surname")})
    title = _text(metadata.find("title-group/article-title"))
    return Article(path.stem, title, ids, body, refs), sha256(raw).hexdigest()


def marked_text(element):
    parts = [element.text or ""]
    for child in element:
        if child.tag == "xref" and child.get("ref-type") == "bibr":
            parts.append(f" ⟦{child.get('rid', '')}⟧")
        elif child.tag not in PARAGRAPH_BLOCKS:
            parts.append(marked_text(child))
        parts.append(child.tail or "")
    return "".join(parts)


def citation_queries(articles, passages=()):
    ownership = defaultdict(set)
    for article in articles:
        for alias in article.aliases:
            ownership[alias].add(article.pmc)
    titles = {article.pmc: " ".join(WORDS.findall(article.title.casefold())) for article in articles}
    searchable_text = defaultdict(set)
    for passage in passages:
        searchable_text[" ".join(WORDS.findall(passage.text.casefold()))].add(passage.paper_id)
    seen_pairs, seen_text = set(), set()
    for article in articles:
        for paragraph, section, _, locator, _ in _paragraphs(article.body, "body", inherited="background"):
            marked = " ".join(marked_text(paragraph).split())
            for ordinal, sentence in enumerate(SENTENCES.split(marked), 1):
                refs = {key for group in MARK.findall(sentence) for key in group.split()}
                if len(refs) != 1:
                    continue
                ids, surnames = article.references.get(next(iter(refs)), ((), ()))
                owners = set().union(*(ownership[alias] for alias in ids))
                if len(owners) != 1 or article.pmc in owners:
                    continue
                gold, = owners
                query = " ".join(MARK.sub("", sentence).split())
                terms = WORDS.findall(query.casefold())
                normalized = " ".join(terms)
                pair = (article.pmc, gold)
                if (not 12 <= len(terms) <= 95 or pair in seen_pairs or normalized in seen_text
                        or searchable_text[normalized] - {article.pmc}
                        or gold.casefold() in normalized or re.search(r"(?:10\.\d{4,}/|pmid\s*:?\s*\d)", query, re.I)
                        or (titles[gold] and titles[gold] in normalized)
                        or any(name in terms for name in surnames if len(name) > 2)):
                    continue
                seen_pairs.add(pair)
                seen_text.add(normalized)
                yield {"source": article.pmc, "gold": gold, "section": section,
                       "locator": f"{locator} sentence {ordinal}", "query": query}


def sample_passages(passages):
    buckets = defaultdict(list)
    for passage in passages:
        buckets[passage.paper_id, passage.section].append(passage)
    return [options[index * len(options) // count] for options in buckets.values()
            if (count := min(PER_SECTION, len(options))) for index in range(count)]


def ranking(values, allowed):
    return sorted(allowed, key=lambda paper: (-float(values[paper]), paper))


def route_pools(query, dense_order, paper_vectors, passage_vectors, by_paper, passage_scores, rng):
    anchors = dense_order[:SEEDS]
    real, placebo = list(anchors), list(anchors)
    allowed = set(dense_order)

    def extend(paper, visited, width):
        best = max(by_paper[paper], key=lambda position: (passage_scores[position], -position))
        return list(_outer_routes(passage_vectors[best], paper, allowed - set(visited), paper_vectors,
                                  query, width, from_passage=True))

    staged, next_hops = list(anchors), []
    for paper in anchors:
        real.extend(extend(paper, real, ROUTES))
        first_hops = extend(paper, staged, ROUTES // 2)
        staged.extend(first_hops)
        if first_hops:
            next_hops.append(first_hops[0])
        unused = sorted(allowed - set(placebo))
        count = min(ROUTES, len(unused))
        if count:
            placebo.extend(rng.choice(unused, size=count, replace=False).tolist())
    for paper in next_hops:
        staged.extend(extend(paper, staged, ROUTES // 2))
    return real[:BUDGET], staged[:BUDGET], placebo[:BUDGET]


def scores_from_rank(rank):
    return {"hit@5": int(0 < rank <= 5), "hit@10": int(0 < rank <= 10),
            "hit@20": int(0 < rank <= 20), "mrr@20": 1 / rank if 0 < rank <= 20 else 0}


def evaluate(papers, documents, passages, queries, encoder):
    vectors = encoder.encode([documents[paper] for paper in papers])
    paragraph_vectors = encoder.encode([f"{' / '.join(p.section_path)}. {p.text}" for p in passages])
    question_vectors = encoder.encode([QUERY_PREFIX + row["query"] for row in queries])
    paper_vectors = dict(enumerate(vectors))
    by_paper = defaultdict(list)
    offsets = {paper: index for index, paper in enumerate(papers)}
    for index, passage in enumerate(passages):
        by_paper[offsets[passage.paper_id]].append(index)
    _, cv, bm, *_ = make_index({paper: [documents[paper]] for paper in papers}, min_df=1)
    lexical = (cv.transform([row["query"] for row in queries]) @ bm.T).toarray()
    dense_scores = question_vectors @ vectors.T
    passage_scores = question_vectors @ paragraph_vectors.T
    records = []
    rng = np.random.default_rng(1941)
    for index, (row, query) in enumerate(zip(queries, question_vectors, strict=True)):
        allowed = set(range(len(papers))) - {offsets[row["source"]]}
        dense_order = ranking(dense_scores[index], allowed)
        lexical_order = ranking(lexical[index], allowed)
        passage_max = {paper: max(passage_scores[index, by_paper[paper]]) for paper in allowed}
        blended = {paper: .35 * dense_scores[index, paper] + .65 * passage_max[paper] for paper in allowed}
        baseline_pool = dense_order[:BUDGET]
        graph, two_hops, placebo = route_pools(query, dense_order, paper_vectors, paragraph_vectors, by_paper,
                                               passage_scores[index], rng)
        hybrid = defaultdict(float)
        for weight, order in ((.65, dense_order), (.35, lexical_order)):
            for rank, paper in enumerate(order, 1):
                hybrid[paper] += weight / (60 + rank)
        arms = {"bm25": lexical_order, "abstract_bge": dense_order, "hybrid": ranking(hybrid, allowed),
                "global_passage": ranking(passage_max, allowed),
                "abstract_shortlist_fulltext": ranking(blended, baseline_pool),
                "nested_fulltext": ranking(blended, graph), "nested_two_hop": ranking(blended, two_hops),
                "random_route_fulltext": ranking(blended, placebo)}
        gold = offsets[row["gold"]]
        receipt = {key: val for key, val in row.items() if key != "query"}
        receipt["query_sha256"] = sha256(row["query"].encode()).hexdigest()
        receipt["ranks"], receipt["top20"] = {}, {}
        for arm, order in arms.items():
            top = order[:BUDGET]
            if len(set(top)) != BUDGET or not set(top) <= allowed:
                raise ValueError(f"Invalid comparable shortlist for {arm}")
            receipt["ranks"][arm] = top.index(gold) + 1 if gold in top else 0
            receipt["top20"][arm] = [papers[paper] for paper in top]
        records.append(receipt)
    return records


def aggregate(rows):
    ranks = {arm: [scores_from_rank(row["ranks"][arm]) for row in rows] for arm in rows[0]["ranks"]}
    summary = {arm: {metric: float(np.mean([row[metric] for row in results])) for metric in results[0]}
               for arm, results in ranks.items()}
    groups = defaultdict(list)
    for index, row in enumerate(rows):
        groups[row["source"]].append(index)
    rng = np.random.default_rng(2154)
    clusters = list(groups.values())
    pooled = [np.concatenate([clusters[i] for i in rng.integers(len(clusters), size=len(clusters))]) for _ in range(1000)]
    differences = {}
    for comparison in ("abstract_shortlist_fulltext", "hybrid", "global_passage", "random_route_fulltext", "nested_two_hop"):
        delta = np.array([a["hit@10"] - b["hit@10"] for a, b in zip(ranks["nested_fulltext"], ranks[comparison], strict=True)])
        differences[comparison] = {"delta_hit@10": float(delta.mean()),
                                   "source_cluster_bootstrap_95": np.quantile([delta[idx].mean() for idx in pooled], [.025, .975]).tolist()}
    return summary, differences


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xml-dir", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, help="Require the exact SHA-256-pinned article snapshot.")
    parser.add_argument("--model", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--inspect", action="store_true", help="Build and count eligible records without running the model.")
    args = parser.parse_args()
    sources = sorted(args.xml_dir.glob("PMC*.xml"))
    if args.manifest:
        expected = json.loads(args.manifest.read_text(encoding="utf-8"))["sources"]
        observed = {path.stem: sha256(path.read_bytes()).hexdigest() for path in sources}
        if expected != observed:
            parser.error("The input folder differs from the pinned XML manifest")
    articles, documents, hashes, rejected, passages = [], {}, {}, {}, []
    title_index, identifiers = set(), set()
    for path in sources:
        try:
            article, digest = read_article(path)
            _, content = load_passages([path], documents)
            title = tuple(WORDS.findall(article.title.casefold()))
            if not content:
                raise ValueError("Missing eligible full-text passages")
            if title in title_index or article.aliases & identifiers:
                raise ValueError("Duplicate normalized title or article identifier")
        except (ET.ParseError, ValueError) as error:
            rejected[path.stem] = str(error)
            continue
        articles.append(article)
        hashes[article.pmc] = digest
        title_index.add(title)
        identifiers.update(article.aliases)
        passages.extend(content)
    queries = list(citation_queries(articles, passages))
    report = {"scope": "Public human genome benchmarking and related human sequencing analysis",
              "papers": len(articles), "passages": len(passages), "queries": len(queries),
              "citing_sources": len({row["source"] for row in queries}),
              "distinct_cited_targets": len({row["gold"] for row in queries}),
              "sections": dict(Counter(row["section"] for row in queries)),
              "xml_sha256": hashes, "excluded_downloads": rejected}
    if not args.inspect:
        if len(articles) <= BUDGET or not queries or args.model is None:
            parser.error("Benchmark needs at least 21 papers, eligible citations, and --model")
        sampled = sample_passages(passages)
        results = evaluate([article.pmc for article in articles], documents, sampled, queries, Encoder(args.model))
        metrics, differences = aggregate(results)
        report.update(model=MODEL, model_passages=len(sampled), top_budget=BUDGET, metrics=metrics,
                      nested_vs=differences, rows=results)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: val for key, val in report.items() if key not in {"xml_sha256", "rows", "excluded_downloads"}}, indent=2))


if __name__ == "__main__":
    main()
