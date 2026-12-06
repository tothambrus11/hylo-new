# Manual review of audit flags

`audit_labels.py` counts names of forbidden inputs in each session log and flags counts above
the smallest count of any batch. A flag is reviewed by reading the log context. A flag whose
every occurrence comes from reading an allowed file (the spec, the guide, the validator) is
cleared; any other occurrence fails the batch, which is then relabelled.

| Language | Batch | Flag | Context in the log | Decision |
|---|---|---|---|---|
| swift | b002 | `records.jsonl` 1 above baseline | the labeller opened `analyzers/common/validate.py` (allowed: guide section 2) and its docstring says "Validate a records.jsonl file"; the other occurrence is in `spec/schema.md` section 1, read by every labeller | cleared |
