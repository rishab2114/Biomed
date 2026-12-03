"use strict";

const network = data.expander;
const adjacency = new Map(Object.keys(network.nodes).map((id) => [id, []]));
for (const edge of network.edges) {
  adjacency.get(edge.from).push({ id: edge.to, edge, reverse: false });
  adjacency.get(edge.to).push({ id: edge.from, edge, reverse: true });
}
const graphState = { trail: ["sample:HG002"], filter: "All", limit: 8 };
const pageSize = 8;

function visibleNodeLink(id) {
  const node = network.nodes[id];
  return `<button class="button node-entry" type="button" data-start="${escapeHtml(id)}">
    <span>${escapeHtml(node.type)}</span> ${escapeHtml(node.title)}</button>`;
}

function searchNodes() {
  const tokens = terms($("node-search").value);
  if (!tokens.length) {
    $("node-results").innerHTML = data.cases.map((item) => visibleNodeLink(`sample:${item.id}`)).join("");
    return;
  }
  const found = Object.entries(network.nodes)
    .map(([id, node]) => {
      const name = node.title.toLowerCase();
      const titleTerms = new Set(terms(name));
      const noteTerms = new Set(terms(node.note));
      const score = tokens.reduce((total, token) => total +
        (titleTerms.has(token) ? 4 : token.length > 2 && name.includes(token) ? 2 : 0) +
        (noteTerms.has(token) ? 1 : 0) + (id === `paper:${token}` ? 12 : 0), 0);
      return { id, score };
    })
    .filter(({score}) => score > 0)
    .sort((a, b) => b.score - a.score || a.id.localeCompare(b.id))
    .slice(0, 7);
  $("node-results").innerHTML = found.length
    ? found.map(({id}) => visibleNodeLink(id)).join("")
    : '<p class="control-label">No matching nodes.</p>';
}

function expand(id, reset = false, backTo = null) {
  if (!Object.hasOwn(network.nodes, id)) return;
  if (reset) graphState.trail = [id];
  else if (backTo !== null) graphState.trail = graphState.trail.slice(0, backTo + 1);
  else if (graphState.trail.includes(id)) {
    graphState.trail = graphState.trail.slice(0, graphState.trail.indexOf(id) + 1);
  } else graphState.trail.push(id);
  graphState.filter = "All";
  graphState.limit = pageSize;
  setView("expander");
  renderNeighborhood();
  $("focus-title").focus();
}

function renderNeighborhood() {
  const id = graphState.trail.at(-1);
  const node = network.nodes[id];
  const neighbors = adjacency.get(id);
  const kinds = ["All", ...new Set(neighbors.map((entry) => network.nodes[entry.id].type))];
  const visible = neighbors.filter((entry) => graphState.filter === "All" ||
    network.nodes[entry.id].type === graphState.filter);
  $("node-trail").innerHTML = graphState.trail.map((key, index) => `
    <button type="button" class="trail-item" data-step="${index}"
      ${index === graphState.trail.length - 1 ? 'aria-current="step"' : ""}>
      ${escapeHtml(network.nodes[key].title)}</button>`).join('<span aria-hidden="true">›</span>');
  $("node-focus").innerHTML = `<div class="graph-focus">
    <span class="eyebrow">${escapeHtml(node.type)}</span>
    <h2 id="focus-title" tabindex="-1">${escapeHtml(node.title)}</h2>
    <p>${escapeHtml(node.note)}</p>
    ${node.url ? sourceLink(node, "Open source") : ""}
    ${node.audit ? '<button type="button" class="button" id="graph-open-audit">Open in benchmark audit ↗</button>' : ""}
  </div>`;
  group("node-filters", Object.fromEntries(kinds.map((kind) => [kind, kind])), graphState.filter);
  $("node-status").textContent = `${visible.length} ${visible.length === 1 ? "connection" : "connections"}`;
  $("node-neighbors").innerHTML = visible.slice(0, graphState.limit).map(({id: neighbor, edge, reverse}) => {
    const destination = network.nodes[neighbor];
    return `<article class="connection">
      <span class="relation"><span aria-hidden="true">${reverse ? "←" : "→"}</span>
        ${escapeHtml(edge.relation)}${reverse ? '<span class="direction"> incoming</span>' : ""}</span>
      <button type="button" class="node connection-node" data-neighbor="${escapeHtml(neighbor)}">
        <span>${escapeHtml(destination.type)}</span>
        <strong>${escapeHtml(destination.title)}</strong>
      </button>
      <p>${edge.url ? sourceLink(edge, edge.source) : escapeHtml(edge.source)}</p>
    </article>`;
  }).join("");
  $("more-neighbors").hidden = visible.length <= graphState.limit;
}

$("node-focus").addEventListener("click", (event) => {
  if (!event.target.closest("#graph-open-audit")) return;
  const destination = network.nodes[graphState.trail.at(-1)].audit;
  Object.assign(state, destination, {metric: "recall"});
  renderCases();
  renderAudit();
  setView("audit");
  $("trace").querySelector(`[data-node="${state.node}"]`).focus();
});
$("node-search").addEventListener("input", searchNodes);
$("node-results").addEventListener("click", (event) => {
  const link = event.target.closest("[data-start]");
  if (link) expand(link.dataset.start, true);
});
$("node-neighbors").addEventListener("click", (event) => {
  const link = event.target.closest("[data-neighbor]");
  if (link) expand(link.dataset.neighbor);
});
$("node-trail").addEventListener("click", (event) => {
  const button = event.target.closest("[data-step]");
  if (button) expand(graphState.trail[Number(button.dataset.step)], false, Number(button.dataset.step));
});
$("node-filters").addEventListener("click", (event) => {
  const button = event.target.closest("[data-key]");
  if (!button) return;
  graphState.filter = button.dataset.key;
  graphState.limit = pageSize;
  renderNeighborhood();
  $("node-filters").querySelector(`[data-key="${graphState.filter}"]`).focus();
});
$("more-neighbors").addEventListener("click", () => {
  graphState.limit += pageSize;
  renderNeighborhood();
  const next = $("node-neighbors").children[graphState.limit - pageSize];
  if (next) next.querySelector("button").focus();
});
$("expand-case").addEventListener("click", () => expand(`sample:${activeCase().id}`, true));
$("papers").addEventListener("click", (event) => {
  const button = event.target.closest("[data-paper-node]");
  if (button) expand(button.dataset.paperNode, true);
});
searchNodes();
renderNeighborhood();
