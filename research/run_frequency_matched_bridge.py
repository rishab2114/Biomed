"""Cross-field graph proposals against frequency-matched controls, on the full PubMed baseline and yearly MeSH.

Plan: research/PREREG_FREQUENCY_MATCHED_BRIDGE.md.

  python3 -m research.run_frequency_matched_bridge scan --work DIR                  # streams ~50 GB, keeps ~1 GB
  python3 -m research.run_frequency_matched_bridge propose --work DIR --cutoff 2022 # writes the receipt
  python3 -m research.run_frequency_matched_bridge legacy                           # the 71-concept version
  python3 -m research.run_frequency_matched_bridge evaluate [--check]
"""

import argparse
import gzip
import hashlib
import json
import math
import random
import re
import subprocess
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

try:
    from isal.igzip import decompress  # same output, about three times faster
except ImportError:
    from gzip import decompress

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "https://ftp.ncbi.nlm.nih.gov/pubmed/baseline/pubmed26n{:04d}.xml.gz"
FILES = 1334
MESH = "https://nlmpubs.nlm.nih.gov/projects/mesh/{0}/xmlmesh/desc{0}.gz"
WINDOWS = {2022: (2023, 2025), 2020: (2021, 2023)}
CATEGORIES = set("ABCDEFGHJL")
MIN_ARTICLES, MAX_ARTICLES, ANCHORS, TOP, POOL, CALIPER = 100, 50_000, 1000, 3, 20, 1.25
LEGACY_POOL, RECENT_YEARS, RESAMPLES, SEED = 5, 3, 5000, 20261229
RECEIPT = ROOT / "benchmarks" / "receipts" / "frequency_matched_bridge.json.gz"
OUTPUT = ROOT / "benchmarks" / "aggregate" / "frequency_matched_bridge.json"
MATCHED = ("frequency_matched", "trend_matched")
FREE = ("popularity", "uniform")


# ---------- data ----------

def scan_one(work, i):
    """Download one baseline file, keep (year, MeSH ids) per article; checks NCBI's md5."""
    target = work / "scan" / f"{i:04d}.npz"
    if target.exists():
        return 0
    url = BASELINE.format(i)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as response:
                raw = response.read()
            with urllib.request.urlopen(url + ".md5", timeout=60) as response:
                expected = re.search(rb"[0-9a-f]{32}", response.read()).group().decode()
            if hashlib.md5(raw).hexdigest() == expected:
                break
        except OSError:
            pass
        if attempt == 3:
            raise RuntimeError(f"{url} failed")
    parse = subprocess.run([str(work / "mesh_scan")], input=decompress(raw), capture_output=True)
    if parse.returncode:
        raise RuntimeError(f"{url}: parse failed")
    out, err = parse.stdout, parse.stderr
    flat, years, lengths, keep, j = np.frombuffer(out, np.int32), [], [], [], 0
    values = flat.tolist()
    while j < len(values):
        years.append(values[j])
        lengths.append(values[j + 1])
        keep.append(j + 2)
        j += 2 + values[j + 1]
    mask = np.ones(len(flat), bool)
    if keep:
        starts = np.array(keep)
        mask[starts - 1] = mask[starts - 2] = False
    staged = target.with_suffix(".tmp.npz")
    np.savez(staged, years=np.array(years, np.int16), lengths=np.array(lengths, np.int16), ids=flat[mask],
             articles=int(err), md5=expected)
    staged.rename(target)
    return len(raw)


def scan(work, workers):
    (work / "scan").mkdir(parents=True, exist_ok=True)
    subprocess.run(["cc", "-O2", "-o", str(work / "mesh_scan"), str(ROOT / "research" / "mesh_scan.c")], check=True)
    # Newest files first only affects order; every file is required before `propose` runs.
    with ThreadPoolExecutor(workers) as pool:
        for done, _ in enumerate(pool.map(lambda i: scan_one(work, i), range(1, FILES + 1)), 1):
            if done % 50 == 0:
                print(f"{done}/{FILES}", flush=True)


def vocabulary(work, year):
    """{descriptor number: (name, set of top-level tree letters, MeSH id)} from that year's own MeSH file."""
    path = work / f"desc{year}.gz"
    if not path.exists():
        urllib.request.urlretrieve(MESH.format(year), path)
    text = gzip.open(path, "rt", encoding="utf-8").read()
    out = {}
    for block in text.split("<DescriptorRecord ")[1:]:
        if not block.startswith('DescriptorClass = "1"') and not block.startswith('DescriptorClass="1"'):
            continue
        ui = re.search(r"<DescriptorUI>(D\d+)</DescriptorUI>", block).group(1)
        name = re.search(r"<DescriptorName>\s*<String>([^<]*)</String>", block).group(1)
        letters = {t[0] for t in re.findall(r"<TreeNumber>([^<]+)</TreeNumber>", block)}
        out[int(ui[1:])] = (name, letters, ui)
    return out, hashlib.sha256(path.read_bytes()).hexdigest()


