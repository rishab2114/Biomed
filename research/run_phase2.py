"""Run or summarize the locked, public HG003–HG005 comparison."""

import argparse
import json
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path
from urllib.request import urlopen

from biomed.benchmark import check_inputs, digest, prepare_masks, read_roc


MANIFEST = Path(__file__).with_name("phase2_benchmark_manifest.json")
JAR_PATH = "rtg/share/rtg-tools-3.12.1-0/RTG.jar"
JAR_SHA256 = "fe560a3f2c939f2011e2b10d9dbece657aa45974cc78d3dcc25fd37233aa37b4"
PRIMARY = ("all", "all-difficult")
SENSITIVITY = ("all-complement", "shared", "shared-difficult", "shared-complement")


def run_tool(command, log):
    with log.open("w") as stream:
        subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=True)


def fetch_inputs(manifest, data):
    data.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=data) as temp:
        staging = Path(temp)
        for item in manifest["files"].values():
            path = data / item["path"]
            if path.exists() and digest(path) == item["sha256"]:
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            partial = staging / path.name
            with urlopen(item["url"], timeout=90) as response, partial.open("wb") as stream:
                shutil.copyfileobj(response, stream, 1024 * 1024)
            if digest(partial) != item["sha256"]:
                raise ValueError(f"download does not match checksum: {path.name}")
            partial.replace(path)


def validate_hashes(directory, hashes):
    for name, expected in hashes.items():
        path = directory / name
        if not path.is_file() or digest(path) != expected:
            raise ValueError(f"missing or changed prepared artifact: {name}")


def load_prepared(manifest, data):
    path = data / "prepared" / "receipt.json"
    receipt = json.loads(path.read_text())
    if receipt.get("manifest_sha256") != digest(MANIFEST) or "prepared_sha256" not in receipt:
        raise ValueError("prepare a fresh data directory with the current manifest and runner")
    validate_hashes(data, {item["path"]: item["sha256"] for item in manifest["files"].values()})
    validate_hashes(data, receipt["prepared_sha256"])
    validate_hashes(data, {JAR_PATH: JAR_SHA256})
    return receipt, digest(path)


def checked_result(output, sample, mask, preparation_hash):
    provenance = output / "provenance.json"
    if not provenance.is_file():
        raise ValueError(f"{output}: legacy or partial result. Score in a fresh data directory.")
    saved = json.loads(provenance.read_text())
    expected = {"preparation_sha256": preparation_hash, "sample": sample, "mask": mask, "protocol": 1}
    if any(saved.get(key) != value for key, value in expected.items()):
        raise ValueError(f"{output}: scored output does not match the current inputs")
    validate_hashes(output, {f"{variant}_roc.tsv.gz": saved["outputs_sha256"][f"{variant}_roc.tsv.gz"]
                             for variant in ("indel", "snp")})
    return {variant: read_roc(output / f"{variant}_roc.tsv.gz") for variant in ("indel", "snp")}


def prepare(manifest, data):
    receipt = check_inputs(manifest, data)
    if receipt["status"] != "checks_passed":
        raise ValueError(json.dumps(receipt, indent=2))
    jar = data / JAR_PATH
    if not jar.exists():
        archive = data / manifest["files"]["comparator"]["path"]
        with tarfile.open(archive) as tool_archive, tempfile.TemporaryDirectory(dir=data) as temp:
            staging = Path(temp) / "RTG.jar"
            member = JAR_PATH.removeprefix("rtg/")
            with tool_archive.extractfile(member) as source, staging.open("wb") as destination:
                shutil.copyfileobj(source, destination)
            if digest(staging) != JAR_SHA256:
                raise ValueError("extracted RTG.jar hash disagrees with the pinned tool")
            jar.parent.mkdir(parents=True, exist_ok=True)
            staging.replace(jar)
    if digest(jar) != JAR_SHA256:
        raise ValueError("RTG.jar hash disagrees with the pinned tool")
    prepared = data / "prepared"
    prepared.mkdir(exist_ok=True)
    receipt["manifest_sha256"] = digest(MANIFEST)
    receipt["jar_sha256"] = JAR_SHA256
    tool = ["java", "-Xmx2g", "-jar", str(jar)]
    reference = prepared / "reference.sdf"
    receipt_path = prepared / "receipt.json"
    if reference.exists():
        if not receipt_path.is_file():
            raise ValueError("unverified reference cache; prepare a fresh data directory")
        load_prepared(manifest, data)
    else:
        with tempfile.TemporaryDirectory(dir=prepared) as temp:
            staging = Path(temp) / "reference.sdf"
            run_tool([*tool, "format", "-o", str(staging), str(data / manifest["files"]["reference"]["path"])],
                     prepared / "format.log")
            staging.rename(reference)
    files = {name: data / record["path"] for name, record in manifest["files"].items()}
    receipt["mask_sizes_bp"] = {}
    for sample in manifest["samples"]:
        query = files[f"{sample}_query"]
        index = query.with_suffix(".gz.tbi")
        if index.exists() and not receipt_path.is_file():
            raise ValueError("unverified query index; prepare a fresh data directory")
        if not index.exists():
            run_tool([*tool, "index", str(query)], prepared / f"{sample}.index.log")
        other = next(key for key in manifest["samples"] if key != sample)
        receipt["mask_sizes_bp"][sample] = prepare_masks(
            files[f"{sample}_confidence"], files["difficult"], prepared / sample,
            files[f"{other}_confidence"],
        )
    artifacts = [path for path in reference.iterdir() if path.is_file()]
    artifacts += list(prepared.glob("*/*.bed"))
    artifacts += [files[f"{sample}_query"].with_suffix(".gz.tbi") for sample in manifest["samples"]]
    receipt["prepared_sha256"] = {str(path.relative_to(data)): digest(path) for path in sorted(artifacts)}
    temporary_receipt = receipt_path.with_suffix(".tmp")
    temporary_receipt.write_text(json.dumps(receipt, indent=2) + "\n")
    temporary_receipt.replace(receipt_path)


