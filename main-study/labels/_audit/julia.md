## Independence audit, julia (D-016)

Integrity: foreign ids, duplicate anchors, records and answers outside the batch's tasks, duplicate answers, unanswered tasks, commit mismatches. Log: references to other batches' directories, manifests, analyzer output and other labellers' working directories, beyond the count common to all logs. A log search finds files opened by name, not files read through a wildcard.

| Batch | Labeller | Tasks | Records | Answers | Foreign ids | Dup. anchors | Outside tasks (records / answers) | Dup. answers | Unanswered | Commit mismatches | Validator errors | Other batches | Manifests | Analyzer output | Other work dirs | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| b001 | L-m-julia-b001 | 49 | 161 | 49 | 0 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 0 | none | records\.jsonl: 2 | 0 | fail |
| b002 | L-m-julia-b002 | 50 | 226 | 50 | 0 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 0 | none | records\.jsonl: 1 | 0 | fail |
| b003 | L-m-julia-b003 | 49 | 201 | 49 | 0 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 0 | none | records\.jsonl: 2 | 0 | fail |
| b004 | L-m-julia-b004 | 50 | 3 | 3 | 0 | 0 | 0 / 0 | 0 | 47 | 0 | 0 | 0 | none | none | 0 | fail |
| b005 | L-m-julia-b005 | 49 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 49 | 0 | n/a | no log | no log | no log | no log | fail |
| b006 | L-m-julia-b006 | 49 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 49 | 0 | n/a | no log | no log | no log | no log | fail |
| b007 | L-m-julia-b007 | 50 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 50 | 0 | n/a | no log | no log | no log | no log | fail |
| b008 | L-m-julia-b008 | 49 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 49 | 0 | n/a | no log | no log | no log | no log | fail |
| b009 | L-m-julia-b009 | 50 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 50 | 0 | n/a | no log | no log | no log | no log | fail |
| b010 | L-m-julia-b010 | 49 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 49 | 0 | n/a | no log | no log | no log | no log | fail |
| b011 | L-m-julia-b011 | 50 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 50 | 0 | n/a | no log | no log | no log | no log | fail |
| b012 | L-m-julia-b012 | 49 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 49 | 0 | n/a | no log | no log | no log | no log | fail |
