"""Cross-field graph proposals against meaning-based proposals: every eligible concept, six separate time windows.

Plan: research/PREREG_GRAPH_VS_SIMILARITY.md. Uses the PubMed scan made by research/run_frequency_matched_bridge.py.

  python3 -m research.run_graph_vs_similarity embed --work DIR --model DIR
  python3 -m research.run_graph_vs_similarity propose --work DIR --cutoff 2022
  python3 -m research.run_graph_vs_similarity learn --work DIR --cutoff 2022   # after all earlier cutoffs
  python3 -m research.run_graph_vs_similarity pack --work DIR
  python3 -m research.run_graph_vs_similarity evaluate [--check]
"""

import argparse
import gzip
import hashlib
import json
import re
import urllib.request
from html import unescape
from pathlib import Path

import numpy as np

from research import run_frequency_matched_bridge as base

ROOT = Path(__file__).resolve().parents[1]
CUTOFFS = (2007, 2010, 2013, 2016, 2019, 2022)
WINDOW = 3
OLD_MESH = "https://nlmpubs.nlm.nih.gov/projects/mesh/1999-2010/xmlmesh/desc{0}.gz"
BASE_ARMS = ("graph", "modern", "timesafe", "combined", "uniform", "graph_control", "modern_control", "combined_control")
LEARNED_ARMS = ("learned", "learned_control", "learned_plus", "learned_plus_control")
ARMS = BASE_ARMS + LEARNED_ARMS
RANKED = ("graph", "modern", "timesafe", "combined", "learned", "learned_plus")
TOP, POOL, CALIPER, RRF, SEED, RESAMPLES = 3, 20, 1.25, 60, 20261229, 1000
STRICT, SHORT, TRAIN_ROWS, CONFIDENT = 3, 30, 1_500_000, (100, 1000)
FEATURES = ("graph", "bridges", "timesafe", "articles_a", "articles_c", "recent_a", "recent_c", "partners_a", "partners_c",
            "modern")  # `modern` is used by the second learned version only
RECEIPT = ROOT / "benchmarks" / "receipts" / "graph_vs_similarity.npz"
OUTPUT = ROOT / "benchmarks" / "aggregate" / "graph_vs_similarity.json"


# ---------- concepts ----------

def descriptors(work, year):
    """{number: (name, tree letters, text)} from that year's MeSH file. Text is the name and its scope note."""
    path = work / f"desc{year}.gz"
    if not path.exists():
        urllib.request.urlretrieve((OLD_MESH if year <= 2010 else base.MESH).format(year), path)
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as stream:
        content = stream.read()
    out = {}
    for block in content.split("<DescriptorRecord ")[1:]:
        if not re.match(r'DescriptorClass\s*=\s*"1"', block):
            continue
        number = int(re.search(r"<DescriptorUI>D(\d+)</DescriptorUI>", block).group(1))
        name = unescape(re.search(r"<DescriptorName>\s*<String>([^<]*)</String>", block).group(1)).strip()
        letters = {t[0] for t in re.findall(r"<TreeNumber>([^<]+)</TreeNumber>", block)}
        # The preferred concept's note; qualifiers carry none.
        preferred = re.search(r'<Concept PreferredConceptYN\s*=\s*"Y".*?</Concept>', block, re.S)
        note = re.search(r"<ScopeNote>(.*?)</ScopeNote>", preferred.group(0) if preferred else "", re.S)
        text = name + (". " + " ".join(unescape(note.group(1)).split()) if note else "")
        out[number] = (name, letters, text)
    return out, hashlib.sha256(path.read_bytes()).hexdigest()


def embed(work, model):
    """One vector per distinct text, over all six vocabularies."""
    from research.run_contextual_graph import Encoder

    texts = sorted({t for y in CUTOFFS for _, _, t in descriptors(work, y)[0].values()}, key=lambda t: (len(t), t))
    encoder, parts = Encoder(model), []
    for start in range(0, len(texts), 3200):
        parts.append(encoder.encode(texts[start:start + 3200]).astype(np.float32))
        print(f"{start + len(parts[-1])}/{len(texts)}", flush=True)
    np.save(work / "gs_vectors.npy", np.concatenate(parts))
    (work / "gs_texts.json").write_text(json.dumps(texts))


