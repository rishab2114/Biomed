"""Dated forecasts from data up to 2025, as promised in PREREG_GRAPH_VS_SIMILARITY.md (Amendment 1).

For every proposable concept: the top 3 cross-field partners by the preregistered learned ranker, by the same ranker with
the regularization explored after the results (explore_learned_ranker.py), and by the graph score, for comparison.
No later data exist, so nothing here has been checked. `--cutoff 2022` repeats a finished window as a test of this code.

  python3 -m research.make_forecasts --work DIR [--cutoff 2022]
"""

import argparse
import json
from pathlib import Path

import numpy as np

from research import run_frequency_matched_bridge as base
from research.explore_learned_ranker import SETTINGS
from research.explore_new_labels import AGE, established
from research.run_graph_vs_similarity import CUTOFFS, FEATURES, SEED, SHORT, TOP, TRAIN_ROWS, WINDOW, descriptors, timesafe_vectors, top

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = ROOT / "benchmarks" / "receipts" / "forecasts_2025.npz"
LISTING = ROOT / "research" / "forecasts_2025_top200.csv"
MODELS = {"learned": {}, "learned_regularized": SETTINGS}


def features(work, cutoff):
    """The time-safe shortlist and features, as in run_graph_vs_similarity.propose, without its other arms."""
    vocab, mesh = descriptors(work, cutoff)
    total, recent, articles = base.article_counts(work, cutoff)
    kept = [d for d in sorted(vocab) if d < 10**6 and total[d] >= base.MIN_ARTICLES]
    column = np.full(max(kept) + 1, -1, np.int64)
    column[kept] = np.arange(len(kept))
    before = base.cooccurrence(work, column, cutoff, cutoff)[0]
    n, letters = total[kept], [vocab[d][1] for d in kept]
    if (np.diag(before) != n).any():
        raise RuntimeError("co-occurrence diagonal differs from the article count")
    bits = np.array([sum(1 << (ord(x) - 65) for x in s) for s in letters])
    use = np.array([i for i in range(len(kept)) if letters[i] and letters[i] <= base.CATEGORIES and n[i] <= base.MAX_ARTICLES])
    meaning = timesafe_vectors([vocab[d][2] for d in kept])[use]
    linked, root = np.packbits(before > 0, axis=1), np.sqrt(n.astype(np.float32))
    weight = before.view(np.float32)
    for i in range(len(kept)):
        weight[i] = before[i].astype(np.float32) / root[i] / root
    np.fill_diagonal(weight, 0)
    partners = np.log(np.bitwise_count(linked).sum(axis=1, dtype=np.int64))[use]
    logn, share = np.log(n)[use], (recent[kept] / n)[use]
    table, owners, graph_top = [], [], []
    for start in range(0, len(use), 1000):
        block = np.arange(start, min(start + 1000, len(use)))
        graph, safe = (weight[use[block]] @ weight)[:, use], meaning[block] @ meaning.T
        for k, a in enumerate(block):
            seen = np.unpackbits(linked[use[a]], count=len(kept)).astype(bool)[use]
            open_ = np.flatnonzero(~seen & ((bits[use] & bits[use[a]]) == 0))
            g = graph[k][open_]
            graph_top.append(open_[top(g, TOP)])
            c = open_[np.unique(np.concatenate([top(x, SHORT) for x in (g, safe[k][open_], g * np.exp(logn[open_] / 2))]))]
            bridges = np.bitwise_count(linked[use[a]] & linked[use[c]]).sum(axis=1, dtype=np.int64)
            one = np.ones(len(c))
            table.append(np.stack([graph[k][c], bridges, safe[k][c], one * logn[a], logn[c], one * share[a], share[c],
                                   one * partners[a], partners[c]], axis=1).astype(np.float32))
            owners.append(np.stack([np.full(len(c), a), c], axis=1).astype(np.int32))
        print(f"{cutoff}: {block[-1] + 1}/{len(use)}", flush=True)
    names = [vocab[kept[i]][0] for i in use]
    info = {"cutoff": cutoff, "mesh_sha256": mesh, "articles_to_cutoff": articles}
    return np.concatenate(table), np.concatenate(owners), np.array(graph_top), np.array(kept, np.int32)[use], n[use], names, info


