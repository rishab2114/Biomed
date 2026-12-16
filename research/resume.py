"""Guarded reuse of finished tool runs and checkpoints.

A finished RTG run is accepted only if its done.json matches the current BED hash, the configuration
fingerprint (tool arguments, input, tool and reference hashes) and the hashes of its own outputs. Before 9
December a run was accepted when done.json merely existed (audit finding).

Runs written before the fingerprint existed carry no "config" key. They are refused, because nothing in them says
which inputs they used. An operator who knows that the data directory is unchanged can record the current
configuration once, with BIOMED_BACKFILL_RUN_CONFIG=1. That is an attestation by the operator, not a proof: the
output hashes and the BED hash are still verified, but the inputs cannot be recovered after the fact.
"""

import hashlib
import json
import os

from biomed.benchmark import digest
from research.run_phase2 import validate_hashes


BACKFILL_ENV = "BIOMED_BACKFILL_RUN_CONFIG"


def backfill_allowed():
    return os.environ.get(BACKFILL_ENV) == "1"


def reference_fingerprint(common):
    """The pinned reference as recorded in sdf_sha256.json (the SDF files vcfeval reads)."""
    return json.loads((common / "sdf_sha256.json").read_text())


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
    validate_hashes(out, done["outputs_sha256"])
    if "config" not in done:
        if not backfill_allowed():
            raise SystemExit(f"{out}: finished run has no configuration record, so its inputs are unknown. Rerun it, "
                             f"or, if the data directory is unchanged, record the current configuration with "
                             f"{BACKFILL_ENV}=1")
        done["config"] = config
        done_path.write_text(json.dumps(done, indent=1))
    elif done["config"] != config:
        raise SystemExit(f"{out}: finished run used a different configuration; remove it to rerun")
    return True


def done_record(bed, config, outputs):
    return json.dumps({"bed_sha256": digest(bed), "config": config, "outputs_sha256": outputs}, indent=1)


def checkpoint_guard(cache, config):
    """Bind a resumable checkpoint file to its configuration via a sidecar; refuse to mix configurations."""
    sidecar = cache.with_name(cache.name + ".config.json")
    if cache.exists() and cache.stat().st_size:
        if not sidecar.exists():
            if not backfill_allowed():
                raise SystemExit(f"{cache} has no configuration record; remove it, or record the current "
                                 f"configuration with {BACKFILL_ENV}=1 after checking that it was produced with it")
            sidecar.write_text(json.dumps(config, indent=1, sort_keys=True))
        elif json.loads(sidecar.read_text()) != config:
            raise SystemExit(f"{cache} was produced with a different configuration; remove it to rerun")
    else:
        sidecar.write_text(json.dumps(config, indent=1, sort_keys=True))
