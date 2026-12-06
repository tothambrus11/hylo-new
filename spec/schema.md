# Neutral traversal-site record, version 2

Status: version 2, frozen for the main study (decision D-023). Every change from v1, with
its reason, its pilot evidence and its compatibility, is in `CHANGELOG.md` ("Version 2");
how version 1 labels convert is in `relabel-map.md`. All v2 changes to the record format are
additions of optional fields, enumeration values and one record type (`file`); v0 and v1
records remain valid against the v2 JSON schema (`schema_version` accepts `"0"`, `"1"` and
`"2"`), but v1 *values* of the fields listed in `relabel-map.md` may differ from what v2 rules
give. Items new or changed in v2 carry the mark **(v2)**. Companion files: `record.schema.json` (machine
schema, JSON Schema 2020-12), `codebook.md` (decision rules; every rule id such as
`R-LOOP-3` cited here is defined there), `conformance/` (idioms with expected
records), `open-questions.md`.

This document says **what** is recorded and what each value means. The codebook says
**how** to decide each value. A reader should be able to build an analyzer, or label
a site by hand, from these two files alone.

Contents: 1 unit and record types · 2 anchor and matching · 3 record fields ·
4 capability axes · 5 vocabularies (kinds, operations, structures, consumption) ·
6 resolution levels · 7 native-protocol mapping tables · 8 conformance comparison.

---

## 1. Unit of observation and record types

A **traversal site** is a place in source code where code traverses a sequence or
collection, or accesses it by position: library algorithm and adaptor calls and
pipelines of them, for-each loops, index loops, iterator/pointer/cursor loops,
while loops that advance a position, comprehensions and generator expressions,
Julia broadcasts, structural recursion over a sequence (`R-REC`), and single
positional accesses (index read/write, front/back, slice, insert, erase, append,
size query). What is *not* a site (keyed lookups, operations on optionals,
whole-container copies, heterogeneous tuples, …) is listed in codebook §2.

How many sites a piece of code contains is fixed by codebook §1 (`R-UNIT-*`). In
short: one maximal pipeline is one site; a loop is one site (including the pipeline
in its header and every access to the traversed sources through its induction
variables); a loop nest whose induction variables jointly index one source is one
site; every other positional access is its own site.

**Candidates and status (v2, D-021).** A record of `record_type` `site` is written for every
candidate whose `site_status` (§3) is `site` or `undetermined`; `not_site` records are
optional (labellers may write them to document a rejection) and are never counted. An
absent `site_status` means `site` (v0 and v1 records).

**Population (v2, D-020).** The primary population is `site_status: site` with
`kind_family` `library`, `loop` or `recursion`. Access-family sites are reported
separately by `access_class`; `undetermined` candidates separately, as a bound.

There are three record types, distinguished by `record_type`:

| `record_type` | Emitted | Counts as a site? |
|---|---|---|
| `site` | once per candidate with status `site` or `undetermined` (optional for `not_site`), at its definition (for generic code: the generic definition; for macro bodies: the macro definition) | yes when `site_status` is `site` (or absent) |
| `instantiation` | once per (generic site, distinct concrete type arguments) seen by the analyzer | no; refers to a `site` by `site_anchor` |
| `file` (v2, optional) | once per file of the checkout an analyzer examined: path, language by codebook R-LANG, whether it was analysed and why not (§3.6) | no |

Every record is one JSON object; an analyzer writes one record per line
(`records.jsonl`), as fixed in `analyzers/README.md`.

## 2. Anchor and cross-level matching

Proxy validation compares the outputs of P0, P1, P2, P3, F and the human labels on
the same code. Every record therefore carries an **anchor**: a deterministic
location that every level can compute from the source text alone.

### 2.1 Anchor fields

```
"anchor": { "path": "src/foo/bar.cpp", "line": 42, "col": 17, "token": "sort", "ordinal": 0 }
```

- `path`: relative to the repository root, `/` separators, no `./`, case preserved,
  symlinks not resolved (the path through which the file was found in the checkout;
  if several, the lexicographically smallest).
- `line`: 1-based line number. Lines end at LF; a CR before LF is part of the line
  terminator.
- `col`: 1-based **byte** column in UTF-8 of the first byte of the anchor token. A
  tab counts as one byte. (Clang, tree-sitter and rustc spans can all produce byte
  columns; Swift and Julia tools that report character columns must convert.)
- `token`: the anchor token's text exactly as spelled (for checking; not used for
  matching).
- `ordinal`: 0 unless two sites would share the same anchor token; then the sites
  are numbered 0, 1, … in the order of their first stage's token in the file
  (`R-ANCHOR-6`). In v0 this happens only for fused canonical forms
  (`R-CANON-*`) that keep separate records.

### 2.2 Anchor token per site kind (rule `R-ANCHOR-1`..`5`)

The anchor is a token **as spelled in the source file before any canonicalisation**.

| Site kind (§5.1) | Anchor token |
|---|---|
| `call`, `pipeline` | For a lazy pipeline bound to a local and used several times (`multi_use`), the name token of the last stage of the binding. Otherwise the name token of the **last stage in data-flow order** that belongs to the site: the unqualified identifier of the function or method (`sort` in `std::ranges::sort(v)`, `sum` in `v.iter().sum()` and in `sum(v)`, `transform` in `v \| views::filter(p) \| views::transform(f)`, `collect` in `….collect()`). If that stage is an operator (`x in v`, `a ++ b`, Swift `a + b` on arrays), the operator token. If it is a subscript, the `[`. If it is spelled with comprehension syntax, the first `for` keyword of the comprehension. |
| `foreach_loop`, `index_loop`, `cursor_loop` | The loop keyword of the **outermost** loop of the site: `for`, `while`, `do` (C++/Swift `repeat`), Rust `loop`. For a Julia comprehension-free `for` with multiple ranges (`for i in 1:m, j in 1:n`), the single `for`. |
| `comprehension` | The opening bracket of the comprehension (`[`, `(`, `{`); for a Julia generator passed as the sole argument without its own parentheses (`sum(f(x) for x in v)`), the generator is a stage, not the driver, and the site anchors on `sum`. |
| `broadcast` | The `.` of the **outermost** dotted operation of the fused broadcast expression (`.` of `.=` in `y .= a .* x .+ y`; the `.` of `f.(x)`); for `@.` the `@` token. |
| `recursion` | The callee name token of the first recursive call in source order. |
| `access` | Subscript: the opening `[` (Julia `v[i]`, C++ `v[i]`, Swift `a[i]`, Rust `v[i]`). Method or function: its name token (`back`, `push_back`, `push!`, `insert`, `len`, `size`, `count`, `data`). |

`R-ANCHOR-7` (v1): a stage spelled as a **constructor** (`std::vector<int>(r.begin(),
r.end())`, `Array(x)`, `Set(seq)`, `vector<T> out(a.size())` for a size site) anchors on the
type-name token (`vector`, `Array`, `Set`); for a qualified or templated name, the last
identifier before the template arguments or the parenthesis. After `R-CANON-4` drops a
`collect` stage, the anchor still stays on its spelled token (canonicalisation never moves
an anchor).

`R-ANCHOR-7` extension (v2): a construction with no spelled type name (the implicit
construction inside `emplace_back(b, e)`, `push_back({b, e})`, a braced initialiser `{b, e}`
converted to a container) anchors on the enclosing call's name token (`emplace_back`), or on
the `{` when there is no call.

`R-ANCHOR-8` (v2): an implicit conversion that has no operation token (Swift `&array` passed to
a pointer parameter, an array argument converted to a pointer by Julia `ccall` or by C array
decay) anchors on the first token of the converted argument (`&` in `&ids`, `v` in
`ccall(.., v, ..)`).

`R-ANCHOR-9` (v2): a dereference of a held iterator outside loops (codebook R-UNIT-10)
anchors on the `*` or `->` token; a destructuring (R-UNIT-11) on the first token of the
destructured expression (or the `[` of a slice pattern); a size query indexed by a constant
(`size(x)[2]`) on the `[` (its last stage).

`R-ANCHOR-5` (macro and generic code): the anchor is always the **spelling
location** in a source file: for a token that came from a macro argument, its
position at the macro invocation; for a token that came from a macro body, its
position in the macro definition (one record per macro definition, codebook
`R-CTX-MACRO`); for template or generic code, the position in the generic
definition. Instantiation records repeat the definition's anchor as
`site_anchor` and add `instantiated_at` (the point of instantiation, or the call
site that caused it, as an anchor-shaped object).

A site in a header included by several translation units has one anchor (the
header path), so deduplication across translation units is by anchor
(`R-CTX-HEADER`).

### 2.3 Matching rule (precision and recall between two outputs)

Given a reference set R (labels, or a higher analyzer) and a test set T of `site`
records for the same repository and commit:

1. **Exact match**: r ∈ R and t ∈ T match if `path`, `line`, `col` and `ordinal`
   are equal. Matching is one-to-one (a well-formed output has unique anchors).
2. **Near match** (reported separately, never counted as a hit): unmatched r and t
   with equal `path` and `line` and equal `kind_family`; pair them greedily in order
   of increasing `|col_r − col_t|`. Near matches diagnose anchor disagreements
   between tools; a high near-match rate means an anchor-implementation bug, not a
   detection error.
3. Detection **precision** = exact matches / |T|; **recall** = exact matches / |R|.
   Both are computed per repository and pooled, per `kind_family`, and with and
   without records whose `context.code_role ≠ src` or `context.vendored` or
   `context.generated` is true.
4. Field agreement (operation, structure, provided, required, …) is computed only
   over exact matches, per field and per capability axis, with `unknown` kept as
   its own category (confusion matrices include an `unknown` row and column).
5. `instantiation` records are excluded from detection matching; they are compared
   on (`site_anchor`, `type_args`) where both sides emit them. In the conformance corpus they
   are placed on the line of `instantiated_at` (fallback `site_anchor`).
6. Each side filters its own records by context (rule 3), so a context disagreement shows
   up as a detection miss in the filtered scope. Per-`kind_family` precision is computed by
   the test record's family, recall by the reference record's family.
7. Duplicate anchors in a malformed output are counted as an error and paired first come,
   first served.