def batches(work):
    for i in range(1, FILES + 1):
        with np.load(work / "scan" / f"{i:04d}.npz") as z:
            yield z["years"], z["lengths"], z["ids"]


def cooccurrence(work, column, cutoff, through):
    """Dense shared-article counts up to the cutoff, and in the later window, for the mapped descriptors."""
    from scipy.sparse import csr_matrix

    size = int(column.max()) + 1
    before, after = np.zeros((size, size), np.int32), np.zeros((size, size), np.int32)
    for years, lengths, ids in batches(work):
        cols = np.where(ids < len(column), column[np.minimum(ids, len(column) - 1)], -1)
        rows = np.repeat(np.arange(len(years)), lengths)
        year = years[rows]
        for matrix, period in ((before, year <= cutoff), (after, (year > cutoff) & (year <= through))):
            use = period & (cols >= 0)
            if use.any():
                x = csr_matrix((np.ones(use.sum(), np.float32), (rows[use], cols[use])), shape=(len(years), size))
                x.data[:] = 1  # an article counts once even if a descriptor were repeated
                shared = (x.T @ x).tocoo()
                matrix[shared.row, shared.col] += shared.data.astype(matrix.dtype)
    return before, after


def article_counts(work, cutoff):
    total, recent, articles = np.zeros(10**6, np.int64), np.zeros(10**6, np.int64), 0
    for years, lengths, ids in batches(work):
        year = np.repeat(years, lengths)
        keep = ids < 10**6  # newer descriptors have numbers above 10^6 and postdate both vocabularies
        total += np.bincount(ids[keep & (year <= cutoff)], minlength=10**6)
        recent += np.bincount(ids[keep & (year <= cutoff) & (year > cutoff - RECENT_YEARS)], minlength=10**6)
        articles += int((years <= cutoff).sum())
    return total, recent, articles


# ---------- proposals ----------

def matched_draw(rng, target, eligible, blocked, distance, size):
    """A random draw from the `size` eligible candidates nearest to the target; None if nothing is left."""
    pool = sorted((c for c in eligible if c not in blocked), key=lambda c: (distance(target, c), c))[:size]
    return rng.choice(pool) if pool else None


def propose_for(anchor, eligible, score, n, recent, rng, pool=POOL):
    """All arms for one anchor. `score`, `n` and `recent` are indexable by candidate."""
    eligible = sorted(eligible)
    graph = sorted(eligible, key=lambda c: (-score[c], c))[:TOP]

    def frequency(a, b):
        return abs(math.log(n[a] / n[b]))

    def trend(a, b):
        return math.hypot(math.log(n[a] / n[b]), math.log((recent[a] + 1) / (recent[b] + 1)))

    out = {"anchor": anchor, "graph": graph,
           "popularity": sorted(eligible, key=lambda c: (-n[c], c))[:TOP],
           "uniform": sorted(rng.sample(eligible, TOP))}
    for arm, distance in zip(MATCHED, (frequency, trend)):
        used, picks = set(graph), []
        for c in graph:
            pick = matched_draw(rng, c, eligible, used, distance, pool)
            if pick is not None and max(n[c], n[pick]) > CALIPER * min(n[c], n[pick]):
                pick = None
            if pick is not None:
                used.add(pick)
            picks.append(pick)
        out[arm] = picks
    return out


