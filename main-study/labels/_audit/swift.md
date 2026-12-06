## Independence audit, swift (D-016)

Integrity: foreign ids, duplicate anchors, records and answers outside the batch's tasks, duplicate answers, unanswered tasks, commit mismatches. Log: references to other batches' directories, manifests, analyzer output and other labellers' working directories, beyond the count common to all logs. A log search finds files opened by name, not files read through a wildcard.

| Batch | Labeller | Tasks | Records | Answers | Foreign ids | Dup. anchors | Outside tasks (records / answers) | Dup. answers | Unanswered | Commit mismatches | Validator errors | Other batches | Manifests | Analyzer output | Other work dirs | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| b001 | L-m-swift-b001 | 50 | 101 | 50 | 0 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 0 | _manifests: 1 | records\.jsonl: 2 | 0 | fail |
| b002 | L-m-swift-b002 | 50 | 83 | 50 | 0 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 0 | _manifests: 1 | records\.jsonl: 2 | 0 | fail |
| b003 | L-m-swift-b003 | 50 | 75 | 50 | 0 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 0 | _manifests: 1 | records\.jsonl: 1 | 0 | fail |
| b004 | L-m-swift-b004 | 50 | 61 | 50 | 0 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 0 | _manifests: 1 | records\.jsonl: 1 | 0 | fail |
| b005 | L-m-swift-b005 | 50 | 82 | 47 | 0 | 0 | 0 / 0 | 0 | 3 | 0 | 2 | 0 | none | none | 0 | fail |
| b006 | L-m-swift-b006 | 50 | 108 | 47 | 0 | 0 | 0 / 0 | 0 | 3 | 0 | 0 | 0 | _manifests: 1 | none | 0 | fail |
| b007 | L-m-swift-b007 | 50 | 1 | 1 | 0 | 0 | 0 / 0 | 0 | 49 | 0 | 0 | 0 | _manifests: 1 | records\.jsonl: 1 | 0 | fail |
| b008 | L-m-swift-b008 | 50 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 50 | 0 | n/a | no log | no log | no log | no log | fail |
| b009 | L-m-swift-b009 | 49 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 49 | 0 | n/a | no log | no log | no log | no log | fail |
| b010 | L-m-swift-b010 | 50 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 50 | 0 | n/a | no log | no log | no log | no log | fail |
| b011 | L-m-swift-b011 | 50 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 50 | 0 | n/a | no log | no log | no log | no log | fail |
| b012 | L-m-swift-b012 | 50 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 50 | 0 | n/a | no log | no log | no log | no log | fail |
| b013 | L-m-swift-b013 | 50 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 50 | 0 | n/a | no log | no log | no log | no log | fail |
| b014 | L-m-swift-b014 | 50 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 50 | 0 | n/a | no log | no log | no log | no log | fail |
| b015 | L-m-swift-b015 | 50 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 50 | 0 | n/a | no log | no log | no log | no log | fail |
| b016 | L-m-swift-b016 | 50 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 50 | 0 | n/a | no log | no log | no log | no log | fail |
