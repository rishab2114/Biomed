"use strict";

const experiment = JSON.parse(document.querySelector("#study-data").textContent);
const byId = (id) => document.getElementById(id);
const esc = (value) => String(value).replace(/[&<>"']/g, (char) => (
  {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[char]);
const session = { reviewer: "", seat: "", cursor: 0, started: 0, picked: new Set(), answers: [] };

function current() {
  return experiment.assignments[session.seat][session.cursor];
}

function selectable(fact) {
  return `<button type="button" class="button record" data-record="${esc(fact.id)}" aria-pressed="false">
    <strong class="record-head">${esc(fact.title)}</strong><span>${esc(fact.text)}</span></button>`;
}

function showTask() {
  const assignment = current();
  if (!assignment) {
    byId("active").hidden = true;
    byId("finished").hidden = false;
    byId("download").focus();
    return;
  }
  const task = experiment.tasks[assignment.id];
  byId("progress").textContent = `TASK ${session.cursor + 1} OF ${experiment.assignments[session.seat].length}`;
  byId("case-title").textContent = `${task.sample} comparison`;
  byId("claim").textContent = task.claim;
  byId("view-label").textContent = assignment.view === "graph" ? "Evidence graph" : "Flat report";
  const graph = assignment.view === "graph";
  byId("records").innerHTML = `${graph ? `<p class="graph-root">${esc(task.sample)} → Two benchmark runs</p>` : ""}
    <div class="record-grid">${["A", "B"].map((side) => `<div class="${graph ? "branch-line" : ""}">
      <p class="record-head">Run ${side}</p>
      ${task.facts.filter((fact) => fact.side === side).map((fact) => graph
        ? `<details><summary>${esc(fact.title)}</summary>${selectable(fact)}</details>`
        : selectable(fact)).join("")}</div>`).join("")}</div>`;
  session.picked = new Set();
  byId("decision-form").reset();
  byId("selection-status").textContent = "Select two evidence records.";
  byId("case-title").focus();
  session.started = performance.now();
}

byId("start-form").addEventListener("submit", (event) => {
  event.preventDefault();
  session.reviewer = byId("reviewer").value.trim();
  session.seat = byId("seat").value;
  if (!Object.hasOwn(experiment.assignments, session.seat)) return;
  byId("setup").hidden = true;
  byId("active").hidden = false;
  showTask();
});

byId("records").addEventListener("click", (event) => {
  const button = event.target.closest("[data-record]");
  if (!button) return;
  const id = button.dataset.record;
  if (session.picked.has(id)) session.picked.delete(id);
  else if (session.picked.size < 2) session.picked.add(id);
  else {
    byId("selection-status").textContent = "Two records selected. Deselect one before choosing another.";
    return;
  }
  button.setAttribute("aria-pressed", String(session.picked.has(id)));
  byId("selection-status").textContent = `${session.picked.size} of two evidence records selected.`;
});

byId("decision-form").addEventListener("submit", (event) => {
  event.preventDefault();
  if (session.picked.size !== 2) {
    byId("selection-status").textContent = "Select exactly two evidence records before continuing.";
    return;
  }
  const choice = new FormData(event.currentTarget).get("decision");
  if (choice !== "accept" && choice !== "reject") return;
  session.answers.push({
    ...current(), decision: choice, evidence: [...session.picked].sort(),
    elapsed_ms: Math.round(performance.now() - session.started),
  });
  session.cursor++;
  showTask();
});

byId("download").addEventListener("click", () => {
  const response = {
    fingerprint: experiment.fingerprint, reviewer: session.reviewer, seat: session.seat,
    answers: session.answers,
  };
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([JSON.stringify(response, null, 2)], {type:"application/json"}));
  link.download = `biomed-review-${session.seat}-${session.reviewer}.json`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
});
