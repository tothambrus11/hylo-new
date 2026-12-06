# Codebook v1: decision rules for traversal-site records

Version 1 (frozen for the pilot). Every change from v0 is listed, with its reason, in
`CHANGELOG.md`; rule ids are unchanged unless the changelog says otherwise.

Companion to `schema.md` (field definitions). Every rule has an id; records may list
the ids they applied in `rules`. The rules are written so that a labeller with only
the source file and no compiler can apply them (§6 says what to record when the type
cannot be determined), and so that an analyzer at any level can implement them.

**Δ notation.** A capability vector is written as the set of values that differ from
the **baseline** `{passes: single, direction: forward, access: sequential, size: none,
position: none, stability: none, mutation: [], element: value, order: none}`. Value
names are unique across axes, so `Δ{multi, random, exact, sorted}` is unambiguous;
`Δ{}` is the baseline. **At most one value per axis** may appear (mutation flags
excepted, which form a set): a stronger value implies the weaker ones on its axis, so
`exact` already means the source is finite and `Δ{…, exact, finite, …}` is ill-formed
(v0 wrote it in five places; `tools/gen_expected.py` now rejects it). A cell that adds
values to a row (`+finite`, `+multi, equality`) replaces the row's value on that axis by
the stronger of the two.

Contents: §1 site units and canonical forms · §2 what is not a site · §3 context ·
§4 required capability (definition, rewrites, axis rules, operation table, loop rules)
· §5 worked examples · §6 labelling without a compiler · §7 judgement-dependent cases
· §8 semantic differences between languages · §9 sources.

---

## 1. What counts as one site

**R-UNIT-1 (maximal pipeline).** Stages connected by direct data flow inside one
expression form one site: a method chain (`v.iter().filter(p).map(f).sum()`), a pipe
chain (`v | views::filter(p) | views::transform(f)`), nested calls
(`sum(map(f, filter(p, v)))`), comprehension clauses (`[f(x) for x in v if p(x)]`), a
fused broadcast expression (`y .= a .* x .+ y`), Julia `|>` chains. A stage extends the
chain when one of its inputs is the sequence produced by the previous stage.

**R-UNIT-2 (local lazy bindings).** A lazy pipeline (last stage `form: lazy`) bound to
a local variable that is not reassigned is merged with its uses in the same function.
One use: the use is appended as the terminal stage of the same site. Several uses:
one site with `consumption.mode = multi_use` and one `uses` entry per use. A
materialised intermediate (`collect`, eager `map`, `sorted()`) ends a site; a later
traversal of that local is a new site whose source is the materialised container.

**R-UNIT-3 (loops).** One site per loop statement. The loop header's pipeline is part
of the site (stages first, then `for_each`). Accesses in the body to a source *through
the loop's induction variable(s) or iterator* belong to the loop site (index reads and
writes, `*it`, `it->x`, `erase(it)`, `a[i+1]`), and appends to a sink whose appended
value is computed from the loop's elements (`out.push(f(a[i]))`: the sink is a source of
the loop site with role `sink`). An access whose subscript uses an induction variable of a
loop belongs to **that** loop's site, also when it is written after that loop has ended
(insertion sort: `a[j] = key` after the inner loop uses the inner loop's `j`, so it belongs
to the inner loop's site, and the outer loop's source is `input`). All other accesses in the
body are separate sites, anchored per schema §2.2 (`[` for a subscript, the method or
function name for a call such as `v.size()`). A **loop nest** whose induction variables appear together in one
subscript of one source (`m[i, j]`, `a[i*ncols + j]`) is one site anchored at the
outermost loop involved, with `nest_depth`; inner loops that do nothing else are
absorbed. A nested subscript `a[i][j]` (array of arrays) is two sites: the outer loop
traverses `a`, the inner loop traverses the row `a[i]` (source expression `a[i]`).

**R-UNIT-4 (closures).** Traversals inside a closure or lambda passed to a stage are
separate sites (the inner `c.iter().sum()` in `v.chunks(3).map(|c| c.iter().sum())`).
Exception: destructuring, or constant-index access to, a tuple-like element produced by
`window`, `zip`, `enumerate` or `chunk` with a literal size (`|w| w[1] - w[0]` after
`windows(2)`, `(x, y)` after `zip`) is part of the producing site, not a separate site.

**R-UNIT-5 (size queries).** A size query of a site's source is part of that site if it
occurs in the loop header or bound, in a local variable whose only use is that bound,
in the initialiser of one of the loop's induction variables (`j = a.size()` for a
converging pair, `hi = len(a)` for a binary search),
inside an index/argument expression of the site (`c[c.size()/2]`,
`std::accumulate(v.begin(), v.begin() + v.size()/2, 0)`), or in the same argument list as
the site's raw view (`f(v.data(), v.size())`). Otherwise it is its own `access` site with
`op: size` (or `is_empty`).

