# Gaps and procedural notes: L1-swift-p1, pilot sites, Swift part 1

All 105 tasks are done; none skipped. Labels follow codebook v1 and use `schema_version` "1" and analyzer version "codebook-v1". Confidence is written twice: in the v1 `confidence` field and as the `conf=` header in `notes` that the guide asks for (guide §6 and schema v1 §3 differ on this).

## Procedural

1. **The commit is missing for sample-B repositories that have no sample-A task.** Sample-B tasks give `commit: null` and no `label_skeleton`. Where the same repository has a sample-A task, I copied that task's commit. Two repositories have no sample-A task: instant-solutions/istimeline (Tf016a9f01f58) and oblador/hush (Td4ae1b93b16b, which is nosite). For those, `commit` is `"unknown"`, because reading `.git` was not allowed. The validator flags this as COMMIT-FORM (2 warnings).
2. **The skeleton says v0.** The `label_skeleton` gives `schema_version` "0" and `codebook-v0`. As instructed, I wrote "1" and "codebook-v1".
3. **The same site appears in more than one task.** A sample-B range sometimes contains a sample-A anchor, or two tasks share an anchor:
   - T250bdb48fdfa contains T1e4da382a531 (flatMap at 47:97).
   - T2c1fdd86cbdf is T7332b6fa63af's sorted(by:) at 66:21.
   - T768d15256e83 contains T5ea111253e9f (forEach at 138:20).

   Each site is written once in labels.jsonl, so there are no duplicate anchors. answers.jsonl counts the site under both tasks and says so in `notes`. That is why answers total 101 labels for 98 records. The guide does not say how to handle shared sites.
4. **Helper used.** A formatting script expanded the Δ shorthand into the nine-axis vectors, filled in the constant fields (repo, commit, analyzer, schema_version), computed byte columns and checked the JSON. It decided no field.

## Codebook gaps