def score(manifest, data, sample, masks):
    prepared = data / "prepared"
    _, preparation_hash = load_prepared(manifest, data)
    result_dir = data / "scores" / sample
    result_dir.mkdir(parents=True, exist_ok=True)
    files = manifest["files"]
    jar = data / JAR_PATH
    tool = ["java", "-Xmx3g", "-jar", str(jar)]
    for mask in masks:
        output = result_dir / mask
        if output.is_dir():
            checked_result(output, sample, mask, preparation_hash)
            continue
        log = result_dir / f"{mask}.log"
        command = [
            *tool, "vcfeval", "--output-mode", "roc-only", "--ref-overlap",
            "--vcf-score-field", "QUAL", "--roc-subset", "indel,snp", "--threads", "3",
            "--baseline", str(data / files[f"{sample}_truth"]["path"]),
            "--calls", str(data / files[f"{sample}_query"]["path"]),
            "--template", str(prepared / "reference.sdf"),
            "--evaluation-regions", str(prepared / sample / f"{mask}.bed"),
            "--output", str(output),
        ]
        with tempfile.TemporaryDirectory(dir=result_dir) as temp:
            staging = Path(temp) / mask
            execution = command[:-1] + [str(staging)]
            (result_dir / f"{mask}.command.json").write_text(json.dumps(execution) + "\n")
            run_tool(execution, log)
            hashes = {}
            for variant in ("indel", "snp"):
                endpoint = staging / f"{variant}_roc.tsv.gz"
                read_roc(endpoint)
                hashes[endpoint.name] = digest(endpoint)
            (staging / "provenance.json").write_text(json.dumps({
                "preparation_sha256": preparation_hash, "sample": sample, "mask": mask,
                "protocol": 1, "outputs_sha256": hashes,
            }, indent=2) + "\n")
            staging.rename(output)


def summarize(manifest, data, masks):
    scores = {}
    receipt, preparation_hash = load_prepared(manifest, data)
    for sample in manifest["samples"]:
        root = data / "scores" / sample
        scores[sample] = {
            mask: checked_result(root / mask, sample, mask, preparation_hash) for mask in masks
        }
    comparisons = [("all-difficult", "all")]
    if "shared" in masks:
        comparisons += [("all-difficult", "all-complement"), ("shared-difficult", "shared"),
                        ("shared-difficult", "shared-complement")]
    gaps = {}
    first, second = manifest["samples"]
    for difficult, baseline in comparisons:
        gaps[f"{difficult}_minus_{baseline}"] = {}
        for variant in ("indel", "snp"):
            values = {sample: 100 * (scores[sample][difficult][variant]["recall"]
                                     - scores[sample][baseline][variant]["recall"])
                      for sample in scores}
            gaps[f"{difficult}_minus_{baseline}"][variant] = {
                **values, f"{second}_minus_{first}": values[second] - values[first]
            }
    return {"experiment_id": manifest["experiment_id"], "inputs": receipt,
            "by_sample_stratum": scores, "paired_recall_gaps_pp": gaps}


def main():
    command = argparse.ArgumentParser(description=__doc__)
    command.add_argument("action", choices=("fetch", "check", "prepare", "score", "summarize"))
    command.add_argument("--data", required=True, type=Path)
    command.add_argument("--sample", choices=("HG003", "HG005"))
    command.add_argument("--primary-only", action="store_true")
    args = command.parse_args()
    manifest = json.loads(MANIFEST.read_text())
    data = args.data.resolve()
    masks = PRIMARY if args.primary_only else PRIMARY + SENSITIVITY
    try:
        if args.action == "check":
            result = check_inputs(manifest, data)
            print(json.dumps(result, indent=2))
            return int(result["status"] != "checks_passed")
        if args.action == "fetch":
            fetch_inputs(manifest, data)
        elif args.action == "prepare":
            prepare(manifest, data)
        elif args.action == "score":
            if args.sample is None:
                command.error("score requires --sample")
            score(manifest, data, args.sample, masks)
        else:
            print(json.dumps(summarize(manifest, data, masks), indent=2))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        command.exit(2, f"phase2: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
