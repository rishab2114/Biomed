"""Check whether a proposed concept link is new to PubMed, not only to the frozen corpus.

Each concept is searched as an exact title/abstract phrase. Counts come from NCBI E-utilities esearch and
are stored in a JSON cache, so a saved check can be replayed offline and audited later.

A pair is labelled:
  unmappable   one concept has fewer than `minimum_concept_records` PubMed records in the window, so a zero
               co-occurrence says more about wording than about novelty
  unexplored   both concepts are well represented but never appear together
  rare         they appear together in at most `rare_max` records
  established  more than `rare_max` shared records
"""

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
TOOL = "biomed-novelty"
EARLIEST_YEAR = 1800
LABELS = ("unmappable", "unexplored", "rare", "established")


def phrase(concept):
    cleaned = " ".join(concept.replace('"', " ").split())
    if not cleaned:
        raise ValueError("A concept must contain text.")
    return f'"{cleaned}"[tiab]'


def date_filter(start, end):
    return f"{start}:{end}[pdat]"


def checked_count(term, result):
    """Return the count of an esearch result, or raise if PubMed did not run the query as written.

    Every query here is an AND of quoted phrases and a date window. PubMed reports a quoted phrase that is not in
    its index under warninglist.quotedphrasesnotfound and returns 0, which is the right count for an AND. The
    results that would be wrong are an ignored phrase (the query ran without it), an unknown field, or a nonzero
    count next to a not-found phrase: each could inflate a count (audit, 10 Dec). They are rejected, not stored.
    """
    if "ERROR" in result or "count" not in result:
        raise ValueError(f"PubMed rejected the query {term!r}: {result.get('ERROR')}")
    warnings, errors = result.get("warninglist") or {}, result.get("errorlist") or {}
    count = int(result["count"])
    if warnings.get("phrasesignored"):
        raise ValueError(f"PubMed ignored a phrase in {term!r}: {warnings['phrasesignored']}")
    if errors.get("fieldsnotfound") or errors.get("phrasesnotfound"):
        raise ValueError(f"PubMed could not resolve {term!r}: {errors}")
    if warnings.get("quotedphrasesnotfound") and count != 0:
        raise ValueError(f"PubMed returned {count} for {term!r} although a phrase was not found: "
                         f"{warnings['quotedphrasesnotfound']}")
    return count


class PubMedCounts:
    """Exact-query PubMed record counts with a replayable cache.

    `fetch` takes the query string and returns an integer; it is replaceable for tests. NCBI allows three
    requests per second without an API key, so live calls are spaced by `pause` seconds.
    """

    def __init__(self, cache_path=None, offline=False, fetch=None, pause=0.34, retries=3):
        self.cache_path = Path(cache_path) if cache_path else None
        self.offline = offline
        self.fetch = fetch or self._fetch
        self.pause = pause
        self.retries = retries
        self.entries = {}
        self._last_call = 0.0
        if self.cache_path and self.cache_path.exists():
            self.entries = json.loads(self.cache_path.read_text(encoding="utf-8"))["queries"]

    def _fetch(self, term):
        query = urlencode({"db": "pubmed", "term": term, "rettype": "count", "retmode": "json", "tool": TOOL})
        for attempt in range(self.retries):
            wait = self._last_call + self.pause - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self._last_call = time.monotonic()
            try:
                with urlopen(f"{ESEARCH}?{query}", timeout=30) as response:
                    result = json.load(response)["esearchresult"]
                return checked_count(term, result)
            except (OSError, KeyError, json.JSONDecodeError):
                if attempt == self.retries - 1:
                    raise
                time.sleep(2 ** attempt)
        raise RuntimeError("unreachable")

    def count(self, term):
        if term not in self.entries:
            if self.offline:
                raise KeyError(f"Not in the offline cache: {term}")
            self.entries[term] = {
                "count": self.fetch(term),
                "retrieved": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            }
        return self.entries[term]["count"]

    def save(self):
        if not self.cache_path:
            return
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"source": ESEARCH, "field": "[tiab] exact phrase", "queries": dict(sorted(self.entries.items()))}
        self.cache_path.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def window_counts(counts, a, b, start, end):
    window = date_filter(start, end)
    return {
        "concept_a": counts.count(f"{phrase(a)} AND {window}"),
        "concept_b": counts.count(f"{phrase(b)} AND {window}"),
        "together": counts.count(f"{phrase(a)} AND {phrase(b)} AND {window}"),
    }


def label(window, minimum_concept_records=5, rare_max=5):
    if min(window["concept_a"], window["concept_b"]) < minimum_concept_records:
        return "unmappable"
    if window["together"] == 0:
        return "unexplored"
    return "rare" if window["together"] <= rare_max else "established"


def assess(counts, a, b, as_of, through=None, minimum_concept_records=5, rare_max=5):
    """Novelty of the pair (a, b) up to `as_of`, and whether it was studied in (as_of, through]."""
    if a == b:
        raise ValueError("A pair needs two different concepts.")
    before = window_counts(counts, a, b, EARLIEST_YEAR, as_of)
    total = counts.count(date_filter(EARLIEST_YEAR, as_of))
    expected = before["concept_a"] * before["concept_b"] / total if total else None
    result = {
        "pair": [a, b],
        "as_of": as_of,
        "before": before,
        "pubmed_records_before": total,
        "expected_together_if_independent": expected,
        "label": label(before, minimum_concept_records, rare_max),
    }
    if through is not None:
        if through <= as_of:
            raise ValueError("`through` must be later than `as_of`.")
        later = counts.count(f"{phrase(a)} AND {phrase(b)} AND {date_filter(as_of + 1, through)}")
        result["after"] = {"through": through, "together": later, "studied_later": later > 0}
    return result
