# Pilot data for the collection-protocol research

Bulk outputs of the pilot described on branch `claude/collection-usage-research`
(see `pilot/run-protocol.md` there).

- `pilot-runs/<language>/<unit>/<LEVEL>/facts.jsonl.gz`: site facts written by each
  analyzer front end, with `run.json` (outcome, timings, counts). A file named
  `partial-facts.jsonl.gz` holds what was extracted from a failed full-level build
  and is not level-F data.
- `pilot-records/<language>/<unit>/<LEVEL>/records.jsonl.gz`: records produced by the
  frozen shared engine from those facts, with `run-summary.json`.

Build logs and checkouts are not included.
