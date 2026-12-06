# Swift: root causes of analyzer–label disagreement (pilot, engine 1.1.0+2026-12-06.4726eeb08697)

Diagnosis only: nothing in analyzers, spec, labels or analysis code was changed. Every case is in
`error-analysis/swift/cases.jsonl` (one line per case: task id, anchor, label and analyzer values, cause, defect id,
blame, one-line explanation). Helper scripts: `/home/user/research-work/error-analysis/swift/`
(`build_cases.py` draws the sets, `causes_*.py` hold the per-case decisions, `assemble.py`, `add_supp.py`,
`finalize.py`, `lit_pop.py`). Snippet runs of the front end (string interpolation, calls in loop-body conditions,
`String + String`) are noted where they back up a cause.

## Method

Only cases on which the two labellers agree are used. Matching and loading reuse `pilot_data.py` and
`run_analysis.py` (`load_records_for`, `pair_fields`).

| set | definition | level | population | analysed |
|---|---|---|---|---|
| false detections | sample-A task, both labellers "no site", level reports the task anchor | P2 | 24 | 24 (of 128 sample-A tasks P2 reports) |
| misses | site written by both labellers at the same anchor in a sample-B region, not reported by the level at that anchor | P2 | 12 | 12 (of 80 sites both labellers wrote) |
| field errors | sample-A task with an exact label from both labellers and a level record; level differs from the label on a field the labellers agree on (needed class, any core required axis, structure class, operation sequence, kind) | P2 / P3 / F | 70 / 61 / 18 | all (of 97 / 97 / 33 matched sites) |
| supplementary | both labellers wrote a site, but at another anchor (same line or relocated), level reports the task anchor | P2 | 2 | 2 |

No set had more than 80 cases, so nothing was sampled (the seed `error-analysis-2026-12-06` is in the script but
was not needed). The source was opened for every case; for most, the facts file was read as well, to tell a missing
fact from a wrong rule.

Cause codes: **FE** front-end fact missing or wrong; **ENG** engine rule defect; **TAB** mapping-table gap;
**CB** the engine follows the codebook literally and the labellers read it differently, or the codebook has no rule
(a codebook problem); **LAB** label error; **ANCH** anchor mismatch; **CMP** comparison artefact; **INFO** `unknown`
(or an unconfirmed candidate) where the level lacks the information. The blame split puts FE+ENG+TAB on the
analyzers, CB on the codebook, LAB on the labels, ANCH+CMP on the comparison. INFO is reported on its own
("information ceiling"): it is not a logic error, but the headline counts it against the analyzers.

## Cause shares per case set

| set (n) | FE | ENG | TAB | CB | LAB | ANCH/CMP | INFO |
|---|---|---|---|---|---|---|---|
| P2 false detections (24) | 6 | 8 | 2 | 2 | 0 | 0 | 6 |
| P2 misses (12) | 6 | 1 | 0 | 5 | 0 | 0 | 0 |
| P2 field errors (70) | 22 | 7 | 14 | 4 | 0 | 0 | 23 |
| P3 field errors (61) | 16 | 3 | 8 | 4 | 0 | 0 | 30 |
| F field errors (18) | 14 | 2 | 2 | 0 | 0 | 0 | 0 |
| supplementary anchor-differs (2) | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

Field errors split by what goes wrong (P2): 41 of the 70 have **only the structure class** wrong (the analyzer
says `unknown`). 29 have a headline field wrong (needed class, core axes, operation sequence or kind). Of those 29,
26 are analyzer defects, 2 are codebook and 1 is information.

### Blame split (P2, all three sets, n = 106)

| analyzers | codebook | labels | comparison | information ceiling |
|---|---|---|---|---|
| 66 (62 %, 95 % CI 53–71) | 11 (10 %, 6–18) | 0 (0 %, upper bound 3.5) | 0 (0 %, upper bound 3.5) | 29 (27 %, 20–37) |