def timesafe_vectors(texts):
    """TF-IDF and a 200-dimension SVD, fitted on this year's texts only."""
    from scipy.sparse import csr_matrix, diags
    from scipy.sparse.linalg import svds

    words, rows, cols = {}, [], []
    for i, text in enumerate(texts):
        for word in re.findall(r"[a-z0-9]{2,}", text.lower()):
            rows.append(i)
            cols.append(words.setdefault(word, len(words)))
    counts = csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(texts), len(words)))
    seen = np.asarray((counts > 0).sum(axis=0)).ravel()
    counts.data = 1 + np.log(counts.data)
    weighted = counts @ diags(np.where(seen >= 2, np.log(len(texts) / seen), 0))
    u, s, _ = svds(weighted, k=200, v0=np.ones(min(weighted.shape)), solver="arpack")
    return unit(u * s)


def unit(x):
    x = np.asarray(x, np.float32)
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)


# ---------- proposals ----------

def top(scores, count):
    """Indices of the best `count` finite scores, best first, ties by index."""
    count = min(count, int(np.isfinite(scores).sum()))
    if not count:
        return np.zeros(0, int)
    edge = np.partition(scores, len(scores) - count)[len(scores) - count]
    keep = np.flatnonzero(scores >= edge)
    return keep[np.lexsort((keep, -scores[keep]))][:count]


def ranks(scores):
    order = np.lexsort((np.arange(len(scores)), -scores))
    out = np.empty(len(scores))
    out[order] = np.arange(1, len(scores) + 1)
    return out


def control(rng, picks, eligible, logn):
    """For each pick, a random draw from the 20 eligible concepts closest in article count, within the caliper."""
    used, out = set(picks.tolist()), []
    for c in picks:
        distance = np.abs(logn[eligible] - logn[c])
        near = np.argpartition(distance, min(POOL + 2 * TOP, len(eligible) - 1))[:POOL + 2 * TOP + 1]
        near = near[np.lexsort((eligible[near], distance[near]))]
        near = [int(eligible[j]) for j in near if int(eligible[j]) not in used][:POOL]
        pick = near[rng.integers(len(near))] if near else -1
        if pick >= 0 and abs(logn[pick] - logn[c]) > np.log(CALIPER):
            pick = -1
        if pick >= 0:
            used.add(pick)
        out.append(pick)
    return np.array(out)


def propose_one(rng, eligible, graph, modern, timesafe, logn):
    """({arm: candidate indices}, {arm: scores}) for one anchor; `eligible` indexes the score arrays."""
    g, m, s = graph[eligible], modern[eligible], timesafe[eligible]
    scores = {"graph": g, "modern": m, "timesafe": s, "combined": 1 / (RRF + ranks(g)) + 1 / (RRF + ranks(m))}
    best = {arm: top(x, TOP) for arm, x in scores.items()}
    picks = {arm: eligible[i] for arm, i in best.items()}
    picks["uniform"] = np.sort(rng.choice(eligible, TOP, replace=False))
    for arm in ("graph", "modern", "combined"):
        picks[arm + "_control"] = control(rng, picks[arm], eligible, logn)
    return picks, {arm: scores[arm][i] for arm, i in best.items()}


def shortlist(eligible, graph, modern, timesafe, logn):
    """Candidates for the learned ranker, and which of them come only from the modern similarity."""
    g = graph[eligible]
    lists = [top(x, SHORT) for x in (g, timesafe[eligible], g * np.exp(logn[eligible] / 2))]
    safe = np.unique(np.concatenate(lists))
    extra = np.setdiff1d(top(modern[eligible], SHORT), safe)
    return eligible[np.concatenate([safe, extra])], np.repeat([False, True], [len(safe), len(extra)])


