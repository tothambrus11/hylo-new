## Independence audit, rust (D-016)

Integrity: foreign ids, duplicate anchors, records and answers outside the batch's tasks, duplicate answers, unanswered tasks, commit mismatches. Log: references to other batches' directories, manifests, analyzer output and other labellers' working directories, beyond the count common to all logs. A log search finds files opened by name, not files read through a wildcard.

| Batch | Labeller | Tasks | Records | Answers | Foreign ids | Dup. anchors | Outside tasks (records / answers) | Dup. answers | Unanswered | Commit mismatches | Validator errors | Other batches | Manifests | Analyzer output | Other work dirs | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| b001 | L-m-rust-b001 | 49 | 119 | 49 | 0 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 0 | _manifests: 1 | records\.jsonl: 2 | 0 | fail |
| b002 | L-m-rust-b002 | 48 | 170 | 48 | 0 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 0 | _manifests: 1 | records\.jsonl: 2 | 0 | fail |
| b003 | L-m-rust-b003 | 49 | 95 | 49 | 0 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 0 | _manifests: 1 | records\.jsonl: 1 | 0 | fail |
| b004 | L-m-rust-b004 | 48 | 14 | 5 | 0 | 0 | 0 / 0 | 0 | 43 | 0 | 0 | 0 | none | none | 0 | fail |
| b005 | L-m-rust-b005 | 49 | 1 | 2 | 0 | 0 | 0 / 0 | 0 | 47 | 0 | 0 | 0 | _manifests: 1 | records\.jsonl: 1 | 0 | fail |
| b006 | L-m-rust-b006 | 48 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 48 | 0 | n/a | no log | no log | no log | no log | fail |
| b007 | L-m-rust-b007 | 49 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 49 | 0 | n/a | no log | no log | no log | no log | fail |
| b008 | L-m-rust-b008 | 48 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 48 | 0 | n/a | no log | no log | no log | no log | fail |
| b009 | L-m-rust-b009 | 49 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 49 | 0 | n/a | no log | no log | no log | no log | fail |
| b010 | L-m-rust-b010 | 48 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 48 | 0 | n/a | no log | no log | no log | no log | fail |
| b011 | L-m-rust-b011 | 49 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 49 | 0 | n/a | no log | no log | no log | no log | fail |
| b012 | L-m-rust-b012 | 48 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 48 | 0 | n/a | no log | no log | no log | no log | fail |
| b013 | L-m-rust-b013 | 49 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 49 | 0 | n/a | no log | no log | no log | no log | fail |
| b014 | L-m-rust-b014 | 48 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 48 | 0 | n/a | no log | no log | no log | no log | fail |
| b015 | L-m-rust-b015 | 49 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 49 | 0 | n/a | no log | no log | no log | no log | fail |