8. Several sites on one line (I32, I72 in the corpus) have distinct columns and match by
   anchor like any other; where a comparator works per line (conformance mode), records on
   one line are paired with the expected records so as to maximise agreeing fields.
   Records on lines without any marker are reported and attributed to the enclosing idiom.
9. **Site status (v2).** Records with `site_status: not_site` are removed from both sides
   before matching. `undetermined` records are matched by anchor like sites; detection
   figures are reported three ways: (a) `site` against `site` only (undetermined records of
   either side removed), (b) `undetermined` counted as `site` on both sides (upper bound), and
   (c) a 3×3 status table over the union of anchors (`site`, `undetermined`, absent), with
   `not_site` and absent pooled. Field agreement is computed over pairs that are `site` on
   both sides, and separately over pairs where either side is `undetermined`.
10. **Files (v2).** A reference record in a file the test level did not analyse (its `file`
    record says `analysed: false`, or the file is outside the build at F) is a coverage miss,
    reported apart from detection misses.

## 3. Record fields (record_type = `site`)

Fields marked † are required in every record; others may be omitted when not
applicable. Every enumerated field admits the value `unknown`. Every field the
codebook lets an analyzer *infer* has an entry in `resolution` (§6).

| Field | Type | Meaning |
|---|---|---|
| `schema_version`† | `"2"` (v2 records); `"1"` and `"0"` are accepted for older records | |
| `site_status` (v2) | `site` `not_site` `undetermined` | codebook §0.1 (R-STATUS); absent = `site` |
| `status_basis` (v2) | `external_type` `external_value` `generic_unconstrained` `tuple_homogeneity` `external_macro` `declaration_not_read` | required iff `site_status` is `undetermined` (R-STATUS-3) |
| `status_checked` (v2) | array of `declaration` `repository` `uses` `tables` | the R-STATUS-3 checklist steps done; labeller records with `undetermined` carry all four |
| `confidence` | `high` `medium` `low` (optional; labellers; v1 addition replacing the `conf=` header in `notes`) | |
| `low_confidence_fields` (v2) | array of field paths (`sources.structure.class`, `required.order`, `early_exit`, …) | labellers: the fields the labeller is unsure of; replaces the `low=` convention in `notes` |
| `record_type`† | `"site"` | |
| `anchor`† | object (§2.1) | |
| `repo`† | string | repository identifier (URL or frame id) |
| `commit`† | string | pinned commit (40 hex digits for git) |
| `language`† | `cpp` `rust` `swift` `julia` `c` `objc` `objcpp` `other` | language of the file the anchor is in, by codebook R-LANG (per file, from the extension table; `.h` by R-LANG-2). **(v2)** `c`, `objc`, `objcpp` and `other` are outside the population: a `site` record with one of them is an error (they are allowed in `file` records) |
| `language_basis` (v2) | `extension` `header_rule` | how R-LANG decided (optional) |
| `analyzer`† | object `{name, version, level}` | `level` ∈ `P0 P1 P2 P3 F L` (`L` = human or agent labeller) |
| `function` | string | enclosing function or method as spelled (qualified if the tool knows it), or `"<toplevel>"` |
| `kind`† | §5.1 | construct that drives the traversal |
| `kind_family`† | `library` `loop` `recursion` `access` | coarse kind, derived from `kind` by the table in §5.1 |
| `stages`† | array of stage objects | at least one; data-flow order (§3.1) |
| `sources`† | array of source objects | at least one (§3.2) |
| `consumption`† | object (§5.4) | how the site's result is used |
| `early_exit`† | `none` `data` `count` `data_and_count` `unknown` | can the traversal stop before the source is exhausted, and why (`R-EXIT`) |
| `mutation`† | `none` `assign` `swap` `append` `structural` `unknown` | strongest mutation of any source by the site (summary of `sources[].required.mutation`; order none < swap < assign < append < structural for the summary only) |
| `execution`† | `sequential` `parallel` `async` `unknown` | |
| `escapes`† | boolean or `unknown` | a value created by the site that still gives access to the source — a lazy pipeline, iterator, view, slice or position — leaves the enclosing function (returned, stored in a field / global / outer variable or captured by an escaping closure, or passed to a callee that is not a known library operation). Returning or storing the **container itself** is not an escape, nor are collected element references (`element: reference`) (codebook `R-SCOPE`, v1 wording). If true, every `required` vector is a **lower bound** |
| `escape_kinds` | array of `returned` `stored` `passed_unknown` `captured` | present iff `escapes` is true |
| `idiom` | operation id (§5.2) or null | for loops and recursion only: the recognised higher-level algorithm from the closed list in `R-IDIOM`, else null |
| `nest_depth` | integer ≥ 1 | number of loops in a loop-nest site (`R-UNIT-3`); 1 otherwise |
| `joint` | object | multi-source joint conditions, currently `{ "finiteness": "any" }` when at least one (unspecified) input must be finite (`R-ZIP-FIN`) |
| `retraversal_group` | string or null | id shared by all sites in one function that traverse the same source value (`R-PASS-2`) |
| `retraversal_with` (v2) | array of anchor-shaped objects | the other traversal sites of the same function matched by R-PASS-2 P2 (P3), `[]` if none; present on every traversal site of a v2 labeller record (the trace of the explicit step) |
| `rerun` (v2) | boolean | the site is re-run for every iteration of an enclosing loop or per-element body over a source defined outside it (R-PASS-2 P4) |
| `continues` (v2) | anchor-shaped object | the earlier site whose cursor this site continues (R-PASS-3a) |
| `access_class` (v2) | `const_index` `computed_index` `slice` `size_query` `raw_view` `structural` | required iff `kind_family` is `access` (codebook R-ACCESS) |
| `uses` | array of stage objects | for a lazy pipeline bound to a local and consumed more than once (`consumption.mode = multi_use`): one terminal stage per use, in source order (`R-UNIT-2`) |
| `context`† | object (§3.3) | |
| `resolution`† | object (§6) | how each field was determined |
| `rules` | array of strings | codebook rule ids applied (audit trail; optional but recommended for labellers) |
| `notes` | string | free text, never compared |

