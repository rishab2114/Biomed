"""Preflight and summarize the fixed Phase 2 public benchmark."""

import gzip
import hashlib
import math
import re
from collections import defaultdict
from pathlib import Path


AUTOSOMES = tuple(f"chr{i}" for i in range(1, 23))
CONTIG = re.compile(r"##contig=<ID=([^,>]+),length=(\d+)")
ROC_COLUMNS = {
    "TPBaseline": "true_positives_baseline", "TPCall": "true_positives_call",
    "FP": "false_positives", "FN": "false_negatives",
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def vcf_header(path):
    lengths = {}
    with gzip.open(path, "rt") as stream:
        for line in stream:
            contig = CONTIG.match(line)
            if contig:
                lengths[contig[1]] = int(contig[2])
            if line.startswith("#CHROM\t"):
                return line.rstrip().split("\t")[9:], lengths
    raise ValueError(f"missing VCF column header in {path.name}")


def read_bed(path):
    """Read BED3, returning merged, sorted half-open autosomal intervals."""
    opener = gzip.open if path.suffix == ".gz" else open
    regions = defaultdict(list)
    with opener(path, "rt") as stream:
        for line in stream:
            if not line.strip() or line.startswith(("#", "track ", "browser ")):
                continue
            chrom, start, end = line.split()[:3]
            if chrom in AUTOSOMES:
                start, end = int(start), int(end)
                if start < 0 or end <= start:
                    raise ValueError(f"invalid interval in {path.name}: {line.strip()}")
                regions[chrom].append((start, end))
    return {chrom: merge(regions[chrom]) for chrom in AUTOSOMES if regions[chrom]}


def merge(intervals):
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1] = merged[-1][0], max(end, merged[-1][1])
        else:
            merged.append((start, end))
    return merged


def intersect(left, right):
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        start = max(left[i][0], right[j][0])
        end = min(left[i][1], right[j][1])
        if start < end:
            result.append((start, end))
        if left[i][1] < right[j][1]:
            i += 1
        else:
            j += 1
    return result


def subtract(left, right):
    result = []
    clipped = intersect(left, right)
    j = 0
    for start, end in left:
        while j < len(clipped) and clipped[j][0] < end:
            before, after = clipped[j]
            if start < before:
                result.append((start, before))
            start = after
            j += 1
        if start < end:
            result.append((start, end))
    return result


def prepare_masks(confident, difficult, output, shared=None):
    """Write sample-specific and common masks, with difficult and disjoint complement."""
    confidence = read_bed(confident)
    difficulty = read_bed(difficult)
    by_name = {"all": confidence}
    if shared is not None:
        other = read_bed(shared)
        by_name["shared"] = {chrom: intersect(intervals, other.get(chrom, []))
                             for chrom, intervals in confidence.items()}
    masks = {}
    for name, regions in by_name.items():
        masks[name] = regions
        for label, operation in (("difficult", intersect), ("complement", subtract)):
            masks[f"{name}-{label}"] = {
                chrom: operation(intervals, difficulty.get(chrom, [])) for chrom, intervals in regions.items()
            }
    output.mkdir(parents=True, exist_ok=True)
    lengths = {}
    for name, regions in masks.items():
        length = sum(end - start for intervals in regions.values() for start, end in intervals)
        if not length:
            raise ValueError(f"empty autosomal evaluation mask: {name}")
        lengths[name] = length
        with (output / f"{name}.bed").open("w") as stream:
            for chrom in AUTOSOMES:
                for start, end in regions.get(chrom, []):
                    stream.write(f"{chrom}\t{start}\t{end}\n")
    return lengths


def check_inputs(manifest, data):
    errors = []
    pending = []
    checked = {}
    for name, item in manifest["files"].items():
        path = data / item["path"]
        if not path.is_file():
            pending.append(f"missing {name}: {path.name}")
            continue
        actual = digest(path)
        checked[name] = actual
        if not item.get("sha256"):
            pending.append(f"unlocked checksum for {name}")
        elif actual != item["sha256"]:
            errors.append(f"checksum mismatch for {name}")
    for sample, details in manifest["samples"].items():
        query, truth = f"{sample}_query", f"{sample}_truth"
        if query not in checked or truth not in checked:
            continue
        query_ids, query_lengths = vcf_header(data / manifest["files"][query]["path"])
        truth_ids, truth_lengths = vcf_header(data / manifest["files"][truth]["path"])
        if query_ids != [details["query_sample"]] or truth_ids != [details["truth_sample"]]:
            errors.append(f"VCF sample name mismatch for {sample}")
        if any(not truth_lengths.get(chrom) or query_lengths.get(chrom) != truth_lengths[chrom]
               for chrom in AUTOSOMES):
            errors.append(f"VCF autosomal contig mismatch for {sample}")
    return {
        "status": "rejected" if errors else "needs_review" if pending else "checks_passed",
        "errors": errors,
        "pending": pending,
        "verified_sha256": checked,
    }


def read_roc(path):
    """Use the final (lowest QUAL) row containing all evaluated PASS calls."""
    header = None
    endpoint = None
    totals = {}
    with gzip.open(path, "rt") as stream:
        for line in stream:
            if line.startswith(("#total baseline variants:", "#total call variants:")):
                name, value = line[7:].strip().split(":")
                totals[name] = int(value)
            elif line.startswith("#score\t"):
                header = line[1:].split()
            elif not line.startswith("#") and line.strip():
                endpoint = line.split()
    if header is None or endpoint is None or len(header) != len(endpoint):
        raise ValueError(f"incomplete RTG ROC output: {path.name}")
    values = dict(zip(header, endpoint))
    counts = {name: float(values[column]) for name, column in ROC_COLUMNS.items()}
    if not all(math.isfinite(count) and count >= 0 for count in counts.values()):
        raise ValueError(f"invalid ROC count in {path.name}")
    tp_truth, tp_query, fp, fn = counts.values()
    total_truth = tp_truth + fn
    total_query = tp_query + fp
    if not total_truth or not total_query:
        raise ValueError(f"empty denominator in {path.name}")
    if (abs(total_truth - totals.get("baseline variants", -1)) > 0.02
            or abs(total_query - totals.get("call variants", -1)) > 0.02):
        raise ValueError(f"ROC endpoint does not account for every truth and query record: {path.name}")
    precision = tp_query / total_query
    recall = tp_truth / total_truth
    return {
        **counts, "truth_total": total_truth, "query_total": total_query,
        "precision": precision, "recall": recall,
        "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
    }
