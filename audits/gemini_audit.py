"""Independent whole-repository audit by Gemini, with proposed edits that are checked before anything changes.

Three steps, each a separate command so a person (or Claude Code) stands between the model and the files:

  python3 -m audits.gemini_audit run      # send the repository to Gemini, save audits/gemini/<date>/audit.json
  python3 -m audits.gemini_audit review   # check every proposed edit applies cleanly; write AUDIT.md and edits.patch
  python3 -m audits.gemini_audit apply E3 E7   # apply only the named edits to the working tree

What is sent: every git-tracked text file (code, Markdown, configuration, and JSON/JSONL up to --max-json-bytes).
Larger data files are listed by path, size and SHA-256 only. Nothing outside git is sent, so local review
assignments, caches and credentials stay local. The request sets store=False, so Google does not keep the
interaction for later retrieval.

Needs GEMINI_API_KEY (or a credential injected by a proxy) and `pip install google-genai`.
"""

import argparse
import difflib
import hashlib
import json
import os
import subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "audits" / "gemini"
MODEL = "gemini-4-neon"
TEXT = {".py", ".md", ".yml", ".yaml", ".toml", ".txt", ".cfg", ".patch", ".html", ".js", ".css", ".sha256"}
DATA = {".json", ".jsonl"}

INSTRUCTIONS = """You are an independent auditor of a research software repository called BioMed. Another AI agent \
(Claude Code) wrote much of the recent work. Do not defer to it: your value is in finding what it and the owner missed.

Audit the whole repository and report:
1. An overview: what the project claims, what evidence supports each main claim, and how strong that evidence is.
2. Findings, most severe first. Look for: claims in Markdown that the committed receipts or code do not support; \
statistical errors (wrong tests, multiple comparisons, post hoc choices presented as planned, leakage between \
development and evaluation data); bugs and nondeterminism in code; reproducibility gaps; mismatches between \
DISCUSSION.md, reports and aggregates; prior work the project should cite or compare against (use Google Search and \
give URLs). Each finding must name the file(s) and quote the exact text or code involved.
3. Proposed edits that fix findings. Each edit is an exact find-and-replace in one file: `old_text` must be copied \
character for character from the file and must occur exactly once; keep edits small. Never edit receipts, \
aggregates, caches, MANIFEST.sha256 or preregistration files; propose a DISCUSSION.md entry instead.
4. A signed DISCUSSION.md debate entry in the repository's format (Position / Reasoning / Evidence / What would \
change my mind), signed "Gemini (independent audit) · <date>", replying to the thread(s) you disagree with most.

Say plainly when something is wrong. Do not pad with praise. If you are unsure, say so and say what would settle it."""

SCHEMA = {
    "type": "object",
    "properties": {
        "overview": {"type": "string"},
        "claims": {"type": "array", "items": {"type": "object", "properties": {
            "claim": {"type": "string"}, "where": {"type": "string"},
            "evidence_strength": {"type": "string", "enum": ["strong", "moderate", "weak", "unsupported"]},
            "why": {"type": "string"}}, "required": ["claim", "where", "evidence_strength", "why"]}},
        "findings": {"type": "array", "items": {"type": "object", "properties": {
            "id": {"type": "string"},
            "severity": {"type": "string", "enum": ["critical", "major", "minor", "note"]},
            "area": {"type": "string"}, "files": {"type": "array", "items": {"type": "string"}},
            "quote": {"type": "string"}, "problem": {"type": "string"}, "recommendation": {"type": "string"},
            "sources": {"type": "array", "items": {"type": "string"}}},
            "required": ["id", "severity", "area", "files", "problem", "recommendation"]}},
        "edits": {"type": "array", "items": {"type": "object", "properties": {
            "id": {"type": "string"}, "finding": {"type": "string"}, "file": {"type": "string"},
            "old_text": {"type": "string"}, "new_text": {"type": "string"}, "rationale": {"type": "string"}},
            "required": ["id", "finding", "file", "old_text", "new_text", "rationale"]}},
        "discussion_entry": {"type": "string"},
    },
    "required": ["overview", "claims", "findings", "edits", "discussion_entry"],
}
PROTECTED = ("benchmarks/receipts/", "benchmarks/aggregate/", "MANIFEST.sha256", "research/PREREG_",
             "research/pubmed_novelty_cache.json")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bundle(max_json_bytes):
    """Return (text sent to the model, manifest of what was sent and what was only listed)."""
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    parts, sent, listed = [], [], []
    for name in sorted(files):
        path = ROOT / name
        if not path.is_file():
            continue
        size = path.stat().st_size
        suffix = path.suffix.lower()
        if suffix in TEXT or (suffix in DATA and size <= max_json_bytes):
            try:
                body = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                listed.append({"path": name, "bytes": size, "sha256": sha256(path)})
                continue
            parts.append(f"===== FILE: {name} =====\n{body}")
            sent.append(name)
        else:
            listed.append({"path": name, "bytes": size, "sha256": sha256(path)})
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    index = "\n".join(f"{f['path']}  {f['bytes']} bytes  sha256 {f['sha256']}" for f in listed)
    text = (f"Repository snapshot at commit {head}.\n\n===== DATA FILES NOT INCLUDED (listed only) =====\n{index}\n\n"
            + "\n\n".join(parts))
    return text, {"commit": head, "sent": sent, "listed_only": listed, "characters": len(text)}


