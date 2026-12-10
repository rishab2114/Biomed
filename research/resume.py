"""Guarded reuse of finished tool runs and checkpoints.

A finished RTG run is accepted only if its done.json matches the current BED hash, the configuration
fingerprint (tool arguments, input and tool hashes) and the hashes of its own outputs. Before 9 December a
run was accepted when done.json merely existed (audit finding). Runs written before the fingerprint existed
carry no "config" key. They are still checked against the BED and output hashes, and the receipts built from
them record those hashes.
"""

import hashlib
import json

from biomed.benchmark import digest
from research.run_phase2 import validate_hashes


def fingerprint(**config):
    """Stable SHA-256 of a JSON-serialisable configuration."""
    return hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()


def finished(out, bed, config):
    """True if out holds a finished run for exactly this BED and configuration; raise if it holds another."""
    done_path = out / "done.json"
    if not done_path.exists():
        return False
    done = json.loads(done_path.read_text())
    if done.get("bed_sha256") != digest(bed):
        raise SystemExit(f"{out}: finished run used a different BED; remove it to rerun")
    if "config" in done and done["config"] != config:
        raise SystemExit(f"{out}: finished run used a different configuration; remove it to rerun")
    validate_hashes(out, done["outputs_sha256"])
    return True


def done_record(bed, config, outputs):
    return json.dumps({"bed_sha256": digest(bed), "config": config, "outputs_sha256": outputs}, indent=1)


def checkpoint_guard(cache, config):
    """Bind a resumable checkpoint file to its configuration via a sidecar; refuse to mix configurations."""
    sidecar = cache.with_name(cache.name + ".config.json")
    if cache.exists() and cache.stat().st_size:
        if not sidecar.exists():
            raise SystemExit(f"{cache} has no configuration record; remove it, or write {sidecar.name} "
                             "after checking that it was produced with the current configuration")
        if json.loads(sidecar.read_text()) != config:
            raise SystemExit(f"{cache} was produced with a different configuration; remove it to rerun")
    else:
        sidecar.write_text(json.dumps(config, indent=1, sort_keys=True))