Per set: false detections are analyzers 67 % (CI 47–82), information 25 %, codebook 8 %. Misses are analyzers 58 %
(32–81), codebook 42 % (19–68). Field errors are analyzers 61 % (50–72), information 33 %, codebook 6 %. At P3 the
split is information 49 %, analyzers 44 %, codebook 7 %. At F it is analyzers 100 % (18 cases).

Confidence: the field-error split rests on 70 independent tasks from 33 repositories, so shares are good to about
±11 points. The false-detection split (24 tasks, 19 repositories) is good to about ±18 points. The miss split rests
on 12 sites from only 6 regions; treat it as indicative only (±25 points or worse, because the clustering is
ignored by the Wilson interval). That no label errors were found is firm for gross errors only: these are cases on
which the labellers agree, and the labellers share one model (D-002), so correlated label errors cannot be excluded.

## The ten most frequent concrete defects

Recovery estimates are unweighted, on the firm subset of P2 (needed class 0.825, core axes 0.753, operation
sequence 0.845, structure class 0.32 on 97 matched sites; recall 0.85 on 80 sites; firm precision ≈ 0.81 on 128
tasks). One case is about 1 point of field accuracy, 1.3 points of recall and 0.8 points of precision. For the
first defect the effect on the population is larger than the effect on the labelled sample.

| # | defect (cause) | cases (P2 / P3 / F) | example | estimated recovery if fixed |
|---|---|---|---|---|
| 1 | **FE-literal-subscript** (FE; also a table fix): integer-literal subscripts are emitted as `args.kind = literal`, not in the index normal form, and the `[` row of `swift.json` has no `k_arg`. The engine then treats `a[0]`, `a[2]` as variable jumps: R-ACC-CONV gives `random`, and R-CANON-12 never yields `front`. | 8 / 8 / 3 | `coordinates[0].x` (pinlayout PinLayout+Between.swift:55): label `front`, single; P2/P3/F `index_read`, random (still random at F with `Array<CGPoint>` known) | needed class and core axes **+8 points**, operation sequence +5. **Population:** 4,168 of the 10,765 P2 sites in the random class (39 %; 46 % weighted 1/π_i) are literal-index accesses classified this way. Fixing this alone moves the Swift random-class share from 26.6 % to about 16 % of sites (weighted 28.0 % → 15.2 %). |
| 2 | **ENG-excl1-string-key** (ENG): a subscript whose key is a string literal (or a `String`-typed variable) is never treated as keyed (R-EXCL-1), although the facts carry the literal. This holds at F too, where the resolved declaration (`Dictionary.subscript`, `HTTPHeaders.subscript(String)`) is present but unused. | 7 FD | `settingsApp.switches["Allow Extension"]` (hush UITests:38) | precision **+5 points** (7 of 24 false detections) |
| 3 | **TAB-components-split** (TAB): Foundation `components(separatedBy:)` has neither an operation row (`split`) nor a library return (`[String]`), so `x.components(separatedBy: ".").last` becomes an access `back` on an unknown receiver. It persists at F. | 7 / 5 / 2 | `filePath.components(separatedBy: "/").last!` (log.swift Log.swift:230): label pipeline split/back, single | kind and operation sequence +4, needed class +3, structure class +7 |
| 4 | **TAB-std-returns** (TAB): library returns missing from the table (`FileManager.urls`, `trimmingCharacters`, `lowercased()`, `Character.unicodeScalars`, `URL.path`) | 6 / 2 / 0 | `stripped` from `trimmingCharacters(in:)`: with the class unknown, `stripped.count` becomes a guessed size access and the earlier traversal is not grouped (passes lost) | structure class +6, core axes +3 |
| 5 | **ENG-site-result-type** (ENG): a local bound to another site's result (`Array(...)`, `sorted()`, eager `compactMap`, `Set(...)`) gets no class; the producing site's result class is not carried to the binding | 5 field + 1 FD | `let sorted = values.sorted(); sorted.last` (businessmath); `ids = Set(...); ids.contains(x)` not excluded as keyed | structure class +5, precision +1 |
| 6 | **FE-interpolation-missing** (FE): no candidates inside string interpolation segments (checked on a snippet) | 4 miss | `"/\(index.joined(separator: ","))/..."` (swiftelasticsearch msearch.swift:58) | recall **+5 points** |
| 7 | **FE P2 local typing gaps** (FE, one family): dictionary-type constructors `[K: V]()`, dictionary literals, `Self.x` static members, `if let x = self.prop`, `String.init(...)`, `as? T` casts, member chains through element types | 11 (5 FD, 6 field) | `var userInfo = [String: Any](); userInfo[key] = …` reported as a positional write | precision +4, structure class +6, needed class +1 |
| 8 | **CB-excl3-vs-collect** (CB): the codebook does not say whether `String(substring)` or `Array(container)` is a whole-container conversion (R-EXCL-3) or a `collect`. The labellers chose R-EXCL-3 for `String(self)` and collect for `Array(path.utf8CString)`. | 2 FD + 2 miss | `String(self)` in `extension StringProtocol` (coercion) | precision +2, recall +2.5, once the rule is written |
| 9 | **FE-f-dump-coverage** (FE, F driver): F counts as available on outcome `partial` even when the typed-AST dump covered no or few files (of the 11 ok/partial units, 5 had fewer than half of their files type-checked: pika 0 of 122, parse-dashboard 13 of 152, pinlayout 26 of 114, easytransitions 24 of 51, fetch 36 of 75), so F records are P2 records | F only: 7 of 18 | `token.hasSuffix("0")` (pika tests): class unknown at F | F structure class and passes on these units; also makes "F no better than P2" partly an artefact of the availability rule |
| 10 | **FE-seq-arg-not-value / FE-receiver-operator-not-split / FE-no-binding-member** (FE): a second sequence argument given as a member expression or array literal is reported as `other` (`starts(with: elementStack.items)`); `(a + [b]).joined()` is not split; an implicit-self member declared in another file gets no binding id, so `heights.min()!...heights.max()!` is not grouped | 2 + 1 + 2 | `words.starts(with: ["copy", "of"])`: second compare source missing, so all core axes differ | core axes +5, needed class +2 |

