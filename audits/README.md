# Independent audits

`gemini_audit.py` asks Gemini (`gemini-4-neon`, with Google Search) for an independent audit of the whole repository. The audit covers:

- an overview of the project's claims and the evidence behind each;
- findings, ranked by severity;
- proposed edits;
- a signed `DISCUSSION.md` entry.

The model never writes to the repository. Each run has three steps, run as separate commands so that a reviewer checks the output before anything changes.

```sh
pip install google-genai
python3 -m audits.gemini_audit run --dry-run   # show what would be sent; no API call
python3 -m audits.gemini_audit run             # needs GEMINI_API_KEY or a proxy-injected key
python3 -m audits.gemini_audit review          # writes audits/gemini/<date>/AUDIT.md and edits.patch
python3 -m audits.gemini_audit apply E2 E5     # apply only the edits a reviewer accepted
```

**What gets sent.** Only git-tracked files are sent: code, Markdown, configuration, and JSON or JSONL files up to 30 kB. About 272 files go in full; larger data files are listed by path, size and SHA-256 only. The request uses `store=False`.

**Which edits can apply.**
- An edit applies only if its `old_text` occurs exactly once in the named file.
- Edits to receipts, aggregates, caches, the manifest and preregistrations are always rejected.
- A mechanical pass only means the text matches. The reviewer still judges whether each edit is right.
- The reviewer records which edits were applied or rejected, and why, in a `DISCUSSION.md` update.

**Treat the auditor's findings as claims to verify, not as facts.**
