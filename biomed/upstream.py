"""Locate the two pinned upstream projects that the early graph experiments import.

The public checkout does not ship them. ARCHIVE.md gives the clone, checkout and patch steps.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

UPSTREAM = ROOT / "upstream"
CROSS_ENGINE = UPSTREAM / "cross-engine"
GRAPH = UPSTREAM / "graph"
CONCEPT_GRAPH_SOURCE = CROSS_ENGINE / "src" / "discovery" / "graph.py"
GFFS_SOURCE = GRAPH / "src" / "gffs" / "graph.py"
SETUP_HINT = "Clone the pinned upstream projects first; see 'Running the public checkout' in ARCHIVE.md."


class UpstreamMissing(FileNotFoundError):
    """Raised when an experiment needs an upstream project that has not been cloned."""


def available():
    return CONCEPT_GRAPH_SOURCE.is_file() and GFFS_SOURCE.is_file()


def require(path=None):
    for source in ((path,) if path else (CONCEPT_GRAPH_SOURCE, GFFS_SOURCE)):
        if not source.is_file():
            raise UpstreamMissing(f"Missing {source.relative_to(ROOT)}. {SETUP_HINT}")


def add_to_path():
    """Put both upstream source trees on sys.path once, so repeated calls do not grow it."""
    require()
    for source in (str(CROSS_ENGINE / "src"), str(GRAPH / "src")):
        if source not in sys.path:
            sys.path.insert(0, source)
