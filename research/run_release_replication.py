"""Replicate the full-mask versus shared-mask experiment on three public GIAB samples."""

import argparse
import json
import shutil
import tarfile
import tempfile
from bisect import bisect_right
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from biomed.benchmark import AUTOSOMES, digest, prepare_masks, read_bed, read_roc, vcf_header
from research.run_phase2 import JAR_PATH, JAR_SHA256, fetch_inputs, run_tool, validate_hashes
from research.verify_phase2_reference import compare

MANIFEST = Path(__file__).with_name("replication_manifest.json")
SCOPES = ("all", "shared")
VARIANTS = ("snp", "indel")


def input_files(manifest):
    for sample in manifest["samples"].values():
        yield sample["query"]
        for files in sample["releases"].values():
            yield from files.values()


def tool(common, memory):
    return ["java", f"-Xmx{memory}", "-jar", str(common / JAR_PATH)]


def verify_files(directory, files):
    validate_hashes(directory, {item["path"]: item["sha256"] for item in files})


def fetch(manifest, data, common):
    fetch_inputs({"files": dict(enumerate(input_files(manifest)))}, data)
    fetch_inputs({"files": manifest["common_files"]}, common)


def format_reference(manifest, common):
    verify_files(common, manifest["common_files"].values())
    jar = common / JAR_PATH
    if not jar.is_file():
        with tarfile.open(common / manifest["common_files"]["comparator"]["path"]) as archive:
            with tempfile.TemporaryDirectory(dir=common) as temp:
                staged = Path(temp) / jar.name
                with archive.extractfile(JAR_PATH.removeprefix("rtg/")) as source:
                    with staged.open("wb") as target:
                        shutil.copyfileobj(source, target)
                if digest(staged) != JAR_SHA256:
                    raise ValueError("RTG JAR checksum mismatch")
                jar.parent.mkdir(parents=True, exist_ok=True)
                staged.rename(jar)
    validate_hashes(common, {JAR_PATH: JAR_SHA256})
    reference = common / "reference.sdf"
    if not reference.exists():
        with tempfile.TemporaryDirectory(dir=common) as temp:
            staged = Path(temp) / "reference.sdf"
            run_tool([*tool(common, "2g"), "format", "-o", str(staged),
                      str(common / manifest["common_files"]["reference"]["path"])],
                     common / "format.log")
            staged.rename(reference)
    return {str(path.relative_to(common)): digest(path) for path in reference.iterdir()
            if path.is_file()}


def approved_mismatches(path, spans, mask):
    if not spans:
        return 0
    if mask is None:
        raise ValueError(f"query REF disagreement: {path}: {len(spans)} records")
    regions = read_bed(mask)
    ends = {chrom: [end for _, end in intervals] for chrom, intervals in regions.items()}
    for chrom, start, end in spans:
        idx = bisect_right(ends.get(chrom, []), start)
        intervals = regions.get(chrom, [])
        if idx < len(intervals) and intervals[idx][0] < end:
            raise ValueError(f"REF disagreement inside assessed coordinates: {path}: {chrom}:{start + 1}")
    return len(spans)


