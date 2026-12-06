# Gaps and codebook problems: L1-swift-p2, Swift pilot part 2

Codebook v1 (frozen), schema v1, labelling guide (v0 procedure). All 105 tasks done; no task left
out. 85 site records, 64 tasks labelled (one sharing its record with another task, P2), 41 answered nosite, none skipped.

## Procedure gaps

P1. **Sample B tasks have `commit: null` and no `label_skeleton`.** For a B task whose repository
also has an A task, I copied the A task's commit, which assumes that the checkout in
`checkouts.csv` is the same pinned commit. For repositories with only B tasks I wrote
`"commit": "unknown"`, which gives the 6 `COMMIT-FORM` validator warnings: swxmlhash
(T8f62bb29e895, 3 labels), log.swift (Td5ccf374190a, T629770a87b15), and
collectionviewlayouttolayouttransitions (T57414333d261). I did not read `.git` (git use is not allowed).

P2. **One site falls in two tasks.** Task T0e500335beda (A, hush `macOS/AppDelegate.swift:9:38`) and
task Ta36bace5a63b (B, lines 1-50 of the same file) are the same `forEach` site. Two records would
duplicate the anchor (validator `ANCHOR-DUP` error), so I wrote the record once. `answers.jsonl` marks
Ta36bace5a63b as `labelled`, 1 label, and says the record is the shared one.

P3. **Confidence field.** Guide section 6 says there is no confidence field, but schema v1 adds an
optional `confidence`. I wrote both the `conf=` header in `notes` (guide format) and `confidence`.

## Codebook gaps (task, anchor, field, readings, choice, rules consulted)

G1. **R-CTX-ROLE case sensitivity.** The example list has lowercase names only (`example(s)`,
`demo(s)`), while the test and bench lists spell capitalised variants (`Tests`, `Benchmarks`). So
`Examples/`, `Example/` and `Demo/` segments match only if the rule ignores case.
Tasks: T7481db67c550 (`Examples/ReactiveExample/...:50:42`), T398bd6eb7dcc (`Demo/...:64:9`),
T98b57e68b1ff (`Example/...:63:18`), Td4375a334729 (`Example/...:46:40`). Readings: `example` (ignore case)
or `src` (literal). I chose the literal reading, `src`, with `low=context.code_role`.

G2. **R-CTX-GENERIC when only the element type is generic.** For `[T]` with `T: Real & BinaryFloatingPoint`
(T0fe6adef88b3, `SpreadsheetStatistics.swift:220:58`), and arrays of a type nested in the generic actor
`MockTunnelClient<Key>` (T2d160d4702e2 `:56:21`, Tce7f6742bf52 `:62:22`), the source's static type
depends on a type parameter, but the sequence type itself (Array) is concrete and there is no
sequence constraint to map to `declared`. Readings: in generic definition (literal) or not. I chose
`in_generic_definition: true`, omitted `declared`, and set `low=context.generic`.

G3. **`joined()` on `[String]`: fold or flatten.** Schema 5.2 lists join-to-string under `fold` and
`joined` under `flatten`. Task Tef453275c167 (`NSColor+Hex.swift:23:54`). I chose `fold`
(join-to-string), with consumption `materialize`/`string`, at medium confidence.

G4. **`split` is missing from R-ORDER O5.** For `components(separatedBy:).last`, which part is last
depends on the enumeration order, but O5 lists no split. Tasks T075fcbe13bd6 (`Utility.swift:545:67`)
and T57414333d261 (`Utilities.swift:29`). I chose `sequenced` by R-REQ-0, `low=required.order`.

G5. **R-MUT with class-typed elements.** In Swift, setting properties on objects reached through
array elements (NSWindow, IndexOp, NSView.removeFromSuperview) changes no array storage. R-MUT's
"fields through a reference is assign" was written for value or borrowed elements. Tasks
T0e500335beda/Ta36bace5a63b, T8f62bb29e895 (`XMLIndexer.swift:232`), Td28fc8be3048, Ta79dc2ffbd86 (J15).
I chose mutation `none`.

G6. **Conditional compilation.** Tf4e375f2ac7e (`Reporters.swift:122:21`) is in the inactive `#else`
branch of `#if swift(>=3.0)`. The codebook is silent. I labelled it like active code, at medium confidence.

G7. **String `+`.** R-CANON-10 names `a + b` only for Swift arrays. I applied it to String
concatenation: T38614d3423ab (`WebSockets.swift:142`) and inside T8f430309c5c0.

G8. **`CharacterSet.remove(charactersIn: String)`** (T8f430309c5c0, `Router.swift:489:29`).
Readings: a keyed set operation (R-EXCL-1, no site), or set algebra over the traversed string argument.
I chose a site: `concat` (eager) followed by `set_algebra` (in place), conf low.

G9. **Raw views by implicit bridging.** `&arguments` passed to a C pointer parameter (T4c27253dae4b,
`HelperTrustProbe.swift:68`) is not in the R-ACC-3 list. I labelled it `raw_view`, anchored on `&`,
conf low. `Array(s.utf8CString)` (lines 61-62): I treated `utf8CString` like an R-CANON-0
element-unit selection and the site as `collect` (`low=stages.op`). Passing `baseAddress` to
`posix_spawn` counts as a known library call, so no escape (J9).

G10. **No operation id for percent-encoding** (T86f07e206c83, `PlayerCore.swift:513`). I chose
`flat_map` (eager), conf low. Other choices were `map` or `unknown`.

G11. **R-UNIT-5 / J21.** A size query compared with the index in a loop body (not the bound, not in a
subscript; T47 Td08544fcccfb `ISTimeline.swift:93:30`) and a bounds-check `index < list.count`
(T8f62bb29e895 `:235`). I labelled each as its own `size` site.

G12. **Cursor loop over a re-sliced Substring** (Tff123fb197aa, `HTTPHeaderValue.swift:117:16`). The
`while` loop advances by re-slicing `remaining` at positions found by `firstIndex`/`split` in the
body. Whether those body calls belong to the loop site, and whether the loop needs `multi, equality`,
is not settled by R-UNIT-3 (which assumes an induction variable or iterator). I chose: loop site with
`Δ{multi, equality, sequenced}`, body calls as separate sites, conf low.

G13. **Codebook section 6 receiver test against library return types.** The test (receiver shown to
be a sequence by a declaration, constructor, iteration or indexing in the file) excludes
`String(cString: ptr)` (Td5ccf374190a line 142) and `String(data: data, ...)` (T64b772aa3972
line 47), whose receivers come from library calls. The same section allows a structure class from a
"library return type", which I used for `NSView.subviews`, `NSApplication.windows`,
`FileManager.urls`, NIO `HTTPHeaders[name]` (Td28fc8be3048, Ta79dc2ffbd86, T0e500335beda,
T1de4607da0f3, T2aebb6cd5b8b, T831cf9ec853f). Two labellers can split on the same construct depending
on which half of section 6 they apply.

G14. **R-PASS-2 "same value".** (a) `words` is conditionally mutated by `removeFirst(2)` between
`starts(with:)` and the later loops (T1cf410711944): I grouped them. (b) A keyed subscript
re-evaluated on each line (`httpRes.headers[.setCookie]`, T2aebb6cd5b8b) yields a fresh array each
time: I did not group them.

G15. **Anchor differs** (not a gap, recorded for the comparator): Tc716b862832f. `points[index]` at
249:52 uses the induction variable of the loop at 247, so it is part of that loop site (R-UNIT-3).
The label is at `for` 247:9 with `anchor-differs`.