**R-UNIT-6 (results used later).** When a site produces a position that is later used to
access or modify the source (`v.erase(it)`, `v.insert(i, x)`, `v[i]`), the later use is
a separate `access` site. **Both sites carry the position requirement**, because each
needs it on its own: the producing site gets `Δ{multi, equality}` because its result is
retained and revisited (`R-RESULT`); the consuming site gets `Δ{multi, equality}` because it
receives a position obtained elsewhere (`R-PASS-3`, `R-POS-1`, R-OP `insert`/`erase` "at a
held position"). This is not double counting: the records are of two different sites.
A position is *held* (comes from elsewhere) when it was produced by another site or an
earlier statement; the current cursor of the loop that performs the mutation is not a held
position (`R-STAB` covers whether it survives the mutation; W9).

**R-UNIT-8 (position arithmetic inside a subscript).** A call that only computes a position
of the same source from a start position and a count, and whose result is used only as the
subscript of that source in the same expression (Julia `s[nextind(s, 0, k)]`, Swift
`s[s.index(s.startIndex, offsetBy: k)]`, C++ `*std::next(v.begin(), k)`), is part of the
access site: one `index_read` (or `index_write`) site anchored at the `[` (or the
dereferenced call's name), whose jump is decided by `R-ACC-1` on the provided access. It is
not a separate `nth` site.

**R-UNIT-7 (one record).** One site produces exactly one `site` record, however many
sources it has. Generic and macro-body sites produce one record per definition
(`R-CTX-GENERIC`, `R-CTX-MACRO`).

### Canonical forms (applied before deciding fields; the anchor stays on the spelled token)

| Rule | Pattern | Canonical form |
|---|---|---|
| R-CANON-1 | `find`/`find_if`/`position`/`firstIndex`/`findfirst`/`s.find(c)` whose result is used **only** in an absence test (`!= end`, `!= npos`, `!== nothing`, `.is_some()`, `!= nil`) | `contains` (value) or `any_all` (predicate), `consumption: scalar` |
| R-CANON-2 | erase-remove: `c.erase(remove_if(b, e, p), e)`, `c.erase(unique(b, e), e)`, `c.erase(remove(b, e, x), e)` | one site, `retain` (or `dedup`), `form: in_place`, mutation `structural` |
| R-CANON-3 | self-zip at constant offsets: `zip(a, a.dropFirst())`, `zip(v, @view v[2:end])`, `v.iter().zip(v.iter().skip(1))`, `v[2:end] .- v[1:end-1]` | `window` with `k` = offset + 1, `args.k: literal`, one source |
| R-CANON-0 | identity adaptors (`view`: `iter()`, `iter_mut()`, `into_iter()`, `copied()`, `cloned()`, `chars()`/`bytes()` (they select the element unit), `.lazy`, `views::all`, `as_const`, `fuse`, `by_ref`, `views::common`) | removed from `stages` (kept in `native`); their effect on element unit or laziness is recorded in `structure` and `form` |
| R-CANON-4 | lazy stage immediately followed by a materialising `collect` (`.map(f).collect()`, `Array(a.lazy.filter(p))`, `collect(Iterators.take(g, 10))`, `std::vector(r.begin(), r.end())` over a view), after R-CANON-0 | that stage with `form: eager`; the `collect` stage is dropped. If no other stage remains, the site is `collect` |
| R-CANON-5 | copy-then-reorder: a local initialised by a whole copy or collection of X (copy constructor, `clone()`, `to_vec()`, `collect()`, `Array(X)`, `copy(X)`) whose next use is an in-place reordering (`sort`, `reverse`, `partition`, `dedup`, `shuffle`, `rotate`) | one site: the reordering op with `form: eager` and source X; anchor on the reordering call |
| R-CANON-6 | composite library operations and element-wise operations over several sources | binary `std::transform`/`ranges::transform` (two input ranges) and a dotted broadcast or `map` over two or more non-scalar sources → `zip, map`; `inner_product` → `zip, map, fold`; binary `transform_reduce` → `zip, map, fold`; unary `transform_reduce`, Julia `mapreduce`, `sum(f, v)`, `count(f, v)` stays `count` → `map, fold`; `adjacent_difference`, Julia `diff` → `window(k=2), map`; `adjacent_find` → `window(k=2), find`; Rust `extend` → `append` |
| R-CANON-7 | slices with constant bounds | constant offset from the front (`v[1..]`, `v[2:end]`, `dropFirst(1)`, `begin()+1`) → `drop` with `k: literal`; constant offset from the back (`v[..len-1]`, `v[1:end-1]`, `dropLast()`, `end()-1`) → `drop_last` with `k: literal`; whole-range stride (`v[1:2:end]`, `stride(from:0, to:n, by:2)` indexing) → `step`; any variable bound → `slice` |
| R-CANON-8 | `a[i], a[j] = a[j], a[i]` (Julia/Swift tuple swap), `std::swap(a[i], a[j])`, `std::iter_swap` | `swap_elements` (one `access` site; anchor: the call name, or for the tuple form the first `[`) |
| R-CANON-9 | Julia `view(v, r)`, `@view v[r]`, code under `@views` | `slice`/`drop`/`step` with `form: lazy`; `v[r]` without them: `form: eager` |
| R-CANON-10 | flattening a literal list or tuple of sequences (`[a, b].joined()`, `Iterators.flatten((a, b))`, `vcat(a, b)`, `[a; b]`, `a + b` on Swift arrays) | `concat` with each listed sequence as a source |
| R-CANON-11 | skipping absent values (`skipmissing(v)`, `v.iter().flatten()` over options, `compactMap { $0 }`, `views::filter(has_value) \| views::transform(deref)`, `filter_map(\|x\| x)`) | one `filter_map` stage |
| R-CANON-13 | `filter(p)` immediately followed by `count()` / `.count` (`v.iter().filter(p).count()`, `a.filter(p).count`) | `count` with a predicate |
| R-CANON-14 | `count`, `size`, `length`, `len`, `distance` with neither a predicate nor a value argument | `size` (an `access` site) if the source's provided size is `exact`, else `count` (a traversal); when the provided size is unknown, `size` with rule tag `R-CANON-14-GUESS`. Exception by meaning, not by idiom: Julia one-argument `count(itr)` counts the elements equal to `true` (an implicit predicate), so it is always `count` with a predicate, never `size` |
| R-CANON-15 | insertion at the end (`v.insert(v.end(), b, e)`, `insert(v, lastindex(v)+1, x)`), Rust `extend`, `extend_from_slice`; flattening of a slice of slices (`vv.concat()`, `vv.join(sep)`), Julia `reduce(vcat, vv)`, `vcat(vv...)` | `append`; `flatten` (eager) |
| R-CANON-12 | last-element subscripts (`v[end]`, `v[v.len()-1]`, `a[a.count-1]`, `*(v.end()-1)`, `last(v)`, `v.back()`, `v.last()`, `a.last`) | `back`; first element (`v[0]`, `v[begin]`, `first(v)`, `front()`) → `front` |

## 2. What is not a site (exclusions)

| Rule | Excluded | Not excluded (contrast) |
|---|---|---|
| R-EXCL-1 | Keyed operations on associative containers: `m.find(k)`, `m[k]`, `m.get(&k)`, `d[k]`, `get(d, k, 0)`, `m.contains(k)`, `k in d`, `x in s::Set`, `HashMap::insert`, `Dict` `setindex!`, `erase(key)` | Traversals of maps and sets: `for (k, v) in m`, `find_if(m.begin(), m.end(), p)`, `m.iter().find(..)`, `d.first(where:)`, `findfirst(p, d)` |
| R-EXCL-2 | Operations on zero-or-one containers and effects: `Option`/`Result`/`std::optional`/Swift `Optional`/futures/tasks: `map`, `and_then`, `filter`, `transform`, `flatMap`, also `for x in opt` | `v.iter().flatten()` over a sequence of options (traverses `v`) |
| R-EXCL-3 | Whole-container copies, moves, clones, conversions between containers of the same elements without traversal at the site (`auto c = v;`, `v.clone()`, `copy(v)`), construction from literals or with a size (`vec![..]`, `zeros(n)`, `Vec::with_capacity(n)`, `std::vector<int>(n)`) | Construction from a range or iterator (`std::vector(b, e)`, `Vec::from_iter`, `collect`, `Array(seq)`, `Set(seq)`) is `collect`; copy-then-reorder is fused (`R-CANON-5`) |
| R-EXCL-4 | Heterogeneous tuples (C++ `std::tuple`/`std::apply`, Swift tuples, Rust tuples, Julia `Tuple` whose element types differ) | Julia `NTuple{N,T}` (homogeneous) is `fixed_array` |
| R-EXCL-5 | Whole-container formatting, printing, hashing, serialisation and operator comparison done by the library (`println!("{:?}", v)`, `print(a)`, `v == w`, `a < b` on containers) | `std::equal`, `elementsEqual`, `iter().eq()` (explicit `compare`) |
| R-EXCL-6 | Iteration inside library implementations (only the call is a site) | |
| R-EXCL-7 | Name collisions: user functions or methods named like sequence operations whose receiver or argument is not a sequence (`image.filter(kernel)`, a user `Map` type's `map`, `counter.count()`, tree `find(key)`) | |
| R-EXCL-8 | Loops that do not traverse a sequence: `while running`, `for i in 0..n` where `i` never indexes or positions any source (a counting loop); its body's own accesses are separate sites | `for i in 0..n { s += a[i] }` |
| R-EXCL-9 | Arithmetic operators on whole arrays without dots (Julia `a + b`, `A * x`), linear-algebra calls (`dot`, `mul!`, BLAS) in v0 | Dotted broadcasts (`a .+ b`) |
| R-EXCL-10 | Doc-comment code (Rust doctests, Julia docstrings, Swift DocC snippets) in v0 | Examples directories (`code_role: example`) |

**R-SCOPE-TEXT.** String operations are sites (`structure.class = string`), flagged
`context.text_op = true` when the operation is text-specific (search, split, trim,
case mapping, `contains(substring)`), so that analyses can include or drop them.
`std::string::find(c)` is a `find` over code units; `s.find("ab")` is `search_subseq`. The
choice is made from the **argument**: a single element (character literal, a variable of the
element type, a predicate) gives `find`; a sequence (string literal, a variable of string
type) gives `search_subseq`. Front ends must therefore report the argument's kind
(literal kind or type). A `search_subseq` has two sources: the haystack and the pattern
(also when the pattern is a literal), each with the R-OP row's requirement.

## 3. Context rules

**R-CTX-ROLE (code role).** Decide from path first, then markers; first match wins.
`test`: a path segment `test`, `tests`, `Tests`, `testing`, `spec`, `__tests__`,
`unittest(s)`; file names `*_test.*`, `*_tests.*`, `test_*.*`, `*Tests.swift`,
`*_unittest.*`; Julia `test/runtests.jl` and files it includes; Rust items under
`#[cfg(test)]` or with `#[test]`; C++ bodies of `TEST(…)`, `TEST_F(…)`,
`TEST_CASE(…)`, `BOOST_AUTO_TEST_CASE(…)`. `bench`: segments `bench`, `benches`,
`benchmark(s)`, `Benchmarks`; Rust `#[bench]`; criterion/BenchmarkTools/Google Benchmark
bodies. `example`: segments `example(s)`, `samples`, `demo(s)`, `tutorial(s)`. `build`:
`build.rs`, `CMakeLists.txt`-adjacent scripts, `Package.swift`, Julia `deps/build.jl`.
`doc`: `docs/`, `doc/` (code examples in documentation sources). Else `src`. If the
role is set by build configuration not visible in the file (Cargo `[[test]] path`,
CMake test targets), P0–P2 and labellers use the path rule and record resolution `P0`.

**R-CTX-VENDOR.** `vendored = true` if a path segment is `vendor`, `third_party`,
`third-party`, `thirdparty`, `external`, `extern`, `deps` (not Julia `deps/build.jl`),
`node_modules`, `.build/checkouts`, `Pods`, `Carthage`; or the path is a git submodule
(`.gitmodules`); or the file is byte-identical to a file of a known upstream
(F level only). Vendored sites are recorded and excluded from primary counts.

**R-CTX-GEN.** `generated = true` if within the first 20 lines a comment contains
`generated` together with `do not edit` / `DO NOT EDIT` / `automatically` /
`@generated` (any case); or the name matches `*.pb.{cc,h}`, `*_pb2.*`, `*.g.*`,
`*_generated.*`, `*.generated.swift`; or the file is under a build output directory
(`build/`, `target/`, `.build/`, `out/`, `cmake-build-*`); or a sibling `*.gyb` template
of the same stem exists (Swift).

**R-CTX-MACRO.** Tokens that come from a macro **argument** are user code at their
spelling location: record the site normally with `context.macro = argument`
(`assert(std::all_of(…))`, `assert!(v.iter().all(…))`, `@assert all(…)`, `@inbounds
for …`, `@threads for …` (also `execution: parallel`), `@views …`, `@.` (kind
`broadcast`)). Tokens that come from a macro **body** defined in the same repository
produce **one record per macro definition**, anchored at the spelling location in the
definition, `context.macro = body`, `macro_name` set, whatever the number of expansions
(it is the macro analogue of `R-CTX-GENERIC`). Bodies of macros defined outside the
repository (system headers, crates, packages) produce no record. Derive and procedural
macros: their output is generated code, not recorded.

**R-CTX-HEADER.** Sites in files reached by `#include` have `header = true`; an analyzer
that sees the header in several translation units emits the record once per anchor
(deduplicate by anchor; if the records differ only in instantiation-dependent fields,
keep the definition record and emit instantiation records).

**R-CTX-GENERIC.** A site is in a generic definition if the static type of one of its
sources depends on a type parameter: a C++ template parameter or `auto` parameter
(including generic lambdas), a Rust generic parameter or `impl Trait` argument, a Swift
generic parameter, `some P` or `any P` (`dynamic: true` for `any`/`dyn`), a Julia
argument that is untyped or annotated with an abstract or parametric type (`dynamic:
true`). Then:
1. `declared_native` = the constraint as spelled (`unconstrained` if none);
   `declared` = its mapping by schema §7 (C++ concepts; Rust traits; Swift protocols;
   Julia annotation: `AbstractVector`/`AbstractArray` → `Δ{multi, reverse_step, random,
   exact, ordered, sequenced}`, `AbstractString` → the `String` row, `AbstractDict` →
   hash_map row with order `unknown`, untyped → every axis `unknown`).
2. `provided` = `declared`.
3. `required` and `used` come from the body, exactly as for concrete code. Where a rule
   needs the provided value (`R-ACC`) and it is `unknown`, apply `R-ACC-CONV`.
4. The site is counted **once per definition**. F-level analyzers additionally emit one
   `instantiation` record per distinct tuple of concrete type arguments they see, with
   the concrete `structure` and `provided`; labellers and P0–P2 do not.
A Julia method with untyped arguments is a generic definition even if only one
concrete type ever reaches it. An **unconstrained** parameter (C++ template without a
concept, Julia untyped argument) still gets `declared` (every axis `unknown`) and
`declared_native: "unconstrained"` (v1; v0's expected records omitted `declared` there).
**Inline generic lambdas are not generic definitions**: a lambda with `auto` parameters
written as an argument of a library stage in the same expression (`views::transform([](auto
c) { … })` over `views::chunk`) is instantiated only by that stage, so its parameter's type is
the stage's element type: record the class that the stage yields (a chunk or window of a
contiguous source: `slice_view`; schema §7.1 `std::ranges::subrange`) and
`in_generic_definition: false`. A labeller who cannot tell records the class from the stage
(R-OP `chunk`/`window` yield sub-ranges of their input).

**R-SCOPE (escapes; fixed in `PLAN.md` D5).** Required capability is judged **within
the enclosing function**. `escapes = true` when a value created by the site that still
gives access to the source leaves the function: a lazy pipeline, iterator, view, slice
or position that is **returned** (`returned`), **stored** in a field, global, static,
outer variable or container (`stored`), **captured** by a closure that is itself
returned or stored (`captured`), or **passed** to a callee that is not a known library
operation (operations in the `R-OP` table and the standard libraries of the four
languages are known) (`passed_unknown`). With `escapes = true`, every `required`
vector of the site is a **lower bound**, and `consumption.mode` is `lazy_escape` (or
`position` for an escaping position). Passing the *container itself* to another
function after the site does not make the site escape: the callee's traversals are its
own sites; likewise **returning or storing the container itself** (Julia `sort!(v)` and
`push!(v, x)` return `v`; `return v`) is not an escape. Element references or pointers
collected into a new container and returned (C++ I70 `std::vector<const int*>`) are not
an escape either: they are recorded as `element: reference` (`R-ELEM`), not as escaping
positions. A lazy site that escapes has `size: none` on its sources unless a stage of the
site itself exhausts them (nothing in the site runs to the end; `R-SIZE-1`). Examples:
- `return v.iter().map(f)` — escapes (`returned`), required = what `map` itself needs.
- `let it = v.iter().filter(p); helper(it)` with `helper` a project function — escapes
  (`passed_unknown`). Same with `sum(it)`/`it.sum()` — does not escape.
- `self.view = std::views::filter(v, p)` — escapes (`stored`).
- `auto it = std::find(b, e, x); return it;` / returning an index from `position` —
  escapes (`returned`), `consumption: position`.
- `for x in &v { … } helper(&v);` — the loop does not escape.

## 4. Required capability

### 4.1 Definition

**R-REQ-0.** For each source, `required` is the weakest capability vector (per axis, in
the orders of `schema.md` §4) under which the site can be executed with

1. the same observable behaviour: the same values returned, written or passed on, in the
   same order where order is observable (`R-ORDER`), the same side effects of
   `for_each` and loop bodies in the same order; library safety checks (bounds checks,
   length/dimension-mismatch assertions) are **not** observable behaviour for this
   purpose;
2. the same **worst-case asymptotic time** in the length n of the source (and of other
   inputs), counting every element access, step, jump, comparison and element move;
3. the same **asymptotic auxiliary memory**, not counting storage for the site's own
   output (an output container may be used as workspace).

The number of element moves is *not* a separate resource: EoP Table 10.1 shows that
the rotate algorithms differ in assignments by constant factors only (n + gcd vs 3n vs
3(n − gcd)), which does not change asymptotic time. Cache behaviour is not a resource
(EoP §10.5 notes stronger concepts are not always faster; concepts do not see caches).
Time and memory are judged against the algorithm the code uses: for loops and recursion,
the code as written; for library calls, the library's documented or chosen
implementation for this source (`R-OP`). When a site's own algorithm already pays a
cost that a weaker capability would also pay (std::lower_bound on a `std::list` makes
O(n) steps), the weaker capability suffices.

The definition is made operational by two closed lists: the rewrite list (`R-RW`, used
for loops and recursion) and the operation table (`R-OP`, used for library calls). A
labeller may not invent other algorithms. **If no rule covers a site, `required` =
`used` and the rule `R-FALLBACK` is recorded** (this is itself a judgement signal for
§7).

**R-REQ-MIN.** `required_min` is the weakest vector under which the operation is
possible at all, ignoring time and memory. It is **derived from `required` by steps M1–M6
for every site**, library calls included; the `required_min` column of the R-OP table is
the result of this derivation for each row and is checked against it (v0 had a column
that disagreed with the derivation in four rows; both are now the same):
- **M1 access**: `sequential`, except `contiguous` when the site's op is `raw_view`.
- **M2 direction**: `forward`.
- **M3 size**: `exact` stays `exact` for `raw_view` (a pointer and length is handed out).
  Otherwise `finite` stays `finite`. `exact` becomes `finite` when it is *semantic* (the
  count is part of what the site computes: an `op: size` site, a size absorbed into an index
  or offset by `R-UNIT-5` such as `c[c.size()/2]`) or when the site is exhaustive (no early
  exit, not an access site, not a lazy escape, not a sink); otherwise (an *algorithmic*
  `exact`, needed only for the conventional algorithm's speed: binary search, R-PAR
  splitting of a sink, reversing a zip under early exit) it becomes `none`.
- **M4 passes**: `multi` if the site rearranges elements in place (op `sort`, `partition`,
  `rotate`, `reverse`, `shuffle`, `select`, `heap` with form `in_place`), or mutation
  includes `swap`, or position is `equality` or higher (EoP §11 p.189: forward is "the
  weakest concept that allows rearrangements", S `survey/eop.md`). Otherwise, if the site
  writes at a position other than the one most recently read (write-behind, two-cursor
  compaction, insertion-sort shifting), passes keeps its `required` value (`restartable` or
  `multi`). Otherwise `single` (a re-traversal can be replaced by a buffer).
- **M5 mutation**: for an in-place rearrangement, `assign` becomes `swap` (a rearrangement
  is possible with exchanges only); other flags unchanged.
- **M6** position, stability, element and order are unchanged.
Because M4 can raise `passes` to `multi` where `required` used `double_ended` with
`single` (in-place reverse), `required_min` is not always below `required` on every axis:
the two are alternative minimal points of the lattice (`R-DISJ`), and `required_min` is
never stronger on the axes other than passes.

**R-USED.** `used` records what the code exercises: for loops, integer indexing of a
source is `random` (the language's subscript is a jump), `p[k]`/`p + k` on iterators
`random`, `--it`/`index(before:)`/decreasing index `reverse_step`, `it < jt`/`i < j`
between positions `ordered`, `.size()`/`len` used anywhere in the site `exact`, address
taken or reference bound to an element and kept `reference`; for library calls, the
`used` column of `R-OP` (the capability the implementation uses for this provided type).

### 4.2 Permitted rewrites (`R-RW`)

When deciding `required` for loops, recursion and pattern-level library use, only these
substitutions may be assumed. Each preserves time and memory.

| Rule | Pattern in the code | May be done with |
|---|---|---|
| R-RW-1 | index increases by one from the first position to the end (or to the end of a prefix), reads/writes at the index | forward iteration (lockstep over several sources: one iterator each) |
| R-RW-2 | index increases by a compile-time constant c | forward iteration that skips c − 1 elements |
| R-RW-3 | the size is used only as a loop bound or termination test | end detection |
| R-RW-4 | the index is used as a number (printed, stored as a number, arithmetic that does not index this source) | a counter |
| R-RW-5 | index decreases by one from the last position (`for i in (0..n).rev()`, `n-1-i`, `i = n; while i > 0 { i -= 1 … }`) | reverse consumption |
| R-RW-6 | two indices converge (one increasing from the front, one decreasing from the back, loop while they have not met) | double-ended consumption |
| R-RW-7 | accesses at constant offsets from the current index (`a[i-1]`, `a[i+1]`, `a[i+2]`) | a buffer of a constant number of elements |
| R-RW-8 | an element is copied, compared or passed by reference without the reference outliving the step | element by value |
| R-RW-9 | `distance(begin, it)` / index of a position found by a forward traversal from the start | a counter |
| R-RW-10 | copy-then-reorder (sorted copy, reversed copy, partition into new containers) | single pass into the output, then in-place work in the output |
| R-RW-11 | restarting a traversal from the start instead of from a retained position, when the worst-case cost of reaching the position by stepping is at most the worst-case work the site does from it (inner loop `for j in i+1..n` over the same source; insertion-sort inner loop) | restart (no position needed; `restartable` suffices) |
| R-RW-12 | drop or ignore the last k elements, k a compile-time constant | a buffer of k elements |
| R-RW-13 | find the last match (`rfind`, `findlast`, `lastIndex(where:)`, backward search) | forward scan remembering the latest match (same worst-case time, O(1) memory) |

### 4.3 Rules per axis

**R-PASS (passes).**
1. `multi` if the site visits an element of the same source more than once within one
   traversal or from a retained interior position: window with variable k,
   `search_subseq` (haystack and pattern, backtracking).
2. **Retraversal**: all traversal sites in one function whose sources are the same
   value (same variable not reassigned in between, or an alias visible in the function)
   get the same `retraversal_group` and at least `passes: restartable` (each needs a fresh
   traversal from the start). Nested loops over the same source whose inner loop can
   restart from the start (`R-RW-11`), `cycle`, the second input of `product` and a lazy
   pipeline consumed twice (`multi_use`) also need `restartable`. Size queries,
   `is_empty` and constant-index accesses are not traversals.
3. `multi` if the site produces a position used later to revisit the source
   (`R-RESULT`), or receives one from another site.
4. `multi` if the site keeps two cursors into the same source at once, other than the
   converging pair of `R-RW-6` (read/write compaction, slow/fast, lead/trail window).
5. `multi` for an `access` site that touches two or more positions (`swap_elements`).
6. `multi` under parallel execution (`R-PAR`).

**R-DIR (direction).**
1. `reverse_only` if the site traverses from the back end without also consuming the
   same range from the front: lazy `reverse`, `back`/`last` element, `pop` from the back,
   `drop_last` with variable k, reading from the back (`R-RW-5`), `ends_with`, reversing a
   zip or enumerate.
2. `double_ended` if the site consumes one range from both ends until they meet: the
   converging pair (`R-RW-6`), in-place `reverse`, double-ended partition.
3. `reverse_step` if the site moves backward from an interior position reached by
   forward movement, by an amount not bounded by a constant (insertion-sort inner loop,
   scanning back from a found position to the start of a word), or the `R-OP` row says so.
4. Backward movement by a constant from the current position is `R-RW-7` (buffer), not a
   direction requirement.

**R-ACC (access).**
1. `random` iff the site's worst-case time on its **actual provided source** would grow
   if every jump were made by stepping. Mechanically, the site contains a jump
   (index or offset by a non-constant amount that is not the induction variable of an
   `R-RW-1`/`2`/`5`/`6` traversal: `a[k]` with variable k outside such a loop, `nth(k)`,
   `drop(k)` or `slice` with a variable start followed by a consumer that does not visit
   the skipped prefix's length in work, `step` by a non-constant stride, binary-search
   midpoints, a loop nest against storage order, `a[idx[i]]`), **and** the provided
   access is `random` or `contiguous`. If the provided access is `sequential` (Swift
   `String.index(_:offsetBy:)`, `std::next` on a list, Julia `nextind` counting), the
   site already pays the stepping cost and `required` stays `sequential`.
2. **R-ACC-CONV**: if provided access is `unknown` (unknown type, unconstrained generic),
   record `random` for a jump (the conventional reading of a subscript or offset) and
   add `R-ACC-CONV` to `rules`.
3. `contiguous` iff the site obtains a raw memory view (`data()`, `&v[0]` used as a
   pointer, `as_ptr`, `as_mut_ptr`, `withUnsafeBufferPointer`, `pointer(v)`,
   `unsafe_wrap`, `GC.@preserve` with pointer arithmetic) or passes the elements to an
   API whose parameter requires contiguous storage (pointer + length, `std::span`
   parameter of a C API, `memcpy`, SIMD loads).
4. Structural operations at an integer offset whose own cost is Θ(n) on the provided
   source (vector insert/erase in the middle) do not require `random` for locating the
   offset.

**R-SIZE (size).**
1. `finite` if the site runs to exhaustion on every path (`early_exit = none`).
2. `finite` if the site requires `reverse_only`, `double_ended`, or `reverse_step` from the end.
3. `exact` if the count is needed before the traversal reaches the end for a purpose
   other than a loop bound (`R-RW-3`): an `op: size` site; a size absorbed into an index
   or offset expression (`c[c.size()/2]`, `v[n-1-i]` combined with forward reads in the
   same loop, preallocation of an output by `len(a)` inside the site); binary search; the
   `exact` cells of `R-OP` (in-place unstable sort, shuffle, heap operations, parallel
   splitting, reversing a zip or enumerate).
4. A sink written in lockstep with an input (output iterator, `out[i] = …`, `back_inserter`)
   gets no size requirement (capacity is a precondition, not a capability). A sink that is
   itself the traversed range (`fill`, in-place `map`) follows R-SIZE-1.

**R-POS (position).**
1. `equality` if the site produces, retains, returns or receives a position that
   outlives one step: a `position` result (`R-RESULT`), a position stored in a variable
   and used after further traversal, an iterator received from another site, an
   insertion/erasure at a held position (a position produced by another site or an earlier
   statement; not the current cursor of the loop performing the mutation, `R-UNIT-6`);
   or compares two positions for equality other than with the end.
2. `ordered` if the site compares two positions of the same source by order (`<`, `min`,
   sorting positions, storing them in an ordered container) **and** the site does not
   also require `random` (random access provides distance, hence order). Comparisons of
   integer offsets returned by searches of the same string (`s.find("a") < s.find("b")`)
   count.
3. Positions passed as range delimiters equal to the whole range (`begin`, `end`,
   iterator pairs of C++ algorithms) and offset operands of the form `begin + k`,
   `std::next(begin, k)` are not position requirements (they are offsets, `R-ACC`).

**R-STAB (stability).** `stable` if the site keeps using a position obtained before a
structural mutation of the same source, and that position was not returned by the
mutation (C++ `std::list`: `l.insert(it, x)` then continue with `it`). Using the
iterator returned by `erase`/`insert`, or adjusting an integer index after the
mutation, needs `none`.

**R-MUT (mutation).** Record the flags the site performs on each source:
- `swap`: the site only exchanges elements of the source (reordering operations in
  place: in-place `sort` with a swap-based algorithm, `reverse`, `rotate`, `partition`,
  `shuffle`, heap operations, `select`, `swap_elements`, two-index swaps in loops);
- `assign`: the site writes values into existing elements (`fill`, `copy` into existing
  storage, `replace`, in-place `map`, `a[i] = …`, `*it = …`, `x = …` through a mutable
  loop variable, merges with a buffer in stable sorts);
- `append`: adds at the end only (`push`, `push_back`, `push!`, `append`, `extend`,
  `back_inserter` sink, `collect` into a target via `extend`);
- `structural`: any other insertion or erasure (`insert`, `erase`, `remove(at:)`,
  `deleteat!`, `pop`, `truncate`, `clear`, `resize`, `retain`, `splice!`).
Mutation of the elements' own fields through a reference (`v[i].x += 1`,
`for p in &mut ps { p.x += 1 }`) is `assign` (`R-RW-8` permits read-modify-write).

**R-ELEM (element).** `reference` iff the address, borrow or identity of an element
outlives the step that read it: collected (`Vec<&T>`, `std::vector<T*>`), stored,
returned (`T&`, `&T`, `T*`), compared by address. Otherwise `value`. Never `proxy` or
`transient`. **R-ELEM-2**: a `transient` provided element satisfies `value` if the site
uses each element only within the step that read it, or copies it (copyable type);
record `R-ELEM-2` in `rules` when relying on the copy.

**R-ORDER (order).** Decide each input source's `order` by the first of these steps that
applies (v1 rewrote this rule into ordered steps; the definition behind it is R-REQ-0: would
the values the site returns or writes change if the source enumerated the same elements in
another order).
- **O1 sorted**: `binary_search`, `merge` (sorted merge and sorted set algebra), and the
  recognised `binary_search` loop idiom. Preconditions of other hand-written algorithms
  (two-pointer sum on sorted input) are **not** recorded (§7, J12).
- **O2 positional element-wise output → none.** If every value the site writes goes to the
  position of the input element(s) it was computed from — `out[i] = f(a[i], b[i])` with one
  index, an in-place `map`, a binary `transform` writing back into one of its inputs, a
  dotted broadcast, a for-each over a `zip` writing through one zipped element, a parallel
  `transform` — every input of that computation is `none`, zip and broadcast partners
  included: each output position depends only on the inputs at the same position. (W14
  follows this step; v0's W14 said `sequenced`.)
- **O3 access sites → none.** `index_read`, `index_write`, `front`, `back`, `size`,
  `is_empty`, `raw_view`, `swap_elements`, `insert`, `erase`, `append` address one position
  or the whole container and carry `none`; the order of the container is not a traversal
  property (convention, §7 J22).
- **O4 sequenced** if the result's own order is observable and follows the source:
  `collect` and any eager stage whose output is the site's result (materialised into an
  order-preserving container), appending to an output in order, `scan`, in-place `reverse`
  and `rotate`, `for_each` and loop bodies (but see O6), `concat`.
- **O5 sequenced** if which elements contribute, or how they are paired, depends on their
  place in the enumeration: `find` (first match), `find_last`; selection by count or from an
  end — `take`, `drop`, `drop_last`, `step`, `slice`, `nth`, `window`, `chunk`, `group`,
  adjacent `dedup`, `take_while`, `drop_while` — even when the terminal is order-free
  (`drop(1), drop_last(1), fold(+)` sums a different multiset if the order differs; I66);
  pairing by enumeration — `zip`, `compare`, `enumerate` — when O2 does not apply (I26).
  Value-based selection (`filter`, `filter_map`) does not by itself make a site sequenced.
- **O6 order-free terminals and loop bodies → none**, when nothing in O4/O5 applies:
  - `fold` and `min_max` whose operation is commutative and associative on the element type
    and cannot reveal which element was chosen: `+`, `*`, `min`, `max`, `&`, `|`, `^`, `&&`,
    `||` on built-in integer and boolean types; set insertion; counting;
    `std::reduce`/`transform_reduce` (order unspecified by contract). Floating point, user
    closures, string concatenation, `min_by_key`/`max(by:)` with a key where equal keys can
    tie, and position results are `sequenced`. **If the accumulator's or element's type is
    not shown to be a built-in integer or boolean type** (unknown element type in a generic
    or macro body, at P0/P1, or for a labeller), record `sequenced` — for library folds and
    loops alike (v0 left library folds undecided; the engine wrote `unknown`). Types visible
    in the definition decide: C++ `int s += x` converts to `int` and is order-free; Julia
    `s = 0; s += x` with `x` of unknown type is `sequenced` (I94; codebook §8).
  - loops whose body consists only of order-insensitive updates: updates of integer/boolean
    accumulators by the operators above, counters, insertion into a hash set, a flag set to
    a constant followed by `break`, positional writes (O2), conditional erasure of the
    current element (retain-like), **and inner loops whose own body satisfies this list
    recursively** (v1: the outer loops of I56 and I109 are order-free).
  - in-place `sort`, `retain`, `partition` (unstable), `set_algebra`, `count`, `contains`,
    `any_all`. Stable sort/partition with a key or comparator: `sequenced`.
- **O7 otherwise** `sequenced` for loops; for library rows the row's own entry.
v0 rule numbers still used elsewhere map as follows: R-ORDER-1 → O4/O5, R-ORDER-2 → O6
(first item), R-ORDER-3 → O6 (second item), R-ORDER-4 → O1, R-ORDER-5 → O6 (third item).
An eager stage whose output is consumed inside the same site does not by itself add
`sequenced` (its intermediate is not observable); the downstream stages decide (`R-PROP`).

**R-RESULT (results).** A result that is a position (iterator, index, `String.Index`,
byte offset, `findfirst` result) is `consumption: position` if it is used to access,
modify or slice the same source, or is returned or stored (`R-SCOPE`); otherwise
(used only as a number or in an absence test) `scalar`. Requirements that arise from the
use of a site's result are attributed to the producing site: a `position` result adds
`Δ{multi, equality}`; comparing two results by order adds `ordered`. A position that is
compared only with the end and immediately dereferenced (`it != end ? *it : d`) is an
element result (`scalar`, no position requirement).

**R-EXIT (early exit).** `data` if the traversal can stop because of element values
(`break`/`return`/`throw` under a condition depending on elements, `?` in a loop or
`try_fold`, short-circuiting `find`/`any_all`/`contains`/`compare`/`take_while`/
`is_sorted`, **every `binary_search`** (library or idiom: it stops when the bisection,
driven by element comparisons, ends), and a sorted `merge` intersection, which stops when
whichever input the data exhausts first ends); `count` if it can stop after a number of elements not equal to the source's
length (`take(k)`, a loop bound `i < k` that is not the source's size, `zip` with a partner
known to be shorter or longer, e.g. provided `infinite`; a `slice` whose upper bound is a
variable); `data_and_count` if both; `none` otherwise (a `zip` of inputs not known to differ
in length is `none`; a constant `drop_last` is `none`, `R-RW-12`). **Access sites** (kind
`access`) always have `early_exit: none`. The early exit is a
property of the whole site; per-source finiteness follows `R-SIZE` and `R-ZIP-FIN`.

**R-ZIP-FIN (lockstep inputs).** In a lockstep traversal of several inputs (`zip`,
broadcast, binary `transform`, `inner_product`, `equal`, an index loop reading several
sources with one index), when the site runs to exhaustion: every input that is not
*provided* `infinite` gets `finite`; an input provided `infinite` gets `none`; if any
input's provided size is `unknown` it gets `finite`. Lockstep traversals with a
data-dependent early exit (`equal`, `mismatch`) give `none` to every input and record
`joint.finiteness = any`. Sorted `merge` intersection: `none` per input, `joint.finiteness
= any`; union and merge: `finite` per input.

**R-ZIP-REV.** Reversing a zip or an enumerate requires `Δ{reverse_only, exact}` of
every input (the ends must be aligned by count; Rust requires `ExactSizeIterator` for
`Zip`'s `DoubleEndedIterator`, S `survey/rust.md`; Julia throws on unequal lengths, V).

**R-PROP (propagation through pipelines).** Lazy element-wise stages (`map`, `filter`,
`filter_map`, `inspect`, `view`, `enumerate`, `take`, `take_while`, `drop`, `drop_while`,
`step` with constant stride, `concat`, `flatten`) pass downstream requirements to their
input, with these changes: `filter`/`filter_map`/`take_while`/`drop_while`/`flatten` turn a
downstream `random` into `sequential` plus `multi` on their input only if the downstream
use visits elements more than once (they cannot be indexed); `take(k)` adds an early exit;
`enumerate` adds nothing; `zip` follows `R-ZIP-FIN`/`R-ZIP-REV`. **Eager stages inside a
site** (v1, replaces v0's sentence that contradicted R-UNIT-1): one expression is one site
(R-UNIT-1), and an eager stage that is not the site's last stage materialises an
intermediate that the downstream stages consume. The materialised copy satisfies the
downstream's capability needs (indexing, reversal, multiple passes), so those are **not**
propagated to the eager stage's input; only the downstream's order dependence (`R-ORDER`)
is, because the copy keeps the source order. The eager stage itself contributes `finite`
(it materialises everything) and its own row's requirements. Example: Julia
`sum(v[1:2:end])` = `step` (eager), `fold`: `v` gets `Δ{finite, sequenced}` (step selects by
count, O5), the same as C++ `fold_left(v | views::stride(2))`.

**R-DISJ (incomparable alternatives).** When two incomparable vectors both meet
`R-REQ-0` (drop the last k: `exact` size or `reverse_only`; in-place partition:
`multi` forward or `single` + `double_ended`), record the one with fewer axes above
baseline; on a tie, the one that is lower on `direction`. The `R-OP` table already
applies this rule; its choices are marked "(R-DISJ)".

**R-PAR (parallel execution).** **Every source** of a parallel site, sinks included (each
worker must jump to its part of the output as well as of the input) (C++ execution
policies other than `seq`, `Threads.@threads`, rayon `par_iter`,
`DispatchQueue.concurrentPerform`) gets `Δ{multi, random, exact}` in addition to what the
operation needs (v0 said "inputs"; the expected records already applied it to sinks): worst-case
parallel time (span) is taken as the time resource, and splitting into balanced parts in
O(1) needs offset and size. (Judgement, §7 J10: C++ parallel algorithms accept forward
iterators; EoP `reduce_balanced` is single pass.)

### 4.4 Operation table (`R-OP`)

Required vector for the principal input (Δ notation, one value per axis; `+finite` = add
`finite` when the operation is exhaustive under `R-SIZE`). The `required_min` column is the
result of `R-REQ-MIN` (M1–M6) applied to the `required` column; "same" means identical.
Order entries are those of `R-ORDER` (O1–O7). "EoP" cites the algorithm-to-weakest-concept
table in `survey/eop.md` (S; page numbers of the EoP authors' edition). `used` is what
the named implementations use on a vector/array input.

| op (form) | required | required_min | used (array input) | Notes / source |
|---|---|---|---|---|
| `for_each` (terminal) | `Δ{finite, sequenced}` | same | sequential | EoP visit: `Iterator` |
| `fold` | `Δ{finite}` + `sequenced` unless R-ORDER-2 | same | sequential | EoP reduce: `Iterator`; balanced reduction is also single pass (`reduce_balanced`) |
| `count`, `contains`, `any_all` | `Δ{finite}` for count; `Δ{}` for contains/any_all (early exit) | same | sequential | EoP linear search/count |
| `find` (element result) | `Δ{sequenced}` | same | sequential | EoP `find_if` |
| `find` (position result, `R-RESULT`) | `Δ{multi, equality, sequenced}` | same | sequential | |
| `find_last` | `Δ{finite, sequenced}` (R-RW-13); position result: `+multi, equality` | same | C++ `find_end`/reverse iterators, Rust `rposition`: double_ended | EoP backward search is `BidirectionalIterator`, but its worst case equals the forward scan |
| `min_max` | `Δ{finite}` + `sequenced` per R-ORDER-2 | same | sequential | |
| `compare` | each input `Δ{sequenced}`; `ends_with`: each `Δ{reverse_only, finite, sequenced}` | `Δ{sequenced}`; `ends_with`: `Δ{finite, sequenced}` | sequential | EoP pairwise compare: `Iterator` |
| `search_subseq` | haystack and pattern `Δ{multi, sequenced}` | `Δ{sequenced}` (buffer) | C++ `std::search`: forward; Rust `str::find`: two-way (random on bytes) | judgement J8 |
| `is_sorted` | `Δ{sequenced}` | same | sequential | EoP adjacent compare copies the previous value: `Iterator` |
| `nth`, `index_read`, `index_write` (variable k) | `random` iff provided random (R-ACC), else `Δ{}`; write adds `assign`; an absorbed size (`c[c.size()/2]`) adds `exact` | `Δ{}`; absorbed size: `Δ{finite}` (semantic `exact`, M3) | random | order `none` (O3) |
| `index_read`, `front` (constant k) | `Δ{}` | same | random | |
| `back` | `Δ{reverse_only, finite}` (R-DISJ over `exact`+`random`) | `Δ{finite}` | random | |
| `slice` (variable bounds) | `random` iff provided random (R-ACC), else `Δ{}`; `sequenced` (O5); followed by the consumer's needs; `early_exit: count` when the upper bound is variable | `Δ{sequenced}` | random | |
| `size` | `Δ{exact}` | `Δ{finite}` | exact | |
| `is_empty` | `Δ{}` | same | | |
| `raw_view` | `Δ{contiguous, exact, reference}` | same | contiguous | |
| `map`, `filter`, `filter_map`, `inspect`, `view`, `enumerate`, `take`, `take_while`, `drop` (constant), `drop_while`, `intersperse`, `split` (lazy) | `Δ{}` + propagation (R-PROP) | same | sequential | |
| any of the above with `form: eager` | `+finite` only if exhaustive (an eager `take(k)` over an infinite source stays `size: none`, I30); `+sequenced` if the eager output is the site's result and is order-preserving (O4; into hash containers: no `sequenced`); an eager intermediate consumed inside the site follows `R-PROP` | same | sequential | |
| `map` (`in_place`) | `Δ{finite, assign}` | `Δ{finite, assign}` | sequential | |
| `drop` (variable k), `step` (variable stride) | R-ACC | `Δ{}` | random | |
| `drop_last` (constant k) | `Δ{}` (R-RW-12) | same | Rust/Swift/Julia slicing: random | |
| `drop_last` (variable k) | `Δ{reverse_only, finite}` (R-DISJ) | `Δ{finite}` | | |
| `step` (constant) | `Δ{sequenced}` (O5) | same | random on arrays | |
| `chunk`, `group` | `Δ{sequenced}` if each chunk/group is consumed once, in order, element by element or materialised; `Δ{multi, sequenced}` if a chunk is retained, measured, indexed or traversed twice | `Δ{sequenced}` | Rust `chunks`, Julia `Iterators.partition`: random (slices/views) | judgement J5 |
| `window` | constant k: `Δ{sequenced}` (R-RW-7); variable k: `Δ{multi, sequenced}`; window passed on as a slice: `+contiguous` | `Δ{sequenced}` | Rust `windows`: contiguous | EoP adjacent compare (no copy) is forward |
| `flatten`, `flat_map` | outer `Δ{}` + propagation; `inner_required` `Δ{}` (+`finite` if exhaustive) | same | | |
| `scan` | `Δ{sequenced}` | same | sequential | |
| `zip` | per input: R-ZIP-FIN, R-ZIP-REV | | | |
| `concat` | each input `Δ{}`; exhaustive: each `finite` | same | | |
| `cycle` | `Δ{restartable}` (buffering would add O(n) memory) | `Δ{}` | | Rust `Cycle` requires `Clone`; Julia `cycle` relies on multipass (S) |
| `product` | first input `Δ{}`, second `Δ{restartable}` | `Δ{}` | | |
| `dedup` adjacent (`lazy`/`eager`) | `Δ{sequenced}` | same | | |
| `dedup` adjacent (`in_place`, incl. R-CANON-2) | `Δ{finite, structural, sequenced}` | same | Rust `Vec::dedup`, C++ `unique`+`erase`: `Δ{multi, assign, structural}` (read/write cursors then truncate) | neutral algorithm on a list: walk and erase |
| `dedup` hashed (`args.hashed`) | `Δ{finite, sequenced}` (keeps first occurrences) | same | | Julia `unique`/`unique!` are hashed (V) |
| `retain` (`in_place`) | `Δ{finite, structural}` | same | Rust `retain`, C++ `remove_if`+`erase`: `Δ{multi, assign, structural}` | |
| `collect` | `Δ{finite, sequenced}` (into hash container: `Δ{finite}`) | same | | |
| `append` (sink side) | sink `Δ{append}`; input `Δ{finite, sequenced}` | same | | |
| `insert`, `erase` | `Δ{structural}`; at a held position: `+multi, equality`; at the back (`pop`): `+reverse_only` | same | | R-ACC-4 |
| `fill`, `replace` | `Δ{finite, assign}` | same | | |
| `copy` | input `Δ{finite, sequenced}`; sink `Δ{assign}` | same | | EoP copy forward: `Iterator` in, `Iterator` out |
| `swap_elements` | `Δ{multi, swap}` + R-ACC for the indices | `Δ{multi, swap}` | random | |
| `reverse` (`in_place`) | `Δ{double_ended, finite, swap, sequenced}` | `Δ{multi, finite, swap, sequenced}` | C++ `std::reverse`, Swift `reverse()`: reverse_step; Rust slice `reverse`, Julia `reverse!`: random | EoP: indexed or bidirectional O(n), O(1) (p.172-173); forward + buffer O(n) memory (p.173-174); forward divide-and-conquer O(n log n) (p.174-175). Double-ended consumption of mutable elements also suffices (Rust `partition_in_place` precedent, S `survey/rust.md` surprise 2) |
| `reverse` (`lazy`) | `Δ{reverse_only, finite, sequenced}` | `Δ{finite, sequenced}` (buffer) | reverse_step (C++), double_ended (Rust), reverse_only (Julia) | |
| `reverse` (`eager`) | `Δ{finite, sequenced}` (R-RW-10) | same | | |
| `rotate` (`in_place`) | `Δ{multi, finite, swap, sequenced}` | same | C++ `std::rotate` dispatches on category (forward/bidirectional/random); Rust `rotate_left`, Julia `circshift!`: random | EoP rotate forward 3(n − gcd) assignments, O(n), O(1) (p.177-186, Table 10.1) |
| `partition` (`in_place`, unstable) | `Δ{multi, finite, swap}` (R-DISJ over `double_ended`) | same | C++ `std::partition`: bidirectional when available; Swift `partition(by:)`: bidirectional | EoP `partition_semistable` forward (p.190-191); `partition_bidirectional` fewer assignments (p.191-192) |
| `partition` (`in_place`, stable) | `Δ{multi, finite, assign, sequenced}` | `Δ{multi, finite, swap, sequenced}` (M5) | C++ `stable_partition` (buffer) | EoP `partition_stable_with_buffer` forward + buffer (p.193-195) |
| `partition` (`eager`, two outputs) | `Δ{finite, sequenced}` | same | | EoP `partition_copy`: `Iterator` |
| `sort` (`in_place`), implementation with O(log n) or O(1) auxiliary memory (C++ `std::sort`, Rust `sort_unstable*`, `select_nth_unstable`) | `Δ{multi, reverse_step, random, exact, swap}` | `Δ{multi, finite, swap}` | random | judgement J7: EoP has no forward-iterator unstable sort with these bounds; the conventional introsort is assumed |
| `sort` (`in_place`), implementation with an O(n) buffer (C++ `stable_sort`, `list::sort` (relinks: `structural`), Rust `sort*` (stable), Swift `sort()` (stable; uses a buffer, V `Sort.swift`), Julia `sort!` default (stable `DEFAULT_STABLE`, scratch space, V `base/sort.jl:1563`)) | `Δ{multi, finite, assign}` + `sequenced` if `key`/comparator given | `Δ{multi, finite, swap}` + `sequenced` if `key`/comparator given (M5, M6) | random (contiguous for Rust/Swift) | EoP `sort_n_with_buffer`: forward + buffer, "the weakest concept that allows rearrangements" (§11 p.189, p.199-205) |
| `sort` (`eager`: `sorted()`, Julia `sort(v)`, itertools `sorted`, R-CANON-5) | `Δ{finite}` + `sequenced` if stable with key | same | | R-RW-10 |
| `select` (`eager`: top-k into new storage) | `Δ{finite}` | same | | |
| `shuffle`, `heap` | `Δ{multi, random, exact, swap}` | `Δ{multi, finite, swap}` | random | |
| `binary_search` | `Δ{multi, random, exact, sorted}` if provided random, else `Δ{sorted}` (a forward scan matches the O(n) steps; plus `multi, equality` for a position result); direction `forward`; `early_exit: data` | `Δ{sorted}` (algorithmic `exact`, M3); position result: `Δ{multi, equality, sorted}` | random | EoP bisection is `ForwardIterator` with O(log n) predicate calls and up to n successors (p.104-107); O(log n) time needs `IndexedIterator` = `random` + `forward` (p.107) |
| `merge` | each input `Δ{sorted}`; union/merge exhaustive: `+finite`; intersection: R-ZIP-FIN | same | sequential | EoP merge copy: `Iterator` |
| `set_algebra` | each input `Δ{finite}` | same | | |

Library-specific `used` values not listed are `unknown` at levels below F.

### 4.5 Loop rules (`R-LOOP`)

Apply to `index_loop`, `cursor_loop` and `foreach_loop` sites, per source.

**R-LOOP-1 (classify every use of the induction variable or cursor).** Each use is one
of: (a) a position into a source (`a[i]`, `a[i+1]`, `*it`, `it->m`, `v.erase(it)`,
`a[i*n + j]`); (b) a number (`R-RW-4`); (c) a comparison with another position
(`i < j`, `it == jt`); (d) passed out of the loop (stored, returned). Uses of kind (a)
decide access and direction; (c) decides position (`R-POS`) unless covered by
`R-RW-3`/`R-RW-6`; (d) decides position and escapes.

**R-LOOP-2 (shape of the index sequence).** Decide `access_pattern` and the rewrite:
- `i` from the first position upward by 1, or by a compile-time constant → `R-RW-1`/`2`:
  `Δ{}` (+`finite` if it runs to the end).
- downward by 1 from the last position → `R-RW-5`: `Δ{reverse_only, finite}`.
- converging pair → `R-RW-6`: `Δ{double_ended, finite}`, `passes: single`.
- loop-invariant non-constant step, data-dependent step, halving, `a[idx[i]]` → a jump:
  `R-ACC-1`.
- upward start at a non-first position `s` (`for i in s..n`): the skip of `s` elements
  costs at most the site's work only if `s` is a constant or if `R-RW-11` applies;
  otherwise it is a jump (`R-ACC-1`), as in Clippy's `.skip(start)` suggestion
  (`needless_range_loop.rs:86-93`).
- loop nest jointly indexing one source: storage order (`m[i, j]` with `i` innermost in
  Julia column-major; `a[i*ncols + j]` with `j` innermost; C++/Rust/Swift row-major) →
  `Δ{}` + `finite`; against storage order → a jump of a non-constant stride: `R-ACC-1`,
  plus `restartable` (the outer loop restarts the traversal).

**R-LOOP-3 (constant-offset neighbours).** Accesses `a[i ± c]` with constant c are
`R-RW-7` (buffer), not jumps; record `window` semantics in `access_pattern` only.

**R-LOOP-4 (bounds).** A bound equal to the source's size (`i < v.size()`, `0..v.len()`,
`1:length(v)`, `eachindex(v)`, `a.indices`, `axes(A, d)`) is `R-RW-3`. **A bound derived from
the source's size** — an expression that contains a size query of the source, directly or
through a local variable assigned from such an expression (`rows = a.size() / cols`,
`n - 1`, `length(v) ÷ 2`) — is also `R-RW-3` when the loop (or loop nest) visits positions
up to the end of the source (v1; resolves R-LOOP-2 against R-LOOP-4 for I57/I58:
`early_exit: none`, `finite`); when it visits only part (`for i in 0..len/2` reading
`a[i]`), it is a prefix (`early_exit: count`). Any other bound expression makes the
traversal a prefix (`early_exit: count` unless the bound is the size of another lockstep
source). A loop over a reversed index range (`reverse(eachindex(a))`, `a.indices.reversed()`,
`(0..n).rev()`) is the shape of the index sequence (`R-RW-5`), not a `reverse` stage. A bound re-evaluated each iteration while the body changes
the source's size makes the site traverse a changing sequence: record the body's
mutation (`append`/`structural`) and decide passes from the remaining rules.

**R-LOOP-5 (mutation of the traversed source in the body).** `append` through the source
while traversing by index: `Δ{append}` (indices remain meaningful); erase/insert using
the returned iterator or an adjusted index: `Δ{structural}`, stability `none`; erase/insert
keeping an older iterator: stability `stable` (`R-STAB`).

**R-LOOP-6 (several sources, one index).** Each source indexed by the same unit-step
index is a lockstep input (`R-RW-1`, `R-ZIP-FIN`).

**R-IDIOM (loop idiom).** Set `idiom` only when the loop matches one of these
signatures exactly; else `null`: `fold` (one accumulator updated with each element by a
binary operation, nothing else), `count` (a counter incremented by a constant, under a
condition or unconditionally, and nothing else in the body except advancing the cursor;
v1: v0 said "under a condition", which contradicted I65),
`find` (early exit that returns or stores the element or position), `any_all` (a boolean
set to a constant then `break`/`return`), `min_max` (compare-and-replace of a scalar),
`map` (`out[i] = f(a[i])` or `push(out, f(x))` for every element), `filter`
(conditional push), `reverse` (converging swap), `compare` (lockstep or converging
comparison with early `false`), `binary_search` (`lo`, `hi`, `mid = lo + (hi-lo)/2` or
`(lo+hi)/2`, one of `lo`/`hi` set to `mid`±1 each iteration), `fill` (assign one value to
every element). The idiom does not change `required`, except `binary_search`, which
takes the `R-OP` row (including `sorted`). **Recursion sites** use the same list read on
the recursive structure: `fold` when the function combines the head (or a constant number
of end elements) with the recursive result on the rest by a binary operation (`s[0] +
f(&s[1..])`); `null` for split recursion (`max(f(l), f(r))`) and anything else. A recursion
site has one stage, `for_each` with form `terminal`.

**R-REC (structural recursion).** A function with a sequence parameter `s` that calls
itself with an argument derived from `s` is one site (kind `recursion`, anchored at the
first recursive call); the base-case emptiness or size test and reads of the head or of
a constant index belong to it. Derivation by dropping a constant number of elements from the
front (`&s[1..]`, `s.subspan(1)`, `s.dropFirst()`, `@view s[2:end]`, `s[2:end]`) is a
forward traversal (`Δ{}` + `finite` if the base case is emptiness); from the back
`Δ{reverse_only, finite}`; splitting at a computed midpoint is a jump (`R-ACC-1`)
with `multi` when both halves are recursed into. Copying slices (`s[2:end]` in Julia)
makes the site slower (O(n²)) but does not raise `required`. Recursion over user-defined
trees or graphs is not a site in v0.

**R-LINT (refactoring-lint preconditions as cases).** Two existing lints decide, with
type information, when an index loop can become a for-each loop; their preconditions and
documented failure modes are adopted as codebook cases, and the analyzer teams will run
them as baseline proxies. Sources: clang-tidy `modernize-loop-convert` documentation and
implementation at tag `llvmorg-18.1.8` (`clang-tools-extra/docs/clang-tidy/checks/modernize/loop-convert.rst`,
`clang-tidy/modernize/LoopConvertCheck.cpp`, V); Clippy `needless_range_loop` at
rust-clippy commit `8dd53dacaae4d6482dac90e01f045fe6f735a14c`
(`clippy_lints/src/loops/needless_range_loop.rs`, V).

| Case | Lint behaviour (V) | Codebook decision |
|---|---|---|
| L1 one container indexed only by the bare index | both convert (Clippy: exactly one container in `indexed_directly`) | `R-RW-1`: `Δ{}` (+`finite`) |
| L2 several containers indexed by one index | Clippy does not lint (requires exactly one indexed container, lines 56-61) | `R-LOOP-6`: lockstep, each `Δ{}`; not a reason for `random` |
| L3 index used for more than element access | Clippy: `nonindex`, suggests `enumerate()` (lines 155-170); clang-tidy: not convertible | `R-RW-4` (counter) if the extra uses are numeric; `R-LOOP-1(c)`/(d) otherwise |
| L4 index expression is not the bare variable (`a[i+1]`, `a[i][i]`) | Clippy: `indexed_indirectly`/`nonindex`, no lint (lines 260-300) | `R-LOOP-3` (constant offset → buffer); other expressions → jump (`R-ACC-1`) |
| L5 container used in the body other than through the index (`v.len()`, `v.push(..)`, passed to a function) | Clippy: `referenced`, no lint (lines 80-84); clang-tidy: lowers confidence to `risky` | record the other use as its own site or as body mutation (`R-LOOP-5`); the loop's requirement is unchanged unless the use mutates the source |
| L6 container mutated in the body while `size()`/`end()` is re-evaluated | clang-tidy documents a wrong `risky` conversion (end evaluated once) | `R-LOOP-4`/`R-LOOP-5` |
| L7 container accessed through an alias (pointer or reference) in the body | clang-tidy cannot see it and converts at `safe` (documented limitation) | treat accesses through any expression the file shows to alias the source as accesses to the source; if aliasing cannot be established from the file, record what is visible and add `R-LINT-ALIAS-UNSEEN` (§7, J14) |
| L8 range starts at `s ≠ 0` or ends before the size | Clippy suggests `.skip(s)`/`.take(e)` (lines 86-130) | `R-LOOP-2` (start) and `R-LOOP-4` (prefix, `early_exit: count`) |
| L9 container declared inside the loop | Clippy does not lint (lines 63-70) | not a traversal by this loop |
| L10 reverse iterator loop `rbegin..rend` | clang-tidy converts to `reverse_view` | `R-RW-5`: `Δ{reverse_only, finite}` |
| L11 loop over a mutable range bound | Clippy `mut_range_bound` | `R-LOOP-4` |

**Taxonomy check against Åkerblom and Castegren 2024.** Their index-sequence categories
(linear increasing, repeated-step increasing, linear decreasing, constant index,
unidentified; `prior-work/bibliography.md` [Ake24], S) map onto `access_pattern`
(`schema.md` §3.4): linear increasing = `inc_unit`; repeated-step increasing =
`inc_const`/`inc_var`, or `nested_cross_order` when it comes from a loop nest; linear
decreasing = `dec_unit`; constant = `constant`; their unidentified residue is split
into `converging`, `two_cursor_forward`, `halving`, `inc_data`, `random`. Our records
can therefore reproduce their shares for array index loops; theirs cannot reproduce our
`required`, which they do not attempt.

### 4.6 Provided capability (`R-PROV`)

1. `provided` comes from the native type through `schema.md` §7: the type's row if the
   type is listed, else the protocol/trait/concept rows for what the type is declared to
   implement, else `unknown`. Record `provided_basis` per axis (`schema.md` §4.3).
2. **R-PROV-2 (passes where the language is silent).** Rust iterators and Julia
   iterables: decide `passes` by structure class: containers, slices, ranges, and lazy
   adaptors over them are `multi` (basis `assumption`); generators (`from_fn`,
   `Channel`, `Stateful`), I/O and user types holding a stream are
   `single`; user types otherwise `unknown`. Exception: a `Clone` of a Rust pipeline over
   elements with interior mutability (`Cell`, `RefCell`) can observe different elements
   (`survey/verification.md` R2): record `multi` with `provided_basis.passes = assumption`
   and add `R-PROV-2-INTERIOR` to `rules`. Swift `Sequence` types that are not
   `Collection`s are `single` unless the per-type table (schema §7.3) says `restartable`.
3. **R-PROV-3 (element in Swift and Julia).** Always `value`.
4. **R-PROV-JULIA.** Method-table resolution plus the per-type table (`schema.md` §7.4);
   traits only where the table is silent and never for passes.
5. An iterator object obtained from a container (`v.iter()`, `v.begin()`, `makeIterator()`,
   `iterate(v)`) in the same function is described by the container: the source is the
   container. Only when a site's source is an iterator received from outside the function
   (a parameter, a field) use the iterator's own row (Rust `slice::Iter`: `Clone`,
   `DoubleEnded`, `ExactSize`).

## 5. Worked examples

Each example gives code (pseudo-syntax or one language), the decisive rules, and the
record fields that matter. Required vectors are per source.

**W1 Index loop, forward read.** `for (size_t i = 0; i < a.size(); ++i) s += a[i];`
(int). Kind `index_loop`; `R-RW-1`, `R-RW-3`; body `s += a[i]` integer → R-ORDER-3 `none`.
`required = Δ{finite}`; `used = Δ{random, exact}`; `required_min = Δ{finite}`; idiom
`fold`; access_pattern `inc_unit`. The gap (provided contiguous, required sequential) is
the PLAN D1 case.

**W2 Stride.** `for i in (0..n).step_by(3) { s += a[i] }` → `R-RW-2`: `Δ{finite}`,
`inc_const`. With `step_by(k)` and `k` a parameter: a jump with non-constant stride →
`Δ{random, finite}` (provided random), `inc_var`.

**W3 Backward.** `for i in (0..n).rev() { out.push(a[i]) }` → `R-RW-5`:
`Δ{reverse_only, finite, sequenced}` for `a`; sink `out` `Δ{append}`.

**W4 Two indices converging.** palindrome: `i=0; j=n-1; while i<j { if a[i]!=a[j]
return false; i++; j-- }` → `R-RW-6`; early exit `data`; `Δ{double_ended, finite,
sequenced}`; `passes: single`; idiom `compare`; `converging`. Returning `(i, j)`
instead would add `R-RESULT` (`position`, `multi`, `equality`) and, for `j` as an index
from the front, `exact` (`R-SIZE-3`).

**W5 Hand-written binary search.** `lo=0; hi=n; while lo<hi { mid=lo+(hi-lo)/2; if
a[mid]<x lo=mid+1 else hi=mid } return lo<n && a[lo]==x` → idiom `binary_search`,
`R-OP` row: `Δ{multi, random, exact, sorted}`; `lo < hi` is covered by `random`
(R-POS-2). Returning `lo` as an index used by the caller would add `escapes`,
`position`, `equality`.

**W6 Two pointers, same direction (compaction).** `w=0; for r in 0..n { if a[r]!=0 {
a[w]=a[r]; w+=1 } } return w` → two cursors (`R-PASS-4`), write behind read:
`Δ{multi, finite, assign, sequenced}`; `required_min` also `multi` (R-REQ-MIN b);
`two_cursor_forward`.

**W7 Matrix, nested loops.** Julia `for j in 1:n, i in 1:m; s += A[i,j]; end` (storage
order) → one site (`R-UNIT-3`), `nest_depth 2`, `Δ{finite}`, `nested_storage_order`.
`for i in 1:m, j in 1:n` (row sweep of a column-major matrix) → stride m between
consecutive accesses: `Δ{restartable, random, finite}`, `nested_cross_order`. C++
`vector<vector<double>> m; for i… for j… s += m[i][j]` → two sites: outer over `m`
`Δ{finite}`, inner over `m[i]` `Δ{finite}`.

**W8 Erase while traversing.** `for (auto it = v.begin(); it != v.end();) { if (p(*it))
it = v.erase(it); else ++it; }` → cursor loop, `R-LOOP-5`: `Δ{finite, structural}`,
stability `none`, order `none` (like `retain`). The Rust equivalent with an index `while
i < v.len() { if p(&v[i]) { v.remove(i); } else { i += 1; } }` gets the same record.

**W9 Insert while traversing a list with a kept iterator.** `for (auto it = l.begin();
it != l.end(); ++it) if (p(*it)) l.insert(it, *it);` → `R-STAB`: `Δ{finite, stable,
structural, sequenced}`. Index version with `i += 2` after `insert(i, x)` → stability
`none`.

**W10 Traverses twice.** `double m = 0; for (x : v) m += x; m /= n; double s = 0; for
(x : v) s += (x-m)*(x-m);` → two loop sites, same `retraversal_group`, each
`Δ{restartable, finite, sequenced}` (floating point, R-ORDER-2). `n = v.size()` used in
arithmetic → separate `size` site `Δ{exact}` (`R-UNIT-5`).

**W11 Sort and sorted copy.** `std::sort(v.begin(), v.end())` → `Δ{multi, reverse_step,
random, exact, swap}`, `required_min` `Δ{multi, finite, swap}`. Rust `v.sort()` (stable,
buffer) on integers → `Δ{multi, finite, assign}`, `required_min` `Δ{multi, finite, swap}`
(M5). `let mut w = v.clone(); w.sort_unstable();` → R-CANON-5: one site,
`sort` eager, source `v`: `Δ{finite}`. Swift `a.sorted()` and Julia `sort(v)` → same.

**W12 Reverse.** In place → `Δ{double_ended, finite, swap, sequenced}` (`required_min`
`Δ{multi, finite, swap, sequenced}`); lazy view iterated → `Δ{reverse_only, finite,
sequenced}`; reversed copy → `Δ{finite, sequenced}`.

**W13 Swap versus assignment.** `rotate`, `partition`, `reverse`, `shuffle` → `swap`;
`fill`, `replace`, in-place `map`, stable sort (merging with a buffer), compaction → `assign`.
Proxy-element sources (C++ `views::zip` of two vectors, `vector<bool>`) provide both
flags in C++ although EoP's `Mutable` (a true reference) excludes them (`survey/eop.md`
surprise 6, S); a Swift `String` provides neither (it is not a `MutableCollection`).

**W14 Length before or after the traversal.** `n = len(a); for i in 0..n { s += a[i] }`
→ `R-UNIT-5`: the size is a loop bound, absorbed, no `exact`. `s = sum(a); avg = s /
len(a)` → two sites: `fold` `Δ{finite}`, and `size` `Δ{exact}`. `out = zeros(len(a));
for i in eachindex(a) out[i] = f(a[i]) end` → `size` site `Δ{exact}` (`required_min`
`Δ{finite}`) plus the loop site (`a`: `Δ{finite}` — positional write, R-ORDER O2; v0 wrote
`sequenced` here, contradicting its own rules; `out` sink `Δ{assign}`).

**W15 Zip with different capabilities.** `v.iter().zip(1..).collect()` → `zip` +
`collect` (R-CANON-4 makes zip eager): `v` `Δ{finite, sequenced}`, `1..` (provided
infinite) `Δ{sequenced}` (R-ZIP-FIN). `a.iter().zip(b).rev()` → R-ZIP-REV: both
`Δ{reverse_only, exact, sequenced}`.

**W16 Lazy pipeline indexed or iterated twice.** `auto t = v | views::transform(f);
return t[k];` → R-UNIT-2 (one use), stages `map, index_read`, `Δ{random}` (provided
random). `let f = a.lazy.filter(p); let c = f.count; let s = f.reduce(0, +)` → one site,
`multi_use`, uses `count`, `fold`: `Δ{restartable, finite}`.

**W17 Generic definition.** `template <std::ranges::random_access_range R> int gsum(R&& r)
{ int s = 0; for (int x : r) s += x; return s; }` → `in_generic_definition`,
`declared = Δ{multi, reverse_step, random, exact, ordered}` (+element per reference type),
`provided = declared`, `required = Δ{finite}`. A call `gsum(vec)` yields an instantiation
record (F only) with `contiguous_growable`.

**W18 Unknown source type.** Julia `function f(xs) sort!(xs) end` never called in the
repository → generic (untyped), `declared`/`provided` all `unknown`; `sort!` default is
stable with scratch: `Δ{multi, finite, assign}` (the R-OP row does not depend on the
type); resolution `P1` for `op`, `unknown` for `structure`. C++ `template <class T> void
f(T& xs) { std::sort(xs.begin(), xs.end()); }` uninstantiated → same, with the
`std::sort` row.

**W19 Name collisions.** `opt.map(f)` (Option), `m.find(k)` (map lookup), `map(f, (1,
2.0, "a"))` (heterogeneous tuple), `image.filter(k)` → no record (R-EXCL-2, 1, 4, 7).
`s.find('x') != npos` → `contains` over a string, `text_op` (R-CANON-1). `map(f, (1, 2,
3))` (Julia `NTuple`) → `map` eager over `fixed_array`.

**W20 Escape.** `fn evens(v: &[i32]) -> impl Iterator<Item=&i32> + '_ { v.iter().filter(|x| *x % 2 == 0) }`
→ `escapes: true`, `returned`, `consumption: lazy_escape`, `required = Δ{}` (lower bound).

## 6. Labelling without a compiler

A labeller reads only the file (and may open other files of the same repository by
name, but runs nothing). Labeller records use `analyzer.level: L`; their `resolution`
values are `L` or `unknown` only. Rules:

| Field | Record when the type or definition cannot be determined from what was read |
|---|---|
| anchor, kind, kind_family | always determinable (syntax) |
| stages[].op | from the name and call shape; if the receiver is not shown to be a sequence (declared, constructed, iterated or indexed in the file), the candidate is **not a site** (R-EXCL-7). This rule is for labellers only: analyzers at P0/P1 (which never see types) keep a candidate unless a collision is *confirmed* by their facts (a known non-sequence or associative receiver, scalar arguments to `min`/`max`); the precision cost is measured, not avoided |
| sources[].structure.class | from a visible declaration, constructor, literal or library return type (P2 table); else `unknown` |
| provided, provided_basis | from the class via `schema.md` §7; if the class is `unknown`, every axis `unknown` |
| provided_traits | from the per-type tables when the type is known; otherwise omit the field |
| required | decidable from the code in almost all cases; for `R-ACC-1` jumps on an unknown source apply `R-ACC-CONV`; for `sort` in place use the language's default library row; for an unknown callee receiving the sequence set `escapes` |
| used | from the code (loops); from `R-OP` (library calls); else `unknown` |
| required_min | derived from `required` by `R-REQ-MIN` |
| consumption, early_exit, mutation, escapes | from the code; a callee defined in another unread file counts as unknown (`passed_unknown`) |
| idiom | from the code |
| context.code_role, vendored, generated | from the path and the first 20 lines |
| context.macro | `argument` when a visible macro invocation wraps the site; `body` only if the macro definition is in the file |
| context.generic | from the enclosing declaration |
| retraversal_group | from the enclosing function |
| resolution | `L` for everything determined, `unknown` for unknown values |

**Fields expected to be undeterminable without a build** (they set the ceiling for P0–P2
and labellers, and their unknown share is a reported result): `structure` and `provided`
for sources typed by inference across files (C++ `auto` from another translation unit,
Rust method-chain types from external crates, Swift type inference across modules),
for untyped Julia arguments and for template/generic parameters; `used` for library
calls whose implementation dispatches on type; whether a call named like a sequence
operation targets the standard operation or a user overload/extension defined elsewhere;
macro bodies defined in other files; `instantiation` records; header deduplication
(which files are included where); `code_role` set by build configuration; `vendored` for
copies outside conventional directories; and the `random`-versus-`sequential` decision of
`R-ACC-1` whenever provided access is unknown.

## 7. Judgement-dependent cases (inputs to the inter-rater study)

These are the cases where I expect two careful labellers following this codebook to
disagree, or where the rule is a convention whose alternative is defensible. Each will
be sampled deliberately in the pilot.

| Id | Case | Rule applied | Why judgement remains |
|---|---|---|---|
| J1 | Whether a loop body is order-insensitive | R-ORDER-3 | the closed list is mechanical, but floating point, user operators and logging calls invite exceptions |
| J2 | Whether a find result is used "as a position" or "as a number" | R-RESULT | an index printed vs. later used in arithmetic that ends in an access |
| J3 | Aliasing in loop bodies (same container through another name) | R-LINT L7 | not visible in the file |
| J4 | Two-cursor patterns that are neither converging nor obviously read/write | R-PASS-4 | e.g. cursors moved by data-dependent rules |
| J5 | Chunks/groups "consumed once in order" vs retained | R-OP chunk | closure bodies may store chunks |
| J6 | Data-dependent forward jumps (`i += len(token)`) | R-LOOP-2 | stepping costs the same as visiting only if work per element dominates |
| J7 | In-place unstable sort's minimal capability | R-OP sort | no forward-iterator algorithm with O(n log n) worst case and O(log n) memory is assumed; the alternative is `multi` forward |
| J8 | Substring search | R-OP search_subseq | depends on the library's algorithm (naive vs two-way vs KMP memory) |
| J9 | Whether a callee is a "known library operation" (escapes) | R-SCOPE | wrappers, extension methods, re-exports |
| J10 | Parallel sites | R-PAR | convention; C++ parallel algorithms accept forward iterators |
| J11 | Order requirement of `find` over hash containers | R-ORDER-1 | the code may not care which match it gets; the rule says `sequenced` |
| J12 | Preconditions of hand-written algorithms (sortedness for two-pointer sum) | R-ORDER-4 | intent is not recorded; only library and idiom rows carry `sorted` |
| J13 | Retraversal across branches (`if c { loop1 } else { loop2 }` on the same source) | R-PASS-2 | the rule groups them; one could argue only one path runs |
| J14 | Constant offset bound for buffering (`a[i+k]` with `k` a named constant vs a variable) | R-RW-7 | "compile-time constant" must be recognised; `const`/`constexpr`/`let K` vs runtime |
| J15 | Whether a structural mutation inside a loop is "of the traversed source" when reached through a method call on an enclosing object | R-LOOP-5 | needs inter-procedural knowledge |
| J16 | Whether a string operation is a text operation | R-SCOPE-TEXT | `split`, `join` on strings vs generic sequences |
| J17 | Whether a recursive function is structural recursion over a sequence | R-REC | helper indices passed instead of slices |
| J18 | Fallback `required = used` when no rule applies | R-FALLBACK | every occurrence is a codebook gap |
| J19 | Results that are keys of a map (Julia `findfirst` on a `Dict` returns a key; C++/Rust return `it->first`/`k`) | R-RESULT | keys are lookup values, not positions, so `scalar`; Julia treats them as indices |
| J20 | `restartable` versus `multi` when an inner loop starts at a position computed by the outer loop (insertion sort) | R-RW-11 | rests on worst-case time; under expected-case time the record would be `multi` |
| J21 | Whether a size query belongs to a site (absorbed) or is its own site | R-UNIT-5 | locals used for a bound and for arithmetic, sizes passed to helpers |
| J22 | Access sites carry `order: none` | R-ORDER O3 | a convention: reading `v.back()` of a sequence whose order were different would give another element |
| J23 | Positional element-wise outputs are order-free for all inputs, zip and broadcast partners included | R-ORDER O2 | permuting one lockstep input alone changes the pairs; the rule follows visit-order independence (both labellers, the engine and coordinator decision a) |
| J24 | Selection by count or from an end makes a site `sequenced` even before an order-free terminal | R-ORDER O5 | both labellers recorded `none` for I66/I31/I103; v1 follows the literal v0 rule and R-REQ-0 (a different multiset reaches the fold) |
| J25 | Inline generic lambdas take the stage's element class | R-CTX-GENERIC | both labellers applied the generic rule literally (class `unknown`) in v0 |
| J26 | Semantic versus algorithmic `exact` in `required_min` | R-REQ-MIN M3 | the classification of a size need as part of the result or as speed only |
| J27 | Whether a size-derived loop bound reaches the end of the source | R-LOOP-4 | needs reading the arithmetic (`rows * cols` covering the array) |

## 8. Semantic differences between languages (conformance overrides)

The same neutral idiom can have genuinely different records in different languages
because the libraries do different things. These are recorded as `lang_overrides` in
`conformance/expected.jsonl`, never as analyzer errors:
1. Default in-place sorts differ in memory: C++ `std::sort` and Rust `sort_unstable` use
   O(log n)/O(1) auxiliary memory (`random` required); Swift `sort()` and Julia `sort!`
   are stable with a buffer (`multi` forward required) (V: Rust `core/src/slice/mod.rs:3080-3083`,
   `alloc/src/slice.rs:69-80`; Swift `Sort.swift:40,234-260` at the swift pin; Julia
   `base/sort.jl:1553-1563`).
2. Swift `zip` is a `Sequence`, so `zip(a, b).reversed()` materialises; the requirement
   drops to `Δ{finite, sequenced}`.
3. C++ `std::string` indexes code units in O(1); Swift `String`, Rust `chars()` and Julia
   `String` reach the k-th character by stepping, so `R-ACC-1` gives `sequential`, and
   `element_unit` differs.
4. Julia broadcasting and `Iterators.reverse(zip(..))` check lengths; checks are not
   observable behaviour (`R-REQ-0`), so the records agree, but the program behaviour on
   unequal lengths differs.
5. Kinds differ where one language has no library form (Swift in-place update is a loop;
   Julia uses comprehensions); idioms that do not prescribe the construct compare only
   `kind_family` or nothing.
6. Accumulator types differ in the code itself: the C++, Rust and Swift versions of I94
   declare or constrain an integer accumulator, the Julia version (`s = 0; s += x` with `x`
   of an unconstrained element type) does not, so Julia's I94 is `sequenced` (R-ORDER O6).
7. Removing the last element returns it in Rust (`pop`) and Julia (`pop!`), and the idiom
   returns that value (`consumption: scalar`); C++ `pop_back` returns nothing and Swift's
   `removeLast()` result is discarded (`in_place`).

## 9. Sources

- `survey/eop.md` (algorithm-to-weakest-concept table and closing lists; S, read
  2026-12-06), `survey/julia.md`, `survey/rust.md`, `survey/swift.md`, `survey/cpp.md`
  and their probe files (S).
- clang-tidy `modernize-loop-convert`, LLVM tag `llvmorg-18.1.8` (V, documentation and
  implementation read); Clippy `needless_range_loop`, rust-clippy `8dd53dac` (V).
- Rust standard library at rustc 1.97.0 `rust-src` (V for the sort documentation lines
  cited).
- Swift `stdlib/public/core/Sort.swift` at `swiftlang/swift@f1c11f05` (V).
- Julia 1.13.4 toolchain `share/julia/base/sort.jl` (V) and the behaviour probes in
  `conformance/julia/probes.jl` (V, run with Julia 1.13.4).
- `prior-work/methods-lessons.md` §0, §1 (M1–M11), §3 and `prior-work/bibliography.md`
  [Ake24] (S).
