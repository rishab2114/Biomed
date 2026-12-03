"use strict";

const contextNames = {
  shares_assessment_scope: "Compare over shared assessment regions",
  uses_a_benchmark: "Use benchmark truth",
  defines_a_reference: "Define a reference",
  reports_a_metric: "Report accuracy",
  stratifies_a_result: "Stratify a result",
  compares_measurement_conditions: "Compare measurement conditions",
  quantifies_uncertainty: "Quantify uncertainty",
  documents_an_exclusion: "Document exclusions",
};
$("context-role").innerHTML = Object.entries(contextNames).map(([key, label]) =>
  `<option value="${key}">${escapeHtml(label)}</option>`).join("");

$("context-snapshot-label").hidden = !data.expandedContext;
const expandedGraph = data.expandedContext;
const semanticEdges = expandedGraph?.edges.filter((edge) => edge.relation === "semantic_neighbor") || [];
if (expandedGraph) {
  const size = Object.values(expandedGraph.nodes).filter((node) => node.type === "Paper").length;
  $("context-snapshot").querySelector('[value="expanded"]').textContent = `${size} abstracts · unreviewed suggestions`;
}
if (semanticEdges.length) {
  $("context-role").add(new Option("Similar abstracts", "semantic_neighbor"));
  const choices = [...new Set(semanticEdges.flatMap((edge) => [edge.from, edge.to]))];
  choices.sort((a, b) => expandedGraph.nodes[a].title.localeCompare(expandedGraph.nodes[b].title));
  for (const key of choices) $("context-paper").add(new Option(expandedGraph.nodes[key].title, key));
}

const reviewNames = {
  supported: "Supported in internal review",
  pending: "Awaiting review",
  insufficient: "Insufficient passage evidence",
  out_of_scope: "Wrong research context",
  unsupported: "Unsupported relationship",
};

function renderNeighbors() {
  const start = $("context-paper").value;
  const { nodes } = expandedGraph;
  const nearby = semanticEdges.filter((edge) => edge.from === start || edge.to === start)
    .sort((a, b) => b.similarity - a.similarity);
  $("context-description").textContent = `${nearby.length} nearby abstracts ranked by model similarity. Open the papers to assess the relationship.`;
  $("context-results").innerHTML = nearby.map((edge) => {
    const other = edge.from === start ? edge.to : edge.from;
    const paper = nodes[other];
    const passage = nodes[edge.passage_anchors[edge.from === other ? 0 : 1]];
    return `<article class="card paper">
      <small>Unreviewed similarity · abstract passage ${passage.index}</small>
      <h2>${escapeHtml(paper.title)}</h2>
      ${sourceLink({url: paper.source_url}, `Open abstract · PMID ${passage.pmid}`)}
      <button type="button" class="button" data-context-neighbor="${escapeHtml(other)}">Explore its neighbors</button>
      </article>`;
  }).join("");
}

function renderContext() {
  const role = $("context-role").value;
  $("context-paper-label").hidden = role !== "semantic_neighbor";
  $("context-snapshot").disabled = role === "semantic_neighbor";
  $("context-rejected").disabled = role === "semantic_neighbor";
  if (role === "semantic_neighbor") {
    $("context-snapshot").value = "expanded";
    renderNeighbors();
    return;
  }
  const expanded = $("context-snapshot").value === "expanded" && data.expandedContext;
  const { nodes, edges } = expanded || data.context;
  const item = nodes[`role:${role}`];
  const candidates = edges.filter((edge) => edge.relation === role && edge.status === "model_suggested");
  const included = candidates.filter((edge) => ["pending", "supported"].includes(edge.review.decision));
  const rejected = candidates.filter((edge) => !included.includes(edge));
  const matched = $("context-rejected").checked ? included.concat(rejected) : included;
  $("context-description").textContent = `${item.definition} ${included.length} candidates · ${rejected.length} excluded in review.`;
  $("context-results").innerHTML = matched.map((edge) => {
    const passage = nodes[edge.from];
    const paper = nodes[`paper:${passage.pmid}`];
    return `<article class="card paper">
      <small>${escapeHtml(reviewNames[edge.review.decision])} · abstract passage ${passage.index}</small>
      <h2>${escapeHtml(paper.title)}</h2>
      ${edge.review.rationale ? `<p>${escapeHtml(edge.review.rationale)}</p>` : ""}
      ${sourceLink({url: paper.source_url}, `Open abstract · PMID ${passage.pmid}`)}
      </article>`;
  }).join("") || "<p>No candidate passages met the screening criteria.</p>";
}

$("context-role").addEventListener("change", renderContext);

$("context-rejected").addEventListener("change", renderContext);
$("context-snapshot").addEventListener("change", renderContext);
$("context-paper").addEventListener("change", renderNeighbors);
$("context-results").addEventListener("click", (event) => {
  const button = event.target.closest("[data-context-neighbor]");
  if (!button) return;
  $("context-paper").value = button.dataset.contextNeighbor;
  renderNeighbors();
  $("context-paper").focus();
});
