"""Verify a signed release gap using two source-backed graph measurements."""

from hashlib import sha256
import math
from pathlib import Path

from biomed.qualified_evidence import CONTEXT_KEYS, graph_from_receipt


SHARED_KEYS = tuple(key for key in CONTEXT_KEYS if key != "truth_release")


def verify_release_gap(claim, older, newer, *, tolerance_pp=0.0005):
    """Recompute the signed gap only when all required qualifiers agree."""
    expected = claim.get("context", {})
    releases = claim.get("releases", ())
    if len(releases) != 2 or not all(releases) or releases[0] == releases[1]:
        return {"decision": "insufficient", "fields": ["ordered distinct truth releases"]}
    derived = []
    for side, item, release in zip(("older", "newer"), (older, newer), releases):
        if not item:
            return {"decision": "insufficient", "fields": [f"{side} endpoint"]}
        context = item.get("context", {})
        shared = {**expected, "truth_release": release}
        mismatches = [key for key in CONTEXT_KEYS
                      if shared.get(key) is not None and context.get(key) is not None
                      and shared[key] != context[key]]
        if mismatches:
            return {"decision": "wrong_context", "fields": [f"{side}.{key}" for key in mismatches]}
        missing = [key for key in CONTEXT_KEYS if not shared.get(key) or not context.get(key)]
        if missing or not item.get("source_receipt") or not item.get("output_sha256"):
            return {"decision": "insufficient", "fields": [f"{side}.{key}" for key in missing]
                    or [f"{side}.provenance"]}
        tp, total = item.get("truth_matched"), item.get("truth_total")
        if any(type(x) not in (int, float) or not math.isfinite(x) for x in (tp, total)) or not 0 <= tp <= total or total <= 0:
            return {"decision": "insufficient", "fields": [f"{side}.counts"]}
        derived.append(tp / total)
    parsed = claim.get("delta_pp")
    if type(parsed) not in (int, float) or not math.isfinite(parsed):
        return {"decision": "insufficient", "fields": ["delta_pp"]}
    recomputed = 100 * (derived[1] - derived[0])
    return {
        "decision": "supported" if abs(parsed - recomputed) <= tolerance_pp else "contradicted",
        "computed_delta_pp": recomputed,
        "sources": [older["source_receipt"], newer["source_receipt"]],
        "outputs": [older["output_sha256"], newer["output_sha256"]],
    }



def verify_receipt_gap(claim, path, trusted_sha256, older_id, newer_id):
    """Resolve the two endpoints only after matching the trusted receipt digest."""
    try:
        source = Path(path)
        raw = source.read_bytes()
    except OSError:
        return {"decision": "insufficient", "fields": ["receipt_unavailable"]}
    if sha256(raw).hexdigest() != trusted_sha256:
        return {"decision": "insufficient", "fields": ["receipt_digest"]}
    measurements = {row["id"]: row for row in graph_from_receipt(raw, source.name)["measurements"]}
    return verify_release_gap(claim, measurements.get(older_id), measurements.get(newer_id))
