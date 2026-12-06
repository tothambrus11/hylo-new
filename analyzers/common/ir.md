# Site facts: the intermediate representation between front ends and the shared engine

Version: IR 2 (`ir_version: "2"`; files written as `"1"` stay valid, every IR 2 addition is optional). Machine schema: `ir.schema.json` (JSON Schema 2020-12). The additions for spec version 2 are in §16.

## Changelog

Rule: after IR 1 the IR changes **only by adding optional fields**. Every change is listed
here with the date, the field and the reason. Front ends written against an earlier
entry keep working.

| Date | Change |
|---|---|
| 2026-12-06 | IR 1, first complete version. |
| 2026-12-06 | Added optional site field `instantiations` (F only: concrete type arguments seen for a generic site, §5.5), optional effect `rhs` value `index` (the update reads an induction variable or enumerate counter as a number, §7.6), optional `bound.from_size_of` (a bound variable computed from the size of a source, e.g. `rows = a.size() / cols`, §7.1), the `result.use` value `assignment_target` (§11: the construct, a subscript, is the target of an assignment, `v[k] = x`), optional `conditional` on body calls (§7.3: the call is under a condition in the body, needed by the `filter` idiom), and the convention that a loop fact **without** `effects` means the body was not analysed (§7). |
| 2026-12-06 (spec v1 update) | Optional fields adopted from the front-end teams' requests (the `x_` spellings stay accepted; see §15): stage `mode` (`read`/`write`/`readwrite` for a subscript that is assigned or compound-assigned; Swift R1, Julia R8, Rust R6), stage `optional_chain`, `implicit_self` (Swift R2, R5), `decl.trait` (Rust R3), stage `comprehension_of` (Julia R1), closure `passes_param_to` (Swift R3), `file.imports` (Swift R4, Julia R9), loop `header_filter` (Swift R7), access `subscripts` (Julia R3), type `method_table` (Julia R4), result `from_closure` (Rust R8) and `compound_op` (Rust R6), body-call `syntax` (`method`/`call`; Julia E4); `var_type`, `receiver_is_iterator` and `element_ref` may be `{value, lvl}` boxes (Swift and Julia `var_type` request, Rust R2, R15; the spelling `<field>` + `x_<field>_lvl` is converted to a box). No field was removed or narrowed. |
| 2026-12-06 (spec v2, IR 2) | Optional additions only, all in §16 (no field removed or narrowed; an IR 1 file is a valid IR 2 file). **Site status** (R-STATUS, §16.2): `binding.declared_in`, `binding.decl_at`; type `origin`, `module`, `decl_at`, `defines`, `tuple`, `element_is_reference`, `extent`; value `from_call`, `sequence_uses`, `searched`; stage `decl` gains `path`, `line`, `module`, `kind`, `owner`, `mutating` and origin `third_party`. **Index kind** (R-ACCESS, §16.3): index normal form `k`, `constant`, `names`, `key`, `value`; the engine reads the `index` of an `index` argument whether or not it carries `value` (E-RUSTIDX). **Language and files** (R-LANG, §16.4): run `repo_has_c_files`; file `cpp_only_token`, `analysed`, `reason`, `code_lines` (list) / `code_lines_rle`, `line_count`, `size_bytes`; `language` admits `c` `objc` `objcpp` `other`. **Region frame** (§16.5, `main-study/region-frame.md` §2): new fact `function` (`id`, `path`, `kind`, `name`, `start`, `end`, `parent`, `outermost`); site `function.kind` admits `closure`, `accessor`, `short_form`. **Other v2 rules** (§16.6): creation lengths (`binding.init.length`, bound `tokens`), operand kinds (`literal_kind`, `operand_role`, `charset`), loop variables (`secondary`, `element.destructured`, loop `locals`), implicit conversions (`implicit_conversion`), conditional compilation (`context.conditional`, `context.compiled`), cursor continuation (ivar `continues`), guards and last-element tests (`result.use` `guard`, `last_element_test`), exits `assert`/`panic`/`abort`, element-storage facts for R-MUT (access `through`, call `mutating`), worklist/draining/re-sliced loops (`condition_tests_empty`, `drains`, `reslices`), conditional data flow (`result.use` `branch_of_conditional`), size compared with zero (`result.zero_test`), splats (argument kind `splat`), destructuring (stage syntax `pattern`), implicit constructions (stage `implicit`), recursion `params` and `exits` (R-REC, R-IDIOM), macro facts (`macro.defined_in_repo` for arguments, `macro.expansion_time`). |
| 2026-12-06 (IR 2 correction, same day, before any front end shipped it) | **Renamed to match the v2 tooling** (`main-study/tools/build_regions.py`, `docs/validation.md`): file `code_lines` is now a **flat list of line numbers**; the run-length form is `code_lines_rle` = `[[first, count], …]` (the first IR 2 text used `code_lines` for `[[first, last], …]` ranges: do not emit that form); file `not_analysed_reason` is now `reason` (the old name stays accepted). `python3 -m engine --frame` now writes tool-readable `file` entries (with the engine's `code_role`, `vendored`, `generated` decisions) and the `function` facts, instead of a partition (the partition is `build_regions.py`'s job). Front ends still do not report `code_role`/`vendored`/`generated` (codebook decisions, §16.4). |

---

## 1. Why this exists and the one rule a front end must follow

Every analyzer is split in two (see `README.md`):

- a **front end**, specific to one language and one level (P0, P1, P2, P3, F of
  `analyzers/README.md`), that reads source code and reports **facts it can see**;
- the **shared engine** (`engine/`), the same for every language and level, that applies the
  codebook (`spec/codebook.md`) and the mapping tables (`spec/tables/<lang>.json`) to those
  facts and writes records valid against `spec/record.schema.json`.

The one rule: **a front end reports observations, never codebook decisions.** It says "the
stage is spelled `sort`, qualified `std::ranges`, receiver `v` whose declared type is
`std::vector<int>`"; it never says "op = sort, form = in_place, required = …". It says "the
loop variable `i` starts at the first index of `a`, is compared with the size of `a`, and
increases by 1"; it never says "R-RW-1 applies". It says "this `size()` call's value is used
only as the bound of loop `f12`"; it never decides that the size query is absorbed
(`R-UNIT-5`). The engine makes every decision, so that two languages, or two levels of
one language, differ only in which facts they could supply.

A front end that cannot see a fact **omits it**. It never fills a gap with a guess: an
absent fact makes the engine record `unknown` for every field that needed it.

## 2. File format

A facts file is JSON lines: one JSON object per line, UTF-8. Each object has a `fact`
member:

| `fact` | How many | Content |
|---|---|---|
| `run` | 0 or 1, first line | the front end: `{fact, ir_version, front_end: {name, version}, language, level}` |
| `file` | one per analysed file | file-level context facts (§4) |
| `site` | one per **candidate** site | the facts of one candidate traversal site (§5) |

A candidate is anything that may be a site: a loop statement, a call or method chain whose
names appear in the language's table (`spec/tables/<lang>.json`, `operations` and
`collisions`), a subscript, a comprehension, a broadcast, a recursive call. Front ends
should over-report candidates rather than under-report: the engine rejects non-sites by
the exclusion rules (`R-EXCL-*`) when the facts allow it.

Ids: every `site` fact has an `id` that is unique within the file of facts (e.g. `f12`).
Facts refer to each other by these ids (a lazy pipeline bound to a local refers to the
sites that use the local, a size query refers to the loop whose bound it is, …).

## 3. Levels on facts (`lvl`)

Every object in a fact **may** carry `lvl` ∈ `P0 P1 P2 P3 F`: the lowest analyzer level
whose information was needed to observe it (`analyzers/README.md`, table "Levels"). An
object without `lvl` inherits it from the nearest enclosing object; the `site` and `file`
objects must carry one.

- `P0`: tokens only (names, keywords, path, bracket nesting, comments).
- `P1`: syntax tree of the file (which name is a receiver, argument shapes, loop structure,
  what a result is bound to, local data flow that the tree shows without resolving names).
- `P2`: P1 plus declared types of locals, parameters and fields in the same file, imports,
  and the fixed tables of known library types and return types (`spec/tables/*.json`,
  `library_returns`).
- `P3`: compiler front end or language server without the project build.
- `F`: the project built or loaded; every type resolved.

The engine is run at one level L (`--level`). Before applying any rule it **deletes every
object whose `lvl` is above L, with its subtree** (array elements are removed). So a front
end may emit facts of several levels into one file and the engine can be run at each level
on the same file: the P2 run sees exactly what a P2 front end would see. Facts that need a
higher level must therefore be put in their own object with their own `lvl` (that is why
types, declarations and bindings are objects).

The engine fills every record's `resolution` from the levels of the facts each field
consulted (the maximum over the facts used), and never reports a level above L.

## 4. `file` facts

```json
{"fact": "file", "path": "src/foo.cpp", "language": "cpp", "lvl": "P0",
 "head_comments": ["Code generated by protoc. DO NOT EDIT."],
 "is_submodule": false, "included_by": ["src/a.cpp", "src/b.cpp"],
 "sibling_templates": [], "identical_upstream": {"value": false, "lvl": "F"},
 "build_role": {"value": "test", "lvl": "P3"}}
```

