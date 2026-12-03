"""Construct and check qualified benchmark claims without mixing incompatible contexts."""

from hashlib import sha256
import json
import math
from pathlib import Path


CONTEXT_KEYS = (
    "sample", "callset_sha256", "reference_sha256", "scorer", "truth_release", "region_sha256",
    "variant_class", "metric",
)


def read_graph(path):
    """Build typed records from the completed HG002 scorer receipt."""
    source = Path(path)
    return graph_from_receipt(source.read_bytes(), source.name)


def graph_from_receipt(raw, filename):
    """Build the graph from the exact receipt bytes."""
    doc = json.loads(raw)
    if doc["status"] != "comparison_complete":
        raise ValueError("Comparison is incomplete")
    source = doc["source"]
    digests = source["sha256"]
    nodes = {}
    edges = []

    def node(kind, key, **attrs):
        identity = f"{kind}:{key}"
        value = {"type": kind, **attrs}
        existing = nodes.setdefault(identity, value)
        if existing != value:
            raise ValueError(f"Conflicting node definition: {identity}")
        return identity

    def edge(start, predicate, end):
        edges.append({"from": start, "relation": predicate, "to": end})

    receipt = node("Receipt", sha256(raw).hexdigest(), name=filename)
    reference = node("Reference", digests["pilot.fa"], assembly="GRCh38")
    measurements = []
    versions = {"rtg": "RTG vcfeval 3.12.1", "xcmp": "hap.py 0.3.15 xcmp"}
    for key, variants in sorted(doc["scores"].items()):
        method, region, version = key.split("/")
        release = doc[f"{version}_release"]
        callset_sha = digests[f"query.{region}.vcf.gz"]
        region_sha = digests[f"{region}.bed"]
        callset = node("Callset", callset_sha, sample=source["sample"], phase_policy=source["selection"])
        region_node = node("RegionSet", region_sha, scope=region, bases=source["scopes_bp"][region],
                           chromosomes=source["chromosomes"])
        truth_sha = digests[f"{version}.{region}.vcf.gz"]
        truth = node("BenchmarkTruth", truth_sha, release=release, sample=source["sample"])
        scorer = node("Scorer", method, version=versions[method])
        run = node("Run", key)
        for predicate, target in (
            ("uses_callset", callset), ("uses_reference", reference), ("evaluates_on", region_node),
            ("compares_against", truth), ("runs_scorer", scorer), ("documented_by", receipt),
        ):
            edge(run, predicate, target)
        for variant, result in sorted(variants.items()):
            nt = result["truth_total"]
            tp = result["TPBaseline"] if method == "rtg" else result["true_positives_baseline"]
            if not 0 <= tp <= nt or nt <= 0 or not math.isclose(tp / nt, result["recall"], abs_tol=1e-6):
                raise ValueError(f"Invalid recall denominator: {key}/{variant}")
            context = dict(zip(CONTEXT_KEYS, (
                source["sample"], callset_sha, digests["pilot.fa"], versions[method], release, region_sha,
                variant, "truth_side_recall",
            )))
            fields = {"context": context, "truth_matched": tp, "truth_total": nt, "recall": tp / nt,
                      "output_sha256": result["output_sha256"], "source_receipt": receipt}
            identity = node("Measurement", f"{key}/{variant}", **fields)
            edge(run, "reports_measurement", identity)
            measurements.append({"id": identity, **fields})
    return {"nodes": nodes, "edges": edges, "measurements": measurements}


def verify_measurement(claim, evidence, *, tolerance=0.000005):
    """Only compare values after every required contextual qualifier matches."""
    claim_context = claim.get("context", {})
    evidence_context = evidence.get("context", {})
    mismatched = [key for key in CONTEXT_KEYS if claim_context.get(key) is not None
                  and evidence_context.get(key) is not None and claim_context[key] != evidence_context[key]]
    if mismatched:
        return {"decision": "wrong_context", "fields": mismatched}
    missing = [key for key in CONTEXT_KEYS if not claim_context.get(key) or not evidence_context.get(key)]
    value = claim.get("recall")
    expected = evidence.get("recall")
    if missing or value is None or expected is None:
        return {"decision": "insufficient", "fields": missing}
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1 for v in (value, expected)):
        raise ValueError("Recall must be a finite fraction between zero and one")
    return {"decision": "supported" if abs(value - expected) <= tolerance else "contradicted", "fields": []}
