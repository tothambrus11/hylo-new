# Engine issues found by the Rust front ends

**Status against the spec-version-1 engine (re-checked 2026-12-06, after the coordinator's
switch to spec v1; answers in `analyzers/common/codebook-issues.md` section F):** E1, E2, E3
fixed; E4 is a comparator/expected-record matter (C6); **E5 and E6 are still open**, each with a
minimal reproduction under `tests/engine-repro/` that `validate.py` rejects:

```
cd analyzers/common
python3 -m engine --facts ../rust/tests/engine-repro/E5_multi_use_without_uses.jsonl --language rust --level P1 --repo r --commit 0000000000000000000000000000000000000000 --out /tmp/e5.jsonl
python3 -I validate.py /tmp/e5.jsonl     # error MULTI-USE: multi_use requires uses
python3 -m engine --facts ../rust/tests/engine-repro/E6_resolution_unknown_source.jsonl --language rust --level P2 --repo r --commit 0000000000000000000000000000000000000000 --out /tmp/e6.jsonl
python3 -I validate.py /tmp/e6.jsonl     # 2 errors RES-KNOWN-VALUE-UNKNOWN
```

E5's reproduction is three facts cut from gir (`src/codegen/doc/mod.rs`): a chain bound to a
local that two loops consume. E6's is one chain with two sources, one typed at P2 and one
without a type fact.

Cases where the shared engine (`analyzers/common/engine/`) produces a wrong record, or no
record, from facts that I believe are correct and complete per `analyzers/common/ir.md`. The
front end does not compensate for any of them. E1–E3 were found with the engine of 02:21
(core.py) and are **fixed in the engine of 02:30** (re-checked by re-running the facts below:
E1 now gives the loop record and the `append` access record; I33 and I94 pass at F). E4–E6
are open with the engine of 02:30 (core.py mtime 2026-12-06 02:30:35), which produced the final
conformance and pilot results. Each case gives the facts (abridged, complete enough to reproduce with
`python3 -m engine --facts F --language rust --level P2 --repo r --commit 0000…`) and the
expected record.

Failures that occur identically when the engine runs on the engine team's own reference facts
(`analyzers/common/tests/oracle/rust.facts.jsonl`) are not repeated here: they are classified in
`analyzers/common/codebook-issues.md` section B (expected-record generator, codebook conflicts)
or are recent engine changes the engine team can see with `tests/run_oracle.py`. See
`conformance-results.md` for the full list.

## E1 (fixed 02:30). A loop whose body calls a method on a value other than the traversed one is dropped (crash)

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

## E2 (fixed 02:30). `element_of` is not used: constant-index access to a window element becomes a separate site (R-UNIT-4)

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

## E3 (fixed 02:30). A non-sequence stage with a concrete result type on a generic receiver loses the generic context (R-CTX-GENERIC)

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

## E5. `multi_use` without `uses` (invalid record)

`validate.py` error `MULTI-USE` ("consumption multi_use requires uses") on 5 P1/P2 records, 4 P3
and 1 F record of the pilot (gir `src/codegen/doc/mod.rs:883`, `src/config/gobjects.rs:403/407/411`,
`src/version.rs:84`). Facts (gir, P1), for
`let self_name = fn_.parameters().iter().find(|p| p.is_instance()).map(|p| p.name());` whose local
is later passed as a stage argument of two chains inside a closure:

```json
{"id": "src/codegen/doc/mod.rs:343", "construct": "chain",
 "chain": {"stages": [{"name": "parameters", "receiver": "v0"}, {"name": "iter", "receiver": "stage:0"},
                      {"name": "find", "receiver": "stage:1", "args": [{"kind": "closure", ...}]},
                      {"name": "map", "receiver": "stage:2", "args": [{"kind": "closure", ...}]}]},
 "result": {"use": "bound", "binding": {"name": "self_name", "reassigned": false,
   "uses": [{"kind": "passed", "callee": {"name": "macro"}}, {"kind": "source_of", "site": "src/codegen/doc/mod.rs:329"},
            {"kind": "passed", "callee": {"name": "macro"}}, {"kind": "source_of", "site": "src/codegen/doc/mod.rs:330"}]}}}
```

Observed record: `stages [find, map]`, `consumption {mode: multi_use}`, no `uses`. Expected: the
engine either builds the `uses` list from the two consumer sites (R-UNIT-2) or, when it cannot
(here the `map` after `find` is `Option::map` at F, so the binding is not a lazy pipeline), does
not choose `multi_use`; a record must not violate schema §3 (`multi_use` iff `uses`).

## E6. Site-level `resolution` of `structure`/`provided` above `unknown` while a source's class is `unknown`

`validate.py` error `RES-KNOWN-VALUE-UNKNOWN` on 222 (P2), 112 (P3) and 98 (F) source fields of
the pilot. Example (sad `src/argparse.rs:259`, P2): `flagset.extend(args.flags.unwrap_or_default()
.split_terminator("").skip(1)…)` has two sources: `flagset` with the P2 type fact
`{"canonical": "Vec<String>", "via": "declaration", "lvl": "P2"}` and `args.flags` with no type
fact (a field of a struct defined in another file). Observed: `resolution.structure = "P2"`,
`resolution.provided = "P2"` at site level, no `sources[i].resolution`, and the second source has
`structure.class = unknown` with every provided axis `unknown`. Expected (schema §6: "a field
whose value is unknown must have resolution unknown"; "a source may override site-level
resolution"): `sources[1].resolution = {"structure": "unknown", "provided": "unknown"}` (or the
site-level value computed per source).

## Main-study repair (D-023): conformance v2 differences seen from correct facts

Engine versions change during the repair round; these were seen with engine 2.0.0 on
`spec/conformance/rust` (re-check before acting on them):

- **I183** (`match v.as_slice() { [a, b] => .. }`): facts give a `pattern` stage with index
  `{terms: [], const: 0, k: literal}` (the C++ oracle's form); the record has `front` (R-CANON-12
  applied to a destructuring), expected `index_read` with `args.k: literal` (codebook R-UNIT-11).
- **I130, I133, I144, I175**: loop facts are present (cursor `while let`, index loop over `0..rows`,
  `for n in 0u64..`, `for i in 0..v.len()`), no record is written.
- **I161** (`*v.iter().next_back().unwrap()`): chain facts anchored on the last spelled stage
  (`unwrap`); no record (E-ANCHORTAIL family).
- **I146** (`(0..3).for_each(|_| sink_call())`, NOSITE): a record is written (R-EXCL-8 on the
  `for_each`-over-range path).
- **I99** (`gen/generated_sum.rs`): no facts by design since the repair: files flagged generated are
  skipped by the front end (D-023 / region frame §1.1), the corpus expects a record with
  `context.generated: true`.
- **I124, I182** (`s.trim().to_string()`, `s[a..b].to_string()`): facts give the chain `[trim|[, to_string]`
  with `result.use: returned` and the function's return type; the record turns `to_string` into a second
  `input` source (`expr: "to_string"`) and makes the site `lazy_escape`; expected one source, consumption
  `materialize` into `string` (a table row mapping `to_string` to `collect` did not change it; withdrawn).
- **I132** (`for &idx in idxs { s += a[idx]; }`): the access is reported with the element variable as a loop
  term (`{terms: [{ivar: "idx", coef: 1}], k: "variable", x_element_var: true}`, R-UNIT-3a/F4); the engine
  makes an `access` site of it whose `index_read` stage has no `args.k` (validator INDEX-KIND) and the loop
  keeps one source instead of two.
