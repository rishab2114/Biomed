"""Run the release-replication pipeline unchanged on HG002, GIAB v3.3.2 -> v4.2.1, with the public DRAGEN callset.

Only the manifest differs from research/run_release_replication.py. Plan: research/PREREG_HG002_READ_SUPPORT.md.

  python3 -m research.run_hg002_replication fetch|prepare|score|summarize --data DIR --common DIR
"""

from pathlib import Path

from research import run_release_replication as pipeline

pipeline.MANIFEST = Path(__file__).with_name("replication_manifest_hg002.json")

if __name__ == "__main__":
    pipeline.main()
