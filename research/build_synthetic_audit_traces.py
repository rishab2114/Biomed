"""Generate labelled event-swap fixtures for a software evidence workflow."""

import json
from pathlib import Path
import random


SEED = 20261201
EVENTS = (
    ("request", ("sample", "reference")),
    ("query_record", ("sample", "reference")),
    ("truth_record", ("sample", "reference", "release")),
    ("reference_record", ("reference",)),
    ("old_region", ()),
    ("new_region", ()),
    ("intersection_region", ("region",)),
    ("difficult_region", ()),
    ("assessed_region", ("region",)),
    ("query_validation", ()),
    ("truth_validation", ()),
    ("software_version", ("software",)),
    ("scoring_policy", ()),
    ("run", ("sample", "reference", "release", "region", "software")),
    ("snv_summary", ("run",)),
    ("indel_summary", ("run",)),
    ("receipt", ("run", "region", "software")),
    ("comparison", ("run",)),
    ("claim", ("run",)),
    ("review", ("run",)),
)
FAULTS = (
    ("query_record", "sample"),
    ("truth_record", "release"),
    ("reference_record", "reference"),
    ("assessed_region", "region"),
    ("receipt", "software"),
    ("claim", "run"),
)


def problems(trace):
    """Check event order and the provenance joins needed to audit a claim."""
    events = trace["events"]
    if [event["type"] for event in events] != [name for name, _ in EVENTS]:
        return ["event_order"]
    actual = {event["type"]: event["keys"] for event in events}
    run = actual["run"]
    run_id = trace["run_id"]
    return [
        f"{event}.{key}"
        for event, keys in EVENTS if event != "run"
        for key in keys
        if actual[event].get(key) != (run_id if key == "run" else run[key])
    ]


def generate(seed=SEED):
    rng = random.Random(seed)
    for family_index in range(12):
        family = f"synthetic-family-{family_index:02}"
        split = "development" if family_index < 8 else "synthetic_holdout"
        templates = [
            (
                f"{family}/template-{index}",
                {
                    event: {
                        "stage": ("recorded", "reviewed", "verified")[(index + ordinal) % 3],
                        "channel": ("registry", "workflow log", "receipt")[(index * 2 + ordinal) % 3],
                    }
                    for ordinal, (event, _) in enumerate(EVENTS)
                },
            )
            for index in range(5)
        ]
        for index in range(6):
            run_id = f"{family}/combination-{index}"
            shared = {key: f"{family}/{key}-{index}" for key in
                      ("sample", "reference", "release", "region", "software")}
            shared["run"] = run_id
            donor_order = rng.sample(templates, len(templates))
            events = []
            for ordinal, (event, keys) in enumerate(EVENTS):
                donor_id, donor_events = donor_order[ordinal % len(donor_order)]
                events.append({
                    "type": event, "donor_template": donor_id, "metadata": donor_events[event],
                    "keys": {key: shared[key] for key in keys},
                })
            base = {"split": split, "family": family, "run_id": run_id}
            valid = {**base, "id": f"{run_id}/valid", "expected_problems": [], "events": events}
            event, key = FAULTS[index]
            corrupted = [
                {**record, "keys": {**record["keys"], key: f"{family}/alternative-{key}"}}
                if record["type"] == event else record
                for record in events
            ]
            invalid = {**base, "id": f"{run_id}/hard-negative",
                       "expected_problems": [f"{event}.{key}"], "events": corrupted}
            for trace in (valid, invalid):
                if len({item["donor_template"] for item in trace["events"]}) != 5:
                    raise ValueError(f"Insufficient donor diversity: {trace['id']}")
                if problems(trace) != trace["expected_problems"]:
                    raise ValueError(f"Fixture label disagrees with audit joins: {trace['id']}")
                yield trace


if __name__ == "__main__":
    path = Path(__file__).with_name("synthetic_audit_traces.jsonl")
    traces = list(generate())
    path.write_text("".join(json.dumps(trace, separators=(",", ":")) + "\n" for trace in traces))
    print(f"Wrote {len(traces)} labelled traces of {len(EVENTS)} events")
