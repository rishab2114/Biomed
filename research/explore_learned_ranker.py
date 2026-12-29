"""Exploratory, after the results were seen: does one standard regularization fix the learned ranker's false certainty?

The preregistered learner (default settings) gives a probability near 1 to a few hundred proposals that never come true.
This repeats it with l2_regularization=1 and min_samples_leaf=200, chosen once and not tuned, with time-safe features only.
It also shows how much each group of features matters by leaving it out.

  python3 -m research.explore_learned_ranker --work DIR
"""

import argparse
import json
from pathlib import Path

import numpy as np

from research.run_graph_vs_similarity import CONFIDENT, CUTOFFS, FEATURES, SEED, TOP, TRAIN_ROWS, WINDOW

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "benchmarks" / "aggregate" / "learned_ranker_exploration.json"
SETTINGS = {"l2_regularization": 1.0, "min_samples_leaf": 200}
GROUPS = {"all": (), "without_graph": ("graph", "bridges"), "without_similarity": ("timesafe",),
          "without_popularity": ("articles_a", "articles_c", "partners_a", "partners_c"), "without_recency": ("recent_a", "recent_c")}


def rows(work, cutoff):
    with np.load(work / f"gs_{cutoff}.npz") as z:
        use = ~z["only_modern"]
        return z["features"][use], z["outcome"][use] > 0, z["pairs"][use]


def top_three(owner, chance):
    order = np.lexsort((-chance, owner))
    first = np.searchsorted(owner[order], np.arange(owner.max() + 1))
    return order[first[:, None] + np.arange(TOP)].ravel()


def rates(chance, hit, pairs):
    """Hit rate over distinct unordered pairs: all picks, and the most confident."""
    picks = top_three(pairs[:, 0], chance)
    picks = picks[np.argsort(-chance[picks], kind="stable")]
    _, first = np.unique(np.sort(pairs[picks], axis=1), axis=0, return_index=True)
    hits = hit[picks[np.sort(first)]]
    return {"all": float(hits.mean()), **{f"top_{k}": float(hits[:k].mean()) for k in CONFIDENT}}


def main():
    from sklearn.ensemble import HistGradientBoostingClassifier

    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--work", type=Path, required=True)
    work, out = cli.parse_args().work.resolve(), {"status": "exploratory, after results", "settings": SETTINGS, "windows": {}}
    data = {c: rows(work, c) for c in CUTOFFS}
    for cutoff in CUTOFFS[1:]:
        past = [c for c in CUTOFFS if c + WINDOW <= cutoff]
        x, y = (np.concatenate([data[c][i] for c in past]) for i in (0, 1))
        if len(y) > TRAIN_ROWS:
            chosen = np.sort(np.random.default_rng([SEED, cutoff, 0]).choice(len(y), TRAIN_ROWS, replace=False))
            x, y = x[chosen], y[chosen]
        test_x, hit, pairs = data[cutoff]
        out["windows"][str(cutoff)] = {}
        for name, dropped in GROUPS.items():
            columns = [i for i, f in enumerate(FEATURES[:-1]) if f not in dropped]
            model = HistGradientBoostingClassifier(random_state=SEED, **SETTINGS).fit(x[:, columns], y)
            chance = model.predict_proba(test_x[:, columns])[:, 1]
            out["windows"][str(cutoff)][name] = {k: round(v, 6) for k, v in rates(chance, hit, pairs).items()}
        print(cutoff, out["windows"][str(cutoff)], flush=True)
    OUTPUT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
