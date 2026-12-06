# Gaps and codebook problems: L2-swift-p2, pilot Swift part 2

Labeller: L2-swift-p2. Codebook v1 (frozen), schema v1, labelling guide (v0 procedure).
All 105 tasks done; no task is left undone. 83 label lines; 63 tasks labelled (84 labels counting the
shared label for task Ta36bace5a63b), 42 no-site answers.

## Format and procedure

- **Commit missing for sample B tasks.** Sample B tasks carry `commit: null` and no `label_skeleton`.
  Where the same repository has a sample A task, I copied that task's commit (one checkout per repo).
  For swxmlhash (T8f62bb29e895), log.swift (Td5ccf374190a, T629770a87b15) and
  collectionviewlayouttolayouttransitions (T57414333d261) no commit is given anywhere I am allowed to
  read, and I may not use git. I wrote `"commit": "unknown"`, which gives 6 COMMIT-FORM warnings.
- **Same site in two tasks.** Ta36bace5a63b (sample B, hush macOS/AppDelegate.swift 1-50) holds the
  site that T0e500335beda anchors (line 9 col 38, `forEach`). I wrote the label once so that
  labels.jsonl has no duplicate anchor. answers.jsonl gives `labels: 1` for both tasks and says so.
- **Confidence field.** The guide (v0) puts confidence in a `conf=` header in `notes`. Schema v1 adds a
  `confidence` field to replace it. I wrote both. The validator accepts this.

## Codebook gaps (by importance)

1. **R-CTX-ROLE, example paths (affects T7481db67c550, T398bd6eb7dcc, T98b57e68b1ff, Td4375a334729).**
   The test and bench lists give capitalised variants (`Tests`, `Benchmarks`), but the example list
   only gives lowercase `example(s)`, `demo(s)`. Swift repositories use `Examples/`, `Example/` and
   `Demo/`. Reading 1: match case-sensitively, so code_role is `src`. Reading 2: match
   case-insensitively, so code_role is `example`. I chose 2 because it is what the rule is for, set
   conf to medium and put `context.code_role` in `low=`.
2. **Swift string conversions and transformations have no rule.**
   - `String(cString:encoding:)` (Td5ccf374190a, line 142) and `String(data:encoding:)`
     (T64b772aa3972, line 47) decode raw bytes. Is that `collect` (construction from a sequence,
     R-EXCL-3 contrast) or library deserialisation (R-EXCL-5)? I chose R-EXCL-5 and wrote no label.
   - `addingPercentEncoding` (T86f07e206c83, line 513) is a text transformation like case mapping.
     There is no operation id for it. I recorded an eager `flat_map` with conf=low. `op: unknown` is
     the alternative.
   - `[String].joined()` (Tef453275c167): §5.2 lists `joined` under `flatten` and "join-to-string"
     under `fold`. I chose `flatten` (eager, R-CANON-15 analogy).
   - `String + String` (T38614d3423ab, line 142): R-CANON-10 names `a + b` only for Swift arrays. I
     applied it to strings as `concat`.
3. **Field writes through class-reference elements (T8f62bb29e895 line 232, T0e500335beda).**
   `ops[ops.count - 1].index = index` (IndexOp is a class) and `windows.forEach { $0.prop = … }`
   leave the array's storage unchanged. R-MUT's sentence on writing element fields through a
   reference makes them `assign`. I followed R-MUT (role `inout`, `assign`). In the forEach case O2
   then gives order `none`. Separately, R-CANON-12 maps a last-element subscript to `back`, but
   `back` has no write form. I kept `back` with `assign`; `index_write` is the alternative.
4. **Size query that guards a subscript (T8f62bb29e895 line 235, Td08544fcccfb).** Two cases:
   `if index < list.count { list[index] }`, and `if (i < sections.count - 1)` inside the loop body.
   Neither is in R-UNIT-5's list (loop header or bound, bound local, induction initialiser, inside
   the index or argument expression, raw-view argument list). So I made each its own `size` site (J21).
   A bounds check is arguably part of the access it guards.
5. **back of an eager intermediate: O3 against O5 (T075fcbe13bd6, T57414333d261).**
   For `s.components(separatedBy: x).last` the site is a pipeline, not an access site, so O3
   ("access sites → none") does not apply. Taking the last component is selection from an end (O5),
   and R-REQ-0 agrees that order matters. I recorded `sequenced` (J22). The `back` row alone would
   give `none`.
6. **R-CTX-GENERIC when only the element type is generic (T0fe6adef88b3, T2d160d4702e2,
   Tce7f6742bf52).** `[T]`, or `[GetParameters]` nested in `Actor<Key>`: by the letter of the rule
   the source type depends on a type parameter, so `in_generic_definition: true`. But the container
   is a concrete Array, so the rule does not say what `declared` and `declared_native` should be. I
   omitted them. Existential elements (`[QueryItem]`, `[CaseType]`) I recorded as not generic.
7. **Raw buffer pointers passed to C APIs (T4c27253dae4b, `posix_spawn`).** R-SCOPE counts as known
   only the R-OP table and the four standard libraries, so `passed_unknown` is one reading. R-ACC-3
   treats C APIs such as `memcpy` as consumers that need contiguous storage, which is the other. I
   recorded `escapes: false` (J9, `low=escapes`). The implicit array-to-pointer conversion
   `&arguments` (line 68) is also a raw view, but it has no name token, so it has no anchor under
   R-ANCHOR. I did not label it.
8. **Loop whose cursor is a resliced Substring (Tff123fb197aa).** In `parse: while remaining.count > 0
   { … remaining = remaining[remaining.index(after: s)...] }` the source variable is itself the
   cursor, and it advances by positions that other sites find. R-UNIT-3 does not say which body
   accesses belong to the loop. I recorded a `cursor_loop` (Δ{sequenced}, data exit, J6) with
   conf=low and `role: inout` because the variable is reassigned.
9. **XCTest/XCUIElementQuery subscripts and Combine `store(in:)`.** I treated these as keyed
   (R-EXCL-1) without hesitation. I list them only because analyzers will flag the `[` tokens.

No R-FALLBACK was needed.
