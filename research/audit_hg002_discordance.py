"""Trace a fixed sample of shared-mask query errors across truth releases."""

import argparse
import gzip
import json
from pathlib import Path

from biomed.benchmark import AUTOSOMES, digest
from research.run_hg002_release import RELEASES, check_score, ensure_prepared


def variants(path):
    with gzip.open(path, "rt") as stream:
        for line in stream:
            if line.startswith("#"):
                continue
            chrom, pos, _, ref, alt, _, filt, _, _, sample = line.rstrip().split("\t")
            yield (chrom, int(pos), ref, alt, sample.split(":", 1)[0]), filt


def classify_position(call, truth):
    alleles = call[2:4]
    if any(key[2:4] == alleles and filt in (".", "PASS") for key, filt in truth):
        return "same_ref_alt_pass_truth_record_at_anchor"
    if truth:
        return "different_or_filtered_truth_record_at_anchor"
    return "no_truth_record_at_anchor"


def audit(data):
    _, preparation_hash = ensure_prepared(data)
    directories = {}
    for release in RELEASES:
        path = data / "comparison" / release / "shared"
        check_score(path, preparation_hash, release, "shared")
        directories[release] = path
    fp_sets = {release: {key for key, _ in variants(path / "fp.vcf.gz")}
               for release, path in directories.items()}
    summary = {}
    for tested, other in (("v4.2.1", "v5.0q"), ("v5.0q", "v4.2.1")):
        only = fp_sets[tested] - fp_sets[other]
        order = {chrom: i for i, chrom in enumerate(AUTOSOMES)}
        per_type = {"snp": [], "indel": []}
        for key in sorted(only, key=lambda key: (order[key[0]], *key[1:])):
            alts = key[3].split(",")
            if len(alts) != 1 or not set(key[2] + alts[0]) <= set("ACGT"):
                continue
            sizes = len(key[2]), len(alts[0])
            variant = "snp" if sizes == (1, 1) else "indel" if sizes[0] != sizes[1] else None
            if variant and len(per_type[variant]) < 5:
                per_type[variant].append(key)
            if all(len(keys) == 5 for keys in per_type.values()):
                break
        selected = set(per_type["snp"] + per_type["indel"])
        other_tp_path = directories[other] / "tp.vcf.gz"
        other_tp = {key for key, _ in variants(other_tp_path) if key in selected}
        lookup = {}
        positions = {key[:2] for key in selected}
        for release, (truth, _) in RELEASES.items():
            by_pos = {site: [] for site in positions}
            for key, filt in variants(data / truth):
                if key[:2] in positions:
                    by_pos[key[:2]].append((key, filt))
            lookup[release] = by_pos
        summary[tested] = {
            "false_positive_query_records": len(fp_sets[tested]),
            "also_false_positive_in_other_release": len(fp_sets[tested] & fp_sets[other]),
            "false_positive_in_this_release_only": len(only),
            "other_true_positive_file_sha256": digest(other_tp_path),
            "sample": [{
                "class": variant, "chromosome": key[0], "position_1_based": key[1],
                "exact_query_record_in_other_tp_file": key in other_tp,
                "truth_records_at_same_anchor": {
                    release: classify_position(key, rows[key[:2]]) for release, rows in lookup.items()
                },
            } for variant, keys in per_type.items() for key in keys],
        }
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(audit(args.data), indent=2))


if __name__ == "__main__":
    main()