def run(args):
    from google import genai

    text, manifest = bundle(args.max_json_bytes)
    if args.dry_run:
        print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in manifest.items()}, indent=1))
        return
    client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
    interaction = client.interactions.create(
        model=args.model,
        system_instruction=INSTRUCTIONS,
        input=text,
        tools=[{"type": "google_search"}],
        response_format={"type": "text", "mime_type": "application/json", "schema": SCHEMA},
        generation_config={"max_output_tokens": 65536, "thinking_level": "high"},
        store=False,
    )
    folder = OUT / args.label
    folder.mkdir(parents=True, exist_ok=True)
    audit = json.loads(interaction.output_text)
    usage = getattr(interaction, "usage", None)
    record = {"model": args.model, "date": args.label, "repository": manifest | {"sent": len(manifest["sent"])},
              "usage": usage.model_dump() if hasattr(usage, "model_dump") else str(usage), "audit": audit}
    (folder / "audit.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (folder / "sent_files.txt").write_text("\n".join(manifest["sent"]) + "\n", encoding="utf-8")
    print(f"Saved {folder.relative_to(ROOT)}/audit.json: {len(audit['findings'])} findings, "
          f"{len(audit['edits'])} proposed edits. Next: python3 -m audits.gemini_audit review")


def check_edit(edit):
    """Return (status, reason, diff). Status is 'applies' or 'rejected'."""
    name = edit["file"]
    if name.startswith(PROTECTED):
        return "rejected", "protected file (receipts, aggregates, caches, manifest, preregistrations)", ""
    path = (ROOT / name).resolve()
    if ROOT not in path.parents or not path.is_file():
        return "rejected", "file not found in the repository", ""
    body = path.read_text(encoding="utf-8")
    hits = body.count(edit["old_text"])
    if hits != 1:
        return "rejected", f"old_text occurs {hits} times (must be exactly once)", ""
    after = body.replace(edit["old_text"], edit["new_text"], 1)
    diff = "".join(difflib.unified_diff(body.splitlines(True), after.splitlines(True), f"a/{name}", f"b/{name}"))
    return "applies", "", diff


def latest(label):
    folder = OUT / label if label else max((p for p in OUT.iterdir() if (p / "audit.json").exists()), default=None)
    if folder is None or not (folder / "audit.json").exists():
        raise SystemExit("No saved audit. Run `python3 -m audits.gemini_audit run` first.")
    return folder, json.loads((folder / "audit.json").read_text(encoding="utf-8"))


def review(args):
    folder, record = latest(args.label)
    audit = record["audit"]
    lines = [f"# Gemini audit, {record['date']}", "",
             f"Model `{record['model']}`; repository commit `{record['repository']['commit']}`; "
             f"{record['repository']['sent']} files sent, {len(record['repository']['listed_only'])} data files "
             "listed by checksum only. Unedited model output: [audit.json](audit.json). The findings below are "
             "the auditor's claims; each needs checking before it is acted on.", "", "## Overview", "",
             audit["overview"], "", "## Claims and evidence", "", "| Claim | Where | Evidence | Why |",
             "| --- | --- | --- | --- |"]
    for c in audit["claims"]:
        lines.append(f"| {c['claim']} | {c['where']} | {c['evidence_strength']} | {c['why']} |".replace("\n", " "))
    lines += ["", "## Findings", ""]
    for f in audit["findings"]:
        lines += [f"### {f['id']} · {f['severity']} · {f['area']}", "", f"Files: {', '.join(f['files'])}", ""]
        if f.get("quote"):
            lines += ["> " + f["quote"].replace("\n", "\n> "), ""]
        lines += [f"**Problem.** {f['problem']}", "", f"**Recommendation.** {f['recommendation']}", ""]
        if f.get("sources"):
            lines += ["Sources: " + " · ".join(f["sources"]), ""]
    lines += ["## Proposed edits", "", "| Edit | Finding | File | Mechanical check | Rationale |",
              "| --- | --- | --- | --- | --- |"]
    patch = []
    for e in audit["edits"]:
        status, reason, diff = check_edit(e)
        lines.append(f"| {e['id']} | {e['finding']} | `{e['file']}` | {status}{': ' + reason if reason else ''} | "
                     f"{e['rationale']} |".replace("\n", " "))
        if diff:
            patch.append(f"# {e['id']} ({e['finding']})\n{diff}")
    lines += ["", "A mechanical pass means only that the text matches; it does not mean the edit is correct.", "",
              "## Proposed DISCUSSION.md entry (not yet added)", "", audit["discussion_entry"], ""]
    (folder / "AUDIT.md").write_text("\n".join(lines), encoding="utf-8")
    (folder / "edits.patch").write_text("\n".join(patch), encoding="utf-8")
    print(f"Wrote {folder.relative_to(ROOT)}/AUDIT.md and edits.patch")


def apply(args):
    _, record = latest(args.label)
    edits = {e["id"]: e for e in record["audit"]["edits"]}
    for edit_id in args.ids:
        edit = edits.get(edit_id)
        if edit is None:
            raise SystemExit(f"No edit {edit_id}")
        status, reason, _ = check_edit(edit)
        if status != "applies":
            raise SystemExit(f"{edit_id} not applied: {reason}")
        path = ROOT / edit["file"]
        path.write_text(path.read_text(encoding="utf-8").replace(edit["old_text"], edit["new_text"], 1),
                        encoding="utf-8")
        print(f"Applied {edit_id} to {edit['file']}")


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = cli.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run")
    r.add_argument("--model", default=MODEL)
    r.add_argument("--label", default=date.today().isoformat())
    r.add_argument("--max-json-bytes", type=int, default=30000)
    r.add_argument("--dry-run", action="store_true", help="Show what would be sent, without calling the API")
    v = sub.add_parser("review")
    v.add_argument("--label")
    a = sub.add_parser("apply")
    a.add_argument("ids", nargs="+")
    a.add_argument("--label")
    args = cli.parse_args()
    {"run": run, "review": review, "apply": apply}[args.command](args)


if __name__ == "__main__":
    main()
