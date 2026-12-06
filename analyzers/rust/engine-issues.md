# Engine issues found by the Rust front ends

Cases where the shared engine (`analyzers/common/engine/`) produces a wrong record, or no
record, from facts that I believe are correct and complete per `analyzers/common/ir.md`. The
front end does not compensate for any of them. Engine snapshot: files dated 2026-12-06 up to
02:21 (core.py). Each case gives the facts (abridged, complete enough to reproduce with
`python3 -m engine --facts F --language rust --level P2 --repo r --commit 0000…`) and the
expected record.

Failures that occur identically when the engine runs on the engine team's own reference facts
(`analyzers/common/tests/oracle/rust.facts.jsonl`) are not repeated here: they are classified in
`analyzers/common/codebook-issues.md` section B (expected-record generator, codebook conflicts)
or are recent engine changes the engine team can see with `tests/run_oracle.py`. See
`conformance-results.md` for the full list.

## E1. A loop whose body calls a method on a value other than the traversed one is dropped (crash)

`AttributeError: 'Unit' object has no attribute 'pos_used'`; the loop produces **no record**.
Frequent in real code: 1 record lost in rust-bitfield, 4 in sad, 8 in content-aware-resize and
31 in gir at every level (pilot `run.json` logs, step `engine`).

Minimal facts (`for x in xs { out.push(0); }`, `out` not written from elements):

```json
{"fact": "site", "id": "L1", "lvl": "P0", "anchor": {"path": "a.rs", "line": 3, "col": 5, "token": "for"}, "construct": "loop",
 "values": [{"vid": "v0", "expr": "xs", "lvl": "P1", "types": [{"canonical": "Vec<i32>", "element": "i32", "via": "declaration", "lvl": "P2"}]},
            {"vid": "v1", "expr": "out", "lvl": "P1", "types": [{"canonical": "Vec<i32>", "element": "i32", "via": "declaration", "lvl": "P2"}]}],
 "loop": {"syntax": "for_in", "iterates": "v0", "element": {"names": ["x"], "binding": "value"}, "lvl": "P1", "accesses": [],
          "calls": [{"value": "v1", "name": "push", "position": null, "args_from_elements": false,
                     "anchor": {"path": "a.rs", "line": 4, "col": 13, "token": "push"}}], "effects": []}}
```

Expected: a `foreach_loop` record for `xs` (`for_each` terminal, `Δ{finite, sequenced}` by
R-OP `for_each`/R-ORDER-3), and, by R-UNIT-3 ("all other accesses in the body are separate
sites"), an `access` record `append` (in place) for `out` anchored on `push` with sink
`Δ{append}`. Observed: nothing (the exception escapes from the unit for the stray call; the
attribute `pos_used` is set in `core.py` and `loops.py` for the other unit kinds only).

## E2. `element_of` is not used: constant-index access to a window element becomes a separate site (R-UNIT-4)

Conformance I33, `v.windows(2).map(|w| w[1] - w[0]).collect()`. The front end reports the two
subscripts as candidates (ir.md §2: over-report rather than under-report) and links the closure
parameter to the producing stage, as ir.md §5.3 prescribes:

```json
{"fact": "site", "id": "idioms.rs:36", "construct": "chain", "anchor": {"path": "idioms.rs", "line": 159, "col": 27, "token": "["},
 "values": [{"vid": "v0", "expr": "w", "lvl": "P1", "binding": {"name": "w", "decl": "closure_param", ...},
             "element_of": {"site": "idioms.rs:35", "stage": 0, "lvl": "P1"}}],
 "chain": {"stages": [{"name": "[", "syntax": "subscript", "receiver": "v0",
                       "args": [{"kind": "index", "index": {"terms": [], "const": 1}}]}]}, "result": {"use": "operand"}}
```

(`idioms.rs:35` is the `windows, map, collect` chain; stage 0 is `windows` with literal 2.)
Expected: no record for these candidates (R-UNIT-4 exception: "constant-index access to a
tuple-like element produced by `window` … with a literal size is part of the producing site").
Observed: two `access`/`index_read` records on line 159, so I33 fails at P1–F. The engine does
not read `element_of` at all (`grep element_of analyzers/common/engine/*.py` finds nothing).
The reference facts avoid the case by not emitting the subscripts.

## E3. A non-sequence stage with a concrete result type on a generic receiver loses the generic context (R-CTX-GENERIC)

Conformance I94, `fn gsum<S: AsRef<[i32]>>(s: S) -> i32 { … for &x in s.as_ref() { t += x; } … }`.
At P3/F the compiler reports the result type of `as_ref` (correct: `AsRef<[i32]>::as_ref`
returns `&[i32]`):

```json
"values": [{"vid": "v0", "expr": "s", "binding": {...}, "types": [{"spelled": "S", "canonical": "S", "generic_param": "S", "via": "declaration", "lvl": "P2"},
                                                                {"spelled": "S", "canonical": "S", "generic_param": "S", "via": "compiler", "lvl": "F"}]}],
"loop": {"syntax": "for_in", "header": {"stages": [{"name": "as_ref", "syntax": "method", "receiver": "v0",
          "result_type": {"spelled": "&[i32]", "canonical": "&[i32]", "element": "i32", "via": "compiler", "lvl": "F"},
          "decl": {"qualified": "std::convert::AsRef::as_ref", "origin": "std", "lvl": "F"}}]}, "iterates": "stage:0", ...},
"function": {"generic_params": [{"name": "S", "constraint": "AsRef<[i32]>", "kind": "type"}], ...},
"instantiations": [{"type_args": ["&std::vec::Vec<i32>"], "at": {"path": "idioms.rs", "line": 548, "col": 5, "token": "gsum"}, ...}]
```

Expected (expected.jsonl I94.a, I94.i): `in_generic_definition: true`, source class `unknown`,
`declared` from `AsRef<[i32]>`, and one instantiation record at line 548. Observed: the engine
makes the stage result a new source of class `slice_view` (`core.py`, "a new source when the
stage's result type is a sequence type of the table"), `in_generic_definition: false`, and so
emits no instantiation record. The rule needs: a stage whose receiver depends on a generic
parameter keeps the site in the generic definition even when its result type is concrete. At
P2 (no result types) the same site passes.

## E4. (not an engine defect; for the comparator/corpus owners) helper instantiations land on a SITE line

At F the front end correctly reports the instantiation of the helper `project_helper<I>` at its
call in I44 (`project_helper(v.iter().filter(..))`, line 221). The engine emits it as an
`instantiation` record with `instantiated_at` line 221, and `compare.py` maps instantiation
records to lines by `instantiated_at`, so I44 fails with "extra instantiation record". The
helper's site is a `HELPER-SITE`; either the expected records should list this instantiation
or the comparator should ignore instantiations whose `site_anchor` is on a `HELPER-SITE` line.
