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