def propose(work, cutoff):
    missing = [i for i in range(1, FILES + 1) if not (work / "scan" / f"{i:04d}.npz").exists()]
    if missing:
        raise SystemExit(f"{len(missing)} baseline files not scanned yet")
    vocab, mesh_sha = vocabulary(work, cutoff)
    total, recent_all, articles = article_counts(work, cutoff)
    kept = [d for d in sorted(vocab) if d < 10**6 and total[d] >= MIN_ARTICLES]
    column = np.full(max(kept) + 1, -1, np.int64)
    column[kept] = np.arange(len(kept))
    before, after = cooccurrence(work, column, cutoff, WINDOWS[cutoff][1])
    n, recent = total[kept], recent_all[kept]
    wrong = np.flatnonzero(np.diag(before) != n)
    if len(wrong):
        raise RuntimeError(f"{len(wrong)} descriptors: co-occurrence diagonal differs from the article count, e.g. "
                           f"{[(vocab[kept[i]][0], int(before[i, i]), int(n[i])) for i in wrong[:5]]}")
    letters = [vocab[d][1] for d in kept]
    proposable = [i for i in range(len(kept)) if letters[i] and letters[i] <= CATEGORIES and n[i] <= MAX_ARTICLES]
    bits = np.array([sum(1 << (ord(x) - 65) for x in s) for s in letters])
    rng = random.Random(f"{SEED}:{cutoff}")
    anchors = sorted(rng.sample(proposable, ANCHORS))
    root = np.sqrt(n.astype(np.float32))
    shared_zero = before[anchors] == 0
    weight = before.view(np.float32)  # reuse the memory; counts stay exact integers until here
    for i in range(len(kept)):
        weight[i] = before[i].astype(np.float32) / root[i] / root
    np.fill_diagonal(weight, 0)
    scores = weight[anchors] @ weight
    allowed = np.zeros(len(kept), bool)
    allowed[proposable] = True
    rows, used = [], set()
    for k, a in enumerate(anchors):
        eligible = np.flatnonzero(allowed & shared_zero[k] & ((bits & bits[a]) == 0)).tolist()
        if len(eligible) < 2 * TOP:
            continue
        row = propose_for(a, eligible, scores[k], n, recent, random.Random(f"{SEED}:{cutoff}:{kept[a]}"))
        row["eligible"] = len(eligible)
        for arm in ("graph", *MATCHED, *FREE):
            row[arm] = [None if c is None else [c, int(after[a, c])] for c in row[arm]]
            used.update(c for c, _ in filter(None, row[arm]))
        used.add(a)
        rows.append(row)
    concepts = {str(i): [vocab[kept[i]][2], vocab[kept[i]][0], "".join(sorted(letters[i])), int(n[i]), int(recent[i])]
                for i in sorted(used)}
    part = work / f"proposals_{cutoff}.json"
    part.write_text(json.dumps({"mesh_sha256": mesh_sha, "articles_to_cutoff": articles,
                                "descriptors_mapped": len(kept), "proposable": len(proposable),
                                "concept_columns": ["mesh_ui", "name", "fields", "articles", "articles_last_3y"],
                                "concepts": concepts, "rows": rows}, separators=(",", ":")))
    print(f"{cutoff}: {len(rows)} anchors, {len(kept)} descriptors, {articles} articles")


def pack(work):
    """One committed receipt from both cutoffs, plus a checksum over every baseline file's NCBI md5."""
    md5s = []
    for i in range(1, FILES + 1):
        with np.load(work / "scan" / f"{i:04d}.npz") as z:
            md5s.append(str(z["md5"]))
    receipt = {"plan": "research/PREREG_FREQUENCY_MATCHED_BRIDGE.md", "baseline": BASELINE, "files": FILES,
               "sha256_of_file_md5_list": hashlib.sha256("\n".join(md5s).encode()).hexdigest(),
               "cutoffs": {str(c): json.loads((work / f"proposals_{c}.json").read_text()) for c in WINDOWS}}
    with gzip.GzipFile(RECEIPT, "wb", mtime=0) as stream:
        stream.write((json.dumps(receipt, separators=(",", ":")) + "\n").encode())


# ---------- 71-concept version ----------

LEGACY = ROOT / "benchmarks" / "aggregate" / "frequency_matched_bridge_71.json"


def legacy():
    from biomed.novelty import PubMedCounts
    from research import run_pubmed_bridge as old

    fields = json.loads(old.FIELDS.read_text(encoding="utf-8"))["fields"]
    counts, out = PubMedCounts(old.CACHE), {}
    try:
        for cutoff, (start, through) in WINDOWS.items():
            n, mapped, shared, weight = old.build_graph(counts, sorted(fields), cutoff)
            rows = []
            for anchor in mapped:
                eligible = [c for c in mapped if fields[c] != fields[anchor] and not shared[tuple(sorted((anchor, c)))]]
                if len(eligible) < TOP:
                    continue
                graph = sorted(eligible, key=lambda c: (-old.path_score(weight, anchor, c), c))[:TOP]
                rng, used, picks = random.Random(f"{SEED}:legacy:{cutoff}:{anchor}"), set(graph), []
                for c in graph:
                    pick = matched_draw(rng, c, eligible, used, lambda a, b: abs(math.log(n[a] / n[b])), LEGACY_POOL)
                    if pick is not None and max(n[c], n[pick]) > CALIPER * min(n[c], n[pick]):
                        pick = None
                    if pick is not None:
                        used.add(pick)
                    picks.append(pick)
                later = {c: counts.count(old.pair_query(anchor, c, start, through)) for c in {*graph, *picks} - {None}}
                rows.append({"anchor": anchor, "graph": [[c, later[c]] for c in graph],
                             "frequency_matched": [None if c is None else [c, later[c]] for c in picks]})
            out[str(cutoff)] = {"rows": rows, "result": compare(rows, "frequency_matched", f"{SEED}:legacy:{cutoff}")}
    finally:
        counts.save()
    LEGACY.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")


