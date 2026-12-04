"""Run the release-replication pipeline unchanged on a second caller (DeepVariant 1.10.0, HG003).

Only the manifest differs from research/run_release_replication.py. Plan: research/PREREG_SECOND_CALLER.md.

  python3 -m research.run_second_caller fetch|prepare|score|summarize --data DIR --common DIR
"""

from pathlib import Path

from research import run_release_replication as pipeline

pipeline.MANIFEST = Path(__file__).with_name("replication_manifest_deepvariant.json")

if __name__ == "__main__":
    pipeline.main()
