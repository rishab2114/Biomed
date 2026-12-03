"""Generate reviewable design candidates from the 10,000-paper graph export."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlparse

import numpy as np

from biomed.section_discovery import load_passages
from research.build_fulltext_corpus import PubMedCentral, fetch_xml, paper_key
from research.evaluate_open_verifier import make_index
from research.run_contextual_graph import Encoder, MODEL, QUERY_PREFIX
from research.run_evidence_feedback import read_feedback, replay


ARMS = ("hybrid", "nested", "shuffled_nested")
ROUTE_COSINE = .65
SEED_COUNT, SHORTLIST, BUDGET = 5, 6, 3


def jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def save(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def ordered(scores):
    return np.argsort(-scores, kind="stable")


def reciprocal_scores(keyword, semantic):
    score = np.zeros(len(keyword))
    for weight, values in ((.35, keyword), (.65, semantic)):
        score[ordered(values)] += weight / (61 + np.arange(len(score)))
    return score


def eligible_bridge_routes(nodes, arrays):
    slots = [(i, slot["role"]) for i, row in enumerate(nodes) for slot in row["representatives"]]
    neighbors = arrays["outer_neighbors"]
    outer = {tuple(sorted((i, int(j)))) for i, row in enumerate(neighbors) for j in row}
    routes = defaultdict(dict)
    for (left, right), value in zip(arrays["cross_pairs"], arrays["cross_cosine"], strict=True):
        if value < ROUTE_COSINE:
            continue
        a, role_a = slots[left]
        b, role_b = slots[right]
        if a == b or tuple(sorted((a, b))) not in outer:
            raise ValueError("A stored inner bridge is missing its outer edge")
        if (role_a == "methods") == (role_b == "methods"):
            continue
        source, target = (a, b) if role_a == "methods" else (b, a)
        routes[source][target] = max(float(value), routes[source].get(target, 0.0))
    return routes


def add_route_scores(base, routes, permutation):
    seeds = ordered(base)[:SEED_COUNT]
    inverse = np.argsort(permutation)
    boost = np.zeros(len(base))
    via = {}
    for rank, seed in enumerate(seeds):
        for target, score in routes.get(int(permutation[seed]), {}).items():
            candidate = int(inverse[target])
            contribution = .004 * score / (1 + rank / 4)
            if contribution > boost[candidate]:
                boost[candidate] = contribution
                via[candidate] = int(seed)
    return base + boost, via


def rank_corpus(tasks, catalog, nodes, arrays, encoder):
    papers = [entry["pmcid"] for entry in catalog]
    if len(papers) != len(set(papers)) or papers != [node["id"] for node in nodes]:
        raise ValueError("Canonical paper IDs and graph positions must match")
    routes = eligible_bridge_routes(nodes, arrays)
    names, cv, bm, *_ = make_index({row["pmcid"]: [row["title"]] for row in catalog}, min_df=1)
    map_positions = {paper: i for i, paper in enumerate(names)}
    attached = np.array([map_positions[paper] for paper in papers])
    encoder.tokenizer.enable_truncation(max_length=64)
    titles = encoder.encode([row["title"] for row in catalog])
    questions = [task["question"] + " " + task["metric"] for task in tasks]
    queries = encoder.encode([QUERY_PREFIX + question for question in questions])
    semantics = queries @ titles.T
    lexical = (cv.transform(questions) @ bm.T).toarray()[:, attached]
    rng = np.random.default_rng(5493)
    perm = rng.permutation(len(papers))
    rows = {}
    for task, keyword, semantic in zip(tasks, lexical, semantics, strict=True):
        base = reciprocal_scores(keyword, semantic)
        real, real_via = add_route_scores(base, routes, np.arange(len(papers)))
        shuffle, shuffle_via = add_route_scores(base, routes, perm)
        variants = {"hybrid": (base, {}), "nested": (real, real_via), "shuffled_nested": (shuffle, shuffle_via)}
        row = {}
        for arm, (scores, via) in variants.items():
            feasible = [i for i in ordered(scores) if any(s["role"] != "methods" for s in nodes[i]["representatives"])]
            row[arm] = [{"paper": papers[i], "via": papers[via[i]] if i in via else None} for i in feasible[:SHORTLIST]]
        rows[task["id"]] = row
    return rows, sum(len(items) for items in routes.values())


def fetch_selected(ids, cache):
    cache.mkdir(parents=True, exist_ok=True)
    missing = sorted(paper for paper in ids if not (cache / f"{paper}.xml").exists())
    fetcher = PubMedCentral()

    def download(batch):
        count = 0
        for peer, raw in fetch_xml(fetcher, batch):
            (cache / f"{peer}.xml").write_bytes(raw)
            count += 1
        return count

    with ThreadPoolExecutor(max_workers=4) as pool:
        batches = [missing[i:i + 125] for i in range(0, len(missing), 125)]
        list(pool.map(download, batches))
    return {paper: cache / f"{paper}.xml" for paper in ids if (cache / f"{paper}.xml").exists()}


def check_anchors(papers, nodes, per_role):
    receipts, rejected = {}, {}
    for paper, rows in nodes.items():
        if paper not in papers:
            rejected[paper] = "full_text_unavailable"
            continue
        try:
            names, fulltext = load_passages([papers[paper]])
        except ValueError:
            rejected[paper] = "full_text_unreadable"
            continue
        if names != [paper]:
            rejected[paper] = "source_id_mismatch"
            continue
        anchors = {slot["locator"]: slot for slot in rows["representatives"] if slot["role"] != "methods"}
        selected = [passage for passage in fulltext if passage.locator in anchors
                    and sha256(passage.text.encode()).hexdigest() == anchors[passage.locator]["sha256"]]
        if selected:
            if per_role:
                by_role = defaultdict(list)
                for passage in fulltext:
                    if passage.section in {"results", "discussion"}:
                        by_role[passage.section].append(passage)
                for passages in by_role.values():
                    offsets = np.linspace(0, len(passages) - 1, min(per_role, len(passages)), dtype=int)
                    selected.extend(passages[i] for i in offsets)
            receipts[paper] = list({passage.locator: passage for passage in selected}.values())
        else:
            rejected[paper] = "archived_passage_hash_or_locator_unmatched"
    return receipts, rejected


def different_paper(article, method_source):
    url = urlparse(method_source["url"])
    identity = url.path.strip("/").casefold()
    if url.hostname == "doi.org" and identity == article["doi"].casefold():
        return False
    if url.hostname == "pubmed.ncbi.nlm.nih.gov" and identity == article["pmid"]:
        return False
    if article["pmcid"].casefold() in identity.split("/"):
        return False
    return paper_key(method_source["title"]) != paper_key(article["title"])


def build_cards(tasks, rankings, verified_passages, panel, catalog, encoder):
    flattened = [(paper, p) for paper, passages in verified_passages.items() for p in passages]
    if not flattened:
        raise ValueError("No archived passage could be verified")
    encoder.tokenizer.enable_truncation(max_length=96)
    vectors = encoder.encode([" / ".join(p.section_path) + ". " + p.text for _, p in flattened])
    by_paper = defaultdict(list)
    for i, (paper, _) in enumerate(flattened):
        by_paper[paper].append(i)
    method_vecs = encoder.encode([m["intervention"] + " " + panel["sources"][m["source"]]["evidence"] for m in panel["methods"]])
    task_vectors = encoder.encode([QUERY_PREFIX + t["question"] + " " + t["metric"] for t in tasks])
    rng = np.random.default_rng(83212)
    cards, audit, key = [], [], {}
    for task, query in zip(tasks, task_vectors, strict=True):
        shadow = {}
        fields = set(task["fields"])
        allowed = [i for i, m in enumerate(panel["methods"]) if set(m["requirements"]) <= fields]
        if not allowed:
            raise ValueError(f"No method with available inputs for {task['id']}")
        task_audit = {"id": task["id"], "eligible_methods": len(allowed), "arms": {}}
        for arm in ARMS:
            picks = []
            for candidate in rankings[task["id"]][arm]:
                paper = candidate["paper"]
                if paper not in by_paper:
                    continue
                index = max(by_paper[paper], key=lambda i: float(query @ vectors[i]))
                passage = flattened[index][1]
                relevance = method_vecs @ (.75 * query + .25 * vectors[index])
                separable = [i for i in allowed if different_paper(catalog[paper], panel["sources"][panel["methods"][i]["source"]])]
                if not separable:
                    continue
                method = panel["methods"][max(separable, key=lambda i: (float(relevance[i]), -i))]
                identity = (paper, passage.locator, method["id"])
                picks.append(identity)
                if identity not in shadow:
                    shadow[identity] = {"method": method, "passage": passage, "arms": []}
                shadow[identity]["arms"].append(arm)
                if len(picks) == BUDGET:
                    break
            task_audit["arms"][arm] = len(picks)
        for i in rng.permutation(len(shadow)):
            paper, locator, method_id = identity = list(shadow)[i]
            item = shadow[identity]
            passage = item["passage"]
            identity_text = f"{task['id']}:{paper}:{locator}:{method_id}"
            code = task["id"] + "-" + sha256(identity_text.encode()).hexdigest()[:12]
            cards.append({"proposal_id": code, **task, "method_change": item["method"]["intervention"],
                          "method_source": panel["sources"][item["method"]["source"]],
                          "candidate_limitation_passage": {"pmcid": paper, "title": passage.paper_title,
                                                           "url": passage.source_url, "role": passage.section,
                                                           "locator": locator, "section_path": passage.section_path,
                                                           "xml_sha256": passage.xml_sha256,
                                                           "passage_sha256": sha256(passage.text.encode()).hexdigest()},
                          "decision_template": "Record a quantitative success threshold before running. No improvement over the comparator falsifies the proposed benefit.",
                          "status": "candidate_evidence_for_blinded_review"})
            key[code] = {"arms": item["arms"], "method": method_id}
        audit.append(task_audit)
    return cards, key, audit


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--questions", type=Path, required=True)
    cli.add_argument("--model", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--xml-cache", type=Path, required=True)
    cli.add_argument("--reuse-ranking", action="store_true")
    cli.add_argument("--evidence-feedback", type=Path, help="Two-review source judgments for this exact card snapshot")
    cli.add_argument("--sample-per-role", type=int, default=0, help="Also sample this many passages per role in a verified paper")
    args = cli.parse_args()
    if not 0 <= args.sample_per_role <= 50:
        cli.error("Choose a sample size from zero to 50 per role")
    args.output.mkdir(parents=True, exist_ok=True)
    research = Path(__file__).resolve().parent
    paths = (args.questions, *[research / name for name in ("fulltext_corpus_10000.jsonl", "fulltext_graph_nodes.jsonl",
                                                           "fulltext_graph_edges.npz", "discovery_panel.json")])
    hashes = {p.name: sha256(p.read_bytes()).hexdigest() for p in paths}
    tasks = json.loads(args.questions.read_bytes())
    if len(tasks) != 36 or len({t["id"] for t in tasks}) != 36:
        raise ValueError("Expected the 36 frozen unique prompts")
    catalog = jsonl(paths[1])
    nodes = jsonl(paths[2])
    encoder = Encoder(args.model)
    ranking_path = args.output / "open_discovery_shortlists.json"
    if args.reuse_ranking:
        ranking_record = json.loads(ranking_path.read_bytes())
        if ranking_record["source_hashes"] != hashes:
            raise ValueError("Cannot reuse rankings after inputs changed")
    else:
        with np.load(paths[3]) as arrays:
            ranks, links = rank_corpus(tasks, catalog, nodes, arrays, encoder)
        ranking_record = {"source_hashes": hashes, "eligible_routes": links, "ranks": ranks, "corpus_papers": len(nodes)}
        save(ranking_path, ranking_record)
    ranks = ranking_record["ranks"]
    requested = {candidate["paper"] for row in ranks.values() for arm in row.values() for candidate in arm}
    print(f"Ranked {len(tasks)} questions against {len(nodes):,} titles. Checking {len(requested)} shortlisted sources.", flush=True)
    checked, rejected = check_anchors(fetch_selected(requested, args.xml_cache),
                                      {node["id"]: node for node in nodes if node["id"] in requested}, args.sample_per_role)
    cards, key, rows = build_cards(tasks, ranks, checked, json.loads(paths[4].read_bytes()),
                                   {row["pmcid"]: row for row in catalog}, encoder)
    save(args.output / "open_discovery_blind_cards.json", cards)
    save(args.output / "open_discovery_coordinator_key.json", key)
    qualification = replay(cards, read_feedback(args.evidence_feedback), key, ranking_record)
    save(args.output / "open_discovery_evidence_gate.json", qualification)
    coverage = {arm: {"filled_proposals": sum(row["arms"][arm] for row in rows),
                      "questions_with_three": sum(row["arms"][arm] == BUDGET for row in rows)} for arm in ARMS}
    audit = {"status": "expert_judgments_pending", "model": MODEL, "source_hashes": hashes,
             "paper_candidates": len(nodes), "question_families": dict(Counter(t["family"] for t in tasks)),
             "proposal_budget_per_question_per_arm": BUDGET, "inner_route_minimum_cosine": ROUTE_COSINE,
             "additional_passage_sample_per_role": args.sample_per_role,
             "eligible_passages_in_shortlist": sum(map(len, checked.values())),
             "eligible_routes": ranking_record["eligible_routes"], "requested_shortlist_papers": len(requested),
             "papers_with_verified_archived_anchor": len(checked), "unverified_sources": rejected,
             "unique_cards": len(cards), "source_qualification": qualification["task_arm_states"],
             "by_arm": coverage, "rows": rows}
    save(args.output / "open_discovery_audit.json", audit)
    print(json.dumps({k: v for k, v in audit.items() if k not in {"rows", "unverified_sources"}}, indent=2))


if __name__ == "__main__":
    main()
