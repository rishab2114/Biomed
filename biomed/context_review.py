"""Bind evidence classifications to the passage and relation that were reviewed."""


REVIEW_DECISIONS = {"supported", "insufficient", "out_of_scope", "unsupported"}


def bind_reviews(graph, reviews):
    """Validate the recorded reviews and keep model scores distinct from judgments."""
    indexed = {}
    for item in reviews:
        key = item["source"], item["target_relation"]
        if key in indexed or item["assessment"] not in REVIEW_DECISIONS or not item["rationale"].strip():
            raise ValueError(f"Invalid or repeated review: {key}")
        indexed[key] = item
    edges = []
    for edge in graph["edges"]:
        if edge.get("status") != "model_suggested":
            edges.append(edge)
            continue
        key = edge["from"], edge["relation"]
        node = graph["nodes"][edge["from"]]
        review = indexed.pop(key, None)
        if review and (
            review["paper"], review["passage_index"], review["source_sha256"], review["similarity"]
        ) != (node["pmid"], node["index"], node["sha256"], edge["similarity"]):
            raise ValueError(f"Review refers to different evidence: {key}")
        edges.append({
            **edge,
            "review": {
                "decision": review["assessment"] if review else "pending",
                "rationale": review["rationale"] if review else "",
            },
        })
    if indexed:
        raise ValueError(f"Review points to an unknown edge: {next(iter(indexed))}")
    return {**graph, "edges": edges}
