"""Run a locked, fixed-callset HG002 benchmark release comparison."""

import argparse
import json
import shutil
import tarfile
import tempfile
from bisect import bisect_right
from pathlib import Path

from biomed.benchmark import AUTOSOMES, digest, prepare_masks, read_bed, read_roc, subtract, vcf_header
from research.run_phase2 import JAR_PATH, JAR_SHA256, fetch_inputs, run_tool, validate_hashes
from research.verify_phase2_reference import compare


MANIFEST = Path(__file__).with_name("hg002_release_manifest.json")
RELEASES = {"v4.2.1": ("old.vcf.gz", "4.2.1.bed"), "v5.0q": ("draft.vcf.gz", "5.0q.bed")}
SCOPES = ("all", "shared")
VARIANTS = ("snp", "indel")
REGIONS = ("difficult", "complement")
STRATA = tuple(f"{scope}-{region}" for scope in SCOPES for region in REGIONS)
EXCLUSIVE = "release-only"


def fetch(data, phase2):
    manifest = json.loads(MANIFEST.read_text())
    fetch_inputs({"files": {name: {**metadata, "path": name}
                            for name, metadata in manifest["files"].items()}}, data)
    fetch_inputs({"files": manifest["phase2_files"]}, phase2)
    jar = phase2 / JAR_PATH
    if not jar.is_file() or digest(jar) != JAR_SHA256:
        with tarfile.open(phase2 / manifest["phase2_files"]["comparator"]["path"]) as archive:
            with tempfile.TemporaryDirectory(dir=phase2) as temp:
                staged = Path(temp) / jar.name
                with archive.extractfile(JAR_PATH.removeprefix("rtg/")) as source:
                    with staged.open("wb") as out:
                        shutil.copyfileobj(source, out)
                if digest(staged) != JAR_SHA256:
                    raise ValueError("comparator hash disagrees with pinned RTG")
                jar.parent.mkdir(parents=True, exist_ok=True)
                staged.replace(jar)
    load_inputs(data, phase2)


def load_inputs(data, phase2):
    manifest = json.loads(MANIFEST.read_text())
    validate_hashes(data, {name: metadata["sha256"] for name, metadata in manifest["files"].items()})
    validate_hashes(phase2, {
        "grch38.fa.gz": manifest["phase2_files"]["reference"]["sha256"],
        "difficult.bed.gz": manifest["phase2_files"]["difficult"]["sha256"],
        JAR_PATH: JAR_SHA256,
    })


def tool(phase2, heap):
    return ["java", f"-Xmx{heap}", "-jar", str(phase2 / JAR_PATH)]