def propose(work, cutoff):
    vocab, mesh_sha = descriptors(work, cutoff)
    total, recent, articles = base.article_counts(work, cutoff)
    kept = [d for d in sorted(vocab) if d < 10**6 and total[d] >= base.MIN_ARTICLES]
    column = np.full(max(kept) + 1, -1, np.int64)
    column[kept] = np.arange(len(kept))
    before, after = base.cooccurrence(work, column, cutoff, cutoff + WINDOW)
    n = total[kept]
    if (np.diag(before) != n).any():
        raise RuntimeError("co-occurrence diagonal differs from the article count")
    letters = [vocab[d][1] for d in kept]
    bits = np.array([sum(1 << (ord(x) - 65) for x in s) for s in letters])
    proposable = np.array([i for i in range(len(kept)) if letters[i] and letters[i] <= base.CATEGORIES
                           and n[i] <= base.MAX_ARTICLES])
    after = np.minimum(after[np.ix_(proposable, proposable)], 255).astype(np.uint8)  # only 1 and 3 matter
    texts = [vocab[d][2] for d in kept]
    where = {t: i for i, t in enumerate(json.loads((work / "gs_texts.json").read_text()))}
    modern = unit(np.load(work / "gs_vectors.npy")[[where[t] for t in texts]])[proposable]
    timesafe = timesafe_vectors(texts)[proposable]
    linked = np.packbits(before > 0, axis=1)
    root = np.sqrt(n.astype(np.float32))
    weight = before.view(np.float32)  # reuse the memory; counts are not needed after `linked`
    for i in range(len(kept)):
        weight[i] = before[i].astype(np.float32) / root[i] / root
    np.fill_diagonal(weight, 0)
    onward = weight[:, proposable].copy(order="C")
    partners = np.log(np.bitwise_count(linked).sum(axis=1, dtype=np.int64))[proposable]
    logn, share = np.log(n)[proposable], (recent[kept] / n)[proposable]
    picks, scores, table, owners, late = [], [], [], [], []
    open_pairs = np.zeros((len(proposable), (len(proposable) + 7) // 8), np.uint8)
    for start in range(0, len(proposable), 1000):
        block = np.arange(start, min(start + 1000, len(proposable)))
        graph = weight[proposable[block]] @ onward
        near, safe = modern[block] @ modern.T, timesafe[block] @ timesafe.T
        for k, a in enumerate(block):
            seen = np.unpackbits(linked[proposable[a]], count=len(kept)).astype(bool)[proposable]
            possible = ~seen & ((bits[proposable] & bits[proposable[a]]) == 0)
            open_pairs[a] = np.packbits(possible)
            eligible = np.flatnonzero(possible)
            if len(eligible) < 2 * POOL:
                raise RuntimeError(f"only {len(eligible)} eligible candidates for {kept[proposable[a]]}")
            rng = np.random.default_rng([SEED, cutoff, kept[proposable[a]]])
            got, value = propose_one(rng, eligible, graph[k], near[k], safe[k], logn)
            picks.append([got[arm] for arm in BASE_ARMS])
            scores.append([value[arm] for arm in RANKED[:4]])
            c, only_modern = shortlist(eligible, graph[k], near[k], safe[k], logn)
            bridges = np.bitwise_count(linked[proposable[a]] & linked[proposable[c]]).sum(axis=1, dtype=np.int64)
            same = np.ones(len(c))
            table.append(np.stack([graph[k][c], bridges, safe[k][c], same * logn[a], logn[c], same * share[a], share[c],
                                   same * partners[a], partners[c], near[k][c]], axis=1).astype(np.float32))
            owners.append(np.stack([np.full(len(c), a), c], axis=1).astype(np.int32))
            late.append(only_modern)
        print(f"{cutoff}: {block[-1] + 1}/{len(proposable)}", flush=True)
    picks, owners = np.array(picks).transpose(1, 0, 2), np.concatenate(owners)  # arm, anchor, rank
    np.savez(work / f"gs_{cutoff}.npz", ids=np.array(kept, np.int32)[proposable], n=n[proposable].astype(np.int32),
             picks=picks, later=later_counts(after, picks), scores=np.array(scores, np.float32).transpose(1, 0, 2),
             features=np.concatenate(table), pairs=owners, only_modern=np.concatenate(late),
             outcome=after[owners[:, 0], owners[:, 1]], open_pairs=open_pairs, after=after,
             meta=json.dumps({"mesh_sha256": mesh_sha, "articles_to_cutoff": articles, "descriptors_mapped": len(kept),
                              "proposable": len(proposable)}))


def later_counts(after, picks):
    anchors = np.arange(picks.shape[1])[None, :, None]
    return np.where(picks >= 0, after[anchors, np.maximum(picks, 0)], 0).astype(np.uint8)


def learn(work, cutoff):
    """Train on earlier cutoffs whose windows have closed, then rank this cutoff's shortlist."""
    from sklearn.ensemble import HistGradientBoostingClassifier

    past = [c for c in CUTOFFS if c + WINDOW <= cutoff]
    with np.load(work / f"gs_{cutoff}.npz") as z:
        x, pairs, only_modern = z["features"], z["pairs"], z["only_modern"]
        possible, after, logn = z["open_pairs"], z["after"], np.log(z["n"])
        ids = z["ids"]
    size, picks, scores, info = len(logn), [], [], {}
    for version, arm in enumerate(("learned", "learned_plus")):
        columns = len(FEATURES) - 1 + version
        xs, ys = [], []
        for c in past:
            with np.load(work / f"gs_{c}.npz") as z:
                use = np.ones(len(z["outcome"]), bool) if version else ~z["only_modern"]
                xs.append(z["features"][use, :columns])
                ys.append(z["outcome"][use] > 0)
        train_x, train_y = np.concatenate(xs), np.concatenate(ys)
        rng = np.random.default_rng([SEED, cutoff, version])
        if len(train_y) > TRAIN_ROWS:
            chosen = np.sort(rng.choice(len(train_y), TRAIN_ROWS, replace=False))
            train_x, train_y = train_x[chosen], train_y[chosen]
        model = HistGradientBoostingClassifier(random_state=SEED).fit(train_x, train_y)
        use = np.flatnonzero(np.ones(len(pairs), bool) if version else ~only_modern)
        chance = model.predict_proba(x[use][:, :columns])[:, 1]
        owner, candidate = pairs[use, 0], pairs[use, 1]
        order = np.lexsort((candidate, -chance, owner))
        starts = np.searchsorted(owner[order], np.arange(size))
        best = order[starts[:, None] + np.arange(TOP)]
        if (owner[best] != np.arange(size)[:, None]).any():
            raise RuntimeError("an anchor has too short a shortlist")
        own = candidate[best].astype(np.int64)
        matched = np.array([control(np.random.default_rng([SEED, cutoff, ids[a], version + 1]), own[a],
                                    np.flatnonzero(np.unpackbits(possible[a], count=size)), logn) for a in range(size)])
        picks += [own, matched]
        scores.append(chance[best].astype(np.float32))
        info[arm] = {"trained_on": past, "training_rows": len(train_y), "training_positive_rate": float(train_y.mean())}
        print(f"{cutoff}: {arm} trained on {past}, {len(train_y)} rows", flush=True)
    picks = np.array(picks)
    np.savez(work / f"gs_{cutoff}_learned.npz", picks=picks, later=later_counts(after, picks), scores=np.array(scores),
             meta=json.dumps(info))


def pack(work):
    """One compact receipt. Later counts above 255 are capped; candidate 65535 means no control within the caliper."""
    out, meta = {}, {}
    for cutoff in CUTOFFS:
        with np.load(work / f"gs_{cutoff}.npz") as z:
            meta[str(cutoff)] = json.loads(str(z["meta"]))
            out[f"{cutoff}_concept"], out[f"{cutoff}_articles"] = z["ids"], z["n"]
            picks, later, scores = z["picks"], z["later"], z["scores"]
        if cutoff != CUTOFFS[0]:
            with np.load(work / f"gs_{cutoff}_learned.npz") as z:
                meta[str(cutoff)]["learned"] = json.loads(str(z["meta"]))
                picks, later = np.concatenate([picks, z["picks"]]), np.concatenate([later, z["later"]])
                scores = np.concatenate([scores, z["scores"]])
        out[f"{cutoff}_candidate"] = np.where(picks < 0, 65535, picks).astype(np.uint16)
        out[f"{cutoff}_later"] = later
        # Positions (anchor * 3 + rank) of the most confident proposals; twice as many as needed, as pairs can repeat.
        flat = scores.reshape(len(scores), -1)
        out[f"{cutoff}_confident"] = np.argsort(-flat, axis=1, kind="stable")[:, :2 * max(CONFIDENT)].astype(np.int32)
    np.savez_compressed(RECEIPT, meta=json.dumps({"plan": "research/PREREG_GRAPH_VS_SIMILARITY.md", "arms": ARMS,
                                                  "windows": meta}, sort_keys=True), **out)


# ---------- analysis ----------

def unique(concept, candidate, later, keep):
    """Distinct unordered pairs of MeSH numbers from an (anchor, rank) table, with their later counts."""
    anchor, rank = np.nonzero(keep)
    a, b = concept[anchor], concept[candidate[anchor, rank]]
    pairs = np.stack([np.minimum(a, b), np.maximum(a, b)], axis=1)
    pairs, first = np.unique(pairs, axis=0, return_index=True)
    return pairs, later[anchor, rank][first].astype(int)


def load():
    """{cutoff: {arm: (pairs, later counts)}}, article counts, the confident subsets and the metadata."""
    data, counts, confident = {}, {}, {}
    with np.load(RECEIPT) as z:
        meta = json.loads(str(z["meta"]))
        for cutoff in CUTOFFS:
            concept, candidate, later = z[f"{cutoff}_concept"], z[f"{cutoff}_candidate"], z[f"{cutoff}_later"]
            counts[cutoff] = dict(zip(concept.tolist(), z[f"{cutoff}_articles"].tolist()))
            arms, data[cutoff] = ARMS[:len(candidate)], {}
            for i, arm in enumerate(arms):
                kept = candidate[i] != 65535
                data[cutoff][arm] = unique(concept, candidate[i], later[i], kept)
                if arm + "_control" in arms:  # a pick without a control is left out of the control-adjusted estimate
                    matched = candidate[arms.index(arm + "_control")] != 65535
                    data[cutoff][arm + "_matched"] = unique(concept, candidate[i], later[i], matched)
            confident[cutoff] = {}
            for arm, order in zip((r for r in RANKED if r in arms), z[f"{cutoff}_confident"]):
                i, found, hits = arms.index(arm), set(), []
                for position in order.tolist():
                    a, rank = divmod(position, TOP)
                    pair = frozenset((a, int(candidate[i, a, rank])))
                    if pair not in found:
                        found.add(pair)
                        hits.append(int(later[i, a, rank]))
                confident[cutoff][arm] = {str(k): sum(h > 0 for h in hits[:k]) / k for k in CONFIDENT}
    return data, counts, confident, meta


def excess(arm, sign=1):
    return [(arm + "_matched", sign), (arm + "_control", -sign)]


CONTRASTS = {
    "graph_minus_modern": [("graph", 1), ("modern", -1)],
    "graph_minus_timesafe": [("graph", 1), ("timesafe", -1)],
    "combined_minus_modern": [("combined", 1), ("modern", -1)],
    "combined_minus_graph": [("combined", 1), ("graph", -1)],
    "graph_minus_own_control": excess("graph"),
    "modern_minus_own_control": excess("modern"),
    "combined_minus_own_control": excess("combined"),
    "graph_minus_modern_after_controls": excess("graph") + excess("modern", -1),
    "learned_minus_combined": [("learned", 1), ("combined", -1)],
    "learned_minus_graph": [("learned", 1), ("graph", -1)],
    "learned_minus_own_control": excess("learned"),
    "learned_minus_combined_after_controls": excess("learned") + excess("combined", -1),
    "learned_plus_minus_learned": [("learned_plus", 1), ("learned", -1)],
    "learned_plus_minus_combined_after_controls": excess("learned_plus") + excess("combined", -1),
}


def analyse(data, thresholds, resamples=RESAMPLES):
    """Rates and contrasts for each threshold, from one shared bootstrap over concepts."""
    concepts = np.unique(np.concatenate([p.ravel() for w in data.values() for p, _ in w.values()]))
    arms = {(c, a): (np.searchsorted(concepts, p), [(later >= t).astype(np.float64) for t in thresholds])
            for c, w in data.items() for a, (p, later) in w.items()}
    windows = {name: [c for c in data if all((c, arm) in arms for arm, _ in parts)] for name, parts in CONTRASTS.items()}

    def contrast(values, parts, cutoff):
        return sum(sign * values[cutoff, arm] for arm, sign in parts)
    rng, draws = np.random.default_rng(SEED), {(name, i): [] for name in CONTRASTS for i in range(len(thresholds))}
    for _ in range(resamples):
        m = np.bincount(rng.integers(len(concepts), size=len(concepts)), minlength=len(concepts)).astype(np.float64)
        sample = [{} for _ in thresholds]
        for key, (ends, hits) in arms.items():
            w = m[ends[:, 0]] * m[ends[:, 1]]
            whole = w.sum()
            for i, hit in enumerate(hits):
                sample[i][key] = float(w @ hit / whole)
        for (name, i), values in draws.items():
            values.append(np.mean([contrast(sample[i], CONTRASTS[name], c) for c in windows[name]]))
    results = []
    for i in range(len(thresholds)):
        rate = {k: float(hits[i].mean()) for k, (_, hits) in arms.items()}
        out = {"rates": {str(c): {a: {"hits": int(arms[c, a][1][i].sum()), "pairs": len(arms[c, a][1][i]), "rate": rate[c, a]}
                                 for a in w} for c, w in data.items()}, "contrasts": {}}
        for name, parts in CONTRASTS.items():
            by_window = {str(c): contrast(rate, parts, c) for c in windows[name]}
            out["contrasts"][name] = {
                "mean_difference": float(np.mean(list(by_window.values()))),
                "concept_bootstrap_95": [float(v) for v in np.quantile(draws[name, i], [.025, .975])],
                "by_window": by_window, "windows_positive": sum(v > 0 for v in by_window.values())}
        results.append(out)
    return results


def verdicts(k):
    """The preregistered decision rules, applied to the primary contrasts."""
    def above(name, needed=0):
        return k[name]["concept_bootstrap_95"][0] > 0 and k[name]["windows_positive"] >= needed
    if above("graph_minus_modern", 5) and above("graph_minus_modern_after_controls", 5):
        graph = "graph wins"
    elif k["graph_minus_modern"]["concept_bootstrap_95"][1] < 0:
        graph = "similarity wins"
    elif not above("graph_minus_modern") and above("graph_minus_timesafe"):
        graph = "unresolved: graph beats only the time-safe similarity"
    else:
        graph = "no clear winner"
    raw, adjusted = above("learned_minus_combined", 4), above("learned_minus_combined_after_controls", 4)
    return {"graph_vs_modern_similarity": graph, "graph_adds_to_similarity": above("combined_minus_modern"),
            "learning": "learning helps" if raw and adjusted else
            "learning mostly picks common concepts" if raw else "learning does not clearly help"}


def build():
    data, counts, confident, meta = load()
    primary, strict = analyse(data, (1, STRICT))
    describe = {}
    for c, w in data.items():
        describe[str(c)] = {arm: {"distinct_concepts": int(len(np.unique(p))), "median_articles_of_rarer_concept": float(
            np.median([min(counts[c][a], counts[c][b]) for a, b in p.tolist()]))} for arm, (p, _) in w.items() if arm in ARMS}
        sets = {a: set(map(tuple, w[a][0].tolist())) for a in ("graph", "modern")}
        describe[str(c)]["pairs_proposed_by_graph_and_modern"] = len(sets["graph"] & sets["modern"])
    return base_round({
        "description": __doc__.strip().splitlines()[0], "plan": meta["plan"], "windows": meta["windows"],
        "primary_at_least_one_article": primary, "strict_at_least_three_articles": strict,
        "hit_rate_of_most_confident": {str(c): v for c, v in confident.items()}, "describe": describe,
        "verdict": verdicts(primary["contrasts"])})


def base_round(value):
    if isinstance(value, float):
        return round(value, 6)
    if isinstance(value, dict):
        return {k: base_round(v) for k, v in value.items()}
    if isinstance(value, list):
        return [base_round(v) for v in value]
    return value


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("action", choices=("embed", "propose", "learn", "pack", "evaluate"))
    cli.add_argument("--work", type=Path)
    cli.add_argument("--model", type=Path)
    cli.add_argument("--cutoff", type=int, choices=CUTOFFS)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.action == "embed":
        embed(args.work.resolve(), args.model.resolve())
    elif args.action == "propose":
        propose(args.work.resolve(), args.cutoff)
    elif args.action == "learn":
        learn(args.work.resolve(), args.cutoff)
    elif args.action == "pack":
        pack(args.work.resolve())
    else:
        text = json.dumps(build(), indent=1, sort_keys=True) + "\n"
        if args.check:
            if OUTPUT.read_text(encoding="utf-8") != text:
                raise SystemExit(f"{OUTPUT} differs from the committed receipt")
            print(f"{OUTPUT.relative_to(ROOT)} matches")
            return
        OUTPUT.write_text(text, encoding="utf-8")
        print(f"Wrote {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