def prepare(manifest, data, common):
    verify_files(data, input_files(manifest))
    sdf_hashes = format_reference(manifest, common)
    inputs = {}
    header_ids = {}
    for name, sample in manifest["samples"].items():
        query = data / sample["query"]["path"]
        ids, lengths = vcf_header(query)
        if ids != [sample["query_label"]]:
            raise ValueError(f"unexpected query sample: {name}: {ids}")
        header_ids[name] = {"query": ids[0]}
        inputs[str(query.relative_to(data))] = (query, None)
        for release, files in sample["releases"].items():
            truth, bed = data / files["truth"]["path"], data / files["bed"]["path"]
            sample_ids, truth_lengths = vcf_header(truth)
            if sample_ids != [sample["truth_labels"][release]]:
                raise ValueError(f"truth sample disagreement: {truth}: {sample_ids}")
            for chrom in AUTOSOMES:
                if chrom in truth_lengths and truth_lengths[chrom] != lengths.get(chrom):
                    raise ValueError(f"contig length disagreement: {truth}: {chrom}")
            header_ids[name][release] = sample_ids[0]
            if tuple(read_bed(bed)) != AUTOSOMES:
                raise ValueError(f"BED lacks autosomes: {bed}")
            inputs[str(truth.relative_to(data))] = (truth, bed)
    reference = common / manifest["common_files"]["reference"]["path"]
    audit = compare(reference, {k: p for k, (p, _) in inputs.items()}, include_mismatch_spans=True)
    audit["mismatches_outside_assessment"] = {
        k: approved_mismatches(path, audit["ref_mismatch_spans"][k], bed)
        for k, (path, bed) in inputs.items()
    }
    del audit["ref_mismatch_spans"]
    for name, sample in manifest["samples"].items():
        query = data / sample["query"]["path"]
        if not query.with_suffix(".gz.tbi").is_file():
            run_tool([*tool(common, "1g"), "index", str(query)], query.parent / "index.log")
        for release, files in sample["releases"].items():
            other_bed = next(entry["bed"]["path"] for version, entry in sample["releases"].items()
                             if version != release)
            masks = data / "work" / name / release
            sizes = prepare_masks(data / files["bed"]["path"], common / "difficult.bed.gz",
                                  masks, data / other_bed)
            files_to_pin = [*masks.glob("*.bed"), query.with_suffix(".gz.tbi")]
            receipt = {
                "manifest_sha256": digest(MANIFEST),
                "mask_sizes_bp": sizes,
                "sample_labels": header_ids[name],
                "prepared_sha256": {str(path.relative_to(data)): digest(path) for path in files_to_pin},
            }
            (masks / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
        older, newer = [data / "work" / name / release / "shared.bed" for release in sample["releases"]]
        if digest(older) != digest(newer):
            raise ValueError(f"shared masks disagree: {name}")
    (data / "reference_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    (common / "sdf_sha256.json").write_text(json.dumps(sdf_hashes, indent=2) + "\n")


def metrics(directory):
    return {variant: read_roc(directory / f"{variant}_roc.tsv.gz") for variant in VARIANTS}


def score(common, data, name, sample, release, scope):
    root = data / "work" / name / release
    design = root / "receipt.json"
    prep = json.loads(design.read_text())
    if prep["manifest_sha256"] != digest(MANIFEST):
        raise ValueError("scoring manifest differs from the prepared run")
    validate_hashes(data, prep["prepared_sha256"])
    output = root / scope
    if output.exists():
        return read_score(root, scope)
    selected = sample["releases"][release]
    bed = root / f"{scope}.bed"
    command = [*tool(common, "3g"), "vcfeval", "--output-mode", "roc-only", "--ref-overlap",
               "--vcf-score-field", "QUAL", "--roc-subset", "indel,snp", "--threads", "3",
               "--baseline", str(data / selected["truth"]["path"]),
               "--calls", str(data / sample["query"]["path"]),
               "--template", str(common / "reference.sdf"),
               "--bed-regions", str(bed), "--evaluation-regions", str(bed)]
    with tempfile.TemporaryDirectory(dir=root) as temp:
        staged = Path(temp) / scope
        run_tool([*command, "--output", str(staged)], root / f"{scope}.log")
        metrics(staged)
        hashes = {f"{v}_roc.tsv.gz": digest(staged / f"{v}_roc.tsv.gz") for v in VARIANTS}
        receipt = {"preparation_sha256": digest(design), "outputs_sha256": hashes}
        (staged / "provenance.json").write_text(json.dumps(receipt, indent=2) + "\n")
        staged.rename(output)


def read_score(root, scope):
    output = root / scope
    receipt = json.loads((output / "provenance.json").read_text())
    if receipt["preparation_sha256"] != digest(root / "receipt.json"):
        raise ValueError(f"cached score does not match preparation: {output}")
    validate_hashes(output, receipt["outputs_sha256"])
    return {"metrics": metrics(output), **receipt,
            "complexity_exclusions": (root / f"{scope}.log").read_text().count("Evaluation too complex")}


def summarize(manifest, data):
    return {
        "manifest_sha256": digest(MANIFEST),
        "reference_audit": json.loads((data / "reference_audit.json").read_text()),
        "samples": {
            name: {
                release: {
                    "preparation": json.loads((data / "work" / name / release / "receipt.json").read_text()),
                    **{scope: read_score(data / "work" / name / release, scope) for scope in SCOPES},
                }
                for release in sample["releases"]
            }
            for name, sample in manifest["samples"].items()
        },
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("fetch", "prepare", "score", "summarize"))
    cli.add_argument("--data", type=Path, required=True)
    cli.add_argument("--common", type=Path, required=True)
    args = cli.parse_args()
    data, common = args.data.resolve(), args.common.resolve()
    manifest = json.loads(MANIFEST.read_text())
    if args.action == "fetch":
        fetch(manifest, data, common)
    elif args.action == "prepare":
        prepare(manifest, data, common)
    elif args.action == "score":
        validate_hashes(common, json.loads((common / "sdf_sha256.json").read_text()))
        validate_hashes(common, {JAR_PATH: JAR_SHA256})
        verify_files(data, input_files(manifest))
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(score, common, data, name, sample, release, scope)
                    for name, sample in manifest["samples"].items()
                    for scope in SCOPES
                    for release in sample["releases"]]
            for job in jobs:
                job.result()
    else:
        print(json.dumps(summarize(manifest, data), indent=2))


if __name__ == "__main__":
    main()
