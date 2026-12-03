"""Plan power for an exact paired retrieval test and screen sealed question manifests."""

import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import unicodedata


def binomial_mass(n, k, p):
    return math.comb(n, k) * p**k * (1 - p)**(n - k)


@lru_cache(maxsize=None)
def conditional_power(discordant, graph_share, alpha):
    tail = 0.0
    rejection = 0.0
    for k in range(discordant // 2 + 1):
        tail += binomial_mass(discordant, k, 0.5)
        if 2 * tail > alpha:
            break
        rejection += (binomial_mass(discordant, k, graph_share)
                      + binomial_mass(discordant, discordant - k, graph_share))
    return rejection


def power(n, change, discordance, alpha=0.05):
    if not 0 < change < discordance < 1 or not 0 < alpha < 1 or n < 1:
        raise ValueError("Require positive n and 0 < change < discordance < 1.")
    graph_share = (discordance + change) / (2 * discordance)
    return sum(binomial_mass(n, d, discordance) * conditional_power(d, graph_share, alpha)
               for d in range(n + 1))


def planning_grid():
    rows = []
    for change in (0.15, 0.10):
        for discordance in (0.25, 0.35, 0.45):
            first = next(n for n in range(1, 501) if power(n, change, discordance) >= 0.8)
            rows.append({"change": change, "discordance": discordance,
                         "first_n_at_80_pct": first,
                         "power_at_180": round(power(180, change, discordance), 4),
                         "power_at_300": round(power(300, change, discordance), 4)})
    return rows


def normalized(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return " ".join(re.findall(r"\w+", text))


def validate_split(manifest):
    """Reject detectable split overlap using coordinator-supplied family IDs."""
    previous_ids, previous_texts, previous_families = set(), set(), set()
    counts = {}
    for split in ("development", "calibration", "held_out"):
        rows = manifest[split]
        if not isinstance(rows, list) or not rows:
            raise ValueError(f"{split} needs at least one question")
        families = set()
        for row in rows:
            identifier = normalized(row["id"])
            question = normalized(row["question"])
            family = normalized(row["family"])
            if not identifier or not question or not family:
                raise ValueError(f"Each question needs an ID, family, and text: {split}")
            if identifier in previous_ids or question in previous_texts:
                raise ValueError(f"Duplicate question ID or normalized text: {row['id']}")
            if family in previous_families or (split == "held_out" and family in families):
                raise ValueError(f"Overlapping or repeated held-out family: {row['family']}")
            previous_ids.add(identifier)
            previous_texts.add(question)
            families.add(family)
        previous_families.update(families)
        counts[split] = {"questions": len(rows), "families": len(families)}
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-split", type=Path)
    args = parser.parse_args()
    if args.check_split:
        result = validate_split(json.loads(args.check_split.read_text()))
    else:
        result = planning_grid()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
