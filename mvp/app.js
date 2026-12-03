"use strict";

const data = JSON.parse(document.querySelector("#demo-data").textContent);
const scopes = {
  all: "Each release’s regions",
  shared: "Shared regions",
  "shared-difficult": "Shared hard-to-map regions",
};
const variants = { snp: "SNVs", indel: "Indels" };
const metrics = { recall: "Recall", precision: "Precision" };
const state = { caseId: "HG002", scope: "all", variant: "indel", metric: "recall",
  node: "score-1", explore: false, shown: 12 };

const $ = (id) => document.getElementById(id);
const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (char) => (
  { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
const percent = (value) => new Intl.NumberFormat("en", {
  style: "percent", minimumFractionDigits: 3, maximumFractionDigits: 3,
}).format(value);
const count = (value) => new Intl.NumberFormat("en", { maximumFractionDigits: 2 }).format(value);
const points = (value) => new Intl.NumberFormat("en", {
  signDisplay: "always", minimumFractionDigits: 3, maximumFractionDigits: 3,
}).format(value * 100).replace("-", "−");
const className = (index) => index === 0 ? "old" : "new";

function activeCase() {
  return data.cases.find((item) => item.id === state.caseId);
}

function caseScores(item) {
  return item.releases.map((release) => {
    const scope = release.scopes[state.scope];
    return { label: release.label, ...scope, score: scope.metrics[state.variant] };
  });
}

function group(id, options, selected, available = () => true) {
  $(id).innerHTML = Object.entries(options).map(([key, text]) => {
    const isAvailable = available(key);
    return `<button type="button" data-key="${key}" aria-pressed="${selected === key}" ${
      isAvailable ? "" : 'disabled title="This region was not scored for this sample"'
    }>${escapeHtml(text)}</button>`;
  }).join("");
}

function renderCases() {
  $("case-list").innerHTML = data.cases.map((item) => `<button type="button"
    data-case="${item.id}" aria-pressed="${item.id === state.caseId}">
    <span class="case-id">${item.id}</span><span class="case-meta">${escapeHtml(item.family)}</span></button>`).join("");
}

function renderChart(scores) {
  const low = Math.min(0.95, Math.floor(Math.min(...scores.map((s) => s.score[state.metric])) * 20) / 20);
  $("chart-description").textContent = `${variants[state.variant]} · ${scopes[state.scope]}`;
  $("chart-content").innerHTML = `<div role="group" aria-label="${metrics[state.metric]} for old and new benchmark releases">
    ${scores.map((row, index) => {
      const value = row.score[state.metric];
      const width = Math.max(0, (value - low) / (1 - low) * 100);
      return `<button type="button" class="chart-row" data-score="score-${index}" title="Inspect score evidence">
        <span class="chart-name"><i class="swatch ${className(index)}" aria-hidden="true"></i>${escapeHtml(row.label)}</span>
        <span class="track" aria-hidden="true"><span class="track-fill ${className(index)}" style="width:${width}%"></span></span>
        <strong class="chart-number">${percent(value)}</strong></button>`;
    }).join("")}
    <div class="axis" aria-hidden="true"><span>${Math.round(low * 100)}%</span><span>100%</span></div></div>
    <p class="chart-caption">Chart range ${Math.round(low * 100)}–100%. Select a score node below for its run record.</p>`;
}

function renderCounts(scores) {
  const rows = [
    ["Assessed bases", (row) => count(row.bp)],
    ["Truth variants", (row) => count(row.score.truth_total)],
    ["Query variants", (row) => count(row.score.query_total)],
    ["False positives", (row) => count(row.score.FP)],
    ["False negatives", (row) => count(row.score.FN)],
  ];
  $("counts").innerHTML = `<table>
    <thead><tr><th scope="col">Measure</th>${scores.map((row) =>
      `<th scope="col">${escapeHtml(row.label)}</th>`).join("")}</tr></thead>
    <tbody>${rows.map(([label, getter]) => `<tr><th scope="row">${label}</th>${scores.map((row) =>
      `<td>${getter(row)}</td>`).join("")}</tr>`).join("")}</tbody>
  </table>`;
}

function traceNode(id, kind, label, classes = "") {
  const active = id === state.node;
  return `<button type="button" class="node ${classes} ${active ? "active" : ""}" data-node="${id}"
    aria-pressed="${active}"><span>${escapeHtml(kind)}</span><strong>${escapeHtml(label)}</strong></button>`;
}

function renderTrace(item, scores) {
  $("trace").innerHTML = `<div class="trace-wrap" aria-label="Connected benchmark inputs and outputs">
    ${traceNode("sample", "Sample", item.id, "via")}
    ${traceNode("query", "Fixed callset", "DRAGEN", "via")}
    <div class="branches">${scores.map((score, index) => `<div class="branch">
      ${traceNode(`release-${index}`, "GIAB release", score.label, `via ${className(index)}`)}
      ${traceNode(`mask-${index}`, "Assessed regions", `${(score.bp / 1e9).toFixed(3)} Gb`, "via")}
      ${traceNode(`score-${index}`, metrics[state.metric], percent(score.score[state.metric]))}
    </div>`).join("")}</div>
  </div>`;
  renderDetail(item, scores);
}

function sourceLink(source, label) {
  const url = new URL(source.url);
  if (url.protocol !== "https:") return "";
  return `<a href="${escapeHtml(url.href)}" target="_blank" rel="noopener noreferrer">${escapeHtml(label)} ↗</a>`;
}

function checksum(value) {
  return value ? `<p>SHA-256 <code>${escapeHtml(value)}</code></p>` : "";
}

function renderDetail(item, scores) {
  let content;
  if (state.node === "sample") {
    content = `<h3>Public human benchmark sample ${item.id}</h3>
      <p>${escapeHtml(item.family)}. Scoring uses the GRCh38 autosomes (chr1–chr22).</p>
      ${sourceLink({url: "https://www.nist.gov/programs-projects/genome-bottle"}, "Genome in a Bottle")}`;
  } else if (state.node === "query") {
    content = `<h3>Identical query callset in both runs</h3><p>${escapeHtml(item.caller)} · VCF sample ${escapeHtml(item.sampleLabel)}</p>
      ${sourceLink(item.query, "Published query VCF")} ${sourceLink(item.reference, "Pinned GRCh38 reference")}
      ${checksum(item.query.sha256)}`;
  } else {
    const [kind, index] = state.node.split("-");
    const release = item.releases[Number(index)];
    const row = scores[Number(index)];
    if (kind === "release") {
      content = `<h3>GIAB ${escapeHtml(release.label)}</h3><p>Benchmark truth variants and the matching released assessment BED.</p>
        ${sourceLink(release.truth, "Truth VCF")} ${sourceLink(release.bed, "Released assessment BED")}
        ${checksum(release.truth.sha256)}`;
    } else if (kind === "mask") {
      const notes = {
        all: "Autosomal bases assessed by this release’s own BED.",
        shared: "Intersection of the two autosomal assessment BEDs. Both scores use the same coordinates.",
        "shared-difficult": "Part of the shared assessment mask within the GIAB low-mappability or segmental-duplication stratum.",
      };
      content = `<h3>${scopes[state.scope]} · ${count(row.bp)} bases</h3>
        <p>${notes[state.scope]}</p>${sourceLink(release.bed, "Original release BED")}`;
      if (state.scope !== "all") content += sourceLink(item.releases[1 - Number(index)].bed, "Other release BED");
      if (state.scope === "shared-difficult") content += sourceLink(item.stratum, "GIAB difficulty stratum");
      content += checksum(row.mask_sha256);
    } else {
      content = `<h3>${escapeHtml(row.label)} · ${variants[state.variant]}</h3>
        <p>Recall ${percent(row.score.recall)} · Precision ${percent(row.score.precision)} · F1 ${percent(row.score.f1)}</p>
        <p>${escapeHtml(item.comparator)}. ${escapeHtml(item.policy)}</p>
        ${checksum(row.output[`${state.variant}_roc.tsv.gz`])}`;
    }
  }
  $("detail").innerHTML = content;
}

function renderAudit() {
  const item = activeCase();
  const scores = caseScores(item);
  $("case-title").textContent = `${item.id} benchmark audit`;
  $("case-subtitle").textContent = `One fixed callset, evaluated against GIAB ${item.releases[0].label} and ${item.releases[1].label}.`;
  $("case-family").textContent = item.family;
  $("hero-metric").textContent = `${metrics[state.metric]} change`;
  $("hero-value").textContent = `${points(scores[1].score[state.metric] - scores[0].score[state.metric])} pp`;
  $("hero-context").textContent = `Newer release minus older · ${variants[state.variant]}`;
  group("scopes", scopes, state.scope, (scope) => Boolean(item.releases[0].scopes[scope]));
  group("variants", variants, state.variant);
  group("metrics", metrics, state.metric);
  renderChart(scores);
  renderCounts(scores);
  renderTrace(item, scores);
}

function setView(view) {
  $("audit-view").hidden = view !== "audit";
  $("evidence-view").hidden = view !== "evidence";
  $("expander-view").hidden = view !== "expander";
  $("context-view").hidden = view !== "context";
  $("case-list").closest(".rail-section").hidden = view !== "audit";
  $("export").hidden = view !== "audit";
  $("section-title").textContent = ({audit: "Benchmark audit", evidence: "Evidence library", expander: "Graph expander", context: "Contextual graph"})[view];
  document.querySelectorAll("[data-view]").forEach((button) => {
    if (button.dataset.view === view) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  if (view === "evidence") renderPapers();
  if (view === "context") renderContext();
}

function exportAudit() {
  const item = activeCase();
  const json = {
    sample: item.id, scope: scopes[state.scope], variant_class: variants[state.variant],
    reference: item.reference, fixed_query: item.query, comparator: item.comparator, policy: item.policy,
    results: item.releases.map((release) => ({
      release: release.label, truth: release.truth, source_assessment_bed: release.bed,
      ...release.scopes[state.scope],
    })),
  };
  const href = URL.createObjectURL(new Blob([JSON.stringify(json, null, 2)], { type: "application/json" }));
  const link = document.createElement("a");
  link.href = href;
  link.download = `biomed-${item.id}-${state.scope}.json`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(href), 1000);
}

function terms(value) {
  return [...new Set(value.toLowerCase().match(/[\p{L}\d]+/gu) || [])];
}

const paperById = new Map(data.papers.map((paper) => [paper.id.toLowerCase(), paper]));
const paperByDoi = new Map(data.papers.filter((paper) => paper.doi).map((paper) => [paper.doi.toLowerCase(), paper]));
const paperByPmcid = new Map(data.papers.filter((paper) => paper.pmcid).map((paper) => [paper.pmcid.toLowerCase(), paper]));
let paperSearchIndex;
$("catalog-coverage").textContent = `${count(data.papers.length)} publication records · ${count(data.curatedCount)} curated in the evidence graph`;

function catalogIndex() {
  const index = new Map();
  for (const paper of data.papers) {
    const weights = new Map(terms([paper.field, paper.journal, paper.summary, ...(paper.concepts || [])].join(" "))
      .map((token) => [token, 1]));
    for (const token of terms(paper.title)) weights.set(token, (weights.get(token) || 0) + 3);
    for (const [token, weight] of weights) {
      if (!index.has(token)) index.set(token, []);
      index.get(token).push([paper, weight]);
    }
  }
  return index;
}

function searchPapers(query) {
  if (!query) return data.papers;
  const cleaned = query.toLowerCase().replace(/^(doi:\s*|https?:\/\/(dx\.)?doi\.org\/|pmid\s*:?\s*)/i, "");
  const exact = paperById.get(cleaned) || paperByDoi.get(cleaned) || paperByPmcid.get(cleaned);
  if (exact) return [exact];
  const tokens = terms(query);
  if (!tokens.length) return data.papers;
  paperSearchIndex ??= catalogIndex();
  const scores = new Map();
  for (const token of tokens) {
    for (const [paper, weight] of paperSearchIndex.get(token) || []) {
      scores.set(paper, (scores.get(paper) || 0) + weight);
    }
  }
  return [...scores].sort((a, b) => b[1] - a[1] || a[0].title.localeCompare(b[0].title))
    .map(([paper]) => paper);
}

function catalogLink(paper) {
  const doiOnly = paper.id.startsWith("doi:");
  const label = doiOnly ? `DOI ${paper.doi}` : paper.id.startsWith("PMC") ? paper.id : `PMID ${paper.id}`;
  const url = paper.url || (doiOnly ? `https://doi.org/${paper.doi}` : `https://pubmed.ncbi.nlm.nih.gov/${paper.id}/`);
  return sourceLink({url}, label);
}

function renderPapers() {
  const query = $("search").value.trim();
  const example = data.related.find((row) => row.id === $("example").value);
  const papers = state.explore && example
    ? example.destination.map((id) => paperById.get(id)).filter(Boolean)
    : searchPapers(query);
  $("evidence-status").textContent = papers.length === 0 ? "No papers matched. Try a different term."
    : state.explore ? `${papers.length} graph-selected papers`
    : `Showing ${Math.min(state.shown, papers.length)} of ${count(papers.length)} papers`;
  $("papers").innerHTML = papers.slice(0, state.shown).map((paper) => `<article class="card paper">
    <small>${escapeHtml([paper.field, paper.year].filter(Boolean).join(" · "))}</small>
    <h2>${escapeHtml(paper.title)}</h2><p>${escapeHtml(paper.summary || `Catalog metadata · ${paper.journal}`)}</p>
    ${catalogLink(paper)}
    ${Object.hasOwn(data.expander.nodes, `paper:${paper.id}`) ? `<button type="button" class="button paper-expand" data-paper-node="paper:${paper.id}">Expand connections</button>` : ""}</article>`).join("");
  $("more-papers").hidden = papers.length <= state.shown;
}

document.querySelectorAll("[data-view]").forEach((button) => {
  button.addEventListener("click", () => setView(button.dataset.view));
});
$("case-list").addEventListener("click", (event) => {
  const button = event.target.closest("[data-case]");
  if (!button) return;
  state.caseId = button.dataset.case;
  if (!activeCase().releases[0].scopes[state.scope]) state.scope = "all";
  state.node = "score-1";
  renderCases();
  renderAudit();
  $("case-list").querySelector(`[data-case="${state.caseId}"]`).focus();
});
for (const [id, property] of [["scopes", "scope"], ["variants", "variant"], ["metrics", "metric"]]) {
  $(id).addEventListener("click", (event) => {
    const button = event.target.closest("[data-key]");
    if (!button || button.disabled) return;
    state[property] = button.dataset.key;
    renderAudit();
    $(id).querySelector(`[data-key="${state[property]}"]`).focus();
  });
}
$("trace").addEventListener("click", (event) => {
  const node = event.target.closest("[data-node]");
  if (!node) return;
  state.node = node.dataset.node;
  $("trace").querySelectorAll("[data-node]").forEach((button) => {
    button.classList.toggle("active", button === node);
    button.setAttribute("aria-pressed", String(button === node));
  });
  const item = activeCase();
  renderDetail(item, caseScores(item));
});
$("chart-content").addEventListener("click", (event) => {
  const score = event.target.closest("[data-score]");
  if (!score) return;
  const node = $("trace").querySelector(`[data-node="${score.dataset.score}"]`);
  node.click();
  node.focus();
});
$("export").addEventListener("click", exportAudit);
$("search").addEventListener("input", () => {
  state.shown = 12;
  if (state.explore) setExplore(false);
  else renderPapers();
});
function setExplore(active) {
  state.explore = active;
  state.shown = 12;
  $("related-controls").hidden = !active;
  $("explore").setAttribute("aria-expanded", String(active));
  $("explore").textContent = active ? "Back to keyword results" : "Explore related evidence ↗";
  renderPapers();
}
$("explore").hidden = data.related.length === 0;
$("explore").addEventListener("click", () => setExplore(!state.explore));
$("example").innerHTML = data.related.map(({ id, question }) => `<option value="${escapeHtml(id)}">${escapeHtml(question)}</option>`).join("");
$("example").addEventListener("change", renderPapers);
$("more-papers").addEventListener("click", () => {
  state.shown += 12;
  renderPapers();
});
renderCases();
renderAudit();