def prepare(data, phase2):
    load_inputs(data, phase2)
    sources = {name: data / name for name in ("query.vcf.gz", "old.vcf.gz", "draft.vcf.gz")}
    query_name, lengths = vcf_header(sources["query.vcf.gz"])
    if query_name != ["PrecisionFDA_v2_HG002_hg38"]:
        raise ValueError(f"unexpected query sample: {query_name}")
    for name in ("old.vcf.gz", "draft.vcf.gz"):
        sample, truth_lengths = vcf_header(sources[name])
        if sample != ["HG002"] or any(not lengths.get(c) or truth_lengths.get(c) != lengths[c]
                                    for c in AUTOSOMES):
            raise ValueError(f"incompatible sample or GRCh38 autosomes: {name}")
    reference_audit = compare(phase2 / "grch38.fa.gz", sources, include_mismatch_spans=True)
    spans = reference_audit["ref_mismatch_spans"]
    unsafe = bool(spans["query.vcf.gz"] or spans["old.vcf.gz"])
    draft_regions = read_bed(data / RELEASES["v5.0q"][1])
    region_ends = {chrom: [end for _, end in regions] for chrom, regions in draft_regions.items()}
    in_scope = []
    for chrom, start, end in spans["draft.vcf.gz"]:
        regions = draft_regions.get(chrom, [])
        index = bisect_right(region_ends.get(chrom, []), start)
        if index < len(regions) and regions[index][0] < end:
            in_scope.append((chrom, start, end))
    reference_audit["draft_mismatch_spans_overlapping_assessment"] = in_scope
    if unsafe or in_scope:
        raise ValueError(f"REF mismatch incompatible with masked scoring: {reference_audit}")
    query_index = data / "query.vcf.gz.tbi"
    if not query_index.is_file():
        run_tool([*tool(phase2, "1g"), "index", str(sources["query.vcf.gz"])],
                 data / "query-index.log")
    prepared = data / "comparison"
    prepared.mkdir(exist_ok=True)
    reference_index = prepared / "reference.sdf"
    if reference_index.exists():
        ensure_prepared(data)
    else:
        with tempfile.TemporaryDirectory(dir=prepared) as temp:
            staging = Path(temp) / "reference.sdf"
            run_tool([*tool(phase2, "2g"), "format", "-o", str(staging),
                      str(phase2 / "grch38.fa.gz")], prepared / "reference-format.log")
            staging.rename(reference_index)
    sizes = {}
    for release, (_, mask) in RELEASES.items():
        other_mask = next(other for _, other in RELEASES.values() if other != mask)
        sizes[release] = prepare_masks(
            data / mask, phase2 / "difficult.bed.gz", prepared / release, data / other_mask
        )
        this = read_bed(data / mask)
        other = read_bed(data / other_mask)
        exclusive = prepared / release / f"{EXCLUSIVE}.bed"
        sizes[release][EXCLUSIVE] = 0
        with exclusive.open("w") as stream:
            for chrom in AUTOSOMES:
                for start, end in subtract(this[chrom], other[chrom]):
                    stream.write(f"{chrom}\t{start}\t{end}\n")
                    sizes[release][EXCLUSIVE] += end - start
    for scope in (f"shared{suffix}" for suffix in ("", "-difficult", "-complement")):
        if digest(prepared / "v4.2.1" / f"{scope}.bed") != digest(prepared / "v5.0q" / f"{scope}.bed"):
            raise ValueError(f"shared mask files must agree: {scope}")
    for release, masks in sizes.items():
        for scope in SCOPES:
            if masks[scope] != masks[f"{scope}-difficult"] + masks[f"{scope}-complement"]:
                raise ValueError(f"strata do not partition {release} {scope}")
    receipt = {
        "manifest_sha256": digest(MANIFEST),
        "reference_audit": reference_audit,
        "mask_sizes_bp": sizes,
        "prepared_sha256": {
            str(path.relative_to(data)): digest(path)
            for path in sorted([query_index, *prepared.glob("*/*.bed"), *reference_index.glob("*")])
        },
    }
    (prepared / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")


def ensure_prepared(data):
    path = data / "comparison" / "receipt.json"
    receipt = json.loads(path.read_text())
    if receipt["manifest_sha256"] != digest(MANIFEST):
        raise ValueError("manifest changed after preparation")
    validate_hashes(data, receipt["prepared_sha256"])
    return receipt, digest(path)


def outputs(output):
    return sorted(path for path in output.glob("*_roc.tsv.gz"))


def score(data, phase2, release, scope):
    load_inputs(data, phase2)
    _, preparation_hash = ensure_prepared(data)
    truth, _ = RELEASES[release]
    directory = data / "comparison" / release
    output = directory / scope
    if output.exists():
        return check_score(output, preparation_hash, release, scope)
    command = [
        *tool(phase2, "3g"), "vcfeval", "--output-mode", "split", "--ref-overlap",
        "--vcf-score-field", "QUAL", "--roc-subset", "indel,snp", "--threads", "3",
        "--baseline", str(data / truth), "--calls", str(data / "query.vcf.gz"),
        "--template", str(data / "comparison" / "reference.sdf"),
        "--bed-regions", str(directory / f"{scope}.bed"),
        "--evaluation-regions", str(directory / f"{scope}.bed"),
    ]
    if scope in SCOPES:
        for region in REGIONS:
            command += ["--roc-regions", f"{region}={directory / f'{scope}-{region}.bed'}"]
    with tempfile.TemporaryDirectory(dir=directory) as temp:
        staging = Path(temp) / scope
        run_tool([*command, "--output", str(staging)], directory / f"{scope}.log")
        for variant in VARIANTS:
            read_roc(staging / f"{variant}_roc.tsv.gz")
        if not all((staging / f"{name}.vcf.gz").is_file() for name in ("fp", "fn")):
            raise ValueError("RTG did not write the expected split VCF outputs")
        receipt = {
            "preparation_sha256": preparation_hash, "release": release, "scope": scope,
            "command": [*command, "--output", str(output)],
            "sha256": {p.name: digest(p) for p in [*outputs(staging), staging / "fp.vcf.gz",
                                                  staging / "fn.vcf.gz"]},
        }
        (staging / "provenance.json").write_text(json.dumps(receipt, indent=2) + "\n")
        staging.rename(output)


def check_score(output, preparation_hash, release, scope):
    receipt = json.loads((output / "provenance.json").read_text())
    if (receipt["preparation_sha256"], receipt["release"], receipt["scope"]) != (
        preparation_hash, release, scope
    ):
        raise ValueError(f"scoring inputs changed for {output}")
    validate_hashes(output, receipt["sha256"])
    return receipt


def summarize(data):
    preparation, preparation_hash = ensure_prepared(data)
    result = {}
    for release in RELEASES:
        result[release] = {}
        for scope in (*SCOPES, *STRATA, EXCLUSIVE):
            output = data / "comparison" / release / scope
            if scope not in SCOPES and not output.exists():
                continue
            receipt = check_score(output, preparation_hash, release, scope)
            metrics = {variant: read_roc(output / f"{variant}_roc.tsv.gz") for variant in VARIANTS}
            result[release][scope] = {"metrics": metrics, "output_sha256": receipt["sha256"]}
    return {"preparation": preparation, "scores": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("fetch", "prepare", "score", "summarize"))
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--phase2", required=True, type=Path)
    parser.add_argument("--release", choices=RELEASES)
    parser.add_argument("--scope", choices=(*SCOPES, *STRATA, EXCLUSIVE))
    args = parser.parse_args()
    data, phase2 = args.data.resolve(), args.phase2.resolve()

    if args.action == "fetch":
        fetch(data, phase2)
    elif args.action == "prepare":
        prepare(data, phase2)
    elif args.action == "score":
        if not args.release or not args.scope:
            parser.error("score requires --release and --scope")
        score(data, phase2, args.release, args.scope)
    else:
        print(json.dumps(summarize(data), indent=2))


if __name__ == "__main__":
    main()