def rank(work, cutoff, x, pairs, size):
    from sklearn.ensemble import HistGradientBoostingClassifier

    past, xs, ys = [c for c in CUTOFFS if c + WINDOW <= cutoff], [], []
    for c in past:
        with np.load(work / f"gs_{c}.npz") as z:
            use = ~z["only_modern"]
            xs.append(z["features"][use, :len(FEATURES) - 1])
            ys.append(z["outcome"][use] > 0)
    train_x, train_y = np.concatenate(xs), np.concatenate(ys)
    if len(train_y) > TRAIN_ROWS:
        chosen = np.sort(np.random.default_rng([SEED, cutoff, 0]).choice(len(train_y), TRAIN_ROWS, replace=False))
        train_x, train_y = train_x[chosen], train_y[chosen]
    out = {}
    for name, settings in MODELS.items():
        chance = HistGradientBoostingClassifier(random_state=SEED, **settings).fit(train_x, train_y).predict_proba(x)[:, 1]
        order = np.lexsort((pairs[:, 1], -chance, pairs[:, 0]))
        best = order[np.searchsorted(pairs[order, 0], np.arange(size))[:, None] + np.arange(TOP)]
        out[name] = pairs[best, 1], chance[best].astype(np.float32)
        print(f"{name}: trained on {past}", flush=True)
    return out, past


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--work", type=Path, required=True)
    cli.add_argument("--cutoff", type=int, choices=(2022, 2025), default=2025)
    cli.add_argument("--list-only", action="store_true", help="rebuild the readable list from the committed receipt")
    args = cli.parse_args()
    if args.list_only:
        return listing(args.work.resolve())
    work, cutoff = args.work.resolve(), args.cutoff
    x, pairs, graph, ids, n, names, info = features(work, cutoff)
    ranked, info["trained_on"] = rank(work, cutoff, x, pairs, len(ids))
    if cutoff != 2025:
        with np.load(work / f"gs_{cutoff}.npz") as z, np.load(work / f"gs_{cutoff}_learned.npz") as learned:
            print("same features:", np.allclose(x, z["features"][~z["only_modern"], :len(FEATURES) - 1], rtol=1e-5, atol=1e-7),
                  "| same graph picks:", float((graph == z["picks"][0]).mean()),
                  "| same learned picks:", float((ranked["learned"][0] == learned["picks"][0]).mean()))
        return
    np.savez_compressed(RECEIPT, concept=ids, articles=n.astype(np.int32), graph=graph.astype(np.uint16), meta=json.dumps(info),
                        **{k: v[0].astype(np.uint16) for k, v in ranked.items()}, **{k + "_chance": v[1] for k, v in ranked.items()})
    listing(work)


def listing(work):
    """The 200 most confident pairs whose headings are both at least five years old. A new heading for an old topic looks
    unlinked only because old articles carry the old heading (explore_new_labels.py)."""
    born, vocab = established(work, (*CUTOFFS, 2025)), descriptors(work, 2025)[0]
    with np.load(RECEIPT) as z:
        ids, n, partner, chance = z["concept"].tolist(), z["articles"], z["learned_regularized"].ravel(), z["learned_regularized_chance"].ravel()
    rows, seen = ["rank,concept_a,concept_b,model_probability,articles_a,articles_b"], set()
    for position in np.argsort(-chance, kind="stable"):
        a, b = int(position) // TOP, int(partner[position])
        new = any(born.get(ids[i], 0) > 2025 - AGE for i in (a, b))
        if not new and frozenset((a, b)) not in seen and len(rows) <= 200:
            seen.add(frozenset((a, b)))
            rows.append(f'{len(rows)},"{vocab[ids[a]][0]}","{vocab[ids[b]][0]}",{chance[position]:.3f},{n[a]},{n[b]}')
    LISTING.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"Wrote {LISTING.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
