# Manual review of audit flags

`audit_labels.py` counts names of forbidden inputs in each session log and flags counts above
the smallest count of any batch. A flag is reviewed by reading the log context. A flag whose
every occurrence comes from reading an allowed file (the spec, the guide, the validator) is
cleared; any other occurrence fails the batch, which is then relabelled.

| Language | Batch | Flag | Context in the log | Decision |
|---|---|---|---|---|
| swift | b002 | `records.jsonl` 1 above baseline | the labeller opened `analyzers/common/validate.py` (allowed: guide section 2) and its docstring says "Validate a records.jsonl file"; the other occurrence is in `spec/schema.md` section 1, read by every labeller | cleared |
| swift | b001 | `_manifests` 1, `records.jsonl` 2 above baseline | `_manifests` occurs in the brief and in guide section 1, which list it as forbidden (this labeller read both in full; the baseline batch read the guide in parts); `records.jsonl` occurs in `spec/schema.md` section 1 and in the docstring of `analyzers/common/validate.py`, which the labeller opened | cleared |
| rust | b003 | `records.jsonl` 1 above baseline | the only occurrence is in the output of the labeller's read of `spec/schema.md` (section 1), found with `main-study/review_flags.py` | cleared |
| rust | b001 | `_manifests` 1, `records.jsonl` 2 above baseline; 1 record outside the batch's tasks | log: 17 occurrences in reads of allowed files and one in the docstring of `validate.py`, printed by a `sed` on that file (allowed); the outside record (anchor line 322, task range 149 to 320) is returned to the labeller for removal | log flags cleared; the labeller removed the record, re-audit shows no integrity issue: passes |
| rust | b002 | `_manifests` 1, `records.jsonl` 2 above baseline | 3 occurrences in reads of allowed files; the rest in the output of a `sed` on `analyzers/common/validate.py` (allowed) | cleared |
| julia | b001 | `records.jsonl` 1 above baseline | the occurrence is in the help text of `analyzers/common/validate.py` (allowed), printed by the labeller's `--help` call | cleared |
| swift | b004 | `_manifests` 1, `records.jsonl` 1 above baseline | all 3 occurrences are in reads of allowed files (brief, guide, schema) | cleared |
| julia | b003 | `records.jsonl` 2 above baseline | occurrences in reads of allowed files and in the `--help` text of `validate.py`; the same command listed `analyzers/common/` (engine source, not analyzer output) | cleared |
| julia | b002 | `records.jsonl` 1 above baseline | all 3 occurrences are in reads of allowed files | cleared |
| swift | b005 | `records.jsonl` 1 above baseline | all 3 occurrences are in reads of allowed files; the labeller also read `spec/CHANGELOG.md`, which guide section 7 directs labellers to | cleared |
