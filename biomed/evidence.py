"""Validate Phase 2 experiment cards against a frozen source packet."""

from datetime import date


REQUIRED = (
    "experiment_id", "question", "workflow", "reference_build", "truth_release",
    "stratum_release", "variant_class", "comparator", "metric", "falsifier",
)


def check_card(card, papers, documents):
    """Check structure and exact spans. Scientific interpretation remains a review step."""
    errors = []
    pending = []
    for field in REQUIRED:
        if not isinstance(card.get(field), str) or not card[field].strip():
            pending.append(f"missing {field}")
    samples = card.get("samples")
    if (not isinstance(samples, list) or len(samples) != 2
            or any(not isinstance(item, str) or not item for item in samples)
            or samples[0] == samples[1]):
        errors.append("two distinct sample identifiers are required")

    raw_cutoff = card.get("source_cutoff")
    cutoff = None
    if raw_cutoff:
        try:
            cutoff = date.fromisoformat(raw_cutoff)
        except (TypeError, ValueError):
            errors.append("source_cutoff must be an ISO date")
    if cutoff is None:
        pending.append("missing valid source cutoff")

    evidence = card.get("evidence")
    lineages = set()
    if not isinstance(evidence, list) or not evidence:
        pending.append("missing source evidence")
    else:
        for item in evidence:
            if not isinstance(item, dict):
                errors.append("invalid evidence entry")
                continue
            pmid = item.get("pmid")
            if not isinstance(pmid, str) or pmid not in papers:
                errors.append(f"unregistered PMID: {pmid!r}")
                continue
            paper_date, lineage = papers[pmid]
            if cutoff and paper_date > cutoff:
                errors.append(f"source {pmid} is after the cutoff")
            if lineage:
                lineages.add(lineage)
            else:
                pending.append(f"source lineage unverified for {pmid}")
            quote = item.get("quote")
            if not isinstance(quote, str) or not quote.strip():
                pending.append(f"source span missing for {pmid}")
            elif pmid not in documents:
                pending.append(f"source text unavailable for {pmid}")
            elif " ".join(quote.split()) not in " ".join(documents[pmid].split()):
                errors.append(f"span does not occur in source {pmid}")

    if len(lineages) < 2:
        pending.append("fewer than two distinct source lineages")
    if not card.get("counterevidence"):
        pending.append("missing counterevidence or documented search")
    return {
        "status": "rejected" if errors else "needs_review" if pending else "checks_passed",
        "errors": errors,
        "pending": pending,
        "source_lineages": sorted(lineages),
    }