Also seen once or twice: `max(a, b)` emitted as an implicit-self method, so the scalar `max`/`min` collision
(syntax `call`) never applies (also at F); `contains { … }` with a trailing closure maps to `contains` instead of
`any_all`; identity `flatMap { $0 }` is not canonicalised to flatten/concat; `contains("lit")` on a known `String`
stays `contains`, because the engine never turns `contains` into `search_subseq` (P3 and F too); `insert(dish, at: 0)`
reports the element `dish` as a held position; a `break` that depends on the element through do/catch is reported as
non-element-dependent; the `append` row has no label condition (`append(transformer:)`); failable `T(rawValue:)` is
not known to return Optional. At F, compiler types are mis-assigned in two ways: an implicit-self member gets
`self`'s type (`heights` typed `Drawer<A>`, `animators` typed as the delegate class), and `[(a: X, b: Y)]` is
canonicalised as a Dictionary.

## What more information would fix, and what it would not

- **Would be fixed by types (P3/F), in principle:** all 29 INFO cases (receiver or field types from other files,
  Apple frameworks, dependencies, closure parameters). In this pilot P3 runs on Linux without the SDKs and with the
  repository's other targets blanked, so 28 of P3's field errors are sources typed `<ERROR TYPE>` (INFO-p3-error-type).
  The P2 local-typing gaps (#7) and TAB-std-returns (#4) are also fixed at a semantic level wherever the compiler
  produces a type.
- **Would not be fixed by more information:** FE-literal-subscript (still wrong at F with `Array` known),
  ENG-excl1-string-key (still wrong at F with the resolved `Dictionary.subscript`), TAB-components-split (still wrong
  at F with `Array<String>` known), ENG-scope-text-contains, ENG-flatmap-identity, the missed candidates
  (interpolation, calls in loop-body conditions, `while` loops inside closures), FE-site-result-as-position, and every
  codebook case. F was 18 of 18 analyzer defects, and 7 of them come from the F driver itself (#9). A working build
  does not help while these remain.
- **A test run** (Swift has no tracing level) would add nothing for these defects.

## Prioritised fix list

**Front end (swiftfe)**
1. Emit literal subscripts in the index normal form (`{"const": k}`) (#1). This has the largest population effect
   of any defect found.
2. Visit interpolated string segments and method calls in `if`/`guard` conditions inside loop bodies; emit loops
   inside closures (#6 and misses).
3. P2 typing: dictionary-type constructors and literals, `Self.x`, optional bindings of same-file properties,
   `T.init(...)`, `as? T`, member chains through element types (#7). Report sequence arguments that are member
   expressions or array literals as values (#10). Split operator receivers (#10). Give implicit-self members a
   binding id even when declared elsewhere (#10).
4. F driver: do not report `partial` when the dump type-checked no files (or record the typed-file share and let the
   analysis condition on it). Fix the implicit-self member typing and the canonicalisation of `[(label: T)]` (#9).
5. Report free-function calls as `syntax: call` (`max(a, b)`). Do not report an element read by another site as a
   position. Track element dependence through do/catch.

**Engine**
1. R-EXCL-1 from the key: a string-literal or `String`-typed subscript key, or a resolved `Dictionary/…subscript(Key)`
   declaration, makes the access keyed (#2).
2. Carry a producing site's result class to bindings initialised from it (#5).
3. Canonicalise identity `flatMap { $0 }`, allow `contains` → `search_subseq` when the haystack is a `String`, and
   treat `Array(x)` over an eager-array result as a copy.

**Tables (`swift.json` / additions)**
1. `[`: add `k_arg: 0` (same effect as front-end fix 1, as a backstop) (#1).
2. Add `components(separatedBy:)` (split, eager into `[String]`) and common Foundation/stdlib returns
   (`trimmingCharacters`, `lowercased`, `uppercased`, `FileManager.urls`, `URL.path`, `Character.unicodeScalars`,
   `String.UnicodeScalarView`) (#3, #4).
3. Condition `contains` (label None) on the absence of a closure argument. Add label conditions to `append`. Add
   failable `init(rawValue:)` → Optional.

**Codebook**
1. Draw the R-EXCL-3 / `collect` boundary for `String(sub)` and `Array(container)` (#8).
2. R-CANON-10: say whether `String + String` (Swift) is concat. Add an operation for character-to-sequence text
   transforms (`addingPercentEncoding`). Say whether an implicit `&array` → pointer argument is a `raw_view`.
3. R-EXIT: say whether a throwing call (`try`) in a loop body is an element-dependent exit. R-CTX-GENERIC: say
   whether `[T]` with only the element generic keeps its concrete class (both labellers said yes; the engine says
   `unknown`). Kinds: a loop whose cursor is a re-sliced `Substring`.
4. §6 asymmetry: labellers drop candidates whose receiver is not shown to be a sequence, while analyzers keep them.
   At P2 this alone makes the 6 INFO false detections (receiver types declared in other files or dependencies) count against the analyzer.
   Either report P0–P2 precision against a labeller rule restricted to the same file, or count these as a separate
   "unconfirmed" category.

**Comparison**
1. Count F as available only when the typed dump covered the files of the sampled sites (#9). As run, 5 of the 11
   "ok/partial" units had fewer than half of their files type-checked, and one (pika) had none.
2. Report structure-class accuracy with `unknown` shown separately from wrong classes. At P2, 41 of 70 field errors
   are only `unknown` classes, and 22 of those are unknowable at P2 (INFO).
3. No case of an anchor mismatch or a comparison artefact was found among firm cases. The two supplementary
   "anchor differs" tasks are real decomposition errors (a recursion argument derivation, and an access through an
   `enumerated()` index that belongs to the loop).