# ---------- analysis ----------

def unique_pairs(rows, arm, partner=None):
    """{unordered pair: studied later}. With `partner`, graph proposals whose control was dropped are left out."""
    out = {}
    for row in rows:
        for i, item in enumerate(row[arm]):
            if item is None or (partner and row[partner][i] is None):
                continue
            out[tuple(sorted((row["anchor"], item[0])))] = item[1] > 0
    return out


def cluster_bootstrap(first, second, seed, resamples=RESAMPLES):
    """Resample concepts; a pair weighs the product of its endpoints' multiplicities. Returns a 95% interval."""
    index = {c: i for i, c in enumerate(sorted({c for p in (*first, *second) for c in p}))}
    rng = np.random.default_rng(int(hashlib.sha256(seed.encode()).hexdigest()[:16], 16))
    arms = [(np.array([[index[a], index[b]] for a, b in arm]), np.array(list(arm.values()), float))
            for arm in (first, second)]
    values = []
    for _ in range(resamples):
        m = np.bincount(rng.integers(len(index), size=len(index)), minlength=len(index))
        weights = [m[ends[:, 0]] * m[ends[:, 1]] for ends, _ in arms]
        if all(w.sum() for w in weights):
            values.append(np.average(arms[0][1], weights=weights[0]) - np.average(arms[1][1], weights=weights[1]))
    return [round(float(v), 6) for v in np.quantile(values, [0.025, 0.975])]


def compare(rows, arm, seed):
    graph = unique_pairs(rows, "graph", arm if arm in MATCHED else None)
    control = unique_pairs(rows, arm)
    dropped = sum(x is None for r in rows for x in r[arm])
    g, c = sum(graph.values()) / len(graph), sum(control.values()) / len(control)
    return {"graph": f"{sum(graph.values())}/{len(graph)}", "control": f"{sum(control.values())}/{len(control)}",
            "graph_rate": round(g, 6), "control_rate": round(c, 6), "difference": round(g - c, 6),
            "concept_cluster_bootstrap_95": cluster_bootstrap(graph, control, f"{seed}:{arm}"),
            "proposals_dropped_by_caliper": dropped}


def balance(part, arm):
    """Median article counts of the proposed concepts, to show how well the matching worked."""
    concepts, rows = part["concepts"], part["rows"]
    pairs = [(g[0], c[0]) for r in rows for g, c in zip(r["graph"], r[arm]) if c]

    def median(values):
        values = sorted(values)
        return values[len(values) // 2]
    return {"median_articles": [median([concepts[str(p[i])][3] for p in pairs]) for i in (0, 1)],
            "median_articles_last_3y": [median([concepts[str(p[i])][4] for p in pairs]) for i in (0, 1)]}


def build():
    with gzip.open(RECEIPT, "rt") as stream:
        receipt = json.load(stream)
    out = {"description": __doc__.strip().splitlines()[0], "plan": receipt["plan"], "cutoffs": {}}
    for cutoff, part in receipt["cutoffs"].items():
        rows = part["rows"]
        out["cutoffs"][cutoff] = {
            "window": WINDOWS[int(cutoff)], "anchors": len(rows), "articles_to_cutoff": part["articles_to_cutoff"],
            "descriptors_mapped": part["descriptors_mapped"], "proposable": part["proposable"],
            "graph_minus": {arm: compare(rows, arm, f"{SEED}:{cutoff}") for arm in (*MATCHED, *FREE)},
            "descriptive_two_or_more_later_articles": {
                arm: f"{sum(x[1] > 1 for r in rows for x in r[arm] if x)}/{sum(x is not None for r in rows for x in r[arm])}"
                for arm in ("graph", *MATCHED, *FREE)},
            "balance_graph_then_control": {arm: balance(part, arm) for arm in (*MATCHED, *FREE)}}

    def passes(arm):
        return all(c["graph_minus"][arm]["concept_cluster_bootstrap_95"][0] > 0 for c in out["cutoffs"].values())
    out["primary_pass_frequency_matched"] = passes("frequency_matched")
    out["trend_matched_pass"] = passes("trend_matched")
    return out


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("action", choices=("scan", "propose", "pack", "legacy", "evaluate"))
    cli.add_argument("--work", type=Path)
    cli.add_argument("--cutoff", type=int, choices=tuple(WINDOWS))
    cli.add_argument("--workers", type=int, default=4)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.action == "scan":
        scan(args.work.resolve(), args.workers)
    elif args.action == "propose":
        propose(args.work.resolve(), args.cutoff)
    elif args.action == "pack":
        pack(args.work.resolve())
    elif args.action == "legacy":
        legacy()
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