| Field | Meaning | Typical level |
|---|---|---|
| `path` | relative to the repository root, `/` separators (schema §2.1) | P0 |
| `language` | `cpp` `rust` `swift` `julia` | P0 |
| `head_comments` | text of every comment that starts within the first 20 lines, in order (used by `R-CTX-GEN`) | P0 |
| `is_submodule` | the file lies in a git submodule (`.gitmodules`) | P0 |
| `included_by` | paths of files that include this one (`#include`, Julia `include`) | P0 (lexical include lines) or P3 |
| `sibling_templates` | paths of sibling template files with the same stem (`*.gyb`) | P0 |
| `identical_upstream` | `{value, lvl}`: byte-identical to a known upstream file | F |
| `build_role` | `{value, lvl}`: role set by build configuration (`test`, `bench`, `example`, `build`) | P3/F |

The engine applies the path rules of `R-CTX-ROLE`, `R-CTX-VENDOR`, `R-CTX-GEN` and
`R-CTX-HEADER` itself; the front end only reports the raw facts above.

## 5. `site` facts: common part

```json
{"fact": "site", "id": "f3", "lvl": "P0",
 "anchor": {"path": "idioms.cpp", "line": 34, "col": 15, "token": "accumulate"},
 "construct": "chain",
 "function": {...}, "context": {...}, "values": [...],
 "chain": {...},
 "result": {...}}
```

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | unique id of this fact |
| `lvl` | yes | default level of everything in the fact |
| `anchor` | yes | the anchor token as fixed by schema §2.2 for the **construct as spelled** (`{path, line, col, token, ordinal?}`, byte columns). For a chain: the name token of the last stage in data-flow order; for a loop: the loop keyword; for a comprehension: the opening bracket; for a broadcast: the outermost `.` (or `@` of `@.`); for recursion: the callee name of the first recursive call; for a subscript: `[`. When the engine merges facts (a lazy binding with its use, `R-UNIT-2`) it chooses which fact's anchor the record keeps. |
| `construct` | yes | `chain` (library calls, methods, pipes, nested calls, operators and subscripts: every call-like or access candidate), `loop`, `comprehension`, `broadcast`, `recursion` |
| `function` | no | enclosing function (§5.1) |
| `context` | no | attributes, macros, doc comments around the site (§5.2) |
| `values` | no | every expression the site reads, writes or traverses, with what is known about it (§5.3) |
| `chain` / `loop` / `comprehension` / `broadcast` / `recursion` | the one named by `construct` | §6–§10 |
| `result` | no | what happens to the value the construct produces (§11) |

### 5.1 `function`

```json
"function": {"id": "idioms.cpp:gsum#1", "name": "gsum", "qualified": "conf::gsum", "kind": "function",
             "generic_params": [{"name": "R", "constraint": "std::ranges::random_access_range", "kind": "type"}],
             "lvl": "P1"}
```

- `id`: unique per function definition in the repository (used to group sites by function
  for `R-PASS-2` and to report `function`); `name`, `qualified` as spelled / as known.
- `kind`: `function` `method` `lambda` `macro` `toplevel`.
- `macro_name`: for `kind: macro`, the macro's name.
- `generic_params`: every type parameter **and** every parameter that makes the function
  generic in the sense of `R-CTX-GENERIC`: `{name, constraint, kind}` with `constraint` as
  spelled (`"unconstrained"` when none) and `kind` ∈ `type` (template / generic type
  parameter), `auto` (C++ `auto` parameter, generic lambda), `impl_trait` (Rust
  `impl Trait` argument), `some`, `any` (Swift), `dyn` (Rust `dyn Trait`), `untyped`
  (Julia argument without annotation), `abstract` (Julia argument annotated with an
  abstract or parametric type, e.g. `xs::AbstractVector`). For Julia the `name` is the
  argument name. Whether a source depends on a parameter is said on the value
  (`types[].generic_param`, §5.3).

### 5.2 `context`

```json
"context": {"enclosing_attrs": ["cfg(test)"],
            "macro": {"role": "argument", "name": "assert", "defined_in_repo": false},
            "in_doc_comment": false, "lvl": "P0"}
```

- `enclosing_attrs`: names of attributes, test macros and annotations that enclose the
  site, innermost last, spelled without `#[`/`]`/`@`: Rust `cfg(test)`, `test`, `bench`;
  C++ `TEST`, `TEST_F`, `TEST_CASE`, `BOOST_AUTO_TEST_CASE`; Swift `Test`; Julia
  `testset`, `benchmark`.
- `macro.role`: `none`; `argument` when the anchor token comes from a macro argument
  (`assert(…)`, `assert!(…)`, `@assert …`, `Threads.@threads for`, `@views`, `@.`,
  `GC.@preserve`, `vec![…]`); `body` when it comes from the body of a macro definition
  (then the site fact is emitted **once, at the definition**, schema §2.2 `R-ANCHOR-5`).
  `macro.name` as spelled (`assert`, `assert!`, `@assert`, `Threads.@threads`);
  `macro.defined_in_repo` for bodies (bodies defined outside the repository must not be
  reported at all).
- `in_doc_comment`: the site is code inside a doc comment (Rust doctest, Julia docstring).

### 5.3 `values`

Every expression the site reads, writes, traverses or receives as a position is listed
once in `values` and referred to elsewhere by its `vid`.

```json
{"vid": "v0", "expr": "v", "lvl": "P1",
 "binding": {"name": "v", "id": "idioms.cpp:idiom_I13#v", "decl": "param", "reassigned": false},
 "types": [{"spelled": "const std::vector<int>&", "canonical": "std::vector<int>",
            "element": "int", "via": "declaration", "lvl": "P2"}]}
```

