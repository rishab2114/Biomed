# Phase 2A — autonomous discovery mapping (2026-12-10)

This is a new workstream extending, not replacing, the December 1 Phase 2 benchmark plan. Objective: identify overlooked, scientifically compatible research combinations without a user-supplied question or a fixed catalog of proposal methods.

## Stage A: implemented development baseline

Run from root:
```sh
node research/autonomous_discovery.mjs --self-test
node research/autonomous_discovery.mjs research/papers.json /tmp/biomed-discovery.json 1000
```
Node 18+, no external dependencies. The mapper enumerates absent direct concept pairs with two-hop co-occurrence paths and at least one distinct cross-scope source witness for each path. It uses normalized concept strings, deduplicates PMID/DOI, and downweights high-degree bridge terms. It ranks the identical eligible candidate set by graph evidence and by endpoint popularity. It returns source IDs, links, bridge scores and explicit unreviewed states. Neither absent co-occurrence nor cross-scope support proves novelty or scientific compatibility.

Development run: 200 unique curated records, 83 tagged concepts, 189 eligible pairs. Graph and popularity share 2/20 top-ranked candidates; both return all 189 at the target cap of 1,000. Three fixture checks passed using the same JavaScript functions in the execution sandbox (not the Node CLI wrapper). The saved pilot contains the top 25 per arm and source lookup, not every ranked row; the command regenerates full outputs. Corpus blob: b9721fe488574334c50d5f4bb48b91b656b82e62. No independent scientific judgments were made.

## Stage B: full corpus and typed links (next)

1. Freeze 10,000-paper manifest and nested graph snapshot; bind source XML, encoder, graph, extraction, seeds and software hashes in a run manifest. Audit provenance and source rights. The 200 curated tags are development only, not a scalable text extractor.
2. Extract typed method, limitation, result, comparator, material, organism, domain, endpoint and evidence polarity from source passages. Attach exact locators, hashes, publication dates and source lineage. Validate source match, scientific context and conflicting evidence; separate analogies from demonstrated claims.
3. Enumerate missing typed edges, method-to-limitation transfers, contradictions under matched conditions and multi-source compositions. Use bounded two/three-hop paths and suppress hub-only connections. Retain all candidate scores and rejection reasons. Target up to 1,000 candidates per arm; report actual counts and computational budget.
4. Generate structured hypotheses using identical optional LLM planner and prompt for every matched retrieval arm. Inputs, comparator, controls, outcome and falsifier required. Check incompatible modalities, source entailment, counterevidence, duplicated evidence lineages and feasibility. Do not treat generic concept co-occurrence as evidence of a causal relation.
5. Search prior art using documented synonyms and relationship-level queries. No-hit means no match under the query, not proof of novelty. Review actual source passages and abstain if inaccessible.

## Stage C: evaluation and promotion

Freeze seed corpus and output budget before comparing typed graph, hybrid retrieval plus the same planner, lexical/popularity, LLM-only (report evidence-access differences), and degree-preserving rewired graph. Use matched candidate and evidence budgets where possible; compare computation/cost separately. Hold out source families, use temporal rediscovery separately from open-ended discovery, blind two independent reviewers to arm identities, retain adjudication. Main outcome: supported, feasible, potentially overlooked proposals per 100 reviewed candidates; separately measure provenance precision, verified prior-art duplication, novelty uncertainty, testability, coverage, cost and reviewer agreement. Pre-register sample size and promotion threshold before independent review; no promotion for any confirmed critical provenance/compatibility defect in accepted proposals. No claim of discovery until source validation and prospective testing. Initial development results do not establish graph superiority.

## Current blockers

10,000-paper full run and full-text source checks not executed in this session; source XML, pinned embeddings and typed extraction pipeline were not available in the execution sandbox. No LLM or new model trained. The existing graph archive is not being modified. The existing passage-ranking improvement remains necessary for Stage B.

## Stage B1 — existing nested graph traversal (executed 2026-12-10)

The earlier 200-paper concept mapper is an auxiliary baseline, not the new architecture. This stage actually consumes the existing archived 10,000-paper graph: compressed node manifest and NPZ edge arrays. It does not create a replacement graph.

```sh
node research/nested_discovery.mjs research/fulltext_graph_nodes.jsonl.gz research/fulltext_graph_edges.npz /tmp/nested-discovery.json 0.75 1000
```

The code checks paper and representative index alignment: all 21,327 within-paper edges join different section roles of the same paper; all 248,179 cross-paper edges join different papers connected by the outer graph, with no duplicate pairs. The 39,389 unique outer links reconcile with the prior inventory. For each Results representative, enumerate Methods and Discussion neighbors from two different other papers, rank by weaker link cosine (ties by sum, bridge degree, stable index), and preserve exact archived locators and hashes. These are section-role paths, **not** verified limitation, causal or scientific relations.

| Cutoff | Retained cross edges | Eligible three-paper paths | Returned | Unique papers in returned paths |
| --- | ---: | ---: | ---: | ---: |
| 0.75 | 9,900 | 979 | 979 | 1,230 |
| 0.65 | 107,057 | 91,426 | 1,000 | 1,258 |

The graph archive holds 26,672 semantic representatives, not embeddings for all 1,355,025 passages. The count difference demonstrates sensitivity to the edge cutoff, not increased discovery quality. The execution sandbox decoded and traversed the actual compressed GitHub blobs using the same mapping functions as the committed Node script; the Node wrapper itself was not executed locally. The [receipt](nested_discovery_pilot.json) preserves summary counts, the top 100 strict candidates and both source blob IDs. The CLI regenerates all ranked candidates up to its requested cap and includes SHA-256 file fingerprints.

Next priority: retrieve the exact candidate passages, match source hashes using the archive's original extraction procedure, then label actual method, finding, limitation and qualifiers. Reject unsupported scientific links and duplicate lineages, search prior art, and draft an executable experimental comparison only for verified candidates. Compare against matched direct retrieval and degree-preserving rewiring; no scientific hypothesis or novelty claim from path counts alone. Raw XML and encoder artifacts remain unavailable in this execution environment, so no text entailment, fresh embeddings, full-passage search or independent validation was performed.