| Task | Anchor | Field | Readings considered | Chosen, why | Rules looked at |
|---|---|---|---|---|---|
| T7bc96c0d1ac8, Tc48941132d15 | Reporters.swift 221:39; msearch.swift 58/71 | stages.op | `[String].joined(separator:)` = `fold` (schema §5.2 "join-to-string") vs `flatten` (§5.2 "join, joined"; R-CANON-15 `vv.join(sep)`) | flatten (eager), because the canonical form is more specific; inner_required finite+sequenced | §5.2, R-CANON-15, R-OP fold/flatten |
| T2fb05528b98a, T756a39b058ae, T84c300569097, Tccdfa2cbd0c7, Tad70e78dec5c, T3a760dd7c350, T9958224f7b5b | sources typed `[T]` in a generic function or type | context.generic, declared | R-CTX-GENERIC applies "if the static type of a source depends on a type parameter". `[T]` is a concrete Array whose element type is generic, so the capabilities do not depend on T | Applied literally: in_generic_definition true, `declared_native` = the spelled `[T]`, `declared` = the Swift Array row. The rule does not say whether an element-only dependency counts | R-CTX-GENERIC, schema §7.3 |
| T1dd75ffe70d2 | ServerThreadingTests.swift 53:21 | kind / site? | `(1...3).forEach { i in … }` with i used only as a number. R-EXCL-8 excludes counting *loops*; it says nothing about library forEach over a range | Labelled as a site (for_each over integer_range), conf=low | R-EXCL-8, R-OP for_each |
| T2fb05528b98a | Tokens.swift 55 | idiom | Recursion compares the head with a stream element and returns an error on mismatch. R-IDIOM for recursion names only `fold` and then "null for … anything else" | `compare`, read as "the same list", conf=low | R-IDIOM, R-REC |
| T060964e21bdf | IDQueryPlan.swift 1063 | kind, sources | A `while true` loop advances `current` (AnyIterator) and refills it with `branches.popLast()`. No rule says whether the refilling container is a loop source | cursor_loop over `current` (early_exit count), with `isEmpty`/`popLast` on branches as separate access sites; conf=low | R-UNIT-3, R-EXCL-8 |
| Tf1393240ee3b | SystemVolume.swift 39 | kind, anchor | `&ids` passed to a C API (implicit array-to-pointer conversion). R-ACC-3 lists explicit spellings only | raw_view anchored on `&`, with contiguous+exact+reference+assign; conf=low | R-ACC-3, R-OP raw_view, §2.2 |
| T61585f5bbcea, T4f46a524a328, T244ed2bc2ae6, T3a760dd7c350, T060964e21bdf | removeLast/popLast | required.size | The R-OP insert/erase row gives "+reverse_only" for pop from the back, with no size. R-SIZE-2 says reverse_only implies finite (and the `back` row has finite) | Added finite (R-SIZE-2); recorded low=sources.required.size | R-OP insert/erase, R-SIZE-2 |
| T7bc96c0d1ac8 etc. (split + last pipelines: CursorModel 13, Log.swift 230, Utilities 29, ReusableCells 27) | `.components(separatedBy:).last` / `split(...).last` | required.order | O3 gives `back` order none (access sites), but here back follows an eager split inside a pipeline. O5 makes selection from an end sequenced, and split resembles group | sequenced; low=sources.required.order | R-ORDER O3/O5, R-PROP |
| Tbbd780eac281, Tcbff68a763dc | `contains(".")`, `contains(": \(x)")` on String | stages.op | Swift has no character literal, so `"."` could resolve to `contains(Character)` (find/contains) or to `contains(StringProtocol)` (search_subseq) | search_subseq, because R-SCOPE-TEXT decides by "string literal" | R-SCOPE-TEXT, R-OP search_subseq |
| T3b8ef9ac7438, T07f564b9dfcc, Tc396414c08dc, T1b7b3b35ac66, T38a7708ae972 | hasSuffix/hasPrefix | context.text_op, sources | R-SCOPE-TEXT does not list prefix/suffix tests. The R-OP compare row says "each input", so the literal pattern was recorded as a second source, as for search_subseq | text_op true; pattern recorded as a source | R-SCOPE-TEXT, R-OP compare |
| T5784e7c3ba42, T7e3f9457d2c3 | `String.append(_ other:)`, `append(contentsOf:)` | kind | Schema §5.1 `access` ("structural modification") vs `call` (the input sequence is traversed) | call; low=kind | §5.1, R-OP append |
| Td051f806e15a, Td85b841157b1 | compactMap / flatMap on Combine publisher, NIO future | site? | R-EXCL-2 names futures/tasks; Combine publishers are not named | nosite (R-EXCL-2, R-EXCL-7) | R-EXCL-2 |
| Ted8ffb353233, T060964e21bdf (1091, 1094) | `try` inside a loop body or a compactMap closure | early_exit | R-EXIT counts `throw`/`?` under element-dependent conditions; a throwing callee is not obviously element-dependent | data (no finite); low=early_exit | R-EXIT, R-SIZE-1 |
| Ta2a519506254 | String+SHA1.swift 74 | early_exit, size | `for i in 0..<80` over `words`, which holds exactly 80 elements. The bound is a literal, not derived from size (R-LOOP-4) | prefix: early_exit count, no finite (literal rule) | R-LOOP-4, J27 |
| T3835e0e91462 | playground Contents.swift | context.code_role | A `.playground/Pages` path matches no R-CTX-ROLE segment (it is example-like) | src | R-CTX-ROLE |
| Tf1210de09ee0 | CodeMeasureKit.swift 146 | structure / R-UNIT-2 | `let x = queue.sync { dict.values }` then `x.forEach`: is this a local lazy binding to merge (`values` = map projection)? | Not merged (the value is returned through DispatchQueue.sync); source class lazy_adaptor over hash_map | R-UNIT-2, R-UNIT-4 |

## Rule conflict

- R-OP's `insert`/`erase` row ("at the back: +reverse_only") vs R-SIZE-2 ("finite if the site requires reverse_only"). I followed R-SIZE-2 because it is consistent with the `back` row. Both rule ids are recorded in `rules`.
