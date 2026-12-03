"""Unblind saved rule-based proposal cards and summarize screening outcomes."""

import argparse
import json
from pathlib import Path


KNOWN = {"Q09": {"37165242", "39397114"}, "Q10": {"38071244"}}


def read(path):
    return json.loads(path.read_text())


def summarize(audit, cards, baseline, new_pmids, known_available):
    by_id = {item["packet_id"]: item for item in cards}
    if len(cards) != 30 or len(by_id) != 30 or len(audit) != 30 or (
            set(by_id) != {row["packet_id"] for row in audit}):
        raise ValueError("expected 30 unique matching masked proposal packets")
    for row in audit:
        card = by_id[row["packet_id"]]
        if row["pmids"] != card.get("source_pmids"):
            raise ValueError("proposal citations do not match the packet key")
    outcomes = {}
    for arm in ("graph", "keyword", "popularity"):
        rows = [row for row in audit if row["arm"] == arm]
        eligible = [by_id[row["packet_id"]] for row in rows]
        if any(row["question_id"] != card["task"] for row, card in zip(rows, eligible)):
            raise ValueError("task IDs do not match the packet key")
        designs = [card for card in eligible if "roles_with_matches" in card]
        if len(designs) != 8:
            raise ValueError("expected eight design cards per retrieval arm")
        both = [c for c in designs if c["roles_with_matches"] == c["roles_required"]]
        outcomes[arm] = {
            "design_cards": len(designs),
            "both_roles_matched": len(both),
            "both_roles_and_multiple_articles": sum(c["distinct_source_records"] >= 2 for c in both),
            "explicit_missing_input_or_check": sum(bool(c["input_to_verify"]) for c in designs),
            "exact_prior_work_control_hits": sum(bool(set(row["pmids"]) & KNOWN.get(row["question_id"], set()))
                                                  for row in rows) if known_available else None,
            "questions_with_changed_sources_vs_original": sum(
                set(row["pmids"]) != set(baseline[row["question_id"], arm]) for row in rows
            ) if new_pmids else None,
            "new_article_slots_vs_original": sum(len(set(row["pmids"]) & new_pmids) for row in rows)
            if new_pmids else None,
            "questions_with_a_random_addition": sum(bool(set(row["pmids"]) & new_pmids) for row in rows)
            if new_pmids else None,
            "cards_where_an_added_paper_matched_evidence": sum(
                any(match["pmid"] in new_pmids for group in card["evidence"].values() for match in group)
                for card in designs
            ) if new_pmids else None,
            "question_results": {card["task"]: {"packet_id": card["packet_id"],
                                                "role_hits": card["roles_with_matches"],
                                                "distinct_source_records": card["distinct_source_records"]}
                                 for card in designs},
        }
    return outcomes


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--original-audit", type=Path, required=True)
    for corpus in ("original", "alternate", "expanded"):
        cli.add_argument(f"--{corpus}-cards", type=Path, required=True)
        if corpus != "original":
            cli.add_argument(f"--{corpus}-audit", type=Path, required=True)
    cli.add_argument("--expanded-corpus", type=Path, required=True)
    args = cli.parse_args()
    baseline = {(r["question_id"], r["arm"]): r["pmids"] for r in read(args.original_audit)["records"]}
    new_pmids = {p["id"] for p in read(args.expanded_corpus) if p.get("scope", "").startswith("random_")}
    report = {}
    for corpus in ("original", "alternate", "expanded"):
        report[corpus] = summarize(read(getattr(args, f"{corpus}_audit"))["records"],
                                   read(getattr(args, f"{corpus}_cards"))["cards"],
                                   baseline, new_pmids if corpus == "expanded" else set(),
                                   corpus != "alternate")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