| Field | Meaning |
|---|---|
| `vid` | id within this fact (`v0`, `v1`, …) |
| `expr` | expression as spelled |
| `binding` | if `expr` is (or starts at) a named variable: `{name, id, decl, reassigned, init, lvl}`. `id` is unique per variable in the repository (same id = same variable); `decl` ∈ `param` `local` `field` `global` `static` `closure_param` `loop_var`; `reassigned`: the variable is assigned again in the function between its initialisation and this site |
| `binding.init` | how the variable was initialised: `{kind, of, site, first_use_is_this_site, lvl}` with `kind` ∈ `copy` (copy construction / `let c = v` of a value type), `clone`, `to_vec`, `collect`, `convert` (`Array(x)`, `Vector(x)`), `sized` (constructed with a size), `literal`, `site_result` (the result of another candidate site, `site` = its id), `call` (another call), `other`; `of`: the vid of the copied/collected value (listed in the same `values`); `first_use_is_this_site`: this site is the first use of the variable after the initialisation (needed by `R-CANON-5`) |
| `types` | everything known about the type, one entry per way it was learned (§5.4) |
| `derived` | the value is part of another value: `{from: vid, how, index}` with `how` ∈ `index` (`m[i]`: a row), `field`, `deref`, `slice`; `index` in the normal form of §7.4 |
| `element_of` | the value is an element produced by a stage of another candidate site (a closure parameter of `map` after `windows(2)`, the chunk `c` in `map(|c| …)`): `{site, stage}` (`stage` = 0-based stage index in that site's chain). Used by `R-UNIT-4`. |
| `literal_list` | the value is a literal list or tuple of sequences (`[a, b]`, `(a, b)`): the vids of its members (`R-CANON-10`) |
| `is_scalar` | the value is known not to be a sequence (a number broadcast with sequences, `a` in `a .* x`) |

### 5.4 Type facts

```json
{"spelled": "const std::vector<int>&", "canonical": "std::vector<int>", "element": "int",
 "generic_param": null, "via": "declaration", "lvl": "P2"}
```

- `spelled`: as written in the source (if it was written).
- `canonical`: the resolved type written in the language's usual spelling **without**
  references, `const`, `mut`, `&`, `*`-to-element or `inout` (`std::vector<int>`,
  `Vec<i32>`, `Array<Int>`, `Vector{Int64}`, `&[i32]` stays `&[i32]` because a slice
  reference is its own structure). The tables in `spec/tables/<lang>.json` are matched
  against `canonical` first and against `spelled` second (after stripping qualifiers as
  the table's `normalize` list says).
- `element`: the element type, spelled, when known (`int`, `f64`, `Option<i32>`,
  `Union{Missing, Int}`). Used by `R-ORDER-2` (integer/boolean/floating point) and
  `R-CANON-11` (optional elements).
- `generic_param`: name of the function's generic parameter (§5.1) this type depends on,
  if any (`R-CTX-GENERIC`).
- `via`: `declaration` (declared type in the same file), `literal` (array/string literal),
  `constructor` (constructed in the same file), `library_return` (from the
  `library_returns` table: `std::views::iota(1)`, `1..`, `eachline(io)`), `inference`
  (local inference by the front end, P2), `compiler` (P3/F), `trace` (Julia tracing, F).
- `lvl`: required in practice (P2 for a declared type, P3/F for compiler types).

### 5.5 `instantiations` (F only)

```json
"instantiations": [{"type_args": ["std::vector<int>"], "at": {"path": "idioms.cpp", "line": 553, "col": 10, "token": "gsum"},
                    "values": [{"vid": "v0", "types": [{"canonical": "std::vector<int>", "via": "compiler", "lvl": "F"}]}], "lvl": "F"}]
```

For a site in a generic definition, one entry per distinct tuple of concrete type arguments the front end saw: `type_args` as spelled, `at` the point of instantiation (or the call that caused it), and `values` giving the concrete types of the site's values (same `vid`s as in `values`). The engine emits one `instantiation` record per entry (`R-CTX-GENERIC` 4).

## 6. `chain` (library calls, methods, pipes, nested calls, operators, subscripts)

```json
"chain": {"stages": [
  {"name": "accumulate", "spelled": "std::accumulate", "qualifier": "std", "syntax": "call",
   "anchor": {"path": "idioms.cpp", "line": 34, "col": 15, "token": "accumulate"},
   "receiver": null,
   "args": [{"kind": "iter", "value": "v0", "pos": "begin"},
            {"kind": "iter", "value": "v0", "pos": "end"},
            {"kind": "literal", "literal": "0"}],
   "decl": {"qualified": "std::accumulate", "origin": "std", "lvl": "P3"}}]}
```

Stages are listed in **data-flow order** (for `sum(map(f, filter(p, v)))`: `filter`, `map`,
`sum`; for `v.iter().filter(p).count()`: `iter`, `filter`, `count`; for
`v | views::filter(p) | views::transform(f)`: `filter`, `transform`). Report every stage as
spelled, including identity adaptors (`iter()`, `views::all`, `.lazy`, `copied()`): removing
them is a codebook decision (`R-CANON-0`). A chain contains only stages connected by direct
data flow inside one expression (`R-UNIT-1`); a lazy pipeline bound to a local is a chain of
its own and its uses are other chains or loops, linked through `result.binding.uses` (§11).

### 6.1 Stage

| Field | Meaning |
|---|---|
| `name` | unqualified name as spelled (`sort`, `count_if`, `iter`, `sort!`, `reversed`, `[` for a subscript, the operator token for an operator: `in`, `∈`, `+`, `!=`) |
| `spelled` | the full spelling (`std::ranges::sort`, `Iterators.reverse`) |
| `qualifier` | namespace/module qualifier as spelled (`std`, `std::ranges`, `std::views`, `Iterators`, `Base`), or omitted |
| `syntax` | `call` (free function), `method` (`x.f()`), `pipe` (`x \| f`, Julia `x \|> f`), `operator`, `subscript`, `macro` (`@view`), `constructor` (`std::vector<int>(b, e)`, `Array(x)`, `[Double](…)`), `property` (Swift `a.last`, `a.count`, `a.isEmpty`, `a.indices`, `.lazy`), `comprehension_clause` |
| `anchor` | anchor of the stage's name token |
| `receiver` | what the stage operates on when it is a method or pipe: a `vid` or `"stage:<n>"` (the output of stage n) |
| `args` | arguments in source order (§6.2); for a free function the sequence arguments appear here too |
| `arity` | number of arguments as written, not counting the receiver of a method or pipe |
| `trailing_closure` | Swift trailing closure present |
| `decl` | the resolved declaration: `{qualified, origin, lvl}`, `origin` ∈ `std` (standard library of the language), `repo` (defined in the analysed repository), `dependency`, `unknown` |
| `result_type` | type fact (§5.4) of the stage's result, when known |
| `receiver_is_iterator` | `true` when the receiver is an iterator/lazy object rather than a container (Rust `it.clone()`); omitted when unknown |

### 6.2 Argument

| `kind` | Fields | Example |
|---|---|---|
| `value` | `value` (vid) | `zip(a, b)`: `b`; `append!(b, a)`: both |
| `stage` | `stage` (`"stage:<n>"`) | `v.erase(std::unique(…), v.end())`: the first argument |
| `iter` | `value`, `pos` ∈ `begin` `end` `rbegin` `rend` `data`, `offset` (optional `{sign, k, value}`) | `v.begin()`, `v.end() - 1` → `{"pos": "end", "offset": {"sign": "-", "k": "literal", "value": 1}}`; `v.begin() + i` → `k: "variable"` |
| `range` | `value`, `lo`, `hi`, `step` each `{base, offset, k}` with `base` ∈ `start` `end` `var` `absent` | `v[1..v.len()-1]` → `lo {start, 1, literal}`, `hi {end, -1, literal}`; `v[i:j]` → both `var` |
| `position` | `site` (id of the site that produced it), `value` (the variable holding it, optional) | `v.erase(it)` after `it = find(…)`; `v.insert(i, x)` after `i = partition_point(…)` |
| `index` | `index` in the normal form of §7.4 (for subscripts outside loops: `{"terms": [], "const": 0}` for `v[0]`, `{"var": true}` for `v[k]`, `{"base": "end", "const": -1}` for `v[v.len()-1]`, `v[end]`) | |
| `closure` | `closure` (§6.3) | `[](int x){ return x > 0; }`, `\|x\| x * x`, `{ $0 < $1 }`, `x -> 2x` |
| `function` | `name` (spelled function object or name) | `std::plus<>{}`, `iseven`, `>(0)` (Julia curried comparison: `name: ">"`, `curried: true`) |
| `projection` | `name` | `&Rec::key` |
| `exec_policy` | `name` | `std::execution::par` |
| `inserter` | `name`, `value` | `std::back_inserter(out)` |
| `literal` | `literal` (text) | `0`, `"ab"`, `'x'` |
| `variable` | `name`, `constant` (bool: `const`/`constexpr`/`let` constant known to the front end) | `k` in `rotate_left(k)` |
| `keyword` | `keyword`, `arg` (a nested argument) | Julia `init = 0`, `dims = 1`, `by = f`; Swift labels go in `label` instead |
| `default` | | C++ `{}` placeholder for a default projection/comparator |
| `other` | `text` | anything else |

Every argument may carry `label` (Swift argument label, `where:`, `of:`, `by:`,
`contentsOf:`) and `lvl`.

### 6.3 Closure

```json
"closure": {"params": 2, "shape": {"kind": "binop", "op": "+"}, "body_sites": ["f9"], "lvl": "P1"}
```

`shape.kind` describes the closure body as written, nothing more:
`binop` (the body is exactly `p0 OP p1` for its two parameters; `op` the operator or
function name: `+`, `*`, `min`, `max`, `&&`); `identity` (`{ $0 }`, `|x| x`);
`projection` (one field or call on the parameter: `r -> r.key`, `|r| r.key`);
`key_compare` (`{ $0.key < $1.key }`); `predicate` (returns a boolean expression of its
parameter); `has_value` (`o.has_value()`, `!isnothing(o)`); `deref` (`*o`, `o!`,
`something(o)`); `other`. `body_sites` lists candidate sites inside the body (they are
separate sites, `R-UNIT-4`). `captures_mutable`: the closure writes a captured variable.

## 7. `loop`

One `site` fact per **outermost** loop statement; nested loops are inside it (`loops`),
because whether an inner loop is its own site or absorbed into a loop nest (`R-UNIT-3`) is
an engine decision.

```json
"loop": {"syntax": "c_for",
  "induction": [{"name": "i", "kind": "integer",
                 "init": {"kind": "start", "of": "v0", "offset": 0},
                 "bound": {"kind": "end", "of": "v0", "offset": 0},
                 "updates": [{"delta": 1}]}],
  "accesses": [{"value": "v0", "index": {"terms": [{"ivar": "i", "coef": 1}], "const": 0},
                "mode": "read", "syntax": "subscript"}],
  "effects": [{"kind": "update", "var": "s", "var_type": "int", "op": "+", "rhs": "element"}]}
```

| Field | Meaning |
|---|---|
| `syntax` | `range_for` (C++ `for (x : r)`), `for_in` (Rust/Swift/Julia `for x in …`), `c_for` (`for (init; cond; step)`), `while`, `do_while` (C++ `do`, Swift `repeat`), `loop` (Rust `loop`), `while_let` (`while let Some(x) = it.next()`), `for_await` (Swift `for await`), `for_multi` (Julia `for i in a, j in b`: one `for`, several ranges; the inner ranges are reported as nested `loops`) |
| `anchor` | for nested loops: the inner loop's keyword (the outermost loop's anchor is the site anchor) |
| `header` | the pipeline in a for-each header, as a chain object `{stages: […]}` whose first stage's receiver/args name the iterated values (`for x in v.iter().rev()`, `for (x : v \| views::reverse)`, `for x in Iterators.reverse(v)`) |
| `iterates` | what a for-each loop iterates: a vid, or `"stage:<n>"` of `header` (the last stage); omitted for index and cursor loops |
| `element` | the for-each element binding: `{names, binding}` with `binding` ∈ `value` `ref` `mut_ref` `destructure` |
| `induction` | induction variables and cursors (§7.1) |
| `condition_reads` | what the loop condition reads besides induction variables: list of `element` (it reads elements of a source, e.g. `a[j-1] > key`), `traversal` (the condition is itself the step of a traversal: `std::getline(in, line)`, `while let Some(x) = it.next()`, `iterate(v, st) !== nothing`), `other` |
| `accesses` | every access to a source in the body, outside nested loops (§7.2) |
| `calls` | every call on a source in the body: push, insert, erase, swap, … (§7.3) |
| `exits` | `break`, `return`, `throw`, `?`, `goto` out of the loop (§7.5) |
| `effects` | the body's other statements, classified by shape (§7.6). Give `effects: []` when the body was analysed and has none; omit the field when the body was not analysed (then every field that depends on the body is `unknown`) |
| `loops` | nested loops, same shape, each with its own `anchor` |
| `body_sites` | ids of other candidate site facts that lie inside the body (chains in the body that are not accesses or calls on a source of this loop); informative |

### 7.1 Induction variables and cursors

```json
{"name": "j", "kind": "integer",
 "init": {"kind": "end", "of": "v0", "offset": 0},
 "bound": {"kind": "ivar", "ivar": "i", "offset": 1},
 "updates": [{"delta": -1}]}
```

| Field | Meaning |
|---|---|
| `name` | as spelled |
| `kind` | `integer` (an integer that may index sources), `iterator` (C++ iterator, Swift index, Rust iterator object), `pointer`, `state` (Julia `iterate` state), `other` |
| `of` | for `iterator`, `pointer`, `state`: the vid it points into |
| `range` | for `for i in R` loops: the vid of the range value `R` (an `integer_range`) when there is one |
| `init` | where it starts, **normalised relative to a source**: `{kind: "start", of, offset}` = the first position of `of` plus `offset` (C++/Rust/Swift index 0, Julia `firstindex`/1, `begin()`, `startIndex`); `{kind: "end", of, offset}` = the past-the-end position plus `offset` (`end` always means one past the last element in every language: C++ `a.size()` and Rust `a.len()` are `{end, 0}`; the last element `a.size()-1`, Julia `length(a)` or `lastindex(a)` is `{end, -1}`); `{kind: "ivar", ivar, offset}` (`j = i + 1`, `j = i`); `{kind: "const", value}` when no source relates; `{kind: "var"}` (a variable the front end cannot relate); `{kind: "param"}` (a parameter of the function, e.g. a pointer argument) |
| `bound` | the termination test on this variable, same normalisation, written as the limit position the variable must stay below (increasing variables: exclusive upper limit, so C++ `i < a.size()` and Julia `i <= length(a)` are both `{end, of, offset: 0}`) or must not go below (decreasing variables: `inclusive: true` means the limit itself is visited): `{kind: "end", of, offset, via_local}` (`i < a.size()`, `i <= length(a)`, `it != v.end()`; `via_local`: the bound is a local such as `n` initialised from the size of `of`), `{kind: "start", of, offset, inclusive}` (descending to the first element), `{kind: "ivar", ivar, offset}` (`i + 1 < j` → `{ivar: "j", offset: -1}`), `{kind: "var", name, from_size_of}` (another variable: `rows`, `cols`, `k`; `from_size_of`: the vid whose size the variable was computed from, as in `rows = a.size() / cols`), `{kind: "const", value}`, `{kind: "sentinel", of}` (`while (*p)`), `{kind: "none"}` (no test on this variable) |
| `updates` | every change in the loop step or body: `{delta, conditional, from_call}`; `delta` is an integer (`1`, `-1`, `3`), `"var"` (loop-invariant non-constant), `"data"` (data-dependent), `"midpoint"` (`lo = mid + 1`, `hi = mid` in a binary search), `"call"` (assigned from a call result, `it = v.erase(it)`; `from_call` = index into `calls`) ; `conditional`: the update is under a condition inside the body |
| `derived` | variables computed from others each iteration: `{kind: "midpoint", of: ["lo", "hi"]}` for `mid` |
| `lvl` | |

For a range-based loop over integers (`for i in 0..a.len()`, `for i in eachindex(a)`,
`for i in a.indices`, `for i in (0..n).rev()`, `for i in stride(from: 0, to: a.count, by: 3)`,
`for i in 1:3:length(a)`), report the integer induction variable with its `init`, `bound`
and `updates` as if the loop were written with a counter. Ranges over iterator pairs
(`for (auto it = b; it != e; ++it)`) are `iterator` induction variables.

### 7.2 Accesses

```json
{"value": "v0", "index": {"terms": [{"ivar": "i", "coef": 1}], "const": -1}, "mode": "read",
 "syntax": "subscript", "anchor": {...}, "element_ref": "none"}
```

- `value`: the accessed source (vid). A nested subscript `m[i][j]` is an access to the
  value `m[i]` (listed in `values` with `derived: {from: m, how: "index", index: …}`) with
  index `j`, and the outer loop has an access to `m` with index `i` (`R-UNIT-3`).
- `index` (normal form): `{terms: [{ivar, coef}], const, base}`; `coef` is an integer or
  `"var"` (`a[i*cols + j]` → `[{i, "var"}, {j, 1}]`); `base` ∈ `start` (default) `end`
  (`a[n-1-i]` → `{terms: [{i, -1}], const: -1, base: "end"}`). Other forms:
  `{midpoint: ["lo", "hi"]}`, `{indirect: true}` (`a[idx[i]]`), `{var: true}` (an index that
  involves no induction variable), `{unknown: true}`. For iterators and pointers, `*it`
  and `it->m` are accesses with index `{terms: [{it, 1}]}`.
- `mode`: `read`, `write`, `readwrite`.
- `syntax`: `subscript`, `deref`, `arrow`, `call` (`at`, `getindex`), `element` (the for-each
  element variable itself, for writes through a mutable element binding).
- `element_ref`: `none`; `kept` when the address or a reference/borrow of the element is
  kept beyond the step (pushed, stored, returned, compared by address).

### 7.3 Calls on sources in the body

```json
{"value": "v1", "name": "push_back", "spelled": "out.push_back", "position": null,
 "args_from_elements": true, "result_to_ivar": null, "anchor": {...}}
```

`value` is the receiver (vid). `position`: the position argument in the index normal form
(`v.erase(it)` → `{terms: [{it, 1}]}`; `v.insert(v.begin() + i + 1, x)` →
`{terms: [{i, 1}], const: 1}`), or `null`. `args_from_elements`: the inserted/appended value
is computed from elements read by this loop. `result_to_ivar`: the call's result is assigned
to that induction variable (`it = v.erase(it)`). `element_ref`: `kept` when the argument is a
reference/address of an element (`out.push_back(&x)`). `conditional`: the call is under a condition in the body.

### 7.4 Index normal form (used by accesses, calls, `index` args, `derived`)

```
{"terms": [{"ivar": "i", "coef": 1}, …], "const": <int>, "base": "start" | "end"}
| {"midpoint": ["lo", "hi"]} | {"indirect": true} | {"var": true} | {"unknown": true}
```

### 7.5 Exits

`{kind, depends, returns, conditional}`: `kind` ∈ `break` `return` `throw` `try` (`?`,
`try`) `goto` `condition` (the loop condition itself reads elements, see
`condition_reads`); `depends` ⊆ {`element`, `ivar`, `other`}: what the exit's condition
reads; `returns`: for `return`, what is returned (`element`, `position`, `const`, `other`,
`none`); `conditional` (default true).

### 7.6 Effects (body statements other than accesses, calls on sources and exits)

| `kind` | Fields | Example |
|---|---|---|
| `update` | `var`, `var_type`, `op`, `rhs` ∈ `element` (one element read by this loop), `elements` (an expression of elements and loop-invariant values), `index` (the expression also reads an induction variable or an enumerate counter as a number), `const`, `other`; `conditional` | `s += a[i]` (`op "+"`, `rhs element`), `s += (x-m)*(x-m)` (`rhs elements`), `++n` (`op "+"`, `rhs const`), `s = s * 0.5 + x` (`op "other"`) |
| `assign` | `var`, `rhs` ∈ `element` `position` `const` `other`, `conditional` | `r = x; break`, `found = true` |
| `call` | `callee`, `origin`, `args_from_elements`, `conditional` | `print(x)`, `helper(x)` |
| `element_ref_escapes` | `how` ∈ `collected` `stored` `returned` `compared` | `out.push_back(&x)` (also visible as a call with `element_ref: kept`) |
| `other` | `text` | anything not covered |

`var_type` is the spelled or resolved type of the accumulator (`int`, `long`, `double`,
`f64`, `Int`, `Float64`); give it a `lvl` object if it needed type information:
`{"kind": "update", …, "var_type": "double", "lvl": "P2"}`.

## 8. `comprehension`

```json
"comprehension": {"bracket": "[",
  "generators": [{"vars": ["x"], "iterates": "v0", "header": null}],
  "filters": 1, "into": {"canonical": "Vector{Int64}", "via": "compiler", "lvl": "F"}}
```

`generators`: one per `for` clause, outermost first; `iterates` a vid or `"stage:<n>"` of
the generator's `header` chain. `filters`: number of `if` clauses. `element_shape`: a
closure-shape object (§6.3) for the produced expression. `driver_call`: when the generator
is the sole argument of a call without its own parentheses (`sum(f(x) for x in v)`), the
chain that consumes it is reported as a `chain` site whose stage has an argument of kind
`stage` pointing at the comprehension; the comprehension fact then has `driver_call` = that
site's id (schema §2.2: the site anchors on the call).

## 9. `broadcast`

```json
"broadcast": {"operands": ["v0", "v1"], "target": "v1", "in_place": true,
              "dotted": ["*", "+"], "macro": false}
```

`operands`: vids of every operand (scalars are values with `is_scalar: true`); `target`: the
vid assigned by `.=`; `in_place`: `.=` (or `@.` with `=`); `dotted`: the dotted operators and
functions as spelled; `macro`: written with `@.`.

## 10. `recursion`

```json
"recursion": {"param": "v0",
  "calls": [{"anchor": {...}, "derivation": {"kind": "drop_front", "k": 1}, "copies": false}],
  "base_case": "empty", "combine": {"shape": {"kind": "binop", "op": "+"}}}
```

`param`: the sequence parameter (vid). `calls`: every recursive call, with `derivation` of
the argument from the parameter: `drop_front` / `drop_back` (`k`), `split_first` /
`split_second` (`at`: `midpoint` or `var`), `other`; `copies`: the derivation copies (Julia
`v[2:end]` without `@view`). `base_case`: `empty`, `size_le_1`, `other`. `combine`: how the
results are combined (a closure object of §6.3, e.g. `{"shape": {"kind": "binop", "op": "+"}}`). Reads of the head/first element and the size
test belong to the recursion site and need no separate facts.

## 11. `result`: what happens to the value the construct produces

```json
"result": {"use": "bound", "lvl": "P1",
  "binding": {"name": "it", "id": "idioms.cpp:idiom_I06#it", "reassigned": false,
              "uses": [{"kind": "deref_after_end_test"}, {"kind": "position_arg", "site": "f7"}]}}
```

| `use` | Meaning |
|---|---|
| `discarded` | the value is not used |
| `returned` | returned from the enclosing function |
| `stored` | assigned to a field, global, static, outer variable or into a container |
| `bound` | bound to a local; `binding` says how it is used later |
| `passed` | passed as an argument; `callee` says to what |
| `absence_test` | compared only with "not found" (`!= end`, `!= npos`, `!== nothing`, `.is_some()`, `!= nil`, `.is_ok()`) |
| `deref_after_end_test` | compared with the end and immediately dereferenced (`it != end ? *it : d`) |
| `compared_order` | compared by `<`/`>` with another value; `compared_with` = the id of the other candidate site when it is one |
| `condition` | used as a boolean condition |
| `operand` | used as an operand of arithmetic or in a larger expression (a number) |
| `iterated` | iterated by a loop or consumed by another candidate (the consumer's fact refers to this one through a value whose `binding.init.site` is this fact, or `stage` args) |
| `loop_bound` | the value is the bound of a loop: `site` = the loop fact's id |
| `ivar_init` | the value initialises an induction variable of loop `site` |
| `index_expr` | the value is used inside an index or argument expression of candidate `site` (`c[c.size()/2]`, `v.begin() + v.size()/2`) |
| `arg_with_raw_view` | the value is passed in the same argument list as a raw view of the same source (`f(v.data(), v.size())`): `site` = the raw-view fact |
| `assignment_target` | the construct (a subscript or `at`) is the target of an assignment (`v[k] = x`) |
| `collected_into` | the value initialises a container (`std::vector<int> out(a.size())`, `zeros(length(a))`): informative |
| `unknown` | |

Other fields: `callee` `{name, origin, known_library, lvl}` (for `passed`; `known_library`:
the callee is a standard-library function of the language or a known library operation);
`binding` `{name, id, reassigned, uses: [use…]}` (for `bound`), with each use one of
`{kind: "source_of", site}` (the local is a source of candidate `site`), `{kind:
"position_arg", site}`, `{kind: "returned"}`, `{kind: "stored"}`, `{kind: "passed", callee}`,
`{kind: "absence_test"}`, `{kind: "deref_after_end_test"}`, `{kind: "number"}`, `{kind:
"compared_order", site}`, `{kind: "loop_bound", site}`, `{kind: "index_expr", site}`,
`{kind: "ivar_init", site}`, `{kind: "operand"}`; `into` (type fact of the container the
result is materialised into, when the construct materialises: the constructor's type,
`collect::<Vec<_>>()` target, `Array(…)`); `element_refs` (the materialised result holds
references/pointers to the source's elements: `Vec<&i32>`); `in_loop_header` (P0 shortcut:
the candidate lies lexically inside the header of loop `site`).

## 12. What the engine does with the facts (overview)

1. Deletes facts above the run level (§3).
2. Links facts: lazy bindings with their uses (`R-UNIT-2`), positions with the sites that
   use them (`R-UNIT-6`), size queries with loops and index expressions (`R-UNIT-5`), copies
   with in-place reorderings (`R-CANON-5`), closure parameters with producing stages
   (`R-UNIT-4`), loop bodies with nested loops (`R-UNIT-3`).
3. Maps stage names to operations with `spec/tables/<lang>.json`, rejects name collisions
   (`R-EXCL-*`), canonicalises (`R-CANON-*`), decides kinds.
4. Decides sources, roles, structure and `provided` from type facts and the tables;
   `required`, `required_min`, `used` from the operation table (`R-OP`) or the loop rules
   (`R-LOOP`, `R-RW`); consumption, early exit, mutation, escapes, idiom, retraversal groups,
   context.
5. Writes one record per site with `rules` and `resolution`.

## 13. Worked examples, one per site kind

The facts below are abridged from `tests/oracle/` (line and column numbers illustrative) (which holds complete, machine-checked
facts for the conformance corpus) and show what a level-F front end emits. A P0 front end
emits the same `anchor`, `construct`, stage `name`s and loop `syntax`, and nothing else
(`p0/`).

### 13.1 `call`: `std::accumulate(v.begin(), v.end(), 0)` (I01, C++)

```json
{"fact": "site", "id": "c-I01a", "lvl": "P0",
 "anchor": {"path": "idioms.cpp", "line": 34, "col": 15, "token": "accumulate"},
 "construct": "chain",
 "function": {"id": "idioms.cpp:idiom_I01_sum_int", "name": "idiom_I01_sum_int", "kind": "function", "lvl": "P1"},
 "values": [{"vid": "v0", "expr": "v", "lvl": "P1",
             "binding": {"name": "v", "id": "idioms.cpp:idiom_I01_sum_int#v", "decl": "param"},
             "types": [{"spelled": "const std::vector<int>&", "canonical": "std::vector<int>",
                        "element": "int", "via": "declaration", "lvl": "P2"}]}],
 "chain": {"stages": [{"name": "accumulate", "spelled": "std::accumulate", "qualifier": "std",
                       "syntax": "call", "lvl": "P0",
                       "args": [{"kind": "iter", "value": "v0", "pos": "begin", "lvl": "P1"},
                                {"kind": "iter", "value": "v0", "pos": "end", "lvl": "P1"},
                                {"kind": "literal", "literal": "0", "lvl": "P1"}]}]},
 "result": {"use": "returned", "lvl": "P1"}}
```

The engine maps `std::accumulate` (table `operations`) to `fold`, `terminal`, default
operator `+`; the element type `int` makes `+` commutative (`R-ORDER-2`), so
`required = Δ{finite}`.

### 13.2 `pipeline` with a local lazy binding: I42 (Rust)

Two facts: the chain bound to `evens`, and the loop that iterates `evens`.

```json
{"fact": "site", "id": "r-I42-bind", "lvl": "P0", "construct": "chain",
 "anchor": {"path": "idioms.rs", "line": 199, "col": 21, "token": "filter"},
 "values": [{"vid": "v0", "expr": "v", "binding": {"name": "v", "id": "idioms.rs:idiom_I42#v", "decl": "param", "lvl": "P1"},
             "types": [{"canonical": "Vec<i32>", "element": "i32", "via": "declaration", "lvl": "P2"}]}],
 "chain": {"stages": [{"name": "iter", "syntax": "method", "receiver": "v0", "lvl": "P1"},
                      {"name": "filter", "syntax": "method", "receiver": "stage:0", "lvl": "P1",
                       "args": [{"kind": "closure", "closure": {"params": 1, "shape": {"kind": "predicate"}}}]}]},
 "result": {"use": "bound", "lvl": "P1",
            "binding": {"name": "evens", "id": "idioms.rs:idiom_I42#evens", "reassigned": false,
                        "uses": [{"kind": "source_of", "site": "r-I42-loop"}]}}}
{"fact": "site", "id": "r-I42-loop", "lvl": "P0", "construct": "loop",
 "anchor": {"path": "idioms.rs", "line": 201, "col": 5, "token": "for"},
 "values": [{"vid": "v0", "expr": "evens", "lvl": "P1",
             "binding": {"name": "evens", "id": "idioms.rs:idiom_I42#evens", "decl": "local",
                         "init": {"kind": "site_result", "site": "r-I42-bind"}}}],
 "loop": {"syntax": "for_in", "iterates": "v0", "lvl": "P1",
          "element": {"names": ["x"], "binding": "destructure"},
          "effects": [{"kind": "update", "var": "s", "var_type": "f64", "op": "other", "rhs": "elements"}]}}
```

The engine merges them (`R-UNIT-2`, one use), drops `iter` (`R-CANON-0`), and emits one
`foreach_loop` record anchored on `for` with stages `filter (lazy), for_each (terminal)`.

### 13.3 `comprehension`: `[x^2 for x in v if iseven(x)]` (I38, Julia)

```json
{"fact": "site", "id": "j-I38", "lvl": "P0", "construct": "comprehension",
 "anchor": {"path": "idioms.jl", "line": 112, "col": 47, "token": "["},
 "values": [{"vid": "v0", "expr": "v", "types": [{"canonical": "Vector{Int64}", "element": "Int64", "via": "declaration", "lvl": "P2"}]}],
 "comprehension": {"bracket": "[", "generators": [{"vars": ["x"], "iterates": "v0"}], "filters": 1, "lvl": "P1"},
 "result": {"use": "returned", "lvl": "P1"}}
```

### 13.4 `broadcast`: `y .= a .* x .+ y` (I79, Julia)

```json
{"fact": "site", "id": "j-I79", "lvl": "P0", "construct": "broadcast",
 "anchor": {"path": "idioms.jl", "line": 397, "col": 7, "token": "."},
 "values": [{"vid": "v0", "expr": "y", "types": [{"canonical": "Vector{Float64}", "element": "Float64", "via": "declaration", "lvl": "P2"}]},
            {"vid": "v1", "expr": "a", "is_scalar": true, "lvl": "P2"},
            {"vid": "v2", "expr": "x", "types": [{"canonical": "Vector{Float64}", "element": "Float64", "via": "declaration", "lvl": "P2"}]}],
 "broadcast": {"operands": ["v1", "v2", "v0"], "target": "v0", "in_place": true, "dotted": ["=", "*", "+"], "lvl": "P1"}}
```

### 13.5 `foreach_loop`: `for (int x : v) s += x;` (I46, C++)

```json
{"fact": "site", "id": "c-I46", "lvl": "P0", "construct": "loop",
 "anchor": {"path": "idioms.cpp", "line": 251, "col": 3, "token": "for"},
 "values": [{"vid": "v0", "expr": "v", "types": [{"canonical": "std::vector<int>", "element": "int", "via": "declaration", "lvl": "P2"}]}],
 "loop": {"syntax": "range_for", "iterates": "v0", "element": {"names": ["x"], "binding": "value"}, "lvl": "P1",
          "effects": [{"kind": "update", "var": "s", "var_type": "int", "op": "+", "rhs": "element"}]}}
```

### 13.6 `index_loop`: two converging indices (I52, Rust)

```json
{"fact": "site", "id": "r-I52", "lvl": "P0", "construct": "loop",
 "anchor": {"path": "idioms.rs", "line": 287, "col": 5, "token": "while"},
 "values": [{"vid": "v0", "expr": "a", "types": [{"canonical": "Vec<i32>", "element": "i32", "via": "declaration", "lvl": "P2"}]}],
 "loop": {"syntax": "while", "lvl": "P1",
   "induction": [{"name": "i", "kind": "integer", "init": {"kind": "start", "of": "v0", "offset": 0},
                  "bound": {"kind": "ivar", "ivar": "j", "offset": -1}, "updates": [{"delta": 1}]},
                 {"name": "j", "kind": "integer", "init": {"kind": "end", "of": "v0", "offset": 0},
                  "bound": {"kind": "none"}, "updates": [{"delta": -1}]}],
   "accesses": [{"value": "v0", "index": {"terms": [{"ivar": "i", "coef": 1}], "const": 0}, "mode": "read"},
                {"value": "v0", "index": {"terms": [{"ivar": "j", "coef": 1}], "const": -1}, "mode": "read"}],
   "exits": [{"kind": "return", "depends": ["element"], "returns": "const"}]}}
```

### 13.7 `cursor_loop`: erase while iterating (I59, C++)

```json
{"fact": "site", "id": "c-I59", "lvl": "P0", "construct": "loop",
 "anchor": {"path": "idioms.cpp", "line": 351, "col": 3, "token": "for"},
 "values": [{"vid": "v0", "expr": "v", "types": [{"canonical": "std::vector<int>", "element": "int", "via": "declaration", "lvl": "P2"}]}],
 "loop": {"syntax": "c_for", "lvl": "P1",
   "induction": [{"name": "it", "kind": "iterator", "of": "v0",
                  "init": {"kind": "start", "of": "v0", "offset": 0}, "bound": {"kind": "end", "of": "v0", "offset": 0},
                  "updates": [{"delta": "call", "from_call": 0, "conditional": true}, {"delta": 1, "conditional": true}]}],
   "accesses": [{"value": "v0", "index": {"terms": [{"ivar": "it", "coef": 1}], "const": 0}, "mode": "read", "syntax": "deref"}],
   "calls": [{"value": "v0", "name": "erase", "position": {"terms": [{"ivar": "it", "coef": 1}], "const": 0}, "result_to_ivar": "it"}]}}
```

### 13.8 `recursion`: `s[0] + sum(&s[1..])` (I77, Rust)

```json
{"fact": "site", "id": "r-I77", "lvl": "P0", "construct": "recursion",
 "anchor": {"path": "idioms.rs", "line": 466, "col": 16, "token": "idiom_I77_recursive_sum"},
 "values": [{"vid": "v0", "expr": "s", "types": [{"canonical": "&[i32]", "element": "i32", "via": "declaration", "lvl": "P2"}]}],
 "recursion": {"param": "v0", "lvl": "P1",
   "calls": [{"derivation": {"kind": "drop_front", "k": 1}}], "base_case": "empty",
   "combine": {"shape": {"kind": "binop", "op": "+"}}},
 "result": {"use": "returned", "lvl": "P1"}}
```

### 13.9 `access`: `v.erase(it)` after a find (I06, C++)

```json
{"fact": "site", "id": "c-I06b", "lvl": "P0", "construct": "chain",
 "anchor": {"path": "idioms.cpp", "line": 56, "col": 25, "token": "erase"},
 "values": [{"vid": "v0", "expr": "v", "types": [{"canonical": "std::vector<int>", "element": "int", "via": "declaration", "lvl": "P2"}]}],
 "chain": {"stages": [{"name": "erase", "syntax": "method", "receiver": "v0", "lvl": "P0",
                       "args": [{"kind": "position", "site": "c-I06a", "value": "it", "lvl": "P1"}]}]},
 "result": {"use": "discarded", "lvl": "P1"}}
```

## 14. Checklist for a front-end author

1. Emit one `file` fact per file with `head_comments` (needed even at P0).
2. Emit a `site` fact for every loop statement (outermost; nested loops inside) and for
   every call/method/pipe chain that contains a name from the table's `operations` or
   `collisions`, every subscript, comprehension, broadcast and recursive call.
3. Give every object you add at a level above the site's own `lvl` its own `lvl`.
4. Never translate names to operations, never decide kinds, roles, absorption, required
   values or exclusions. If you are tempted to, report the observation that would let the
   engine decide, and if the IR has no field for it, ask for an optional field (changelog).
5. Validate your output against `ir.schema.json` (`python3 -m engine.validate_ir FILE`).


## 15. Fields adopted from front-end requests (spec v1 update)

All optional. The engine also reads the earlier `x_` spelling of each (shown in brackets).

| Field | Where | Meaning | Engine use |
|---|---|---|---|
| `mode` [`x_mode`, `x_readwrite`] | chain stage (subscript) | `write`: target of `=`; `readwrite`: target of a compound assignment | `index_write` (in place); `readwrite` makes the source `inout` |
| `compound_op` [`x_compound_op`] | result with `use: assignment_target` | the compound operator | same as `mode: readwrite` |
| `optional_chain` [`x_optional_chain`] | chain stage | the member is reached through optional chaining; give the receiver's unwrapped type | informative |
| `implicit_self` [`x_implicit_self`] | chain stage | unqualified call on implicit `self` inside an extension of a sequence type | informative (report `self` as the receiver value when known) |
| `decl.trait` [`decl.x_trait`] | stage declaration | the trait that declares the resolved method | informative |
| `comprehension_of` [`x_comprehension`] | chain stage / comprehension fact | links a generator reported as stages of the consuming call to its comprehension fact | the comprehension fact with `driver_call` (or this link) is absorbed into the call (no second record) |
| `passes_param_to` [`x_passes_param_to`] | closure | `[{name, origin, known_library}]`: the closure passes its parameter to these callees | a callee that is not a known library operation makes a raw view or lazy value escape (`passed_unknown`) |
| `imports` [`x_imports`] | file, `{value, lvl}` | imported modules | informative |
| `header_filter` [`x_where_clause`] | loop | a header condition that filters elements (Swift `for … where`) | a `filter (lazy)` stage before `for_each` |
| `subscripts` [`x_subscripts`] | loop access | one normal form per dimension of a multi-dimensional subscript | informative (the engine uses the linear form in `index`) |
| `method_table` [`x_method_table`] | type fact | methods applicable to the type (`{"getindex": "ok", "setindex!": "ok", "push!": "nomethod", …, "supertypes": [...]}`) | R-PROV-JULIA for types absent from the per-type table: class `user_defined`, provided from the schema §7.4 trait rows; `passes` stays unknown |
| `from_closure` [`x_returned_from: "closure"`] | result with `use: returned` | the value is the closure's result | not an escape of the enclosing function |
| `syntax` | loop body call | `call` for free-function mutators (`push!(out, x)`), `method` otherwise | operation lookup; without it the engine tries method rows, then call rows |
| boxed `var_type`, `receiver_is_iterator`, `element_ref` | effects, stages, accesses/calls | `{value, lvl}` so that the fact can carry a higher level than its object (an update visible at P1 whose type is P2) | the box is deleted above the run level, otherwise unboxed |

Conventions confirmed in answer to questions: a generator passed as the sole argument of a call may be reported either as stages of the call (`syntax: comprehension_clause`) or as a comprehension fact with `driver_call`; when both are present the comprehension fact is absorbed. A state-passing cursor (`iterate(v, st)`) may be an induction variable of kind `state` (with or without an access through it); both forms give a `cursor_loop` over `v`. For `search_subseq` versus `find` (R-SCOPE-TEXT v1) report the pattern argument with its kind: a `literal` keeps its spelling (`"ab"` versus `'a'`), a `value` carries its type; the engine adds the pattern as a second source.


## 16. IR 2: facts for spec version 2

All fields below are optional. A front end that cannot know a fact **omits it**; the engine
then decides as the codebook prescribes for missing information (for site status: `undetermined`,
never `site` or `not_site` by default; for fields: `unknown`). Every object may carry `lvl` as in
§3, and a fact that needs a higher level than its object goes in its own object (or a `{value, lvl}`
box). Rule ids refer to `spec/codebook.md` v2; the CHANGELOG v2 §7 front-end list (F1–F9) is
mapped to fields in §16.7.

### 16.1 Versions

`run.ir_version` is `"2"` for files that use any field of this section (`"1"` stays accepted).

### 16.2 Site status (R-STATUS-1..5): what shows that a receiver is, or is not, a sequence

The engine decides `site_status` per candidate from the **receiver value** (for a free function:
the first sequence-like argument; for a loop: the iterated value; for a subscript: the subscripted
value). It reads, in R-STATUS-1 order: the type (step 1), then same-value uses (step 2); then the
exclusions (R-STATUS-2); then what was searched (to choose `undetermined` and its basis). The facts:

| Field | Where | Meaning | Level |
|---|---|---|---|
| `binding.declared_in` | value binding | `same_file`, `other_file` (the declaration of the variable, parameter or field is in another file of the repository, or in a header/dependency the front end did not read), `not_found` (no declaration was found where the front end looked) | P1 (`same_file` when the tree shows it), P3 |
| `binding.decl_at` | value binding | `{path, line}` of the declaration | P1/P3 |
| `types[].origin` | type fact | where the type is defined: `std` (standard library of the language), `builtin` (language built-in: C arrays, pointers, tuples, Rust slices/arrays, literals), `repo` (defined in the repository), `third_party` (a dependency), `unknown` | P2 (same file, std, tables), P3/F |
| `types[].module` | type fact | for `third_party`: the module/crate/package/framework name as spelled (`serde_json`, `Qt6Core`, `Combine`, `StaticArrays`) | P2/P3 |
| `types[].decl_at` | type fact | `{path, line}` of a repository type's definition | P2/P3 |
| `types[].defines` | type fact | for a repository type whose definition was read: the subset of `iteration_protocol` (C++ `begin`/`end`, Rust `Iterator`/`IntoIterator` impl, Swift `Sequence`/`Collection` conformance, Julia `iterate` method) and `int_subscript` (`operator[]`/`Index<usize>`/`subscript(Int)`/`getindex(::T, ::Int)`) that it defines. `[]` means the definition was read and defines neither (R-STATUS-1.1: not a sequence); absent means it was not read | P2 (same file), P3/F |
| `types[].tuple` | type fact | for tuple types: `{elements: [spelled element types], vararg: bool}`; `vararg: true` for `args...`/`Tuple`/`Tuple{Vararg}` whose element types are not visible (R-EXCL-4, `tuple_homogeneity`) | P1/P2 |
| `types[].element_is_reference` | type fact | the elements are references to storage outside the container: class instances (Swift `class`, Julia `mutable struct`), pointers, smart pointers, `Rc`/`Box`/`&T` (R-MUT element-storage rule) | P2/P3 |
| `types[].extent` | type fact | the element count when it is a compile-time constant or fixed by a literal construction in the function (`std::array<T, 4>`, `[T; 3]`, `SVector{3}`, a tuple literal, a 2×2 matrix literal); copied to `structure.extent` | P1/P2 |
| `value.from_call` | value | the value is the result of a call, or a field of a call's result: `{name, qualified, origin, module}` with `origin` as for `decl` below (`external_value` when the callee is third-party and unlisted) | P1 (name), P2/P3 (origin) |
| `value.sequence_uses` | value | the other uses of the **same value** (same binding id, not reassigned in between) in the enclosing function that R-STATUS-1.2 accepts: `[{kind, anchor, name}]`, `kind` ∈ `foreach` (iterated by a for-each loop or comprehension), `seq_call` (passed to a standard-library or table operation whose parameter accepts only sequences; `name` = the call as spelled), `int_subscript` (subscripted by an integer position: a literal, `end`, or an integer-typed index) | P1 (names; `seq_call` qualified calls), P2 |
| `value.searched` | value | the searches the front end carried out for this value, a subset of `declaration` (the receiver's declaration in the enclosing function, its parameters and its class/struct), `repository` (the definition of its type, field or producing function in other files: P3/F), `uses` (the other uses of the value in the function; with `uses` present, an empty or absent `sequence_uses` means none was found). The engine adds `tables` and writes the union to `status_checked` | as the search |
| `stage.decl` | stage | the resolved declaration of the stage's callee (F6). IR 1 fields plus: `origin` also `third_party` (same as `dependency`); `path`, `line` (repository declarations; a declaration in the same file is visible at P1 and may carry `lvl: "P1"`); `module` (third-party module name); `kind` ∈ `function`, `method`, `constructor`, `subscript`, `operator`, `macro`; `owner` (canonical type that declares the method or subscript: `Dictionary`, `serde_json::Map`, `boost::function`); `mutating` (the declaration may modify its receiver: non-`const` member, `&mut self`, `mutating`, Julia function documented to mutate) | P1 (same file), P3/F |
| `context.macro.defined_in_repo` | site context | now also for `role: argument`: whether the macro whose argument holds the anchor is defined in the repository (R-CTX-MACRO; external macros are looked up in the tables' lists) | P1 |
| `context.macro.expansion_time` | site context | the site is code of a Julia macro function that runs at expansion time (not inside a returned quote): `macro: none` | P1 |

How the engine uses them (summary of `engine/status.py`): a type that the tables list as a
sequence, a repository type with a non-empty `defines`, a generic parameter with a sequence
constraint, or a `sequence_uses` entry → `site`; a type the tables list as a non-sequence, an
associative container used by key, a repository type with `defines: []`, an exclusion, or a callee
whose `decl` is a repository function (R-EXCL-7a) or an unlisted third-party function (R-EXCL-11) →
`not_site`; otherwise `undetermined` with `status_basis` from the facts (`external_type` from a
`third_party` type, `external_value` from `from_call`, `generic_unconstrained` from a generic
parameter without constraint, `tuple_homogeneity` from `tuple.vararg` or unequal elements,
`external_macro` from an external unlisted macro, and below P3 `declaration_not_read` when
`binding.declared_in` is `other_file` or no type fact exists).

### 16.3 Index kind (R-ACCESS, R-CANON-12, R-EXCL-1)

Additions to the index normal form (§7.4), wherever an index appears (stage `index` arguments,
loop accesses, calls' `position`, `derived.index`):

| Field | Meaning |
|---|---|
| `k` | the index kind as written: `literal` (an integer literal, or an end-relative literal form `v[end]`, `v[end-1]`, `v[v.len()-1]`, `a[a.count-1]`), `constant` (a named compile-time constant visible in the repository: C/C++ `const`/`constexpr` variable, enumerator, object-like macro whose definition is an integer constant expression, `sizeof` expression, Rust `const`, Swift `let` global / `static let` with a literal initialiser, Julia `const` global), `variable` (anything else, including parameters and loop-invariant locals). Optional: when absent the engine derives `literal` from `{terms: [], const: c}` and `variable` from `{var: true}` |
| `constant`, `names` | with `{var: true}`: the index is a named constant in the sense above (`constant: true`), `names` its spelled names (`["CENTER"]`) |
| `key` | the subscript argument is a non-integer literal key: `string` (`d["k"]`), `symbol` (`d[:x]`), `char`, `other` (R-EXCL-1). Report it; never reduce a literal key to `{var: true}` |
| `value` | the vid (in `values`) of the index expression, so that its type is known: a `String`-typed or other non-integer key is a keyed lookup (R-EXCL-1), an integer-typed one a position |

`base: "end"` (with `const`) marks an index counted from the end (`args.from_end`). The **index
argument** of a subscript stage is `{"kind": "index", "index": {…}}`; it carries no `value` (the
subscripted value is the stage's `receiver`). The engine reads the `index` member whether or not a
`value` is present (defect E-RUSTIDX), and also reads a `literal` argument of a subscript stage
(`{"kind": "literal", "literal": "0"}`) as a literal index (`"\"k\""` / `":x"` as a literal key), as
a backstop for front ends that report literals that way.

### 16.4 Language and files (R-LANG-1..3, schema §3.5)

The engine decides each file's language by R-LANG from its path and these facts, and writes one
`file` record per `file` fact (`schema_version: "2"`). Front ends emit a `file` fact for **every**
file of the checkout they examined, including the files they did not analyse.

| Field | Where | Meaning |
|---|---|---|
| `repo_has_c_files` | `run` fact | the checkout contains at least one `.c` file (R-LANG-2 step 2) |
| `language` | file | as before, now any of `cpp rust swift julia c objc objcpp other`: the language the **front end** treated the file as (informative; the engine's R-LANG decision is what the records carry) |
| `cpp_only_token` | file (`.h` files) | `{value: bool, token}`: a C++-only token was seen outside comments and string literals (`namespace`, `template`, `class`, `typename`, `constexpr`, `nullptr`, an access specifier, `::`, an `#include` of an extension-less standard header) (R-LANG-2 step 1); `token` = the first one seen |
| `analysed` | file | `false` when the front end did not analyse the file; default `true` |
| `reason` | file | why not analysed (with `analysed: false`): `outside_population` (its extension is not one of the language's), `size_cap`, `time_limit`, `parse_failure`, `not_in_build` (F: no compile command / not loaded; F front ends must emit a file fact with this reason for every source file outside the build, so the comparison can count coverage), `generated_excluded`. (`not_analysed_reason` accepted as an alias.) |
| `code_lines` | file | the in-scope code lines (non-blank and not only comment) as a **flat list of 1-based line numbers** (region frame §1.1) |
| `code_lines_rle` | file | the same, run-length encoded: `[[first, count], …]` (use one of the two) |
| `line_count`, `size_bytes` | file | the file's number of lines and size in bytes (the D-023 size cap) |

`code_role`, `vendored` and `generated` are codebook decisions (R-CTX-ROLE, R-CTX-VENDOR,
R-CTX-GEN): the engine derives them from `path`, `head_comments`, `is_submodule`,
`identical_upstream` and `build_role` exactly as for site records, and writes them, with the
function spans, into the region-frame output (`python3 -m engine --frame FRAME.jsonl`, §16.5), so
that the frame and the records agree on scope. The frame output is a JSON-lines file of `file` entries
`{fact: "file", path, language, language_basis, code_lines_rle, code_role, vendored, generated, analysed, reason}` and the
`function` facts, the input format of `main-study/tools/build_regions.py`.

### 16.5 Function facts (region frame, `main-study/region-frame.md` §2)

One `function` fact per **function-like definition** in the file, whether or not it contains a
candidate (level P1 and above):

```json
{"fact": "function", "id": "src/a.cpp:sum@12", "path": "src/a.cpp", "kind": "function", "name": "sum",
 "qualified": "ns::sum", "start": {"line": 12, "col": 1}, "end": {"line": 20, "col": 1},
 "parent": null, "outermost": true, "lvl": "P1"}
```

| Field | Meaning |
|---|---|
| `id` | unique in the repository; **the same string** that site facts carry in `function.id` |
| `path` | file path (§4) |
| `kind` | `function`, `method`, `closure` (lambda, closure, Julia anonymous function or `do` block), `accessor` (Swift `get`/`set`/`willSet`/`didSet`/`_modify`/`_read`, computed-property bodies, `subscript`), `macro` (Julia `macro … end`, Rust `macro_rules!` with a body), `short_form` (Julia `f(x) = …`) |
| `name`, `qualified` | as spelled / as known |
| `start` | `{line, col}` of the signature's first token (attributes and doc comments excluded; a C++ template header included) |
| `end` | `{line, col}` of the closing token (`}`, `end`, or the last token of a short form) |
| `parent` | id of the enclosing function, or `null` when the definition is not inside a function (a method inside a type body that is not inside a function has `parent: null`; `parent_type` may name the type) |
| `parent_type` | optional: the enclosing type or namespace as spelled |
| `outermost` | `true` iff no enclosing function: the definition starts a function region |
| `generic_params` | as in §5.1 (optional; lets the engine read constraints for sites of this function) |

Site facts keep `function.id`; site `function.kind` now also admits `closure`, `accessor` and
`short_form`. The engine builds the region partition of region-frame §1 (function regions from
`outermost` functions, 200-line parts, 50-line blocks of the remaining code lines; a line shared by
two definitions belongs to the first) in `main-study/tools/build_regions.py`, from these facts or from the engine's
`--frame` output (module `engine/regions.py`).

### 16.6 Facts for the other version 2 rules

| Rule | Field | Where | Meaning |
|---|---|---|---|
| R-LOOP-4.2 (F2) | `binding.init.length` | value binding | the creation length of the source: `{tokens: "n * 2", dims: ["rows", "cols"], declared: bool}` — the length operand of the creating expression as written (one entry per dimension in `dims` for multidimensional constructors), `declared: true` for a declared length (C array, `std::array`, `[T; N]`) |
| R-LOOP-4.2 (F2) | `binding.init.length.invalidated_before` | value binding | ids of loop sites before which a variable of the length operand is assigned or the source structurally mutated after creation |
| R-LOOP-4 | `tokens` | `bound` / `init` of an induction variable (`ivar_pos`) | the bound expression as written (the engine normalises whitespace, redundant parentheses and integer literals before comparing with a creation length) |
| R-SCOPE-TEXT (F3) | `literal_kind` | argument | for `literal` arguments: `char`, `string`, `regex`, `integer`, `float`, `bool`, `symbol`, `other` (the engine also reads the spelling) |
| R-SCOPE-TEXT (F3) | `charset` | argument | the argument is a character set (`CharacterSet`, `&[char]`, a C++ string of characters for `find_first_of`) |
| R-SCOPE-TEXT (F3) | `operand_role` | argument | informative: `pattern` or `constant` as the front end reads the call; the engine decides from the operation table |
| R-UNIT-3a (F4) | `secondary` | induction variable | the variable is a secondary cursor: initialised before the loop or in its header, changed in the body only by `±=` a constant, not reset |
| R-UNIT-3a (F4) | `element.destructured` | loop | names bound by destructuring an induction or element variable in the first statement that uses it: `[{names: ["mm", "nn"], from: "k", how: "cartesian"}]` |
| R-UNIT-3b (F4) | `locals` | loop | single-assignment locals of the body: `[{name, assigned_once: bool, before_loop: bool, index: <normal form of the defining expression>, reads: [ivar names]}]`; the front end may also apply the substitution itself and report the substituted index on the access |
| R-ACC-3, R-ANCHOR-8 (F5) | `implicit_conversion` | argument | `{to: "pointer", param_type, anchor}`: the argument is converted implicitly to a raw pointer (Swift `&x`/array to `Unsafe*Pointer`, Julia `ccall` argument of a `Ptr` C type, C array decay); `anchor` = the converted argument's first token |
| R-CTX-COND (F7) | `context.conditional` | site context | the site is inside a branch of conditional compilation (`#if`, `#[cfg(...)]` on an item, Swift `#if`) |
| R-CTX-COND (F7) | `context.compiled` | site context | P3/F: whether that branch was compiled; `false` sites are dropped |
| R-PASS-3a (F8) | `continues` | induction variable | the cursor is resumed from an earlier loop without reinitialisation: `{site, copied, compared_other, revisited}` (the earlier loop's fact id; whether the cursor was copied, compared other than with the end, or used to revisit an element in between) |
| R-UNIT-5 (F9) | `result.use: "guard"` | size-query site | the size query is used only in a comparison that guards an element access of the same source by the same index; `site` = the guarded access's fact id |
| R-UNIT-5 | `result.use: "last_element_test"` | size-query site | inside a loop over the source, the size is compared with a loop variable (`i == n-1`); `site` = the loop's fact id |
| R-CANON-14 | `result.zero_test` | size-query site | the size is compared with zero (`len() > 0`, `size() == 0`, `!v.size()`, `length(v) == 0`): `is_empty` |
| R-UNIT-12 | `result.use: "branch_of_conditional"` | site | the site's value is one alternative of a conditional expression that chooses among sequences; `site` = the consumer's fact id |
| R-EXIT | exit `kind` `assert`, `panic`, `abort` | loop exits | the exit is an assertion failure, panic or abort (not an exit under R-EXIT v2); `throw`/`try` keep `depends` |
| R-MUT | `through` | loop access / stage with `mode` | the write goes through a field or method of the element: `field` (`v[i].x = …`), `method` (`v[i].f()`); with `element_is_reference` on the type, not a mutation of the container |
| R-MUT | `mutating` | body call, stage | the called method's declaration may modify its receiver (as `decl.mutating`) |
| R-UNIT-3f | `condition_tests_empty` | loop | vid of the container whose emptiness the loop condition tests (worklist loop) |
| R-UNIT-3i | `drains` | loop | `{value, call}`: the loop repeatedly calls the draining method `call` on `value` until exhaustion (`recv`, `next`, `take!`) |
| R-UNIT-3g | `reslices` | loop | vid of the local view that the body reassigns to a slice of itself |
| R-CANON-19 | argument kind `splat` | argument | `xs...` passed as an argument (`value` = vid) |
| R-UNIT-11 | stage syntax `pattern` | stage | destructuring a sequence into a fixed number of names (`a, b = v`, `let [a, b] = v[..]`); `arity` = number of names, `name` = `=` |
| R-REC, R-IDIOM | `params`, `exits` | recursion | `params`: vids of every sequence parameter derived in the recursive call (two for a lockstep comparison of two sequences; `param` stays the first); `exits`: early returns, same shape as loop exits (§7.5), e.g. `{kind: "return", depends: ["element"], returns: "const"}` for a return on a mismatch |
| R-ANCHOR-7 | `implicit` | stage | the stage is an implicit construction (no spelled token); its `anchor` is the enclosing call's name |

### 16.7 Front-end checklist for version 2 (CHANGELOG v2 §7, F1–F9)

| Item | Facts |
|---|---|
| F1 language and files | a `file` fact per file examined, with `analysed`/`reason`, `cpp_only_token` for `.h`, `code_lines` or `code_lines_rle`, `line_count`, `size_bytes`; `run.repo_has_c_files`; at F a file fact with `analysed: false, reason: not_in_build` for each source file outside the build |
| F2 creation lengths | `binding.init.length`, bound `tokens` |
| F3 operand kinds | `literal_kind`, `charset`, `value` arguments with types |
| F4 loop variables | `element`, `element.destructured`, ivar `secondary`, loop `locals` |
| F5 implicit conversions | argument `implicit_conversion` |
| F6 resolution | `stage.decl` (origin, path/line or module, owner, mutating), `binding.declared_in`, type `origin`/`module`/`defines`, value `from_call` |
| F7 conditional compilation | `context.conditional`, `context.compiled` |
| F8 continuation | ivar `continues` |
| F9 guards | `result.use: guard` / `last_element_test` |
| region frame | `function` facts for every definition |
| site status | `value.searched`, `value.sequence_uses` |
| index kind | index `k` / `constant` / `key` / `value` |