Instantiation records (`record_type = "instantiation"`) carry `schema_version`,
`record_type`, `site_anchor` (the generic site's anchor), `instantiated_at`,
`repo`, `commit`, `language`, `analyzer`, `type_args` (array of spelled concrete
types), `sources` (each with `id` matching the site's source id, `native_type`,
`structure`, `provided`) and `resolution`. Their `required` is not repeated: it is
a property of the definition.

### 3.1 Stage object

| Field | Meaning |
|---|---|
| `op`† | neutral operation id (§5.2) |
| `form`† | `lazy` (produces a view or iterator), `eager` (produces a new materialised value), `in_place` (modifies one of the site's sources: an input in place, **or the existing storage of a sink**, e.g. `std::transform(par, a.begin(), a.end(), out.begin(), f)`), `terminal` (consumes and produces a scalar/position/side effect), `unknown` |
| `native` | spelled name(s), e.g. `"std::ranges::sort"`, `"iter().rev()"`, `"sorted"` |
| `inputs` | source ids or `"stage:<n>"` (output of stage n) feeding this stage |
| `syntax` | `call` `method` `operator` `pipe` `comprehension` `broadcast` `macro` `subscript` `loop` |
| `args` | object; operation parameters that matter to the rules: `k` (`literal`, `constant`, `variable`, `absent`) for take/drop/step/window/chunk/nth, **(v2)** and for every index stage (`index_read`, `index_write`, `front`, `back`, `swap_elements`, `insert`, `erase`: the index kind, codebook R-ACCESS; required on these in v2); **(v2)** `from_end` (bool: the index is counted from the end); **(v2)** `lo`, `hi` (`literal`, `constant`, `variable`, `absent`: the bounds of a standalone slice or a copy destination, R-UNIT-9, R-CANON-23); **(v2)** `ends` (`both`, `start`, `end`) for `trim`; **(v2)** `unordered` (bool: output order unspecified by contract, O6); `stable` (bool) for sort/partition; `key` (bool, a key or comparator function is given); `commutative` (bool) for fold (`R-ORDER-2`); `dims` (bool) for Julia reductions over dims; `hashed` (bool) for dedup |
| `evaluation` | lazy stages only: `recompute` or `memoize` (§4.2) |
| `anchor` | anchor-shaped object for this stage's name token (helps diagnose partial detections) |

Loops have a final stage with `op: for_each`, `form: terminal`, `syntax: loop`.

### 3.2 Source object

A **source** is a sequence the site traverses, accesses, or writes into. A site has
one source per distinct sequence value: zip-like sites and loops over several
arrays have several; a sink written by the site (output array, `back_inserter`
target, `push!` target) is a source with `role: sink`.

| Field | Meaning |
|---|---|
| `id`† | `s0`, `s1`, … in order of first appearance in the source text |
| `role`† | `input` (read only), `inout` (read and modified; **every structural operation** — `insert`, `erase`, `pop`, `retain`, `dedup` in place — makes its source `inout`, also when no element value is read, because positions and length are), `sink` (only written: elements assigned without being read (`fill`, `out[i] = …`, `v[k] = x`), or appended to (`push`, `back_inserter`, `extend` target)) |
| `expr` | expression as spelled (`v`, `self.items`, `m[i]`) |
| `native_type` | the type as the analyzer knows it, spelled in the language, or `unknown` |
| `structure`† | object `{class, over, element_unit, std, extent}`: `class` from §5.3; `over` (nested structure object) for `lazy_adaptor`, `slice_view` and nested containers; `element_unit` for strings (`code_unit` `byte` `scalar` `grapheme`); `std` (bool: standard library type); **(v2)** `extent` (integer ≥ 0: the element count when it is a compile-time constant or fixed by a literal construction in the function: tuples, `std::array`, `[T; N]`, `size(x)` results, `SVector{3}`, a 2×2 matrix literal; lets analyses set aside record-like fixed containers, D-020) |
| `provided`† | capability vector (§4): what the source guarantees at this site. For a generic parameter, what the declared constraint guarantees |
| `provided_basis` | object axis → `type` (encoded in a type, trait, protocol or concept the analyzer resolved), `doc` (stated only in documentation; taken from the §7 tables), `assumption` (neither: an axiom the language cannot state, e.g. multipass for a Julia iterable or a Rust `Clone` iterator; value taken from the §7 per-type tables), `unknown`. See §4.3 |
| `provided_traits` | object (§4.2): complexity departures and caches, size hint, splittability, segmentation, const-iterability, distinctness (provided side only) |
| `required`† | capability vector (§4): the **weakest capabilities under which the site keeps its worst-case asymptotic time and its asymptotic auxiliary memory** (codebook `R-REQ-0`). This is the headline field |
| `used` | capability vector: the capabilities the code *as written* exercises on this source (for a loop: the operations it performs, e.g. integer indexing = `random`; for a library call: what the library's implementation uses for this provided type, per the `R-OP` table). Typically provided ≥ used ≥ required |
| `required_min` | capability vector: the weakest capabilities under which the operation can be performed **at all**, ignoring time and memory (codebook `R-REQ-MIN`); e.g. an in-place reverse is possible with `multi`/`forward` (EoP `reverse_n_forward`, O(n log n)) although it needs `double_ended` to stay O(n) with O(1) memory |
| `inner_required` | capability vector for the traversal of each *element* when the site also traverses the elements (flatten, nested loop over rows handled as one site) |
| `declared` | capability vector derived from a declared generic constraint (generic definitions only); `provided` equals `declared` there |
| `declared_native` | constraint as spelled (`std::ranges::random_access_range R`, `C: RandomAccessCollection`, `xs::AbstractVector`, `I: IntoIterator<Item = i32>`, `unconstrained`) |
| `access_pattern` | observed shape of the positions visited (§3.4); describes the code, not the need |
| `resolution` | per-source override of the site-level `resolution` object |

### 3.3 Context object

| Field | Values | Rule |
|---|---|---|
| `generic` | `{ "in_generic_definition": bool, "type_params": [..], "dynamic": bool }` (`dynamic`: existential / `any P` / `dyn Trait` / Julia abstract or untyped argument) | `R-CTX-GENERIC` |
| `code_role` | `src` `test` `bench` `example` `build` `doc` `unknown` | `R-CTX-ROLE` |
| `macro` | `none` `argument` (tokens from a macro argument) `body` (tokens from a macro definition) | `R-CTX-MACRO` |
| `macro_name` | string | |
| `vendored` | bool | `R-CTX-VENDOR` |
| `generated` | bool | `R-CTX-GEN` |
| `header` | bool (C/C++: anchor in a file that is `#include`d) | `R-CTX-HEADER` |
| `text_op` | bool: a string operation (search, split, trim, …) on a `string` source | `R-SCOPE-TEXT` (v2: closed list) |
| `conditional` (v2) | bool: the site is inside a branch of conditional compilation | `R-CTX-COND` |

### 3.4 Observed access pattern (per source)

Separate from the requirement (prior work: `prior-work/methods-lessons.md` M2 notes
that the only prior measurement of access shape, Åkerblom and Castegren 2024,
records observed order and explicitly does not infer requirements). Values:

| Value | Meaning | Åkerblom–Castegren 2024 category (`prior-work/bibliography.md` [Ake24], secondary) |
|---|---|---|
| `inc_unit` | positions increase by one | linear increasing |
| `inc_const` | increase by a compile-time constant > 1 | repeated-step increasing (constant step) |
| `inc_var` | increase by a loop-invariant non-constant step | repeated-step increasing |
| `inc_data` | increase by a data-dependent amount | (unidentified) |
| `dec_unit`, `dec_const`, `dec_var`, `dec_data` | mirror images | linear decreasing / decreasing |
| `converging` | one cursor from each end towards the middle | (unidentified; two interleaved linear sequences) |
| `two_cursor_forward` | two cursors moving forward at different rates (read/write, slow/fast, window trail/lead) | (two interleaved increasing) |
| `constant` | a fixed position (literal or loop-invariant) | constant index |
| `halving` | binary-search midpoints | (unidentified) |
| `nested_storage_order`, `nested_cross_order` | loop nest visiting a 2-D layout in / against storage order | repeated-step increasing (cross order) |
| `random` | data-dependent arbitrary positions (`a[idx[i]]`) | (unidentified) |
| `whole` | the library operation visits the whole source in an unspecified order (sort, shuffle) | n/a |
| `none` | no positional access (e.g. the site only appends) | n/a |

Library calls set `access_pattern` from the operation (`inc_unit` for linear
traversals, `dec_unit` for reverse, `halving` for binary search, `whole` otherwise).
Every Åkerblom–Castegren category maps to one of these values, so their shares can be
recomputed from our records (restricted to arrays and index loops).

### 3.5 File records (v2)

`record_type: "file"` carries `schema_version`, `repo`, `commit`, `analyzer`, `path`
(as in §2.1), `language` (R-LANG, any value of the enumeration), `language_basis`,
`analysed` (bool) and, when not analysed, `reason` (`outside_population`, `size_cap`,
`time_limit`, `parse_failure`, `not_in_build`, `generated_excluded`). Analyzers emit one per
file examined, so that per-file language attribution and coverage can be audited; labellers
do not.

## 4. Capability axes

Nine axes. Each axis has values ordered from weakest to strongest (mutation is a set).
The same vocabulary is used for `provided`, `required` and `declared`; a few values
are meaningful on one side only (noted). Each vector object has exactly these keys:

```
{ "passes": .., "direction": .., "access": .., "size": .., "position": ..,
  "stability": .., "mutation": [..], "element": .., "order": .. }
```

Every axis also admits `unknown` (mutation: the array `["unknown"]`).

### 4.1 Definitions (operational)

**passes** — `single` < `restartable` < `multi` (glossary: *single-pass source*,
*restartable (re-derivable) source*, *multipass*).
- *provided* `single`: a traversal consumes the source; nothing can traverse the same
  elements again (stream, generator, I/O, Swift `Sequence` without a re-iteration
  guarantee, Julia `Stateful`). `restartable`: a **fresh** traversal from the start can be
  obtained again (re-iterating a container that is a value or borrow, Python/Java-style
  `iter()` again), but a traversal state cannot be copied mid-way (Rust iterators that are
  not `Clone`, Swift `Sequence` types documented or known to re-iterate such as `StrideTo`).
  `multi`: in addition, a traversal state or position can be copied and both copies
  continue independently with the same results (C++ forward iterators, Swift `Collection`
  indices, Rust `Clone` iterators over borrowed collections, D `save`).
- *required* `restartable`: the site traverses the source again from the start
  (retraversal across sites, `R-PASS-2`; restart instead of resuming, `R-RW-11`; `cycle`;
  the inner input of `product`; a lazy pipeline consumed twice). `multi`: the site holds
  two traversal states at once that are not both at the start, revisits a retained
  position, or visits an element twice within one traversal (codebook `R-PASS`).

**direction** — `forward` < `reverse_only` < `double_ended` < `reverse_step` (glossary:
*reverse-only traversal*, *double-ended consumption*, *backward stepping*).
- `reverse_only`: an independent traversal from the back end can be started; it shares
  no state with a forward traversal (Julia `Iterators.reverse`, `EachLine` reversed,
  Flux devel `reverse_iterable`, Python `__reversed__`).
- `double_ended`: elements can be taken from either end of **one** shrinking range, and
  the two ends detect when they meet (Rust `DoubleEndedIterator`, D bidirectional
  ranges). Implies `reverse_only` (take only from the back).
- `reverse_step`: a position can be moved backward by one in O(1) (C++ bidirectional,
  Swift `index(before:)`, EoP `predecessor`, rs-stl `form_prior`, Julia `prevind`). With
  `multi` and an O(1) end position it implies `double_ended` (two positions converging,
  compared for equality); a source that steps back but cannot reach its end in O(1)
  (non-common C++ ranges) records `reverse_step` and the cost in `provided_traits.costs`.
- *required* `reverse_only`: the site traverses from the back without a forward cursor
  over the same range (lazy or loop reverse, `back`/`last`, `pop` from the back, an index
  loop descending from the end, `ends_with`, reversing a zip). `double_ended`: the site
  consumes the same range from both ends until they meet (converging two-pointer, in-place
  reverse, double-ended partition). `reverse_step`: the site moves backward from an
  interior position reached by forward movement, by an amount not bounded by a constant
  (insertion-sort inner loop), or the `R-OP` row says so (in-place introsort).

**access** — `sequential` < `random` < `contiguous`.
- `random`: O(1) jump by an arbitrary offset and O(1) distance between positions (or
  O(1) integer indexing). `contiguous`: random, and elements are stored adjacently in
  memory so that a pointer/length or span view is obtainable.
- *required* `random` iff the site's worst-case asymptotic time on its actual source
  would get worse if every jump had to be made by stepping (`R-ACC`); `contiguous` iff
  the site obtains a raw memory view (pointer, `data()`, `as_ptr`, `withUnsafeBufferPointer`,
  `pointer(v)`) or passes the elements to an API that requires one.

**size** — `none` < `finite` < `exact`; plus `infinite` (provided only).
- *provided* `exact`: O(1) element count. `finite`: known finite but counting is
  linear (filter of a finite source, `std::forward_list`, Swift `String`). `none`:
  nothing known (generator, I/O). `infinite`: known never to end (unbounded range,
  `cycle`, `repeat`). `infinite` satisfies only `none`. An *estimate or bound*
  (glossary: *size hint*; Rust `size_hint`, Swift `underestimatedCount`, C++
  `approximately_sized_range`) is not a size value: it is `provided_traits.size_hint`.
  Rust `ExactSizeIterator` is a safe trait that may report a wrong length (only the
  unstable `TrustedLen` is trusted, `survey/rust.md` §1.8, S); it maps to `exact` with
  `provided_basis: doc`.
- *required* `finite`: the site runs to exhaustion on every path (no early exit), or
  needs the back end (`R-SIZE-2`). `exact`: the site needs the count before the
  traversal has reached the end, other than as a loop bound (`R-SIZE-3`).

**position** — `none` < `equality` < `ordered`.
- *provided*: the source has positions (iterators, indices, cursors, `String.Index`)
  that name an element independently of a traversal, compared by equality, or also by a
  **traversal-consistent** total order (`i < j` iff `j` is reachable from `i` by
  advancing; glossary *traversal-consistent order*). A *default* order that does not
  agree with traversal (EoP §12.1 "default total ordering", usable only to sort or key
  positions) does not count: such a source records `equality`, and the default order is
  noted in `notes`. Rust iterators provide `none`; slices provide `ordered` (`usize`).
- *required* `equality`: the site produces, retains or receives a position that
  outlives one step (returned/stored/used later to access, erase or insert), or
  compares two positions for equality other than end detection. `ordered`: the site
  compares two positions to decide which comes first in traversal, in a way that is not
  already covered by a `random` requirement (`R-POS`). Integer indices count as positions
  when they index the source.

**stability** — `none` < `stable`.
- *provided* `stable`: positions (and references) to elements not erased stay valid
  across insertion and erasure elsewhere (node-based containers). `none` otherwise,
  including sources without positions. No surveyed language reifies stability in a
  protocol; it is documentation only (`survey/verification.md` S17), hence always
  `provided_basis: doc`.
- *required* `stable`: the site keeps using a position obtained before a structural
  mutation of the same source and not returned by that mutation (`R-STAB`).

**mutation** — a set ⊆ {`swap`, `assign`, `append`, `structural`}; `[]` = none
(glossary: *permutable (swap-only)*, *mutable element*, *structural mutation*).
- `swap`: exchange two elements in place (permutation only). `assign`: overwrite an
  element with a new value. `append`: add elements at the end only. `structural`:
  insert or erase elsewhere, truncate, pop, clear, resize, retain.
- Satisfaction: `assign` provided also satisfies `swap` required (three assignments);
  `structural` provided satisfies `append` required. Nothing else is implied.
- Positional mutation only: assigning `d[k] = v` by key on a map is a keyed operation,
  out of scope (codebook §2), but assigning through an iteration element
  (`it->second = v`, `for (_, v) in &mut m`) is `assign`.

**element** — `transient` < `value` < `proxy` < `reference` (`transient` provided only) (glossary: *lending
(transient) element*, *reference / proxy / value element*).
- *provided*: what reading an element yields: a reference/lvalue to storage
  (`reference`), an object standing in for one (`vector<bool>::reference`, C++ zip
  tuples of references, Rust `(&A, &B)` from `zip`) (`proxy`), a value (`value`), or an
  element valid only until the next advance (`transient`: Rust lending/streaming
  iterators, C++ input iterators whose reference dies on increment, D `byLine`, Swift
  `Iterable` spans). Swift and Julia yield values; in-place mutation goes through
  accessors (`_modify`, `setindex!`), recorded on the mutation axis. Hylo
  *projections* are not covered in v0 (open question Q-ELEM).
- *required* `reference` iff the address, borrow or identity of an element escapes the
  step that read it (stored, returned, collected, compared by identity) (`R-ELEM`);
  otherwise `value`. Neither `transient` nor `proxy` is ever required. A `transient`
  provided element satisfies a `value` requirement when the site uses the element only
  within the step or the element type is copyable (the codebook records which, `R-ELEM-2`).

**order** — `none` < `sequenced` < `sorted`.
- *provided*: `none` — iteration order is unspecified (hash containers, heaps);
  `sequenced` — a defined, stable order (arrays, lists, ranges, insertion-ordered
  maps); `sorted` — sequenced and non-decreasing by the container's comparator
  (`std::set`/`map`/`multiset`, `BTreeMap`, an increasing integer range). Distinctness
  is separate (`provided_traits.distinct`), so a hash set is `none` + distinct and a
  `std::set` is `sorted` + distinct (glossary: *capability characteristics*; Java
  `SORTED`/`DISTINCT`/`ORDERED`).
- *required* `sequenced` iff the observable result would change if the source
  enumerated the same elements in another order; `sorted` iff the site's result is
  meaningful only for sorted input (binary search, merge, sorted set algebra)
  (`R-ORDER`).

### 4.2 Provided traits that are not axes

`provided_traits` (per source, provided side only; never required, not part of the gap)
records properties the survey identifies but that do not change what a site needs
(`survey/matrix.md` section (c); `survey/verification.md` S4, S7, S8, S9, S10):

| Key | Values | Meaning |
|---|---|---|
| `costs` | array of `linear_first` (obtaining the first position or `begin`/`startIndex` is not amortised O(1): Swift `LazyFilterCollection`, `Dictionary.startIndex` as implemented, released Flux `filter`, Julia `Iterators.filter`), `cached_first` (it is O(n) once and cached in the adaptor: C++ `filter_view`, `drop_view`, `drop_while_view`, `reverse_view` over non-common ranges, `split_view`, `slide_view`, `chunk_by_view`; whether the cache survives a copy is unspecified by the standard, `survey/verification.md` R1), `linear_end` (the end position costs O(n)), `departure` (any other documented complexity departure) | complexity departures and caches; used when computing a site's time in `R-REQ-0` |
| `size_hint` | bool | an estimate or bound is available (Rust `size_hint`, Swift `underestimatedCount`, C++ `approximately_sized_range`) |
| `splittable` | `none` `unbalanced` `balanced` | O(1) split into parts for parallel traversal (rayon indexed producers: `balanced`; unindexed: `unbalanced`; SplittablesBase `halve`) |
| `segmented` | bool | exposes contiguous segments (Austern; Swift `nextSpan`; `VecDeque::as_slices`; `std::deque` internally but not exposed: false) |
| `const_iterable` | bool or `n/a` | C++: `ranges::range<const V>` (false for `filter_view`, `drop_while_view`, …); `n/a` elsewhere |
| `distinct` | bool | no two elements equal (sets, map keys) |

Stages carry `evaluation` (`recompute` / `memoize` / `unknown`) for lazy stages: whether a
second traversal recomputes elements (C++ views, Rust adaptors, Swift lazy, Julia
generators: `recompute`) or replays stored results (Scala `LazyList`-style; none of the
four standard libraries) (`survey/verification.md` S5).

Relation to *Elements of Programming* (`survey/eop.md`, S): EoP's `Iterator` =
passes `single`; `ForwardIterator` = `multi`; `IndexedIterator` (O(1) offset and
distance, no predecessor, no `<`) = `multi` + direction `forward` + access `random`
(close precedents: D infinite random-access ranges, `survey/matrix.md` (c));
`BidirectionalIterator` = `reverse_step`; `RandomAccessIterator` = `random` +
`reverse_step` + position `ordered`. EoP's `Mutable` (true reference) = mutation
`assign` + element `reference`. EoP has no double-ended-consumption concept (precedents:
D bidirectional ranges, the older one, and Rust `DoubleEndedIterator`) and no swap-only
concept (precedents: Flux 1.0 `permutable`, rs-stl `ReorderableCollection`, Hylo
`swap_at`, D `hasSwappableElements`, swift-collections `PermutableContainer`; C++
`permutable` is an algorithm requirement, not a collection level).

### 4.3 Which values an analyzer can decide, and how (`provided_basis`)

Some differences between axis values are axioms or costs, not operations, so no static
analyzer can observe them (`survey/eop.md`, "What this means…" item 3: single pass
versus forward differs only in whether successor is regular; indexed versus forward
only in cost). For each provided value:

| Axis | Value | C++ | Rust | Swift | Julia | When neither type nor documentation decides |
|---|---|---|---|---|---|---|
| passes | multi / restartable / single | type (`forward_iterator` vs `input_iterator`; the regularity axiom is assumed from the concept) | doc for std containers' iterators; assumption for `Clone` iterators (no replay contract) | type (`Collection` = multi); a `Sequence` that is not a `Collection` is `single` unless the per-type table says `restartable` (assumption) | **assumption** (no trait; method-table + per-type table, `R-PROV-JULIA`) | record the per-type table value with basis `assumption`; for an unknown user type record `unknown` |
| direction | reverse_only | type (bidirectional) | type (`DoubleEndedIterator`) | type (`BidirectionalCollection`; `reversed()` on a plain Sequence is eager) | method table (`iterate(::Iterators.Reverse{T})` exists) | `unknown` |
| direction | double_ended | type (bidirectional + common) | type (`DoubleEndedIterator`) | type (`BidirectionalCollection`) | not expressible for iterables (`Iterators.reverse` is a separate traversal); type for `AbstractArray` (indices) | `unknown` |
| direction | reverse_step | type | not expressible for iterators; type for indexable containers | type | method table (`prevind`/`getindex` on `AbstractArray`) | `unknown` |
| access | random | type + doc (complexity is documented, not checkable) | doc (`Index<usize>` makes no complexity promise; std types documented O(1)) | type + doc | method table (`getindex(::T, ::Int)`) + doc; `AbstractArray` is assumed O(1) | basis `doc`; for user types implementing indexing, `assumption` |
| access | contiguous | type (`contiguous_iterator`) | type (`[T]`, `as_ptr`) | doc (`withContiguousStorageIfAvailable` returns non-nil only at run time) | type (`DenseArray`) / method (`pointer`, `strides`) | `assumption` |
| size | exact | type (`sized_range`) + doc | type (`ExactSizeIterator`) | type (`RandomAccessCollection`) or doc (`count` documented O(1)) | trait `IteratorSize` **can be wrong** (default `HasLength`; String `length` is O(n)); use the per-type table | `unknown` |
| size | infinite | type (`unreachable_sentinel_t`) | doc | doc | trait `IsInfinite` (S: `cycle` says `IsInfinite` even when empty) | `unknown` |
| position | equality / ordered | type | type for indices (`usize`) | type (`Comparable` Index) | method table (`keys`, `eachindex`, `<` on the index type) | `unknown` |
| stability | stable | doc (container invalidation clauses) | doc | doc | doc | `none` with basis `doc` only for known std types; else `unknown` |
| mutation | each flag | type (`indirectly_writable`, container members) | type | type (`MutableCollection`, `RangeReplaceableCollection`) | method table (`setindex!`, `push!`, `deleteat!`) | `unknown` |
| element | reference/proxy/value | type (`iter_reference_t`) | type (`Item`) | always value | always value | `unknown` |
| order | sorted/none | doc (container class) | doc | doc | doc | `sequenced` for arrays and lists by class; `unknown` for user types |

`required` and `used` are decided from the site's code (codebook §4), not from these
bases; their resolution levels are in `resolution`.

### 4.4 Satisfaction and gap

`provided` satisfies `required` iff, axis by axis, provided ≥ required in the
orders above, with the special cases stated (`infinite` satisfies only `none`;
`transient` satisfies `value` per `R-ELEM-2`; mutation set rule). The **gap** of a site is, per axis,
the pair (provided, required); the headline statistic of RQ2 is the distribution of
required values and of gaps. A required value above provided is possible: it means
the site relies on something the type does not guarantee (e.g. `sequenced` on a hash
map), and is a finding, not an error.

Axes are independent by construction: each is defined by its own operations, and the
corpus contains sources that are high on one and low on another (Rust `iter_mut()`:
`single` passes, `double_ended`, `assign`; C++ `std::list`: `multi`, `reverse_step`,
`sequential`, `stable`; Swift `String`: `multi`, `reverse_step`, `sequential`,
`ordered`, size `finite`). Laziness is **not** an axis: it is a property of stages
(`form: lazy`) and of the structure class `lazy_adaptor`.

### 4.5 Needed-capability class (for sampling and reporting)

The sampling design (`sampling/`) and the agreement statistics use a five-class summary of
a site's `required` vectors. It is derived, never recorded: for each non-sink source,
`random` if access is `random` or `contiguous`; else `bidirectional` if direction is
`reverse_only`, `double_ended` or `reverse_step`; else `multipass` if passes is
`restartable` or `multi`; else `single`. The site's class is the highest over its non-sink
sources (`random` > `bidirectional` > `multipass` > `single`); `unknown` when an `unknown`
axis could raise the class. (Adopted from `analyzers/common/docs/validation.md` §7 A7.)

## 5. Vocabularies

### 5.1 Site kinds

| `kind` | `kind_family` | Construct |
|---|---|---|
| `call` | library | one library (or library-like) operation on a sequence |
| `pipeline` | library | two or more chained operations (method chain, pipe, nested calls, local lazy binding) |
| `comprehension` | library | comprehension or generator expression that drives the traversal (Julia `[f(x) for x in v]`, `(… for …)`) |
| `broadcast` | library | Julia dot broadcast or `@.`, `map!`-free |
| `foreach_loop` | loop | language for-each (`for x in v`, `for (auto& x : v)`, `for x in v` Swift) |
| `index_loop` | loop | loop whose induction variable is an integer index into a source (`for i in 0..n`, `for (i=0;i<n;++i)`, `while i < n`, `for i in eachindex(v)`, `for i in a.indices`) |
| `cursor_loop` | loop | loop advancing an iterator, pointer or iteration state (`for (it=b; it!=e; ++it)`, `while let Some(x) = it.next()`, `while (y = iterate(v, st)) !== nothing`, `while (*p)`, `while (getline(in, s))`) |
| `recursion` | recursion | function recursing on a sub-sequence of its sequence argument (`R-REC`) |
| `access` | access | single positional access or structural modification not inside a loop site of the same source |

The kind is decided **after** canonicalisation (codebook §1) and after `R-UNIT-2` merges statements: a library-family site is `comprehension` if a comprehension or generator expression *drives* it — the comprehension's own value is the site's result (materialised, returned or stored); a generator that is an argument of another call (`sum(x for x in v)`, `collect(Iterators.take((… for …), 10))`) is a stage and the site is a `pipeline` —, `broadcast` if a dotted broadcast drives it in the same sense, otherwise `call` when exactly one stage remains (and no `uses`) and `pipeline` when more remain (so C++ `inner_product`, canonically `zip, map, fold`, is a `pipeline`).

### 5.2 Operations (closed vocabulary)

Each id lists its meaning; the mapping from native names is in §7.6. Families are for
reporting only.

| Family | Ids |
|---|---|
| Traversal terminals | `for_each`, `fold` (reduce, sum, product, accumulate; **(v2)** not joins, which are `flatten`, codebook R-CANON-15), `count` (with or without predicate), `find` (first match: element or position), `find_last`, `contains` (value membership, linear), `any_all` (any/all/none predicates), `min_max` (min, max, minmax, argmin/argmax, extrema), `compare` (equal, lexicographic compare, mismatch, starts_with, ends_with), `search_subseq` (find a subsequence/substring), `is_sorted`, `nth` (element at an offset reached by iteration) |
| Element-wise adaptors | `map` (transform, projection such as keys/values/elements), `filter`, `filter_map` (compactMap, filter_map), `flat_map`, `flatten` (join, joined), `scan` (inclusive/exclusive scan, partial_sum, Julia `accumulate`), `inspect` (tap/peek with side effect), `view` (identity adaptors: `iter`, `cloned`, `copied`, `lazy`, `views::all`, `as_const`, `fuse`, `by_ref`, `common`) |
| Shape adaptors | `zip`, `enumerate`, `take`, `take_while`, `drop`, `drop_while`, `drop_last` (drop k from the back), `step` (stride), `chunk`, `window`, `split` (by delimiter), `group` (adjacent grouping: chunk_by/group_by), `dedup` (adjacent or hash-based duplicates removal; `args.hashed`), `concat` (chain), `cycle`, `product` (cartesian), `intersperse` (join_with) |
| Reordering | `sort`, `select` (nth_element, partial sort, top-k), `reverse`, `rotate`, `partition`, `shuffle`, `heap` (make/push/pop heap) |
| Searching sorted | `binary_search` (lower/upper bound, equal_range, partition_point, searchsorted*, partitioningIndex) , `merge` (sorted merge and sorted set algebra: union/intersection/difference/includes), `set_algebra` (hash/unsorted set algebra over sequences) |
| Writing | `fill`, `copy` (into existing storage), `replace`, `swap_elements`, `index_write` |
| Materialising | `collect` (to_vec, collect, `Array(x)`, `vector(first,last)`, `ranges::to`, Julia `collect`, `[x;]`) |
| Positional access | `index_read`, `front`, `back`, `slice`, `size`, `is_empty`, `raw_view` (data(), as_ptr, pointer, withUnsafeBufferPointer) |
| Structural | `append` (push/extend/append(contentsOf)/insert at end), `insert`, `erase` (erase/remove(at:)/deleteat!/pop/truncate/clear), `retain` (erase by predicate: remove-erase, retain, removeAll(where:), filter!), **(v2)** `resize` (resize/resize!/truncate-or-extend) |
| Text (v2) | `trim` (strip, trim, trimmingCharacters; codebook R-CANON-22) |

`op: unknown` is allowed when a stage is clearly a sequence operation that the analyzer
cannot name.

### 5.3 Structure classes (closed vocabulary)

| `class` | Typical native types |
|---|---|
| `contiguous_growable` | `std::vector` (not `<bool>`), `llvm::SmallVector`, `Vec`, `SmallVec`, Swift `Array`, `ContiguousArray`, Julia `Vector` |
| `fixed_array` | C array, `std::array`, `[T; N]`, Swift `InlineArray`, Julia `NTuple`, `SVector` |
| `slice_view` | `std::span`, `&[T]`, `&mut [T]`, Swift `ArraySlice`, `UnsafeBufferPointer`, `Span`, Julia `SubArray` (`over` gives the base) |
| `string` | `std::string`, `std::string_view`, `const char*` C string, Rust `String`/`&str`, Swift `String`/`Substring`, Julia `String`/`SubString` (`element_unit` required) |
| `bit_array` | `std::vector<bool>`, Julia `BitVector`/`BitArray` |
| `linked_list` | `std::list`, `std::forward_list`, `LinkedList` |
| `deque` | `std::deque`, `VecDeque`, swift-collections `Deque`, DataStructures `Deque` |
| `hash_map`, `hash_set` | `unordered_map/set`, `HashMap/HashSet`, `Dictionary/Set`, `Dict/Set` |
| `sorted_map`, `sorted_set` | `std::map/set/multimap/multiset`, `BTreeMap/BTreeSet`, DataStructures `SortedDict/SortedSet` |
| `insertion_ordered_map`, `insertion_ordered_set` | `indexmap`, swift-collections `OrderedDictionary/OrderedSet`, `OrderedDict/OrderedSet` |
| `heap` | `std::priority_queue`, `BinaryHeap`, swift-collections `Heap`, DataStructures `BinaryHeap` |
| `integer_range` | `views::iota`, `a..b`, `a..`, `stride(from:to:by:)`, `Range<Int>`, `1:n`, `Base.OneTo`, `StepRange`, `eachindex` result |
| `float_range` (v2) | arithmetic progressions of non-integer values: Julia `0:0.1:1`, `range(a, b; length=n)`, `LinRange`, `StepRangeLen`; Swift `stride(from: 0.0, to: 1.0, by: 0.1)` |
| `sparse_array` (v2) | Julia `SparseMatrixCSC`/`SparseVector` (stdlib SparseArrays), Eigen `SparseMatrix`, sprs `CsMat` |
| `raw_buffer` (v2) | a raw pointer to non-character elements used as an array base: `T*`, `UnsafePointer<T>`, `UnsafeMutablePointer<T>`, Rust `*const T`/`*mut T`, Julia `Ptr{T}` (no length; codebook R-PROV-6d) |
| `multidim_array` | Julia `Matrix`/`Array{T,N}`, `std::mdspan`, `ndarray::Array` |
| `generator` | coroutine generators, `std::generator`, `iter::from_fn`, `successors`, Swift `sequence(first:next:)`, `AnyIterator`, `AsyncStream`, Julia `Channel`, `Iterators.Stateful` |
| `io` | `istream_iterator`, `getline` loops, `BufRead::lines`, `readLine()` loops, Julia `eachline`, `readeach` |
| `lazy_adaptor` | any lazy view/iterator adaptor (`filter_view`, `Map<I,F>`, `LazyFilterSequence`, `Base.Generator`, `Iterators.Filter`); `over` gives the base |
| `tuple_heterogeneous` | never a site (codebook §2); listed so labellers can say why a candidate was rejected |
| `user_defined` | a project-defined type; `provided` from its conformances (§7) |
| `unknown` | |

### 5.4 Consumption

`consumption` = `{ "mode": .., "into": structure class or null }`.

| `mode` | Meaning |
|---|---|
| `materialize` | result stored into a container created for this result (`into` = its class), including an empty local filled through an output iterator or `back_inserter` in the same function (C++ I74 `set_intersection(…, back_inserter(out))`); **(v2)** also a new container created by the site and passed on directly as an argument (`trace!("{}", ps.join(", "))`, `f(map(g, v))`) |
| `scalar` | a single value: aggregate, boolean, element, count, or an integer used only as a number (`R-RESULT`) |
| `position` | a position into a source that is later used as a position (access, erase, insert, slice) or returned/stored (`R-RESULT`) |
| `loop` | the site is a loop; its body consumes the elements (**(v2)** also when the loop escapes: codebook R-SCOPE) |
| `side_effect` | `for_each` with a closure |
| `in_place` | the site modifies an existing source (input or pre-existing sink storage) and produces nothing else used |
| `lazy_escape` | a lazy pipeline, **(v2)** slice or other view that is returned, stored or passed on unevaluated (`escapes` is true) |
| `view` (v2) | the site produces a slice, substring or trimmed view that is bound to a local or handed to a known library operation in the function; its later uses are separate sites (codebook R-UNIT-9, R-UNIT-2) |
| `multi_use` | a lazy pipeline bound to a local and consumed several times in the function (`uses` lists the terminals) |
| `discarded` | result unused |
| `unknown` | |

## 6. Resolution levels

`resolution` is an object with one entry per inferred field:

```
"resolution": { "kind": "P1", "op": "P1", "structure": "P2", "provided": "P2",
                "required": "P1", "consumption": "P1", "escapes": "P1", "context": "P0" }
```

Each value is the **lowest analyzer level whose information sufficed** to determine
the field, using the names fixed in `analyzers/README.md`:

| Value | Information used |
|---|---|
| `P0` | lexical tokens only (path rules, keywords, names) |
| `P1` | concrete syntax tree, no name or type resolution |
| `P2` | P1 + declared types of locals, parameters and fields in the same file, imports, and the fixed table of known library types and return types |
| `P3` | compiler front end or language server without a successful project build |
| `F` | full build, every type resolved (for Julia: inference over methods reachable from tests and precompile workload, plus tracing) |
| `L` | human or agent labeller reading the source file (no compiler) |
| `unknown` | not determined; the field's value must be `unknown` |

An analyzer at level X never reports a resolution higher than X. `L` is not on the
ladder: labeller records (`analyzer.level = L`) use only `L` or `unknown`, and ladder
analyzers never use `L`. A source may override site-level resolution
(`sources[i].resolution`).

**Keys.** The recognised keys are `kind`, `op` (the stage list), `structure`, `provided`,
`required`, `required_min`, `used`, `consumption`, `early_exit`, `mutation`, `execution`,
`escapes`, `idiom`, `context`, **(v2)** `site_status`, `access_class`, `retraversal`, and dotted forms naming one part of a field
(`required.access`, `context.code_role`). A missing key for a known value is allowed.

**Unknown.** A field whose value is `unknown` must have resolution `unknown`, and vice
versa. For multi-valued fields (a capability vector, the stage list, `context`) the field
counts as unknown only when **all** its values are `unknown`; a partly unknown field keeps
the level of the information used for its known parts (validators may warn,
`RES-PARTLY-UNKNOWN`). For the site `mutation` summary with an unknown source mutation,
`unknown` or any value at least the strongest known flag is valid.

## 7. Native-protocol mapping tables

These tables define `provided` from native types and protocols. Status marks:
**V** verified in this session (I read the source or compiled a probe), **S**
secondary (taken from a colleague's survey file in `survey/`, where it is marked
verified by its author), **U** unverified. Codebook `R-PROV` says what to do where a
language cannot express or does not guarantee a value.

### 7.1 C++ (iterator/range concepts)

Concept-level mapping. Section labels are stable labels of the working draft
(`survey/cpp.md`, sources table, S).

| Native | passes | direction | access | size | position | element |
|---|---|---|---|---|---|---|
| `input_iterator` / `input_range` [iterator.concept.input] | single | forward | sequential | none | none (only sentinel comparison is guaranteed meaningful) | per `iter_reference_t` |
| `forward_iterator` [iterator.concept.forward] | multi | forward | sequential | none | equality | ″ |
| `bidirectional_iterator` | multi | reverse_step | sequential | none | equality | ″ |
| `random_access_iterator` | multi | reverse_step | random | (with `sized_sentinel_for`) exact | ordered (`totally_ordered`) | ″ |
| `contiguous_iterator` | multi | reverse_step | contiguous | exact | ordered | reference |
| `sized_range` | | | | exact | | |
| `unreachable_sentinel_t` end / unbounded `iota_view` | | | | infinite | | |
| `indirectly_writable` (output) | | | | | | (mutation `assign`) |
| `permutable` / `indirectly_swappable` | | | | | | (mutation `swap`) |

`element`: `reference` if `iter_reference_t` is an lvalue reference; `proxy` if it is
a class type standing in for a reference (`vector<bool>::reference`, `zip_view`'s
tuple); `value` if it is a prvalue of the value type (`transform_view`, `iota_view`).
Container-level facts (S, from `survey/cpp/conformance-gcc13-libstdcxx.txt`, a
compiled probe; V for the rows I re-checked by compiling `conformance/cpp`):

| Class / type | passes | direction | access | size | position | stability | mutation | element | order |
|---|---|---|---|---|---|---|---|---|---|
| `std::vector<T>`, `std::string` | multi | reverse_step | contiguous | exact | ordered | none | swap, assign, append, structural | reference | sequenced |
| `std::array`, C array | multi | reverse_step | contiguous | exact | ordered | none | swap, assign | reference | sequenced |
| `std::vector<bool>` | multi | reverse_step | random | exact | ordered | none | swap, assign, append, structural | proxy | sequenced |
| `std::deque` | multi | reverse_step | random | exact | ordered | none | swap, assign, append, structural | reference | sequenced |
| `std::list` | multi | reverse_step | sequential | exact | equality | stable | swap, assign, append, structural | reference | sequenced |
| `std::forward_list` | multi | forward | sequential | finite | equality | stable | swap, assign, structural | reference | sequenced |
| `std::set` / `std::map` | multi | reverse_step | sequential | exact | equality | stable | structural (map: + assign of mapped value) | reference | sorted (distinct) |
| `std::unordered_set/map` | multi | forward | sequential | exact | equality | none (rehash invalidates iterators) | structural (map: + assign) | reference | none |
| `std::span`, `string_view` | multi | reverse_step | contiguous | exact | ordered | none | swap, assign (span of non-const) | reference | sequenced |
| `std::ranges::subrange` of contiguous iterators (the element of `views::chunk`/`slide` over a vector; class `slice_view`) | multi | reverse_step | contiguous | exact | ordered | none | as the base | reference | sequenced (status U: values of the `std::span` row; v1 addition, engine table issue D3) |
| `const char*` C string (loop `while (*p)`) | multi | reverse_step | contiguous | none (sentinel) | ordered | none | [] (`char*`: swap, assign) | reference | sequenced |
| `istream_view`, `istream_iterator` | single | forward | sequential | none | none | none | [] | value | sequenced |
| `iota_view(a,b)` / `iota_view(a)` | multi | reverse_step | random | exact / infinite | ordered | none | [] | value | sorted (distinct) |
| `filter_view<V>` | multi if V forward | min(V, reverse_step) | sequential | finite | equality | none | assign (C++20/23: UB if the new value no longer satisfies the predicate; current draft after P3725R3: a note, UB only for a forward base when the predicate is re-evaluated on that element, S `survey/cpp.md` F2.7(d)); `provided_traits.costs: cached_first`, `const_iterable: false` | as V | as V |
| `transform_view<V>` | as V | as V | min(V, random) | as V | as V | none | [] | value | sequenced |
| `zip_view<…>` | min | min (bidirectional needs all bidi; reverse of zip needs all random+sized, `R-ZIP-REV`) | min(random) | min | min | none | swap (proxy) | proxy | sequenced |
| `std::priority_queue` | not a range (no iteration) | | | | | | | | |

### 7.2 Rust (traits and std types)

Trait mapping (traits: `core::iter::traits`, S via `survey/rust.md` §1; the
`DoubleEnded`/`ExactSize`/`Clone` columns per type are from the compiled probe
`survey/rust/trait-probe-results.md`, S):

| Native | Axis value |
|---|---|
| `Iterator` | passes single, forward, sequential, size none, position none, element per `Item` |
| `Iterator + Clone` over a borrowed collection | passes multi (the clone copies a borrow; `Clone` has no replay contract, `survey/rust.md` surprise 3: decide by source class, `R-PROV-2`). Exception: with interior mutability (`Cell` elements) a clone of a pipeline can see different elements (`survey/verification.md` R2) |
| `DoubleEndedIterator` | direction double_ended (never reverse_step) |
| `ExactSizeIterator` | size exact; otherwise size from the source class (`size_hint` is advisory and never counts) |
| `Iterator<Item = &T>` / `&mut T` / `T` | element reference / reference / value |
| `zip` items `(&A, &B)` | element proxy (a value standing in for a pair of references, like C++ zip) |
| `[T]`, `Vec<T>`, `&[T]` via `Index<usize>` + `len` | access contiguous, position ordered (`usize`), size exact |
| `IndexMut`, `iter_mut` | mutation assign |
| `<[T]>::swap` | mutation swap |
| `Vec::{insert, remove, retain, truncate}` / `push`, `extend` | mutation structural / append |
| Iterator adaptors | provided computed from the base by the adaptor rows of the probe table (`survey/rust/trait-probe-results.md`); adaptors absent from that table and C++ views absent from §7.1 (e.g. `chunk_by_view` sizing: `finite`, not sized) are filled in the mapping tables with status U (engine table issue D4) |

| Class / type | passes | direction | access | size | position | stability | mutation | element | order |
|---|---|---|---|---|---|---|---|---|---|
| `Vec<T>` (and `.iter()`) | multi | reverse_step (indices) | contiguous | exact | ordered | none | swap, assign, append, structural | reference | sequenced |
| `[T; N]`, `&mut [T]`, `&[T]` | multi | reverse_step | contiguous | exact | ordered | none | swap, assign (not for `&[T]`) | reference | sequenced |
| `VecDeque` | multi | reverse_step | random (indices; not contiguous) | exact | ordered | none | swap, assign, append, structural | reference | sequenced |
| `LinkedList` | multi | double_ended | sequential | exact | none (cursors unstable) | none | assign, swap, append, structural (ends only) | reference | sequenced |
| `HashMap`, `HashSet` | multi | forward | sequential | exact | none | none | structural (map: + assign via `iter_mut`/`values_mut`) | reference | none |
| `BTreeMap`, `BTreeSet` | multi | double_ended | sequential | exact | none | none | structural (map: + assign) | reference | sorted (distinct) |
| `BinaryHeap` (`iter`) | multi | double_ended | sequential | exact | none | none | append, structural | reference | none |
| `str` via `chars()`, **and `String`/`&str` methods that select neither view** (`find`, `contains`, `split`; v1, engine table issue D2) | multi | double_ended | sequential | finite | ordered (byte offsets) | none | append, structural (`String` only) | value | sequenced (`element_unit: scalar`) |
| `str` via `bytes()` / `as_bytes()` | multi | reverse_step | contiguous | exact | ordered | none | [] | value | sequenced (`element_unit: byte`) |
| `Range<i32>` and other ExactSize ranges | multi | double_ended | random (O(1) `nth` by implementation: `Step::forward_checked`, `core/src/iter/range.rs:832-842, 1007`, V; no documented complexity, so `provided_basis.access = assumption`) | exact | none | none | [] | value | sorted (distinct) |
| `Range<u64>`, `RangeInclusive<i32>` | multi | double_ended | random | finite (not ExactSize, S) | none | none | [] | value | sorted (distinct) |
| `RangeFrom` (`a..`) | multi | forward | random | infinite | none | none | [] | value | sorted (distinct) |
| `iter::from_fn`, `successors` | `from_fn`: single; `successors`: multi (it is `Clone`; basis assumption) (`R-PROV-2`) | forward | sequential | none | none | none | [] | value | sequenced |
| `BufRead::lines` | single | forward | sequential | none | none | none | [] | value | sequenced |

### 7.3 Swift (protocols and std types)

Protocol mapping (`survey/swift.md` sections A–B, S):

| Native | Axis value |
|---|---|
| `Sequence` / `IteratorProtocol` | passes single (the documentation permits destructive consumption), forward, sequential, size none (`underestimatedCount` is a hint), position none |
| `Collection` | passes multi, position ordered (`Index: Comparable`), size finite (generic `count` is O(n)) |
| `BidirectionalCollection` | direction reverse_step |
| `RandomAccessCollection` | access random, size exact |
| `MutableCollection` | mutation swap, assign |
| `RangeReplaceableCollection` | mutation append, structural |
| `withContiguousStorageIfAvailable` returning non-nil / `ContiguousArray` / `Array` of non-class elements | access contiguous (Array: contiguous on Linux; bridged `NSArray` storage is Apple-only) |
| `LazySequenceProtocol` | stages are lazy (no axis) |
| `AsyncSequence` | passes single, `execution: async` |
| Element access | always `value`; Swift exposes no stable element references outside unsafe pointers (`R-PROV-3`) |

| Class / type | passes | direction | access | size | position | stability | mutation | element | order |
|---|---|---|---|---|---|---|---|---|---|
| `Array`, `ContiguousArray` | multi | reverse_step | contiguous | exact | ordered | none | swap, assign, append, structural | value | sequenced |
| `ArraySlice` | multi | reverse_step | contiguous | exact | ordered (shares base indices) | none | swap, assign, append, structural | value | sequenced |
| `String`, `Substring` | multi | reverse_step | sequential | finite | ordered (`String.Index`) | none | append, structural | value | sequenced (`element_unit: grapheme`) |
| `String.UTF8View` | multi | reverse_step | sequential (O(1) for native strings but not guaranteed, S) | finite (documented contract: every view's `count` is O(n), `String.swift:247-249`; native strings are O(1) by implementation, S `survey/verification.md` S13) | ordered | none | [] | value | sequenced (`element_unit: code_unit`) |
| `Dictionary`, `Set` | multi | forward | sequential | exact | ordered (Index is Comparable) | none | structural (Dictionary: + assign of values) | value | none |
| `Range<Int>`, `ClosedRange<Int>` | multi | reverse_step | random | exact | ordered | none | [] | value | sorted (distinct) |
| `PartialRangeFrom<Int>` (`1...`) | restartable (a `Sequence` only; re-iteration by implementation, basis assumption) | forward | sequential | infinite | none | none | [] | value | sorted (distinct) |
| `StrideTo`, `StrideThrough` | restartable (`Sequence` only, not `Collection`: `survey/verification.md` R3 refutes the survey's Collection claim; re-iteration by implementation, basis assumption) | forward | sequential | none | none | none | [] | value | sorted (distinct) if step > 0 |
| `UnfoldSequence` (`sequence(first:next:)`) | single | forward | sequential | none | none | none | [] | value | sequenced |
| `AsyncStream` | single | forward | sequential | none | none | none | [] | value | sequenced |
| `LazyFilterSequence/Collection` | as base | min(base, reverse_step) | sequential | finite | as base | none | [] | value | as base |
| `LazyMapSequence/Collection` | as base | as base | as base (min random) | as base | as base | none | [] | value | sequenced |
| `Zip2Sequence` | restartable if both bases are (Sequence only) | forward | sequential | none | none | none | [] | value | sequenced |

### 7.4 Julia (informal interfaces and traits)

(`survey/julia.md` families 1–5, S; probes marked V were run with Julia 1.13.4 in this
session.)

**Julia `provided` is not read from traits** (`R-PROV-JULIA`). Julia's protocol has no
single-pass/multipass distinction, `IteratorSize` defaults to `HasLength` for every
type and can be wrong, and Base itself uses `isa AbstractArray` as its can-iterate-twice
test (`survey/julia.md`, surprise 1 and disagreements 3–4, S). An F-level Julia analyzer
determines `provided` for a concrete type by **method-table resolution**: which methods
are applicable to the concrete type (`iterate`, `length`, `size`, `getindex(::T,
::Int)`, `firstindex`/`lastindex`, `keys`/`eachindex`, `prevind`, `iterate(::Iterators.Reverse{T})`,
`setindex!`, `push!`, `deleteat!`, `pointer`/`strides`), each mapped by the trait rows
below, then corrected by the per-type table (which wins where it disagrees, e.g.
`String` size `finite` despite `HasLength`). Passes come only from the per-type table
(`AbstractArray`, ranges, tuples, `Dict`, `Set`, `String`, `Base.Generator` and
`Iterators.*` over a multipass base: `multi`; `eachline`, `readeach`, `Channel`,
`Iterators.Stateful`, `IO`-holding user types: `single`); a user iterable not in the
table gets `passes: unknown` with basis `unknown`. Two Base types are conformance
idioms because other languages lack them: `skipmissing` (a filter view that shares its
parent's indices and caches nothing: `position: ordered` from the parent's `keys`,
`size: finite`, S `survey/julia.md` surprise 3) and `eachline` with `Iterators.reverse`
(`single` yet `reverse_only` on seekable streams, S surprise 2).

| Native | Axis value |
|---|---|
| `iterate(x[, state])` | forward; passes **not expressed**: decide by structure class (`R-PROV-2`); Base itself uses `isa AbstractArray` as the multipass test (S) |
| `IteratorSize`: `HasLength`/`HasShape` → exact; `SizeUnknown` → none (finite if the base is finite and the adaptor cannot create elements, e.g. `Iterators.filter`); `IsInfinite` → infinite | size |
| `Iterators.reverse(x)` defined (an `iterate(::Reverse{T})` method exists) | reverse_only (`EachLine` is single-pass and reversible, S) |
| `AbstractArray` with `getindex(::Int)` | access random, position ordered (Int or CartesianIndex), size exact, direction reverse_step |
| `DenseArray`, `StridedArray` with unit stride, `pointer` | access contiguous |
| `setindex!` | mutation swap, assign |
| `push!`/`append!` / `insert!`/`deleteat!`/`resize!`/`filter!` | mutation append / structural |
| element access | `value` (no references to array slots) |

| Class / type | passes | direction | access | size | position | stability | mutation | element | order |
|---|---|---|---|---|---|---|---|---|---|
| `Vector{T}` | multi | reverse_step | contiguous | exact | ordered | none | swap, assign, append, structural | value | sequenced |
| `Matrix{T}` / `Array{T,N}` | multi | reverse_step | contiguous (column-major) | exact | ordered | none | swap, assign | value | sequenced |
| `BitVector` | multi | reverse_step | random | exact | ordered | none | swap, assign, append, structural | value | sequenced |
| `SubArray` (`view`) | multi | reverse_step | random (contiguous if unit-strided over dense) | exact | ordered | none | swap, assign | value | sequenced |
| `NTuple{N,T}` | multi | reverse_step | random | exact | ordered | none | [] | value | sequenced |
| `UnitRange`, `OneTo` | multi | reverse_step | random | exact | ordered | none | [] | value | sorted (distinct) |
| `StepRange` | multi | reverse_step | random | exact | ordered | none | [] | value | sorted (distinct) if step > 0 else sequenced |
| `Iterators.countfrom` | multi | forward | sequential | infinite | none | none | [] | value | sorted (distinct) |
| `String` | multi | reverse_step (`prevind`) | sequential (by character; byte indices are not consecutive) | finite (`length` is O(n); `IteratorSize` says `HasLength`, a disagreement recorded in `survey/julia.md`, V for the trait value) | ordered (byte index) | none | [] (immutable) | value | sequenced (`element_unit: scalar`) |
| `Dict`, `Set` | multi | forward | sequential | exact | none | none | structural (Dict: + assign by key, out of scope) | value | none |
| `Base.Generator` (generator expression) | as base | as base | sequential | as base | none | none | [] | value | sequenced |
| `Iterators.Filter` | as base | as base (V: `Iterators.reverse(Iterators.filter(iseven, 1:6))` works) | sequential | finite / none (V: `SizeUnknown`) | none | none | [] | value | as base |
| `Iterators.Zip` | as bases | reverse_only only if all bases have equal known length (V: reversing a zip of unequal lengths throws `ArgumentError`) | sequential | min | none | none | [] | value | sequenced |
| `eachline`, `Channel`, `Iterators.Stateful` | single | forward (eachline: reverse_only on seekable streams, S) | sequential | none | none | none | [] | value | sequenced |
| `skipmissing(v::Vector)` | multi | reverse_step (shares parent indices) | sequential | finite | ordered (parent indices) | none | [] | value | sequenced |

### 7.4b Classes added in v2, and the tables' third-party and non-sequence rows

Status U for every row in this subsection (values from the classes' definitions; the tables
will carry the per-library rows, `CHANGELOG.md` v2 §8 "Tables"):

| Class / type | passes | direction | access | size | position | stability | mutation | element | order |
|---|---|---|---|---|---|---|---|---|---|
| `raw_buffer` (`T*`, `UnsafeMutablePointer<T>`, `*mut T`, `Ptr{T}`) | multi | reverse_step | contiguous | none | ordered | none | swap, assign (none for pointer-to-const) | reference | sequenced |
| `float_range` (Julia `StepRangeLen`, `LinRange`) | multi | reverse_step | random | exact | ordered | none | [] | value | sorted (distinct) if step > 0 |
| `float_range` (Swift `StrideTo<Double>`) | restartable | forward | sequential | none | none | none | [] | value | sorted (distinct) if step > 0 |
| `sparse_array` (Julia `SparseMatrixCSC`) | multi | reverse_step | sequential (indexed lookup is a search, not O(1)) | exact | ordered | none | assign (structural when a zero entry is set) | value | sequenced |

Rust strings (v2 clarification of the §7.2 `str` rows): `len()`, byte-range slicing
`&s[a..b]`, `as_bytes()` and `is_char_boundary` select the **byte** view (size `exact`,
`element_unit: byte`); `chars()` and methods that select neither view keep the `chars()` row.

**Third-party rows.** `spec/tables/` carries rows for the third-party libraries named in
codebook R-PROV-6; a type absent from both the standard rows and the third-party rows is
`unknown`, and a candidate whose receiver has it is `undetermined` (codebook R-STATUS-3).
**Non-sequence rows.** The tables also list types that are **not** sequences although they
have members named like sequence operations (`std::function`/`boost::function` `empty`,
`clear`, `contains`; smart pointers' `data`-like members; `std::error_code::clear`; Eigen
transforms' `rotate`; Qt model classes' `sort`, `data`; `Cell::get`, `PathBuf::push`, bitflags
`contains`, parser-combinator `map`); a receiver of such a type is shown not to be a sequence
(R-STATUS-1.1).

### 7.5 What a language cannot express (summary of `R-PROV`)

- Rust iterators, Julia `iterate` and Swift `Sequence` have no position concept:
  `position: none` for those sources even when the underlying container has indices;
  the container itself (slice, `AbstractArray`, `Collection`) provides positions.
- Multipass is not a declared property in Rust (`Clone` has no replay contract) or
  Julia: decide by structure class (`R-PROV-2`).
- `reverse_step` does not exist for Rust iterators (only `double_ended`); Julia iterables have `reverse_only` but not `double_ended`.
- Swift and Julia never provide `reference`; Swift and Julia sources never require it
  except through unsafe pointer APIs (`raw_view`).

### 7.6 Operation name mapping (abridged; the corpus implementations in `conformance/` show every mapping used, and codebook §1 gives the canonical forms)

| Neutral | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| `fold` | `accumulate`, `reduce`, `fold_left`, `inner_product`→zip+map+fold, `transform_reduce`→map+fold | `fold`, `sum`, `product`, `reduce` | `reduce`, `reduce(into:)` | `sum`, `prod`, `reduce`, `foldl`, `mapreduce`→map+fold |
| `scan` | `partial_sum`, `inclusive_scan`, `exclusive_scan` | `scan` | — (swift-algorithms `reductions`) | `accumulate`, `cumsum` |
| `find` | `find`, `find_if`, `ranges::find*` | `find`, `position`, `find_map` | `first(where:)`, `firstIndex(of:/where:)` | `findfirst`, `findnext`, `first(Iterators.filter)` |
| `find_last` | `find_end` (subseq: `search_subseq`), reverse+find | `rfind`, `rposition` | `last(where:)`, `lastIndex` | `findlast`, `findprev` |
| `contains` | `find(...) != end` (`R-CANON-1`), `ranges::contains` | `contains` (slice, str) | `contains(_:)` | `in`, `∈`, `occursin` (char) |
| `any_all` | `any_of`, `all_of`, `none_of` | `any`, `all` | `contains(where:)`, `allSatisfy` | `any`, `all` |
| `min_max` | `min_element`, `max_element`, `minmax_element`, `ranges::min/max` | `min`, `max`, `min_by_key`, … | `min()`, `max()`, `min(by:)`, … | `minimum`, `maximum`, `extrema`, `argmin`, `findmax` |
| `sort` | `sort`, `stable_sort`, `ranges::sort`, `list::sort` | `sort`, `sort_unstable`, `sort_by_key`, itertools `sorted` | `sort()` (in place), `sorted()` (eager) | `sort!` (in place), `sort` (eager) |
| `reverse` | `reverse` (in place), `reverse_copy`, `views::reverse`, `rbegin/rend` ranges | `reverse` (slice), `rev` (lazy) | `reverse()` (in place), `reversed()` (lazy on Bidirectional, eager array on Sequence) | `reverse!`, `reverse` (eager), `Iterators.reverse` |
| `binary_search` | `lower_bound`, `upper_bound`, `equal_range`, `binary_search`, `partition_point` | `binary_search*`, `partition_point` | — (swift-algorithms `partitioningIndex`) | `searchsortedfirst/last`, `searchsorted`, `insorted` |
| `window` | `views::slide`, `views::adjacent<k>`, `adjacent_difference`→window+map, `adjacent_find`→window+find | `windows`, itertools `tuple_windows` | `zip(a, a.dropFirst())` (`R-CANON-3`), swift-algorithms `windows(ofCount:)`, `adjacentPairs` | `diff`→window+map, `zip(v, @view v[2:end])` (`R-CANON-3`) |
| `chunk` | `views::chunk` | `chunks`, `chunks_exact` | swift-algorithms `chunks(ofCount:)` | **`Iterators.partition`** (trap: not a partition) |
| `partition` | `partition`, `stable_partition` (in place), `partition_copy` (eager) | `partition` (iterator → two collections, eager), `partition_in_place` (unstable) | `partition(by:)` (in place) | — (use `filter` twice) |
| `retain` | `erase(remove_if(...), end)` (`R-CANON-2`), `erase_if` | `retain`, `retain_mut` | `removeAll(where:)` | `filter!`, `deleteat!` with mask |
| `dedup` | `erase(unique(...), end)` (`R-CANON-2`) | `dedup`, itertools `dedup`/`unique` (hashed) | swift-algorithms `uniqued()` (hashed) | `unique`, `unique!` (**hashed**, not adjacent: V) |
| `collect` | `vector(b, e)`, `ranges::to` (C++23; absent in libstdc++ 13, V) | `collect`, `to_vec` | `Array(...)` | `collect`, `[x...]` |
| `map` | `transform` (algorithm, in place or into sink), `views::transform`, `views::keys/values/elements` | `map`, `keys()`, `values()` | `map` (eager), `lazy.map`, `mapValues` | `map` (eager), `map!`, `f.(x)` (broadcast), `(f(x) for x in v)`, `Iterators.map` |

Names that collide with non-traversal meanings are listed in codebook §2.

## 8. Conformance comparison

`conformance/expected.jsonl` holds the expected records, one line per record, keyed by
`idiom` and `record`. They omit what depends only on the native type (`provided`,
`provided_basis`, `provided_traits`, `native_type`) — checked separately against §7 —
and what depends on the library implementation (`used`). An analyzer passes an idiom in
a language when, after applying that language's `lang_overrides`, its records anchored
on `SITE` marker lines match the expected records on:
1. `record_type`; `kind_family` (when not null); `kind` (only when present);
2. the stage `op` sequence after canonicalisation (codebook §1), and the `form` at every
   position where **either** side has `terminal` or `in_place` (op sequences of different
   length disagree); `uses`;
3. the **multiset** of sources, each compared on `role`, `structure.class`, `required`,
   `required_min`, `inner_required` and `declared` (source ids are not compared, since the
   order of first appearance differs between languages);
4. `consumption.mode` and `into`, `early_exit`, `mutation`, `execution`, `escapes`,
   `escape_kinds`, `idiom`, `nest_depth`, `joint`, presence of `retraversal_group`, and the
   `context` flags given.
Records anchored on lines marked `HELPER-SITE` are ignored, **(v2)** and so are instantiation
records whose `site_anchor` lies on a `HELPER-SITE` line (the settlement of the engine
builder's view on I44: such a record is correct, R-CTX-GENERIC 4, but belongs to the helper);
lines marked `NOSITE` must produce no record (a `not_site` record there is not a record).
**(v2) Fields added to the comparison:** `site_status` (absent = `site`), `access_class`
(access sites), and the index kind `args.k` and `args.from_end` of every index stage (paired
by position in the stage list). These are written in `expected.jsonl` from v2 on; a
comparator that does not yet compare them still passes the idioms (the changelog lists the
comparator change). Per-language differences that are semantic, not analyzer errors, are
the `lang_overrides` (codebook §8 explains each); an override replaces a top-level key of
the expected record wholesale.

File conventions of `expected.jsonl` (v1 makes them explicit): the key `idiom` holds the
idiom id and the record's own `idiom` field is stored as `idiom_field`; `record` is the
record letter; `languages` lists where the idiom is natural; a line with `record_type:
"none"` is a trap. Optional fields absent from an expected or tested record take their
defaults: `idiom` null, `nest_depth` 1, `escape_kinds` [], `uses` [], `joint` none,
`retraversal_group` null, `inner_required` and `declared` not applicable; `required_min`
and the required fields of §3 have no default (absent = disagreement). An expected record
with `kind_family: null` does not compare `kind_family`, but compares `kind` when present
(Julia I79). Labeller confidence goes in the optional `confidence` field (v1); v0 labels
used a `conf=` header at the start of `notes`. **(v2)** Expected records may carry
`site_status` (default `site`), `access_class`, a stage-level `args` object, a
`context.generic` object with `in_generic_definition: false` (asserting a non-generic site)
and `context.conditional`; defaults for absent v2 fields: `site_status` `site`,
`access_class` not applicable, `args` not compared, `conditional` false.
