"""Count full-text containment and encode one representative per role and paper."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from time import monotonic, sleep

import numpy as np

from biomed.section_discovery import load_passages
from research.run_contextual_graph import Encoder, MODEL_HASHES
from research.run_section_citation_benchmark import WORDS, citation_queries, read_article


ROLES = ("methods", "results", "discussion")
PAPER_TOKENS, PASSAGE_TOKENS, CHUNK = 128, 64, 250


def manifest_rows(path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    keys = [row["pmcid"] for row in rows]
    if not keys or len(keys) != len(set(keys)):
        raise ValueError("Corpus must contain unique article IDs")
    return rows


def frozen_queries(receipt, raw_dir):
    articles, passages = [], []
    for paper, expected in sorted(receipt["xml_sha256"].items()):
        path = raw_dir / f"{paper}.xml"
        article, digest = read_article(path)
        if digest != expected:
            raise ValueError(f"Changed prior citation source {paper}")
        articles.append(article)
        passages.extend(load_passages([path])[1])
    actual = {(q["source"], q["gold"], q["locator"]): q for q in citation_queries(articles, passages)}
    result = []
    for row in receipt["rows"]:
        key = row["source"], row["gold"], row["locator"]
        query = actual[key]
        if sha256(query["query"].encode()).hexdigest() != row["query_sha256"]:
            raise ValueError(f"Query text changed for {key}")
        result.append(query)
    return result


def article_file(folder, entry, timeout=600):
    path = folder / f"{entry['pmcid']}.xml"
    stop = monotonic() + timeout
    while True:
        if path.exists() and sha256(path.read_bytes()).hexdigest() == entry["xml_sha256"]:
            return path
        if monotonic() >= stop:
            raise ValueError(f"Missing or changed XML for {entry['pmcid']}")
        sleep(1)


def normalized(text):
    return " ".join(WORDS.findall(text.casefold()))


def extract_article(path, pmc, queries):
    documents = {}
    ids, passages = load_passages([path], documents)
    if ids != [pmc] or not passages:
        raise ValueError(f"Missing eligible full text for {pmc}")
    sections = defaultdict(set)
    by_role = defaultdict(list)
    matches = set()
    for passage in passages:
        sections[passage.section].add(passage.locator.rsplit("/p[", 1)[0])
        by_role[passage.section].append(passage)
        if queries and (key := queries.get(normalized(passage.text))):
            matches.update(key)
    if queries:
        doc = f" {normalized(documents[pmc])} "
        for query, offsets in queries.items():
            if f" {query} " in doc:
                matches.update(offsets)
    reps = []
    for role in ROLES:
        if options := by_role.get(role):
            suitable = [p for p in options if 12 <= len(p.text.split()) <= 45] or options
            passage = suitable[len(suitable) // 2]
            reps.append({"role": role, "locator": passage.locator, "sha256": sha256(passage.text.encode()).hexdigest(),
                         "text": f"{' / '.join(passage.section_path)}. {passage.text}"})
    return {"id": pmc, "document": documents[pmc],
            "sections": {role: len(items) for role, items in sections.items()},
            "passages": {role: len(items) for role, items in by_role.items()},
            "exact_query_matches": sorted(matches), "representatives": reps}


def prepare_index(args):
    fingerprint = sha256(args.manifest.read_bytes()).hexdigest()
    args.output.mkdir(parents=True, exist_ok=True)
    queries_file = args.output / "queries.json"
    if args.queries_only:
        receipt = json.loads(args.prior_receipt.read_text(encoding="utf-8"))
        queries = frozen_queries(receipt, args.prior_xml)
        temp = queries_file.with_suffix(".tmp")
        temp.write_text(json.dumps(queries, ensure_ascii=False), encoding="utf-8")
        temp.replace(queries_file)
        print(f"Verified {len(queries)} original masked queries", flush=True)
        return

    entries = manifest_rows(args.manifest)
    if args.leakage:
        queries = defaultdict(list)
        for index, row in enumerate(json.loads(queries_file.read_text(encoding="utf-8"))):
            queries[normalized(row["query"])].append(index)
        matches = {}
        for entry in entries[args.worker::args.workers]:
            pmc = entry["pmcid"]
            row = extract_article(article_file(args.xml_dir, entry), pmc, queries)
            if row["exact_query_matches"]:
                matches[pmc] = row["exact_query_matches"]
        (args.output / f"overlap-{args.worker:03d}.json").write_text(json.dumps(matches), encoding="utf-8")
        print(f"Overlap audit shard {args.worker} completed", flush=True)
        return

    encoder = Encoder(args.model)
    windows = [entries[start:start + CHUNK] for start in range(0, len(entries), CHUNK)]
    for block in [*range(1, len(windows)), 0]:
        window = windows[block]
        if block % args.workers != args.worker:
            continue
        output = args.output / f"block-{block:03d}.npz"
        if output.exists():
            with np.load(output) as cache:
                if cache["manifest"].item() != fingerprint or cache["model_hashes"].tolist() != list(MODEL_HASHES.values()):
                    raise ValueError(f"Stale index block {block}")
            continue
        records = []
        for entry in window:
            pmc = entry["pmcid"]
            record = extract_article(article_file(args.xml_dir, entry), pmc, {})
            if set(record["passages"]) != set(entry["sections"]):
                raise ValueError(f"Section coverage differs from corpus manifest for {pmc}")
            records.append(record)
        encoder.tokenizer.enable_truncation(max_length=PAPER_TOKENS)
        outer = encoder.encode([row["document"] for row in records])
        encoder.tokenizer.enable_truncation(max_length=PASSAGE_TOKENS)
        inner = encoder.encode([slot.pop("text") for row in records for slot in row["representatives"]])
        temp = output.with_suffix(".tmp")
        with temp.open("wb") as stream:
            np.savez_compressed(stream, outer=outer, inner=inner, manifest=fingerprint,
                                model_hashes=list(MODEL_HASHES.values()),
                                records=json.dumps(records, ensure_ascii=False, separators=(",", ":")))
        temp.replace(output)
        print(f"Indexed block {block:02d}: {len(window)} papers, {len(inner)} semantic representatives", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--xml-dir", type=Path, required=True)
    parser.add_argument("--prior-receipt", type=Path, required=True)
    parser.add_argument("--prior-xml", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--worker", type=int, default=0)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--queries-only", action="store_true")
    parser.add_argument("--leakage", action="store_true")
    args = parser.parse_args()
    if not 0 <= args.worker < args.workers:
        parser.error("--worker must be within 0 and --workers minus one")
    prepare_index(args)


if __name__ == "__main__":
    main()
