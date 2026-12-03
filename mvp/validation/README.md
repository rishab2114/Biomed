# Biomed graph usability pilot

## Test question

With the same evidence in both interfaces, can reviewers verify a benchmark claim more accurately or quickly using graph navigation? This pilot compares a small, controlled branch explorer with a flat report. It evaluates interface design separately from the earlier keyword-versus-graph paper retrieval experiments.

## Setup and assignments

- Invite two people who understand variant-calling benchmark inputs. Use distinct reviewer codes and assign one to seat A and the other to seat B.
- Give each person the standalone reviewer HTML. Keep this coordinator guide, source code and answer key with the coordinator. Ask reviewers to open the downloaded file in a desktop browser, keep it open until the end, and complete the tasks alone in one sitting without outside research or interruptions.
- Each reviewer sees each of the eight tasks once, with four flat-report and four graph tasks. Within each reviewer and view there are two valid and two invalid claims. Seats use opposite views on each task and alternate view order.
- The study uses the four public benchmark samples and receipt-derived facts. Four scenarios contain deliberate fixture edits. A decision requires an accept or reject choice and two evidence records. The study records elapsed time from task presentation to submission. Reviewers return the exported response JSON manually. The page runs offline.

## Scoring

A verified decision requires a correct accept/reject answer and the two decisive evidence records. Compare verified counts, incorrect approvals of invalid claims, and median graph-minus-report time for tasks verified in both views. Review every discordant task and inspect the by-reviewer counts before interpreting timing. With two reviewers, the phase is a formative usability pilot. Person effects, interruptions and prior familiarity may influence the measurements.

Use the tests as a decision aid. Favor accuracy and catching invalid comparisons, then look at timing on correctly verified tasks. A graph advantage here should be confirmed with more reviewers and fresh real tasks before making an efficiency claim.

## Generate and score

Run these commands from the repository root.

```sh
python3 -m mvp.validation.build --key /tmp/biomed-coordinator-key.json
python3 -m mvp.validation.score review-A.json review-B.json --key /tmp/biomed-coordinator-key.json
```

The coordinator key pins the exact fixtures, assignments and answers. The exported responses bind to the same study fingerprint. Reviewer data should be kept apart from the project archive.
