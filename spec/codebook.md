# Codebook v2: decision rules for traversal-site records

Version 2 (frozen for the main study, decision D-023). Every change from v1 is listed, with
its reason, the pilot evidence and its effect on the pilot disagreements, in `CHANGELOG.md`
(section "Version 2"); rule ids are unchanged unless the changelog says otherwise. Rules
that are new in v2 or whose text changed in v2 carry the mark **(v2)**. How version 1 labels
are converted is in `relabel-map.md`.

Companion to `schema.md` (field definitions). Every rule has an id; records may list
the ids they applied in `rules`. The rules are written so that a labeller with only
the repository's source files and the shared mapping tables (`spec/tables/`, schema §7) and
no compiler can apply them, and so that an analyzer at any level can implement them with
the **same** rule (§0 and §6 say what each records when a type cannot be determined; v2
removes the v1 rule under which labellers and analyzers treated unconfirmed receivers
differently).

**One source of type knowledge for everyone (v2).** Labellers and analyzers decide types,
structure classes and whether a name is a sequence operation from exactly three sources:
(1) the repository's own source files, (2) the standard libraries of the four languages
(their documentation and the schema §7 tables), and (3) the third-party rows of the mapping
tables in `spec/tables/`. General knowledge of a third-party library that the tables do not
list is not used, by labellers or analyzers. Where these three sources do not decide, the
value is `unknown` (fields) or `undetermined` (site status, §0).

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

Contents: §0 site status, population and language attribution (v2) · §1 site units,
access classes and canonical forms · §2 what is not a site · §3 context · §4 required
capability (definition, rewrites, axis rules, operation table, loop rules) · §5 worked
examples · §6 labelling without a compiler, and what each analyzer level reports ·
§7 judgement-dependent cases · §8 semantic differences between languages · §9 sources.

---

## 0. Site status, population and language attribution (v2)

### 0.1 Site status (decision D-021)

Every **candidate** (a token sequence that one of the §1 unit rules would make a site if
its receiver and arguments are sequences) gets one of three statuses, recorded in the
site field `site_status`:

| `site_status` | Meaning | Counted |
|---|---|---|
| `site` | the candidate is a site under §1 and no §2 exclusion applies | yes |
| `not_site` | a §2 exclusion applies, or the receiver is shown **not** to be a sequence (R-STATUS-2) | never; recording it is optional |
| `undetermined` | neither: the receiver (or the sequence argument) cannot be shown to be a sequence, nor shown not to be one, from the three sources of type knowledge (R-STATUS-3) | reported separately: estimates exclude these candidates and, as a bound, include them (D-021) |

**R-STATUS-1 (a receiver is shown to be a sequence) (v2).** Decide the receiver's type
first, then fall back to uses; the first step that applies decides.
1. **Type known.** The type of the receiver value is known when it is declared (variable,
   parameter, field, return type of a function defined in the repository), constructed or
   given by a literal in the repository's source, or is the documented return type of a
   standard-library function or of a function listed in the tables. Then the type decides:
   a type the tables list as a sequence class, a repository type that defines the
   language's iteration protocol (`begin`/`end`, `Iterator`/`IntoIterator`, `Sequence`,
   `iterate`) or a positional subscript by an integer, a generic parameter whose declared
   constraint is a sequence concept, trait, protocol or abstract type (`std::ranges::range`,
   `IntoIterator`, `Collection`, `AbstractVector`; schema §7), or an alias of either →
   **sequence**.
   A type the tables list as a non-sequence (schema §7 "not a sequence" rows), an
   associative container used by key, or a repository type with neither iteration protocol
   nor positional subscript → **not a sequence**. A type from a third-party library that
   the tables do not list → **cannot be shown** (go to R-STATUS-3; uses do not override a
   known external type).
2. **Type not known** (an untyped or unconstrained generic parameter, a value whose type
   comes only from inference that the reader cannot follow inside the repository): the
   receiver is a sequence if, in the enclosing function, the **same value** (the same
   variable, not reassigned between the two uses) is (a) iterated by a for-each loop or
   comprehension, (b) passed to a standard-library or table operation whose parameters accept
   only sequences (`std::sort`, `std::ranges::*`, Julia `sort!`, `reverse!`, `deleteat!`,
   `Iterators.*`, Swift global `zip`, Rust slice functions), or (c) subscripted with an
   integer position (`x[i]`, `x[1]`, `x[end]`; not with a key expression of a non-integer
   type). Otherwise it cannot be shown.
A value passed unchanged to a parameter whose type is declared in the repository has that
type (R-STATUS-1.1). Methods called on the receiver by name (`x.size()`, `x.count`,
`x.append(..)`) are never evidence on their own: those names are shared by non-sequences.

**R-STATUS-2 (not a site) (v2).** `not_site` when a §2 exclusion applies (keyed
operation, optional, whole-container copy, heterogeneous tuple, formatting, call of a
repository function or of an unlisted third-party function, counting loop, …), or the
receiver is shown not to be a sequence by R-STATUS-1.1.

**R-STATUS-3 (undetermined) (v2).** `undetermined` when R-STATUS-1 cannot show the
receiver to be a sequence and R-STATUS-2 does not apply. Record in `status_basis` which
case holds:

| `status_basis` | Case |
|---|---|
| `external_type` | the receiver's declared or constructed type is a third-party type the tables do not list |
| `external_value` | the receiver is returned by, or is a field of a value returned by, a third-party function the tables do not list, and no declaration in the repository gives its type |
| `generic_unconstrained` | the receiver is an unconstrained generic parameter (C++ template parameter without a concept, untyped Julia argument) with no R-STATUS-1.2 use |
| `tuple_homogeneity` | the receiver is a tuple whose element types are not all visibly the same (Julia `args...`, `s::Tuple`, R-EXCL-4) |
| `external_macro` | the candidate's tokens are an argument of a macro defined outside the repository that the tables list neither as evaluating nor as non-evaluating (R-CTX-MACRO) |
| `declaration_not_read` | analyzers below P3 only: the declaration that would decide is in a file the level does not read (P0–P2 read one file) |

A labeller may answer `undetermined` only after doing all four steps of the checklist below,
and records the steps in `status_checked` (schema §3): `declaration` (the receiver's
declaration in the enclosing function, its parameters and its class or struct), `repository`
(a search of the whole repository for the definition of the receiver's type, of the field,
or of the function that returned the value, by name), `uses` (the other uses of the same
value in the enclosing function, for R-STATUS-1.2), and `tables` (the schema §7 and
`spec/tables/` rows, including the third-party rows). `declaration_not_read` is never a
labeller's basis.

**R-STATUS-4 (fields of an undetermined candidate) (v2).** An `undetermined` record carries
every field it would carry as a site, decided as if the receiver were a sequence of unknown
class (`structure.class: unknown`, `provided` all `unknown`, `required` from the code by the
usual rules with R-ACC-CONV), so that the upper-bound estimates can include it.

**R-STATUS-5 (one rule for all) (v2).** Labellers and every analyzer level apply R-STATUS-1
to R-STATUS-4 identically; they differ only in what information they have (§6.2 lists, per
level, which steps it can carry out and what it reports when it cannot). No level keeps a
candidate as `site` because it cannot confirm a collision, and no level drops one as
`not_site` because it cannot confirm a sequence.

### 0.2 Population (decision D-020)

The **primary population** is the traversal sites: `kind_family` `library`, `loop` and
`recursion`, with `site_status: site`. Access-family sites (`kind_family: access`) are
recorded with the same fields and reported separately, split by `access_class` (R-ACCESS,
§1). `undetermined` candidates of either family are reported separately (§0.1).

### 0.3 Language of a file (v2; frozen with D-023)

**R-LANG-1.** The language of a file is decided per file, from its path, by this table; the
first matching row wins. A file whose language is not one of `cpp`, `rust`, `swift`, `julia`
is outside the population: it is not analysed and produces no site record (an analyzer may
emit a `file` record for it, schema §3.5). Matching is case-insensitive on the extension.

| Extension | Language |
|---|---|
| `.cpp` `.cc` `.cxx` `.c++` `.cp` `.hpp` `.hh` `.hxx` `.h++` `.ipp` `.tpp` `.inl` `.ixx` `.cppm` | `cpp` |
| `.ino` (Arduino sketch: C++) | `cpp` |
| `.h` | by R-LANG-2 |
| `.c` | `c` (outside the population) |
| `.m` | `objc` (outside) |
| `.mm` (Objective-C++; the C++ front ends cannot parse it) | `objcpp` (outside) |
| `.cu` `.cuh` (CUDA) | `other` (outside) |
| `.rs` | `rust` |
| `.swift` | `swift` (not `.swiftinterface`, which is generated) |
| `.jl` | `julia` |
| anything else | `other` (outside) |

**R-LANG-2 (`.h` headers).** A `.h` file is `cpp` if (1) it contains a C++-only token
outside comments and string literals: the keywords `namespace`, `template`, `class`,
`typename`, `constexpr`, `nullptr`, `public:`/`private:`/`protected:`, the scope operator
`::`, or an `#include` of a standard C++ header without extension (`<vector>`, `<string>`);
otherwise (2) it is `cpp` if the repository contains no `.c` file; otherwise (3) it is `c`.
The decision is per file and does not depend on which files include it.

**R-LANG-3.** `language` in a record is the language of the file the anchor is in, decided
by R-LANG-1/2, never the repository's main language. Records of files outside the population
are an error.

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
**Slices and views are not lazy pipelines for this rule (v2).** A slice or positional view
(`&v[a..b]`, `v[a:b]` under `@views`, `view(v, r)`, `@view v[r]`, `std::span(v).subspan(..)`,
`std::string_view(s).substr(..)`, Swift `a[i..<j]`, `dropFirst(k)` on a
collection) bound to a local is **not** merged with its uses: the binding is its own
`access` site (op `slice`, R-UNIT-9), and every later use of the local is a site whose source
is the local, class `slice_view` (`over` = the base's class). Reason: a lazy pipeline does its
work at the use, so the use is where its capabilities are needed; a slice does its work (the
bounds) at the binding, and its uses traverse a view that has the capabilities of its base.
This also settles a slice local that has several uses and escapes: the slice site records
the escape (R-SCOPE), each use is its own site. A slice local is an alias of its base for
R-PASS-2.

**R-UNIT-3 (loops).** One site per loop statement. The loop header's pipeline is part
of the site (stages first, then `for_each`). Accesses in the body to a source *through
the loop's induction variable(s) or iterator* belong to the loop site (index reads and
writes, `*it`, `it->x`, `erase(it)`, `a[i+1]`), and appends to a sink whose appended
value is computed from the loop's elements (`out.push(f(a[i]))`: the sink is a source of
the loop site with role `sink`). **(v2)** "Computed from the loop's elements" means that the
appended expression reads an element of a source of the loop or a loop variable (R-UNIT-3a);
an append of a value that reads neither (`out.extend(vec![x; k])`, `push!(out, 0)`) is its
own site. An access whose subscript uses an induction variable of a
loop belongs to **that** loop's site, also when it is written after that loop has ended
(insertion sort: `a[j] = key` after the inner loop uses the inner loop's `j`, so it belongs
to the inner loop's site, and the outer loop's source is `input`). All other accesses in the
body are separate sites, anchored per schema §2.2 (`[` for a subscript, the method or
function name for a call such as `v.size()`). A **loop nest** whose induction variables appear together in one
subscript of one source (`m[i, j]`, `a[i*ncols + j]`) is one site anchored at the
outermost loop involved, with `nest_depth`; inner loops that do nothing else are
absorbed. A nested subscript `a[i][j]` (array of arrays) is two sites: the outer loop
traverses `a`, the inner loop traverses the row `a[i]` (source expression `a[i]`).

**R-UNIT-3 clarifications (v2).** These make "through the loop's induction variable(s)"
mechanical.
- **a. Loop variables.** The loop variables of a loop are: its induction variables, the
  element variable of a for-each loop or comprehension and every name bound by
  destructuring it (`for ((idx, _), r) in ..`, `for (i, x) in enumerate(v)`,
  `mm, nn = k.I` for a `CartesianIndex` k, when the destructuring is the first statement
  that uses k), and its **secondary cursors**: variables initialised before the loop (or in
  its header), changed inside the loop only by adding or subtracting a constant (`k += 1`,
  `k++`, `--w`; conditional or not), and not reset inside the loop. A secondary cursor that
  indexes a source is a cursor of the loop (W6), whether it advances on every iteration or
  only under a condition.
- **b. Substitution.** Before deciding whether a subscript belongs to a loop, replace every
  local that is assigned exactly once inside the loop body (or once before the loop, from
  loop-invariant values) by its defining expression, repeatedly. A subscript belongs to the
  loop site if the substituted index expression contains a loop variable of that loop
  (`pf = tests[ti].pf; tjPixelSize[pf]` → `tjPixelSize[tests[ti].pf]` belongs to the `ti`
  loop as a data-dependent jump; `gx = x / CELL; counts[gy*CELLS + gx]` belongs to the `x`/`y`
  nest). If it contains loop variables of several nested loops, it belongs to the outermost
  of them (the nest rule above).
- **c. Element accesses only.** What a loop absorbs are **element accesses**: subscripts with
  a scalar index, dereferences, `erase`/`insert` at the cursor, and the appends of the
  sink rule. A **range subscript** (slice) through a loop variable (`r[1:i]`, `&v[i..]`) does
  not belong to the loop: it is a stage of whatever body site consumes it (`sum(r[1:i])` is a
  `slice, fold` site in the body), and that body site is re-run on every iteration (R-PASS-2,
  P4).
- **d. Header subscripts by an outer loop variable.** A subscript or slice in the header of an
  inner loop that uses an outer loop's variable (`for x in conn[k, :]`, `for x in &m[i]`,
  `for (auto v : rows[i])`) is the nested-subscript case: the outer loop traverses the base
  (`conn`, `m`, `rows`) by its outer dimension, the inner loop traverses the row (source
  expression `conn[k, :]`). The outer loop is a traversal even when its variable is used
  nowhere else.
- **e. Comprehensions.** The variables of a comprehension or generator are loop variables
  of the comprehension site: element subscripts through them belong to it, exactly as for a
  loop; traversal sites in its body are separate (R-UNIT-4) and re-run per element.
- **f. Worklist loops.** A loop whose condition tests the emptiness of a container `c`
  (`while !c.empty()`, `while let x = c.popLast()`, `while !isempty(c)`) and whose body
  removes elements from `c` is a `cursor_loop` over `c` (role `inout`): the body's `back`,
  `front`, `pop`, `push`/`append` and emptiness tests on `c` belong to it.
- **g. Re-sliced cursors.** A loop whose condition tests a local view `r` (`r.count > 0`,
  `!r.isEmpty`, `!isempty(r)`) and whose body reassigns `r` to a slice of itself
  (`r = r[i...]`, `r = &r[n..]`) is a `cursor_loop` over `r`'s base (role `input`: reassigning
  the local does not modify the base). The searches in the body that compute the new start are
  separate sites; the loop receives their positions (held positions, R-UNIT-6).
- **i. Draining loops.** A loop that repeatedly calls a draining method of one object until
  it reports exhaustion (`while let Ok(x) = rx.recv()`, `loop { match rx.recv() { Ok(x) => ..,
  Err(_) => break } }`, `while let x = it.next()`, Julia `take!` until a closed `Channel`) is a
  `cursor_loop` over that object (a channel is class `generator`).
- **h. Where a loop site ends.** A loop site is the header plus the absorbed accesses; every
  other operation in the body is its own site, also when it reads a source of the loop.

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
**(v2)** Three further cases are absorbed, so that J21 no longer needs judgement:
- a size query held in a local is absorbed into **every** site in which the local occurs (by
  the substitution of R-UNIT-3b); it is its own `size` site only if some use of the local
  lies outside every site (arithmetic kept as a number, printing, an argument of a call that
  is not a site, a return);
- inside a loop over a source, a comparison of that source's size with a loop variable
  (`if i < n - 1`, `i == a.count - 1`: "is this the last element") belongs to the loop site
  and is end detection (R-RW-3; a one-element look-ahead, R-RW-7), not `exact`;
- outside loops, a size query used only in a comparison that guards an element access of
  the same source by the same index (`if i < a.len() { a[i] }`, `i < count(v) && v[i]`) is
  absorbed into that access site and counts as an absorbed size (`exact`, R-SIZE-3).
A size query in the source expression of a site over another source (`1:length(r)` as the
range of a comprehension) belongs to that site (header rule).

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
**(v2)** Two things are **not** held positions: (1) an integer offset that was not produced
by a site of the same source in the same function (a parameter `i`, `pos + 2`, a counter):
it is an offset, decided by `R-ACC`; (2) a cursor that a later site **continues** (R-PASS-3a):
the same iterator, index or iteration state, left by an earlier traversal of the same source
and resumed by the later one without being copied, compared other than with the end, or
used to revisit an element.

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

**R-UNIT-9 (standalone slices) (v2).** A slicing expression that does not feed another stage
of the same expression (it is bound to a local, passed to a call that is not a sequence
operation, returned, stored, compared with `==`, or used as the destination of a copy) is
an `access` site with op `slice`; R-CANON-7 does **not** turn it into `drop`/`drop_last`/`step`
(those forms exist for stages). The bounds are recorded in the stage `args.lo` and `args.hi`
(`literal`, `constant`, `variable`, `absent`). Its requirement: `R-ACC-1` for a `variable`
lower bound (a jump), `Δ{}` otherwise; `finite` and `reverse_only` when the upper bound is
counted from the end with a variable offset (as `drop_last`, R-DISJ); order `none` (O3).
`early_exit: none` (R-EXIT: an access site traverses nothing). A slicing expression that
feeds a stage (`sum(v[2:end])`, `v[a..b].iter().max()`) is a stage, canonicalised by R-CANON-7.
A slice used as the destination of a copy or fill is R-CANON-23.

**R-UNIT-10 (straight-line cursor use) (v2).** Outside loops, dereferencing an iterator
variable at a constant number of `++`/`--` (or `next`/`prev` with literal counts) from the
`begin()`/`end()` it was obtained from (`it = c.begin(); a = *it; ++it; b = *it`) is an
`index_read` access site per dereference, anchored on the dereference token (`*`, `->`),
with `args.k: literal` (and `args.from_end` when counted from `end()`); it needs `Δ{}`
(`Δ{reverse_only, finite}` from the end, as `back`). Comparing such an iterator with
`end()`/`begin()` after a literal number of steps (`next(next(begin)) == end`) is a length
test by stepping: an `is_empty`-like `size` test that needs no `exact` (op `size` with
`args.k: literal`, `Δ{}`; from the end `Δ{reverse_only, finite}`).

**R-UNIT-11 (destructuring) (v2).** Destructuring a sequence into a fixed number of
variables (Julia `a, b = v`, Rust slice patterns `let [a, b] = v[..]` / `match v[..] { [a, b]
=> .. }`, C++ structured bindings of a `std::array`) is one `access` site: op `index_read`,
`args.k: literal`, anchored on the first token of the destructured expression (`v` in
`a, b = v`, the `[` of the pattern otherwise). A pattern that also tests the length (`[a, b]`
in a `match`) needs `Δ{}` (a length test by stepping). Destructuring a tuple follows R-EXCL-4.

**R-UNIT-12 (conditional data flow) (v2).** A conditional expression (`if`/ternary/`match`
choosing among sequences) breaks the chain of R-UNIT-1: each alternative is its own site,
and the consumer of the conditional's value is a separate site whose source is that value.

### Access classes (`access_class`) (v2, decision D-020)

**R-ACCESS.** Every site with `kind_family: access` has exactly one `access_class`, decided
from its canonical op and the stage `args` by this table (first row that matches). The table
also fixes when a site is an access site at all: `kind_family` is `access` iff the canonical
site has exactly one stage, that stage's op is in the table, and the site has no `input`
source other than the accessed container (so `s.append(t)` with a sequence `t`, a `copy`, or a
pipeline ending in `back` are library sites).

| Canonical op (after §1 canonical forms) | `args` | `access_class` |
|---|---|---|
| `size`, `is_empty` | | `size_query` |
| `raw_view` | | `raw_view` |
| `append` (one element), `insert`, `erase`, `resize`, single-element removals (`pop`, `remove(at:)`, `deleteat!`, `clear`, `truncate`) | | `structural` |
| `slice` | | `slice` |
| `index_read`, `index_write`, `front`, `back`, `swap_elements` | every index `literal` or `constant` (`front`, `back` always) | `const_index` |
| `index_read`, `index_write`, `swap_elements`, `nth` | some index `variable` | `computed_index` |

**Index kinds (every index read and write).** Every `index_read`, `index_write`, `front`,
`back`, `nth`, `swap_elements`, `insert` and `erase` stage records its index in `args.k`
(`literal`, `constant`, `variable`; `swap_elements` with two indices records the weaker of the
two, `variable` < `constant` < `literal`) and `args.from_end: true` when the index is counted
from the end (`v[end-1]`, `v[v.len()-2]`, `*std::prev(v.end(), 2)`). `literal`: an integer
literal after the end-relative forms of R-CANON-12 are applied (`v[0]`, `v[end]`, `v[end-1]`,
`a[a.count-1]`). `constant`: a name or expression whose value is fixed at compile time and
visible in the repository: C/C++ `const`/`constexpr` variables, enumerators, object-like
macros whose definition is an integer constant expression, `sizeof` expressions, Rust
`const`, Swift `let` globals and `static let` with literal initialisers, Julia `const`
globals. `variable`: anything else, including parameters and loop-invariant locals.
Inside loop sites the absorbed accesses are not classified (they are not access sites).

### Canonical forms (applied before deciding fields; the anchor stays on the spelled token)

| Rule | Pattern | Canonical form |
|---|---|---|
| R-CANON-1 | `find`/`find_if`/`position`/`firstIndex`/`findfirst`/`s.find(c)` whose result is used **only** in an absence test (`!= end`, `!= npos`, `!== nothing`, `.is_some()`, `!= nil`) | `contains` (value) or `any_all` (predicate), `consumption: scalar`. **(v2)** When the argument is a sequence (a string literal or a string-typed value: R-SCOPE-TEXT), the op stays `search_subseq` with `consumption: scalar` and the pattern as a second source; R-CANON-1 never turns a substring search into `contains` |
| R-CANON-2 | erase-remove: `c.erase(remove_if(b, e, p), e)`, `c.erase(unique(b, e), e)`, `c.erase(remove(b, e, x), e)`; **(v2)** also written over two statements, `auto it = remove_if(b, e, p); c.erase(it, e);`, when the local is used by that `erase` only | one site, `retain` (or `dedup`), `form: in_place`, mutation `structural`; anchor on the `erase` |
| R-CANON-3 | self-zip at constant offsets: `zip(a, a.dropFirst())`, `zip(v, @view v[2:end])`, `v.iter().zip(v.iter().skip(1))`, `v[2:end] .- v[1:end-1]` | `window` with `k` = offset + 1, `args.k: literal`, one source |
| R-CANON-0 | identity adaptors (`view`: `iter()`, `iter_mut()`, `into_iter()`, `copied()`, `cloned()`, `chars()`/`bytes()` (they select the element unit), `.lazy`, `views::all`, `as_const`, `fuse`, `by_ref`, `views::common`; **(v2)** whole-range slices and views (R-CANON-7), Julia `reshape` and `vec` (same storage order), `peekable()`) | removed from `stages` (kept in `native`); their effect on element unit or laziness is recorded in `structure` and `form`. **(v2)** A lazy transposing view (`A'`, `transpose(A)`, `PermutedDimsArray`) is not removed: in the same expression as `A` it is the same source read a second time (`A .+ A'`: one source, `multi`, and `random` for the cross-order reads, R-PASS-1) |
| R-CANON-4 | lazy stage immediately followed by a materialising `collect` (`.map(f).collect()`, `Array(a.lazy.filter(p))`, `collect(Iterators.take(g, 10))`, `std::vector(r.begin(), r.end())` over a view), after R-CANON-0 | that stage with `form: eager`; the `collect` stage is dropped. If no other stage remains, the site is `collect` |
| R-CANON-5 | copy-then-reorder: a local initialised by a whole copy or collection of X (copy constructor, `clone()`, `to_vec()`, `collect()`, `Array(X)`, `copy(X)`) whose next use is an in-place reordering (`sort`, `reverse`, `partition`, `dedup`, `shuffle`, `rotate`); **(v2)** also when the local is initialised by a lazy pipeline over X followed by a materialising collect (`x.iter().map(f).collect()` then `sort_unstable()`) | one site: the reordering op with `form: eager` and source X, preceded by the pipeline's stages (with R-CANON-4 applied to them); anchor on the reordering call. R-CANON-5 is applied before R-CANON-4 |
| R-CANON-6 | composite library operations and element-wise operations over several sources | binary `std::transform`/`ranges::transform` (two input ranges) and a dotted broadcast or `map` over two or more non-scalar sources → `zip, map`; `inner_product` → `zip, map, fold`; binary `transform_reduce` → `zip, map, fold`; unary `transform_reduce`, Julia `mapreduce`, `sum(f, v)`, `count(f, v)` stays `count` → `map, fold`; `adjacent_difference`, Julia `diff` → `window(k=2), map`; `adjacent_find` → `window(k=2), find`; Rust `extend` → `append` |
| R-CANON-7 | slices that **feed another stage** (standalone slices are R-UNIT-9) | constant offset from the front (`v[1..]`, `v[2:end]`, `dropFirst(1)`, `begin()+1`, `substr(1)`) → `drop` with `k: literal` (or `constant`); constant offset from the back (`v[..len-1]`, `v[1:end-1]`, `dropLast()`, `end()-1`) → `drop_last` with `k: literal`; **(v2)** both bounds constant from the front (`v[2..5]`, `&out[RANGE]` with a `const` range) → `drop` (k = lower bound) then `take` (k = length), both `k: literal`/`constant`; **(v2)** a variable offset from the back (`end() - k`, `v[..len-k]`, `v[1:end-k]`, `dropLast(k)`) → `drop_last` with `k: variable` (so the variable-k rows of R-OP and R-DIR-1 apply); whole-range stride (`v[1:2:end]`, `stride(from:0, to:n, by:2)` indexing) → `step`; any other variable bound → `slice`. **(v2)** A whole-range slice or view (`&v[..]`, `v[...]`, `v[:]` under `@views`, `view(v, :)`, `std::span(v)`, `v.as_slice()`) is the identity adaptor of R-CANON-0 |
| R-CANON-8 | `a[i], a[j] = a[j], a[i]` (Julia/Swift tuple swap), `std::swap(a[i], a[j])`, `std::iter_swap` | `swap_elements` (one `access` site; anchor: the call name, or for the tuple form the first `[`) |
| R-CANON-9 | Julia `view(v, r)`, `@view v[r]`, code under `@views` | `slice`/`drop`/`step` with `form: lazy`; `v[r]` without them: `form: eager` |
| R-CANON-10 | flattening a literal list or tuple of sequences (`[a, b].joined()`, `Iterators.flatten((a, b))`, `vcat(a, b)`, `[a; b]`, `a + b` on Swift arrays) | `concat` with each listed sequence as a source |
| R-CANON-11 | skipping absent values (`skipmissing(v)`, `v.iter().flatten()` over options, `compactMap { $0 }`, `views::filter(has_value) \| views::transform(deref)`, `filter_map(\|x\| x)`); **(v2)** `flat_map`/`flatMap` whose closure returns an optional (`Option`, `Optional`, `std::optional`, `nothing`-or-value) | one `filter_map` stage |
| R-CANON-13 | `filter(p)` immediately followed by `count()` / `.count` (`v.iter().filter(p).count()`, `a.filter(p).count`) | `count` with a predicate |
| R-CANON-14 | `count`, `size`, `length`, `len`, `distance` with neither a predicate nor a value argument; **(v2)** also the shape and extent queries `size(A, d)`, `axes(A)`, `axes(A, d)`, `lastindex(v)`, `ncodeunits(s)`, `rows()`, `cols()` (matrices), `sizeof(a)` and `sizeof(a)/sizeof(a[0])` on a C array; a size query indexed by a constant in the same expression (`size(x)[2]`, `A.shape()[0]`) and a reduction over a size tuple (`prod(size(A))`) are one `size` site (anchor: the last stage, i.e. the `[` or the reduction's name) | `size` (an `access` site) if the source's provided size is `exact`, else `count` (a traversal); when the provided size is unknown, `size` with rule tag `R-CANON-14-GUESS`. Exception by meaning, not by idiom: Julia one-argument `count(itr)` counts the elements equal to `true` (an implicit predicate), so it is always `count` with a predicate, never `size`. **(v2)** A size compared with zero (`len() > 0`, `size() == 0`, `!v.size()`, `count != 0`, `length(v) == 0`) is `is_empty` |
| R-CANON-15 | insertion at the end (`v.insert(v.end(), b, e)`, `insert(v, lastindex(v)+1, x)`), Rust `extend`, `extend_from_slice`; flattening of a slice of slices (`vv.concat()`, `vv.join(sep)`, **(v2)** Swift `joined()`/`joined(separator:)` on a sequence of strings or arrays, Julia `join(xs, sep)`), Julia `reduce(vcat, vv)`, `vcat(vv...)`; **(v2)** `mapreduce(f, vcat, xs)` and `reduce(vcat, map(f, xs))` | `append`; `flatten` (eager); `flat_map` (eager). **(v2)** `extend`/`insert(b, e)`/`merge` into a hash or sorted associative container is bulk keyed insertion: `set_algebra` (R-OP), not `append`. A join is never `fold` (v2 deletes "join-to-string" from the `fold` row of schema §5.2); the separator is a constant operand, not a source (R-SCOPE-TEXT) |
| R-CANON-12 | last-element subscripts (`v[end]`, `v[v.len()-1]`, `a[a.count-1]`, `*(v.end()-1)`, `last(v)`, `v.back()`, `v.last()`, `a.last`; **(v2)** `*std::prev(v.end())`, `v.iter().next_back()`, `a[a.index(before: a.endIndex)]`, `name[sizeof(name)-1]`, and a local holding the size substituted by R-UNIT-3b) | `back`; first element (`v[0]`, `v[begin]`, `first(v)`, `front()`; **(v2)** `nth(0)`, `*v.begin()`, `only(v)`, Julia `v[1]` only when the source is shown to be 1-based: `Vector`, `Array`, `String`, tuples, not an untyped or `AbstractArray` value) → `front`. **(v2)** These forms apply to reads **and writes** (`v[0] = x` is `front` with `index_write`'s mutation `assign`; role `sink` when the element is only written). Other constant offsets (`v[1]`, `v[end-1]`, `nth(2)`, `*std::next(v.begin(), 2)`, `at(3)`) are `index_read`/`index_write` with `args.k: literal` (`from_end` when counted from the end); named constants (`v[CENTER]`) are `index_read`/`index_write` with `args.k: constant`, never `front`/`back`. **(v2)** `A[:, end]`, `A[.., end]` (a slab at a constant position of one dimension) are `back` over that dimension; `A[:, 1]` is `front` over it |
| R-CANON-16 (v2) | substring and sub-range construction: `s.substr(pos, n)`, `std::string(s.c_str() + pos, n)`, `std::string(&s[pos], n)`, `s.compare(pos, n, t)` | `slice` (eager) of `s` (then `compare` for the last form); `c_str()`/`&s[pos]` used only to delimit the slice is part of it, not a `raw_view` site |
| R-CANON-17 (v2) | gather and scatter by an index sequence: `v[idx]` and `@view v[idx]` with `idx` a vector (not a range) of indices, `A[p, q]` with index vectors, `v[idx] .= x`, `v[idx] = w` | gather: `map` over `idx` with data-dependent reads of `v`: sources `idx` (input, traversed) and `v` (input, read at jump positions: R-ACC-1, order `none` by O3, no size requirement); 2-D: `product, map` (the second index source `restartable`). Scatter: `fill`/`copy` into `v` (sink, R-ACC-1) driven by `idx` |
| R-CANON-18 (v2) | all matching positions: Julia `findall(p, v)`, Swift `indices(where:)`, itertools `positions` | `filter` (eager) whose output is positions; `consumption: position` when the positions are used on `v`, else `materialize` |
| R-CANON-19 (v2) | splatting a sequence into a container constructor or literal: `Dict(ps...)`, `Set([xs...])`, `[xs..., y]`, `vcat(xs...)`, `tuple(xs...)`, `Core.svec(xs...)`, Swift `[a, b] + xs` covered by R-CANON-10 | `collect` (eager) with the splatted sequence as source (`concat` when several sequences are splatted); splatting into a library sequence operation (`max(xs...)`) is that operation; splatting into any other call is argument passing, not a site |
| R-CANON-20 (v2) | string concatenation and appending: C++ `s + t`, `s += t`, `s.append(t)`; Swift `s + t`, `s += t`, `s.append(contentsOf: t)`; Rust `s + &t`, `s.push_str(&t)`, `s += &t`; Julia `s * t`, `string(s, t)`, `*(a, b, c)` | `concat` (eager) of the string operands when the result is a new string; `append` (sink: the left string, input: the right one) when the left string is extended in place. Appending a single character (`s += 'c'`, `s.push(c)`, `push!` of a `Char`) is a one-element `append` (access, `structural`). String literal operands are constant operands, not sources (R-SCOPE-TEXT) |
| R-CANON-21 (v2) | text transformations that map each element to zero or more elements: percent-encoding and -decoding (`addingPercentEncoding`, `removingPercentEncoding`, Julia `escapeuri`), escaping (`escape_string`, `escape_default`), case mapping (`uppercased()`, `to_lowercase()`, `uppercase(s)`), Unicode normalisation | `flat_map` (eager; `lazy` for Rust iterator forms such as `escape_default()`), `text_op: true` |
| R-CANON-22 (v2) | trimming: `strip`, `lstrip`, `rstrip`, `trim`, `trim_start`, `trim_end`, `trimmingCharacters(in:)`, `trimmed()`, Rust `trim_matches` | op `trim` (`form: lazy` when the result is a view: Rust `&str`, Julia `SubString`; `eager` when a new string: Swift); `args.ends`: `both`, `start`, `end` |
| R-CANON-23 (v2) | a slice used as the destination of a copy, fill or assignment: `v[3:4] = x`, `v[r] .= c`, `v[4..].copy_from_slice(&x)`, `std::copy(b, e, v.begin() + 4)`, Swift `a[2..<4] = x[...]` (same length) | one `copy` (or `fill`) stage, no slice stage: the base is the sink (`assign`; R-ACC-1 for a variable start offset), the destination bounds go in `args.lo`/`args.hi`. A replacement that can change the length (`replaceSubrange`, `splice!`) is `erase` + `insert` at that range: `structural` |

## 2. What is not a site (exclusions)

| Rule | Excluded | Not excluded (contrast) |
|---|---|---|
| R-EXCL-1 | Keyed operations on associative containers: `m.find(k)`, `m[k]`, `m.get(&k)`, `d[k]`, `get(d, k, 0)`, `m.contains(k)`, `k in d`, `x in s::Set`, `HashMap::insert`, `Dict` `setindex!`, `erase(key)`; **(v2)** also the erase of a key range obtained by a keyed lookup (`m.erase(m.equal_range(k).first, ..second)`, `m.erase(m.lower_bound(k), m.upper_bound(k))`) | Traversals of maps and sets: `for (k, v) in m`, `find_if(m.begin(), m.end(), p)`, `m.iter().find(..)`, `d.first(where:)`, `findfirst(p, d)`; **(v2)** size queries of maps and sets (`m.size()`, `length(d)`) are `size` sites, and clearing a whole map or set (`m.clear()`, `empty!(d)`) is an `erase` access site (`structural`); bulk insertion of a sequence's elements is `set_algebra` (R-OP) |
| R-EXCL-2 | Operations on zero-or-one containers and effects: `Option`/`Result`/`std::optional`/Swift `Optional`/futures/tasks: `map`, `and_then`, `filter`, `transform`, `flatMap`, also `for x in opt`; **(v2)** reactive publishers and promises (Combine `Publisher`, NIO `EventLoopFuture`), and dereferencing a one-element box (`r[]` on a Julia `Ref`, `RefValue`, `Lockable`, or a zero-dimensional array) | `v.iter().flatten()` over a sequence of options (traverses `v`); `AsyncSequence`/`AsyncStream` (async sequences, `execution: async`); `v[]` on a value shown to be a one-element `Vector` is `front` (R-CANON-12) |
| R-EXCL-3 | Whole-container copies, moves, clones, conversions between containers of the same elements without traversal at the site (`auto c = v;`, `v.clone()`, `copy(v)`), construction from literals or with a size (`vec![..]`, `zeros(n)`, `Vec::with_capacity(n)`, `std::vector<int>(n)`). **(v2) Boundary, mechanical:** a construction or conversion whose argument is a **named value** (variable, field, call result: not a stage of the same expression) is excluded when the result has the same structure class **and** the same `element_unit` as the argument: copies, `String(substring)`, `Array(arraySlice)`, `Array(contiguousArray)`, `to_vec()`, `to_owned()`, `to_string()` on `&str`, `std::string(string_view)`, `std::string(const char*)`, Julia `String(sub)`, `Vector(v)` | Construction from a range, an iterator, an iterator pair or a lazy pipeline (`std::vector(b, e)`, `Vec::from_iter`, `collect`, `Array(seq)`, `Set(seq)`), from a container of another class (`Set(array)`, `Array(set)`), or with a change of element unit (decoding: `String(decoding: bytes, as: UTF8.self)`, `String::from_utf8(bytes)`, `String(cString: p)` to Swift `String`, `s.utf8CString`) is `collect`; a conversion applied to a stage of the same expression (`String(host.dropLast())`, `Array(a.lazy.map(f))`) is `collect` (R-CANON-4); copy-then-reorder is fused (`R-CANON-5`) |
| R-EXCL-4 | Heterogeneous tuples (C++ `std::tuple`/`std::apply`, Swift tuples, Rust tuples, Julia `Tuple` whose element types differ). **(v2)** A tuple is homogeneous only when its element types are visibly identical: `NTuple{N,T}`, a tuple literal or constructor whose elements have one declared or literal type, the result of `size`/`axes`/`divrem`-like functions documented to return integers. Visibly different element types → excluded (`not_site`); element types not visible (`args...` varargs, `s::Tuple`) → `undetermined` with basis `tuple_homogeneity` | Julia `NTuple{N,T}` (homogeneous) is `fixed_array`; **(v2)** a tuple type for which the repository defines `iterate` (Julia) or the iteration protocol is a repository sequence type (`user_defined`) |
| R-EXCL-5 | Whole-container formatting, printing, hashing, serialisation and operator comparison done by the library (`println!("{:?}", v)`, `print(a)`, `v == w`, `a < b` on containers); **(v2)** string interpolation, `format!`/`String(format:)`, parsing (`parse`, `tryparse`, `Int(s)`, `from_str`) | `std::equal`, `elementsEqual`, `iter().eq()` (explicit `compare`); decoding constructors (R-EXCL-3 contrast) |
| R-EXCL-6 | Iteration inside library implementations (only the call is a site) | |
| R-EXCL-7 | **(v2, rewritten)** Calls whose callee is not a sequence operation of a standard library or of the tables: (a) a call that resolves to a function, method or constructor **defined in the repository** is never a site, whatever its name and whatever its arguments (its body's traversals are the sites; passing a lazy pipeline, view or position to it makes that site escape, R-SCOPE). Exempt are the language's sequence-protocol syntax applied to a repository sequence type: for-each iteration (which calls the type's `begin`/`end`, `into_iter`, `makeIterator`, `iterate`), a subscript `x[i]` with an integer (which calls its `operator[]`, `Index` impl, `subscript`, `getindex`), and standard-library operations applied to it; these are sites with class `user_defined`; (b) a method called on a receiver shown not to be a sequence (R-STATUS-1.1: `image.filter(kernel)`, `fn.contains(f)` on `boost::function`, `isom.rotate(q)` on an Eigen transform, `pathbuf.push(p)`, `Cell::get`, a repository `Map` type's `map`, `counter.count()`); (c) a candidate whose receiver cannot be shown to be a sequence is `undetermined`, not excluded (R-STATUS-3) | A protocol method that a repository sequence type inherits from the standard library (`myCollection.map(f)` with `map` from Swift `Sequence`; `sum(x)` on a repository `AbstractVector` subtype) is a site |
| R-EXCL-8 | Loops that do not traverse a sequence: `while running`, `for i in 0..n` where `i` never indexes or positions any source (a counting loop); its body's own accesses are separate sites. **(v2)** A loop variable "positions a source" when it is used in an element subscript of that source (after R-UNIT-3b substitution), when it is a secondary cursor used so, or when it is passed as an argument to a call that also receives the source (`helper(word, i)`: the position is passed out, R-LOOP-1(d), and the loop escapes `passed_unknown`). **(v2)** A `for_each`/`forEach`/`foreach` call over an integer range whose element positions no source (`(1...3).forEach { _ in f() }`) is a counting loop spelled as a call, excluded likewise | `for i in 0..n { s += a[i] }`; `map`, `collect`, `filter` and other calls over integer ranges that produce a sequence are sites (I30) |
| R-EXCL-9 | Arithmetic operators on whole arrays without dots (Julia `a + b`, `A * x`), linear-algebra calls (`dot`, `mul!`, BLAS) in v0; **(v2)** in every language: vector and matrix arithmetic and linear-algebra operations of linear-algebra libraries listed in the tables (Eigen products, `norm()`, `normalize()`, `dot`, decompositions, nalgebra, ndarray `dot`), and lane-wise arithmetic on SIMD vectors | Dotted broadcasts (`a .+ b`); explicit reductions (`sum`, `maximum`, `.sum()` on SIMD lanes) are `fold`/`min_max` sites |
| R-EXCL-10 | Doc-comment code (Rust doctests, Julia docstrings, Swift DocC snippets) in v0 | Examples directories (`code_role: example`) |
| R-EXCL-11 (v2) | Calls of third-party library functions and methods that the tables do not list, with a known external receiver type or as free functions (GLib `g_strdupv`, CPython `PyList_SET_ITEM`, a `quote!` repetition, a futures combinator not in the tables) | Third-party operations listed in the tables (itertools, rayon, swift-algorithms, swift-collections, Qt containers, Eigen fixed-size access, …) are sites like standard-library ones |
| R-EXCL-12 (v2) | A whole-range identity view that is not consumed by another stage (`assert_eq!(x, &v[..])`, `f(&mut buf[..])`, `std::span<const int>(v)` passed on): R-CANON-0 removes it and nothing remains (passing the container itself) | A whole-range view consumed by a stage is removed and the stage's site remains |

**R-SCOPE-TEXT (v2, rewritten).** String operations are sites (`structure.class = string`).
- **Pattern operands are sources; constant operands are not.** The needle of a search
  (`search_subseq`, `find`/`contains` with a sequence argument, `split` by a substring,
  the pattern of an eager `replace`), the pattern of a prefix, suffix or equality test
  (`starts_with`, `hasPrefix`, `ends_with`, `endswith`) and the character set of a
  set-search (`find_first_of`) are sources, literal or not, with the R-OP row's
  requirement. Separators of a join, replacement strings, literal operands of a
  concatenation, padding and format strings are constant operands, not sources.
- **find versus search_subseq** is decided from the **argument**: a single element (a
  character literal, a variable of the element type, a predicate) gives `find`; a sequence (a
  string literal, a variable of string type) gives `search_subseq`. A one-character string
  literal is a sequence (Swift `contains(".")`, C++ `find(".")`); a character literal
  (`'.'`, Swift `Character(".")`) is an element. Front ends report the argument's kind.
- **Regular expressions:** matching a regex against a string (`occursin(r"..", s)`,
  `Regex::is_match`, `s.contains(/../)`, `std::regex_search`) is `search_subseq` with the
  haystack as the only source (`Δ{multi, sequenced}`; J8); the regex is not a source.
- **`text_op`** is `true` exactly for these ops on a `string` source: `search_subseq`,
  `split`, `trim`, `replace`, the R-CANON-21 transformations (`flat_map` with `text_op`),
  and `find`, `contains`, `compare` whose argument is a string, a character set or a
  character-class predicate; `false` for everything else (`concat`, `append`, `flatten` of
  strings, `size`, element access, iteration, `collect`).

## 3. Context rules

**R-CTX-ROLE (code role).** Decide from path first, then markers; first match wins.
**(v2)** Path segments and file-name patterns match **case-insensitively** (`Example/`,
`Examples/`, `Demo/`, `TESTS/` match like their lowercase forms); a segment ending in
`.playground` (Swift playgrounds) is `example`; `Samples` and `Sample` match `samples`.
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
`node_modules`, `.build/checkouts`, `Pods`, `Carthage`, **(v2)** `contrib`, `3rdparty`,
`extlibs`, or a directory whose name is a library name followed by a version number
(`zfp-0.5.5`, `lua-5.4.6`, `boost_1_84_0`: a segment matching `^[A-Za-z][A-Za-z0-9_.+]*[-_]v?[0-9]+([._][0-9]+)+$`); matching is case-insensitive; or the path is a git submodule
(`.gitmodules`); or the file is byte-identical to a file of a known upstream
(F level only). Vendored sites are recorded and excluded from primary counts.

**R-CTX-GEN.** `generated = true` if within the first 20 lines a comment contains
`generated` together with `do not edit` / `DO NOT EDIT` / `automatically` /
`@generated` (any case); **(v2)** or a comment in the first 20 lines contains `Generated by`
followed by a tool name (`Generated by Cython 0.29.13`, `Generated by the protocol buffer
compiler`, `generated by bindgen`; any case); or the name matches `*.pb.{cc,h}`, `*_pb2.*`, `*.g.*`,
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
**(v2) Arguments of macros defined outside the repository.** They are user code
(`context.macro = argument`) for the standard-library macros of the four languages and for
the macros the tables list as evaluating their arguments (logging and assertion macros,
`@threads`, `@distributed`, `@inbounds`, `@views`, `@.`, `@test`, `@time`, `tracing::info!`,
`anyhow!`, …). For macros the tables list as **non-evaluating** (template and DSL macros:
Rust `quote!`, `html!`; Julia `@sym`, `@variables`, `@formula`; their arguments are syntax
that the macro reinterprets) the tokens are not sites; a lazy pipeline or view handed to such a
macro escapes (`passed_unknown`). For an external macro the tables do not list, a candidate
inside its arguments is `undetermined` (basis `external_macro`) in Julia, whose macros
receive unevaluated syntax, and user code in C++ (textual substitution), Rust and Swift (their
macros receive expressions that are normally evaluated).
**(v2) Expansion-time code.** In a Julia `macro` definition, a Rust procedural-macro crate or
a Swift macro implementation, code outside the quoted template runs when the macro expands,
on syntax objects; it is ordinary code (`macro: none`) and its sites are recorded like any
other. Only tokens inside the quoted template (`quote … end`, `:( … )`, `quote! { … }`) that
appear in expansions get `macro: body`.

**R-CTX-HEADER.** Sites in files reached by `#include` have `header = true`; an analyzer
that sees the header in several translation units emits the record once per anchor
(deduplicate by anchor; if the records differ only in instantiation-dependent fields,
keep the definition record and emit instantiation records).

**R-CTX-GENERIC (v2, condition rewritten).** A site is in a generic definition if the
**sequence type** of one of its sources depends on a type parameter. The sequence type is
the type whose capabilities `provided` describes: the container, view, range or iterator
type itself, not its element type. It depends on a type parameter when it **is** a type
parameter or an `auto`/`impl Trait`/`some P`/`any P` parameter type (C++ template parameter
or `auto` parameter, including generic lambdas that are not inline, see below; Rust generic
parameter or `impl Trait` argument; Swift generic parameter, `some P`, `any P`), or a member
type of one (`T::container_type`, `C.SubSequence`). It does **not** depend on a type
parameter when only the element type does: `std::vector<T>`, `T values[5]`, `T* p`,
`Vec<T>`, `&[T]`, `[T]`, `Array<T>`, `Vector{T}`, `Matrix{T}`, `Dict{K,V}`, and nested
generic types such as `Vec<Individual<G>>` are concrete sequence types (class from §5.3,
`provided` from §7, no `declared`), whatever `T` is. A stage that converts a generic receiver
to a concrete sequence type starts a concrete source (`s.as_ref()` with `S: AsRef<[T]>` yields
`&[T]`, class `slice_view`; `collect(x)` yields a `Vector`; `reader.lines()` yields `io`).
**Julia.** A source is generic iff its value is (i) an argument that is untyped, annotated
`Any`, an abstract container type (`AbstractVector`, `AbstractArray`, `AbstractString`,
`AbstractDict`, `AbstractRange`) or a method type parameter bound to one (`x::T where
T<:AbstractVector`), (ii) a local that aliases such an argument without conversion, or (iii) a
field of such an argument, or of a struct whose field is declared with such a type. A local
computed from a generic argument by an operation with a known result class (`collect`,
`1:n`, `zeros`, `similar` of a concrete type, `copy` of a concrete type) is concrete and
takes that class; a field declared with a concrete parametric type (`θ::Array{T,2}`,
`colptr::Vector{Ti}`) is concrete. `dynamic: true` for (i) with an abstract or `Any`
annotation and for untyped arguments. Then:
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

**R-CTX-COND (conditional compilation) (v2).** Sites in every branch of conditional
compilation (`#if`/`#ifdef`/`#else`, `#[cfg(..)]` items and blocks, Swift `#if`, Julia
`@static if`) are recorded, whichever branch a particular build would compile, with
`context.conditional = true`. A statement split across branches is recorded from each
branch's own text. (Front ends that see only the active branch report the branches they see;
the comparison counts the others as information misses, not errors.)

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

**R-SCOPE additions (v2).**
- **Known callees.** The standard libraries of the four languages, the operations in the
  tables, and the **ISO C standard library** functions called from any of the four
  languages (`strlen`, `memcpy`, `memset`, `memcmp`, `fprintf`, `printf`, `fwrite`, `qsort`,
  `strcmp`, …; C++ `<cstring>`/`<cstdio>`/`<cstdlib>`, Rust `libc::` items of those names,
  Swift `Glibc`/`Darwin` imports of those names, Julia `ccall(:memcpy, ..)`) are known library
  operations: passing a raw view or pointer to them is not an escape. POSIX and every other C
  API (`open`, `write`, `syslog`, HDF5, jansson, CPython, project functions) are unknown
  callees: `passed_unknown`.
- **External macros.** A lazy pipeline, view or position handed to a macro defined outside
  the repository that the tables list as non-evaluating, or that the tables do not list in
  Julia (R-CTX-MACRO), escapes `passed_unknown`.
- **Consumption of escaping sites by family.** For library and access sites an escaping site
  has `consumption.mode` `lazy_escape` (a lazy pipeline, slice or other view) or `position`
  (an iterator, index or raw pointer: R-OP `raw_view`). **Loop and recursion sites keep
  their own mode** (`loop`; a recursion's mode from its result) and record the escape only in
  `escapes`/`escape_kinds` (a loop that passes its index and the source to a project function,
  W24); a `multi_use` site keeps `multi_use` when one of its uses escapes. This settles the
  v1 conflict between R-SCOPE and the validator's `LOOP-CONSUMPTION` rule.
- **Size of an escaping lazy site.** "`size: none` unless a stage of the site exhausts the
  source" concerns the exhaustion part of `finite` (R-SIZE-1). A stage that needs the back end
  keeps its `finite` (R-SIZE-2): an escaping lazy `reverse` needs `Δ{reverse_only, finite}`.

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
2. **Retraversal (v2: an explicit step with a trace).** All traversal sites in one function
   whose sources are the same value get the same `retraversal_group` and at least `passes:
   restartable` (each needs a fresh traversal from the start). Because the pilot showed that
   this step is the one most often skipped (18 of the 66 adjudicated labeller errors), it is
   done as a fixed procedure for **every** traversal site, and its result is recorded so that a
   validator can check it:
   - **P1 (which sites count).** Traversal sites are the sites of `kind_family` `library`,
     `loop` and `recursion`. Access sites (size queries, `is_empty`, element accesses, slices,
     raw views, structural operations) are not traversals, nor is a keyed lookup. Within a
     traversal site, only sources with role `input` or `inout` count: a `sink` that is only
     written or appended to is not traversed.
   - **P2 (same value).** Two source expressions denote the same value when they are the same
     local or parameter not reassigned between the two sites in source order (mutation through
     a method, such as `removeFirst(2)`, is not reassignment), the same field path of the same
     object (`self.items`, `a.b.c`) not assigned in the function between them, or an alias
     visible in the function (a reference or pointer bound to it, a slice or view of it, a
     `let` of it). A call or keyed lookup in the source expression (`headers[.setCookie]`,
     `f(x)`, `m[k]`) yields a fresh value at each evaluation and is never the same value as
     another evaluation, unless its result is bound to a local. Sites in different branches
     of a conditional are grouped (J13).
   - **P3 (record).** Every traversal site records `retraversal_with`: the anchors of all
     other traversal sites of the same function that P2 matches to one of its `input`/`inout`
     sources (also those outside the labelled region), or `[]`. A non-empty list goes with a
     `retraversal_group` id shared by those sites; an empty list with none. Each grouped
     source has at least `restartable`.
   - **P4 (re-run by an enclosing loop).** A traversal site inside the body of a loop (or of a
     closure or comprehension body that runs once per element) re-traverses its source on
     every iteration when that source is defined outside the enclosing body (it is not
     created anew in each iteration): `restartable`, and `rerun: true` on the site. This
     covers an inner loop over a source unrelated to the outer loop (a cartesian product,
     `for x in a { for y in b { … } }`: `b` restartable) as well as the same-source nests of
     `R-RW-11`. It does not apply when the enclosing loop provably runs at most once (it
     ends with an unconditional `break`/`return`).
   - **P5 (others).** `cycle`, the second input of `product` and a lazy pipeline consumed twice
     (`multi_use`) also need `restartable`.
   A validator checks P3 mechanically (schema §3, `RETRAV-*`): two traversal sites in one
   labels file with the same `function` and the same source `expr` must share a group, a group
   needs two members or a `retraversal_with` entry outside the file, and grouped sources need
   `restartable`.
3. `multi` if the site produces a position used later to revisit the source
   (`R-RESULT`), or receives one from another site (a held position, R-UNIT-6).
   **3a. Continuation (v2).** A site that **continues** a cursor left by an earlier traversal of
   the same source (R-UNIT-6: the same iterator, index or iteration state, resumed without
   being copied, compared other than with the end, or used to revisit) does not receive a
   held position: neither site gets `multi` or `equality` for it. The earlier site stops early
   (`early_exit` `data` or `count`), the continuing site follows the usual rules (`finite` if
   it runs to the end). Together the two sites are one forward pass, which a single-pass
   source supports (`while (it != e && *it == ' ') ++it; for (; it != e; ++it) …`; a tail loop
   after a word loop over the same index). Continuing sites are not a retraversal (P2 matches
   them, but they get no group: record the earlier site in `continues`).
4. `multi` if the site keeps two cursors into the same source at once, other than the
   converging pair of `R-RW-6` (read/write compaction, slow/fast, lead/trail window).
4a. **(v2)** A constant-offset write behind the read position in a loop (`a[i] = f(a[i+1])`,
   `Zt[j, i+1] = w * Zt[j+1, i+1]`) is a second cursor (write behind read), not a buffer:
   `R-RW-7` covers reads only.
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
5. **(v2) `back` and `last` depend on what the source provides.** Taking the last element
   needs `Δ{reverse_only, finite}` when the source provides a reverse direction (or the
   provided direction is unknown: the conventional reading, as `R-ACC-CONV`; record
   `R-DIR-CONV`); when the source provides only `forward` (a Rust `Iterator` that is not
   `DoubleEndedIterator`, a Swift `Sequence` that is not a `BidirectionalCollection`), the
   operation walks to the end and needs only `Δ{finite}` (the site already pays the walk,
   R-REQ-0's last paragraph).
6. **(v2) Descending index loops that do not start at the last position.** A loop whose index
   decreases from a start that is not the last position (`for i in (0..=s).rev()` with `s` a
   parameter, `for (i = n-1; …)` with `n` not the source's size) starts with a jump to an
   interior position: `R-ACC-1`, direction `forward`, and `early_exit: count` (it stops at the
   front after a number of elements that is not the length). A start at the last position
   minus a constant is `R-RW-5` plus `R-RW-7`.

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
   parameter of a C API, `memcpy`, SIMD loads). **(v2)** Also an implicit conversion of an array to a pointer: Swift
   `&array` (or an array) passed to an `UnsafePointer`/`UnsafeMutablePointer`/`UnsafeRawPointer`
   parameter, a Julia array passed to `ccall` as `Ptr{T}`/`Cstring`, a C array decaying to a
   pointer argument of a C function; each is a `raw_view` site anchored on the converted
   argument's first token (R-ANCHOR-8).
4. Structural operations at an integer offset whose own cost is Θ(n) on the provided
   source (vector insert/erase in the middle) do not require `random` for locating the
   offset.
5. **(v2) Index expressions outside the affine form.** An index that is not an affine
   function of loop variables with constant coefficients (bit operations, shifts, a modulo
   other than the wrap-around of R-LOOP-3a, a value read from an element, a hash) is a
   jump: R-ACC-1 applies (`random` iff provided random; `R-ACC-CONV` when unknown), never
   `access: unknown`.
6. **(v2) Fixed-size sources.** The rule is applied to the source's provided access whatever
   its length, also for a constant-size array (`CHARS[k]` on a 16-element table): the
   record describes the operation on the type, and `structure.extent` lets analyses set
   fixed-size sources aside (J28).

**R-SIZE (size).**
1. `finite` if the site runs to exhaustion on every path (`early_exit = none`). **(v2)** A
   source whose provided size is `infinite` (a `RangeFrom`, `countfrom`, `iota(0)`, a
   listener's `incoming()` and other sources the tables mark infinite) gets `none` instead:
   the site cannot rely on an end that never comes (as `R-ZIP-FIN` already does for lockstep
   inputs).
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
0. **(v2)** Integer offsets that were not produced by a site of the same source in the same
   function (parameters, counters, `pos + 2`) are offsets (`R-ACC`), not positions, and a
   continued cursor (R-PASS-3a) is not a received position.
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
   **(v2)** "Iterator pairs of C++ algorithms" means pairs equal to the whole range or to
   `begin + k`/`end - k` offsets only: an iterator pair in which one end is a held position
   (a received iterator, or a position produced by another site: `std::find(it, key_end, c)`
   with `it` a parameter) delimits a sub-range and is a received position (R-POS-1,
   R-PASS-3).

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
**(v2) Which element writes mutate the source.** Writing a field of an element, or calling a
mutating method on it, mutates the source (`assign`) only when the element is stored in the
container (inline value types: C++ class objects, Rust structs reached through `&mut`/
`IndexMut`, Swift structs and enums, Julia immutable structs written through `setindex!`).
When the elements are references to objects stored elsewhere (Swift class instances, C++
pointers and smart pointers, Rust `Rc`/`Box`/`&T`, Julia mutable structs, Java-like
handles), the write changes the referenced object, not the container: mutation `none`
for that write. A method call mutates when it is declared non-`const` (C++), takes
`&mut self` (Rust) or is `mutating` (Swift); when its declaration is not visible in the
repository, the call is not recorded as a mutation (mutation is recorded only where the
code shows it). An access site whose only effect is such a mutating call is `index_write`
(role `inout`); writing a whole element (`v[i] = x`) without reading it is `sink`. Writes
to the elements of a row of a nested container (`dp[i][j] = x`) are `assign` on the row
source (the inner site) and, by the field rule, on the outer container.

**R-ELEM (element).** `reference` iff the address, borrow or identity of an element
outlives the step that read it: collected (`Vec<&T>`, `std::vector<T*>`), stored,
returned (`T&`, `&T`, `T*`), compared by address. Otherwise `value`. **(v2)** Borrowed
sub-sequences (`&str` pieces from `split`, `chunks`, `windows`, `Substring`s, `SubArray`s)
are views of the source, not element references: collecting them gives `value` (their
lifetime ties them to the source, but no element's identity is used); collecting borrows of
the elements themselves (`Vec<&T>`, `Vec<&&str>` from a set of `&str`) gives `reference`. Never `proxy` or
`transient`. **R-ELEM-2**: a `transient` provided element satisfies `value` if the site
uses each element only within the step that read it, or copies it (copyable type);
record `R-ELEM-2` in `rules` when relying on the copy.

**R-ORDER (order).** Decide each input source's `order` by the first of these steps that
applies (v1 rewrote this rule into ordered steps; the definition behind it is R-REQ-0: would
the values the site returns or writes change if the source enumerated the same elements in
another order).
**Principle used to settle every order question (v2).** A site depends on the enumeration
order only through operations that use it: **enumerative** operations consume elements in
the order the source yields them and place or select results by their rank in that order
(`map`, `collect`, comprehensions, eager adaptors, appending, `find`, `take`, `split`,
`back`/`last`/`first` of a pipeline); **positional** operations address elements by their
position or index, so that the result is the same whichever order a traversal visits them
in (`out[i] = f(a[i])`, dotted broadcasts, in-place maps, `v[i]`, `v.back()` on a container,
gathers `v[idx[k]]`). O2 and O3 are the positional cases, O4 and O5 the enumerative ones.
- **O1 sorted**: `binary_search`, `merge` (sorted merge and sorted set algebra), and the
  recognised `binary_search` loop idiom. Preconditions of other hand-written algorithms
  (two-pointer sum on sorted input) are **not** recorded (§7, J12).
- **O2 positional element-wise output → none.** If every value the site writes goes to the
  position of the input element(s) it was computed from — `out[i] = f(a[i], b[i])` with one
  index, an in-place `map`, a binary `transform` writing back into one of its inputs, a
  dotted broadcast, a for-each over a `zip` writing through one zipped element, a parallel
  `transform` — every input of that computation is `none`, zip and broadcast partners
  included: each output position depends only on the inputs at the same position. (W14
  follows this step; v0's W14 said `sequenced`.) **(v2)** "A dotted broadcast" means every
  broadcast, in place (`y .= f.(x)`) **or** producing a new array (`f.(v)`, `v .+ 1`): a
  broadcast computes `result[I] = f(v[I])` by index. An eager `map(f, v)`, `collect`, a
  comprehension and every eager adaptor are enumerative and follow O4, also in Julia where
  `map(f, v)` and `f.(v)` give equal arrays for a `Vector` (J23b). **(v2)** O2 applies only
  when each output position equals the position of **every** input element it is computed
  from, by the same index: an output computed from neighbours at offsets (`(b[1:end-1] .+
  b[2:end]) ./ 2`, `out[i] = a[i+1] - a[i]`) is a `window` and follows O5.
- **O3 access sites → none.** `index_read`, `index_write`, `front`, `back`, `size`,
  `is_empty`, `raw_view`, `swap_elements`, `insert`, `erase`, `append` address one position
  or the whole container and carry `none`; the order of the container is not a traversal
  property (convention, §7 J22). **(v2)** O3 covers access **sites** (`kind_family:
  access`): the same ops as the last stage of a pipeline select by rank and follow O5. A
  one-element `append` access site is O3 `none` for its sink; a library-family `append` of a
  sequence (`extend`, `append(contentsOf:)`, `s += t`) gives its **input** `sequenced` by O4
  (the R-OP row), its sink `none`. **(v2)** A source that a site reads only at computed
  positions (a data-dependent jump `a[idx[i]]`, a gather, `a[k]` with `k` from another
  source) and never traverses is addressed positionally: `none`.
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
  **(v2)** Also: `split` (pieces are runs of adjacent elements, like `group`) and `trim`
  (which elements are dropped depends on their place); `back`, `front`, `nth` and `index_read`
  as a **stage of a pipeline** after another stage (`s.split(",").last`, `split(s)[end]`,
  `components(separatedBy:).last`), whose selected element is the one at a rank of the
  enumeration. The order dependence passes through an eager intermediate (R-PROP), so
  `split` (eager) followed by `last` gives the string `sequenced`.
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
  - **(v2)** operations whose output order is unspecified by contract: futures
    `buffer_unordered`, rayon `par_iter().collect()` into an unordered container, Swift
    `TaskGroup` results consumed in completion order, `std::reduce`: `none` (a different
    enumeration order gives an allowed result).
  - **(v2)** The list is closed: a loop body statement that is not on it (a call that is its
    own site, an append to a sink, a field write through a reference element, I/O) makes the
    loop `sequenced` (O7).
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
element result (`scalar`, no position requirement). **(v2)** A `raw_view` site always has
`consumption: position` (the pointer is a contiguous iterator, also when it travels with a
length), whether the pointer is passed to a callee, stored, returned or used locally; its
R-OP row is complete: R-RESULT adds no `multi, equality` to it (contiguous access already
provides ordered pointer positions). Whether it escapes is decided by R-SCOPE (ISO C
functions are known callees).

**R-EXIT (early exit).** **(v2)** An exit counts only if after it the program continues
normally in the caller or after the loop: `break`, `return`, `goto` out of the loop, `throw`
and Julia `error(..)`/`throw(..)`, Rust `?` and `return Err`, Swift `try` of a throwing call
inside a throwing function. Assertion failures and aborts (`assert`, `assert!`,
`assert_eq!`, `debug_assert!`, `@assert`, `precondition`, `fatalError`, `panic!`,
`unreachable!`, `abort()`, `unwrap()`/`expect()`/`!` on an absent value, `@test` failures
recorded by the test framework) end the program or test abnormally and are, like library
bounds checks (R-REQ-0 item 1), **not** exits. An exit is element-dependent when its
condition, or the arguments of the throwing call, read an element of a source of the site or
a value computed from one; an exit that depends on no element (an I/O error in `try
write()` with no element argument) is not recorded. Then: `data` if the traversal can stop
because of element values (`break`/`return`/`throw` under a condition depending on
elements, `?` in a loop or `try_fold`, `try f(x)` with `x` an element, short-circuiting `find`/`any_all`/`contains`/`compare`/`take_while`/
`is_sorted`, **every `binary_search`** (library or idiom: it stops when the bisection,
driven by element comparisons, ends), and a sorted `merge` intersection, which stops when
whichever input the data exhausts first ends); `count` if it can stop after a number of elements not equal to the source's
length (`take(k)`, a loop bound `i < k` that is not the source's size, `zip` with a partner
known to be shorter or longer, e.g. provided `infinite`; a `slice` whose upper bound is a
variable); `data_and_count` if both; `none` otherwise (a `zip` of inputs not known to differ
in length is `none`; a constant `drop_last` is `none`, `R-RW-12`). **Access sites** (kind
`access`) always have `early_exit: none`, **(v2)** standalone slices included (R-UNIT-9:
a slice that feeds no stage traverses nothing; the R-OP `slice` row's `count` concerns a
slice that is a stage of a traversal). **(v2)** A short-circuiting terminal after an **eager**
stage (`all(y .== yg)`, `"x" in [f(c) for c in xs]`) does not stop the traversal of the
sources, which the eager stage has already exhausted: `early_exit: none` (and `finite` by
R-SIZE-1). The early exit is a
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
**(v2) Descending lockstep index loops.** In an index loop that runs from the last position
of one source down to the first and reads several sources with the same index, the source
whose size gives the start (`i = a.size()`, `for i in (0..a.len()).rev()`, `length(a):-1:1`)
gets `Δ{reverse_only, finite}` (R-RW-5); every other lockstep source gets
`Δ{reverse_only, exact}` (its back must be aligned with the first source's by count), unless
R-LOOP-4 shows its length to be the same expression (the same creation length), in which
case it also gets `Δ{reverse_only, finite}`.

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

**R-DISJ (incomparable alternatives) (v2, tie-break order corrected).** When two
incomparable vectors both meet `R-REQ-0` (drop the last k: `exact` size or `reverse_only`;
`back`: `random` + `exact` or `reverse_only` + `finite`; in-place partition: `multi` forward or
`single` + `double_ended`), record the one that is lower on `access`; if equal, lower on
`size`; if equal, the one with fewer axes above baseline; if equal, the one lower on
`direction`. (v1 said "fewer axes, then direction", which contradicted the table's own
`back` and `drop_last` rows; the corrected order reproduces every row marked "(R-DISJ)".)

**R-PAR (parallel execution).** **Every source** of a parallel site, sinks included (each
worker must jump to its part of the output as well as of the input) (C++ execution
policies other than `seq`, `Threads.@threads`, **(v2)** `@distributed` and `pmap` (Julia
`Distributed`), rayon `par_iter`, `DispatchQueue.concurrentPerform`) gets `Δ{multi, random, exact}` in addition to what the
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
| `index_read`, `front` (constant k) | `Δ{}`; **(v2)** a constant offset from the end (`args.from_end`, `v[n-2]` with `n` the size, `v[end-1]`) as `back`: `Δ{reverse_only, finite}` | same (from the end: `Δ{finite}`) | random | |
| `back` | `Δ{reverse_only, finite}` (R-DISJ over `exact`+`random`); **(v2)** `Δ{finite}` when the source provides only `forward` (R-DIR-5) | `Δ{finite}` | random | order: O3 as an access site, O5 as a pipeline stage |
| `slice` (variable bounds), as a **stage** | `random` iff provided random (R-ACC), else `Δ{}`; `sequenced` (O5); followed by the consumer's needs; `early_exit: count` when the upper bound is variable | `Δ{sequenced}` | random | |
| `slice`, **standalone** (R-UNIT-9, access) | `random` iff the lower bound is `variable` and provided random (R-ACC), else `Δ{}`; `+reverse_only, finite` for a variable offset from the end; order `none` (O3); `early_exit: none` | per M1–M6 | random | consumption `view` (used locally), `lazy_escape` (escapes), `materialize` for an eager copy (`substr`, R-CANON-16) |
| `size` | `Δ{exact}` | `Δ{finite}` | exact | |
| `is_empty` | `Δ{}` | same | | |
| `raw_view` | `Δ{contiguous, exact, reference}` (+ `assign` when the callee or the code writes through the pointer) | same | contiguous | **(v2)** `consumption: position` always; no R-RESULT addition; escape by R-SCOPE (ISO C known). Implicit conversions (Swift `&array` to an `Unsafe*Pointer` parameter, an array argument converted by Julia `ccall`) are raw views anchored on the converted argument's first token (R-ANCHOR-8) |
| `map`, `filter`, `filter_map`, `inspect`, `view`, `enumerate`, `take`, `take_while`, `drop` (constant), `drop_while`, `intersperse`, `split` (lazy) | `Δ{}` + propagation (R-PROP); order by R-ORDER (**(v2)** `split`, `take`, `drop`, `take_while`, `drop_while` are `sequenced` by O5) | same | sequential | with a substring separator, `split` also has the pattern as a source (`Δ{multi, sequenced}`, R-SCOPE-TEXT) |
| any of the above with `form: eager` | `+finite` only if exhaustive (an eager `take(k)` over an infinite source stays `size: none`, I30); `+sequenced` if the eager output is the site's result and is order-preserving (O4; into hash containers: no `sequenced`); an eager intermediate consumed inside the site follows `R-PROP` | same | sequential | |
| `map` (`in_place`) | `Δ{finite, assign}` | `Δ{finite, assign}` | sequential | |
| `drop` (variable k), `step` (variable stride) | R-ACC | `Δ{}` | random | |
| `drop_last` (constant k) | `Δ{}` (R-RW-12) | same | Rust/Swift/Julia slicing: random | |
| `drop_last` (variable k) | `Δ{reverse_only, finite}` (R-DISJ) | `Δ{finite}` | | |
| `step` (constant) | `Δ{sequenced}` (O5) | same | random on arrays | |
| `chunk`, `group` | `Δ{sequenced}` if each chunk/group is consumed once, in order, element by element or materialised; `Δ{multi, sequenced}` if a chunk is retained, measured, indexed or traversed twice | `Δ{sequenced}` | Rust `chunks`, Julia `Iterators.partition`: random (slices/views) | judgement J5 |
| `window` | constant k: `Δ{sequenced}` (R-RW-7); variable k: `Δ{multi, sequenced}`; window passed on as a slice: `+contiguous` | `Δ{sequenced}` | Rust `windows`: contiguous | EoP adjacent compare (no copy) is forward |
| `flatten`, `flat_map` | outer `Δ{}` + propagation; `inner_required` `Δ{}` (+`finite` if exhaustive; **(v2)** `+sequenced` when the outer input gets `sequenced` by O4, i.e. the flattened output is the site's order-preserving result: the inner order is observable there as well) | same | | joins: R-CANON-15 |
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
| `insert`, `erase` | `Δ{structural}`; at a held position: `+multi, equality`; at the back (`pop`, `removeLast`, `pop!`): `+reverse_only, finite` **(v2: `finite` added, R-SIZE-2)** | per M1–M6 (pop: `Δ{finite, structural}`) | | R-ACC-4 |
| `resize` (v2) | `Δ{structural}` (shrinking erases, growing appends; `structural` provided satisfies `append`) | same | | |
| `fill`, `replace` | `Δ{finite, assign}` | same | | |
| `copy` | input `Δ{finite}` + `sequenced` unless O2 applies (a positional copy such as a broadcast `a .= b` is `none`) **(v2)**; sink `Δ{assign}`; **(v2)** an output-stream sink (`ostream_iterator`, a `Write` sink) is class `io` with `Δ{append}`, consumption `in_place` | same | | EoP copy forward: `Iterator` in, `Iterator` out |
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
| `merge` | each input `Δ{sorted}`; union/merge exhaustive: `+finite`; intersection: R-ZIP-FIN; **(v2)** sorted difference `a − b`: `a` `+finite`, `b` none; symmetric difference: both `+finite`; `includes`/`is_subset`: `early_exit: data`, none per input, `joint.finiteness = any` | same | sequential | EoP merge copy: `Iterator` |
| `set_algebra` | each input `Δ{finite}`; **(v2)** bulk insertion or removal of a sequence's elements into or from a hash container (`merge!(d, d2)`, `HashSet::extend`, `formUnion`, `CharacterSet.remove(charactersIn:)`, `m.insert(b, e)` on a map): the argument is an input `Δ{finite}`, the target a `sink` with `Δ{structural}` (keyed insertion is not traversal) | same | | |
| `find` with a set argument (v2) (`find_first_of`, `find_last_of`, `find_first_not_of`, `strpbrk`, Rust `find(&[..][..])`/`find([..])`) | haystack as `find` (`find_last` for `_last_`); the set is a source `Δ{restartable}` (scanned again for every element; a hash-set argument used with `contains` is keyed, not a source) | haystack as `find`; set `Δ{}` | | `text_op` on strings |
| `trim` (v2) | both ends or the end: `Δ{finite, sequenced}` (the end is found by a forward scan that remembers the last kept element, R-RW-13); start only: `Δ{sequenced}`, `early_exit: data` | same | Rust/Julia/Swift scan back from the end: reverse_step / double_ended | O5 |
| `replace` (eager) (v2) (`str::replace`, Julia `replace(s, p => r)`, Swift `replacing(_:with:)`) | haystack `Δ{finite, sequenced}`; with a sequence pattern: haystack `Δ{multi, finite, sequenced}` and the pattern a source `Δ{multi, sequenced}` (as `search_subseq`, J8); the replacement is a constant operand | haystack `Δ{finite, sequenced}`; pattern `Δ{sequenced}` | | `text_op` |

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
**R-LOOP-3a (wrap-around neighbours) (v2).** In a loop over `a`, `a[(i ± c) % n]` (also
`mod1(i + c, n)`, `(i + c) % a.size()`) with `c` constant and `n` the size of `a` (a size query
or a local holding one) is `R-RW-7` with a buffer of the first `c` elements kept for the wrap:
no jump, and the size is used as end detection (R-RW-3), not as an absorbed size (no `exact`).

**R-LOOP-4 (bounds) (v2, rewritten).** Decide whether the loop (or loop nest) visits its
source up to the end, so that `early_exit` is `none` and R-SIZE-1 gives `finite`, or only a
prefix, so that `early_exit` is `count`. Write the loop as visiting positions `first …
last` (inclusive; `last` = bound − 1 for `<`, `..`, `..<`; `last` = bound for `<=`, `..=`,
`...`, Julia `a:b`). The loop reaches the end of source `a` if one of these holds:
1. **Size query.** The bound is a size query of `a` (`i < v.size()`, `0..v.len()`,
   `1:length(v)`, `eachindex(v)`, `a.indices`, `axes(A, d)`, `size(A, d)` for the dimension
   indexed, `lastindex(v)`), directly or through a local assigned once from it, or an
   expression derived from it that still reaches the end: the size itself plus or minus a
   constant that is compensated by the start (`for i in 1..len` reading `a[i-1]`), or, in a
   nest that indexes `a` jointly as `a[i*k + j]`, `size ÷ k` for the outer bound with `k` the
   inner bound (`rows = a.size() / cols`; I57/I58). Any other derived bound (`len/2`, `n - 1`
   reading `a[i]` up to `n - 2`) is a prefix.
2. **Creation length (v2).** `a` is created in the same function, or declared as a C array,
   `std::array`, `[T; N]` or fixed-size field with a length visible in the repository, by an
   expression with a length operand `E` (`T a[E]`, a VLA `T a[E]`, `new T[E]`,
   `malloc(E * sizeof(T))`, `calloc(E, sizeof(T))`, `std::vector<T> a(E)`, `vec![x; E]`,
   `[x; E]`, `Array(repeating: x, count: E)`, `[T](repeating:count:)`,
   `zeros(E)`, `Vector{T}(undef, E)`, `Array{T}(undef, …, E, …)` and `zeros(…, E, …)` for the
   dimension indexed, `falses(E)`), no variable in `E` is assigned between the creation and the
   loop, no structural mutation of `a` lies between them, and the loop's visited count equals
   `E`: the bound (exclusive) or `last + 1` (0-based) / `last` (1-based, from 1) is spelled
   like `E` after removing whitespace and redundant parentheses and folding integer literals
   (`n1 + 1 - 1` is `n1`). No other algebra is done.
3. **Lockstep partner.** The bound is the size (by 1 or 2) of another source read in lockstep
   with the same index (R-LOOP-6, `R-ZIP-FIN`).
Otherwise the traversal is a prefix: `early_exit: count`, no `finite`. In particular a bound
that is a parameter or a field not tied to `a`'s creation, a literal that is not `a`'s declared
length, or the separate length parameter of a pointer parameter (`f(const double* p, size_t
n)`) gives a prefix, even when documentation or every caller makes it the whole buffer: a raw
pointer provides no size (class `raw_buffer`, provided size `none`), so a site over it never
requires `finite` from it. A loop over a reversed index range (`reverse(eachindex(a))`,
`a.indices.reversed()`, `(0..n).rev()`) is the shape of the index sequence (`R-RW-5`), not a
`reverse` stage; for a descending loop the same tests apply to its first visited position
(R-DIR-6). A bound re-evaluated each iteration while the body changes the source's size makes
the site traverse a changing sequence: record the body's mutation (`append`/`structural`) and
decide passes from the remaining rules. (v1's J27 is settled by item 2; what remains is item
1's list of derived bounds.)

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
`map` (`out[i] = f(a[i])` or `push(out, f(x))` for every element; **(v2)** also appending a
sequence computed from each element, `s.push_str(&f(x))`, `out += g(x)` on a string or array,
`append!(out, f(x))`, and writing through a secondary cursor `out[k++] = f(a[i])` for every
element), `filter` (conditional push, **(v2)** or conditional write through a secondary cursor;
`fold` is for scalar accumulators only, never for an accumulator of a sequence type), `reverse` (converging swap), `compare` (lockstep or converging
comparison with early `false`), `binary_search` (`lo`, `hi`, `mid = lo + (hi-lo)/2` or
`(lo+hi)/2`, one of `lo`/`hi` set to `mid`±1 each iteration), `fill` (assign one value to
every element). The idiom does not change `required`, except `binary_search`, which
takes the `R-OP` row (including `sorted`). **(v2)** Parallel or asynchronous execution does
not change the idiom (a `Threads.@threads` loop `out[i] = f(a[i])` is `map`, as I49). **Recursion
sites** use the same list read on the recursive structure: `fold` when the function combines
the head (or a constant number of end elements) with the recursive result on the rest by a
binary operation (`s[0] + f(&s[1..])`); **(v2)** `compare` when it compares the heads of two
sequences and returns `false` (or an error) on a mismatch before recursing on the rests;
`find`/`any_all` when it returns on a matching head; `null` for split recursion (`max(f(l),
f(r))`) and anything else. A recursion
site has one stage, `for_each` with form `terminal`.

**R-REC (structural recursion).** A function with a sequence parameter `s` that calls
itself with an argument derived from `s` is one site (kind `recursion`, anchored at the
first recursive call); the base-case emptiness or size test and reads of the head or of
a constant index belong to it. Derivation by dropping a constant number of elements from the
front (`&s[1..]`, `s.subspan(1)`, `s.dropFirst()`, `@view s[2:end]`, `s[2:end]`) is a
forward traversal (`Δ{}` + `finite` if the base case is emptiness **(v2)** and no other exit
depends on element values: a recursion that also returns on a mismatch has `early_exit:
data` and no `finite`, by R-SIZE-1); from the back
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
6. **R-PROV-CLASS (structure class of types not in the standard tables) (v2).** Decide the
   class, in order: (a) the type's row in the tables, standard or third-party (`spec/tables/`
   holds rows for Qt, Eigen, Boost, LLVM, smallvec/tinyvec/arrayvec, indexmap, bytes,
   ndarray, serde_json, StaticArrays, OffsetArrays, DataStructures, SparseArrays,
   swift-collections, swift-algorithms and the other libraries listed there); (b) a type
   alias or `typedef` of a listed type takes that type's class; (c) a type defined in the
   repository is `user_defined` (also an intrusive list or a wrapper around a `std::vector`),
   with `provided` from its declared conformances; (d) a raw pointer to non-character
   elements used as the base of subscripts or pointer arithmetic (`T*`, `const T*`,
   `UnsafePointer<T>`/`UnsafeMutablePointer<T>`, Rust `*const T`/`*mut T`, Julia `Ptr{T}`) is
   `raw_buffer` (provided `Δ{multi, reverse_step, contiguous, ordered, reference}`, size
   `none`, mutation `swap, assign` unless pointer-to-const); `char*`/`const char*` stay
   `string` (schema §7.1); (e) a third-party type the tables do not list is `unknown`, and a
   candidate whose receiver has such a type is `undetermined` (R-STATUS-3). A receiver known
   only through such a type (a field of an external struct, a value returned by an external
   function) is `unknown` likewise. A labeller never classes a type from general knowledge of
   a library that the tables do not list.
7. **Projection views (v2).** `keys`/`values` projections of an associative container
   (Swift `Dictionary.Keys`/`.Values`, Julia `keys(d)`/`values(d)`, Rust `m.keys()`/`m.values()`,
   C++ `views::keys`) are `lazy_adaptor` with `over` = the container's class.
8. **New classes (v2).** `float_range` (an arithmetic progression of non-integer values:
   Julia `0:0.1:1`, `range(a, b; length=n)`, `LinRange`, `StepRangeLen`, a float range scaled
   or shifted by a scalar; Swift `stride(from: 0.0, to: 1.0, by: 0.1)`), `sparse_array`
   (Julia `SparseMatrixCSC`/`SparseVector`, Eigen `SparseMatrix`, sprs: positions exist but a
   lookup by index is not O(1), so access `sequential`), `raw_buffer` (item d). Their rows are
   in schema §7.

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

Worked examples added in v2 (each from a pilot case; the task id is given):

**W21 Bound equal to the creation length (R-LOOP-4.2).** `s2_t s2[LENGTH]; … for (i = 0; i <
LENGTH; i++) s += s2[i].x;` (T31f2ca6dfd74) → the bound is spelled like the declared length:
`early_exit: none`, `Δ{finite}`. `std::vector<int> dp(n1 + 1); for (int i = 0; i <= n1; ++i)`
(T05c744e67931) → `last + 1` = `n1 + 1` = the creation length: end reached. `void f(const
double* m, int n) { for (int i = 0; i < n; ++i) s += m[i]; }` (T91bc4f289ad7) → `raw_buffer`,
the bound is a parameter: `early_exit: count`, `Δ{}`.

**W22 Raw views (R-OP `raw_view`, R-SCOPE).** `fprintf(f, "%s", s.c_str())` (T4b9678e606de)
→ `raw_view`, `consumption: position`, `escapes: false` (ISO C). `syslog(LOG_INFO, "%s",
msg.c_str())` (T8d537bb5cac2) → the same with `escapes: true`, `passed_unknown`. Neither
adds `multi, equality`.

**W23 Standalone slice (R-UNIT-9).** `let after_tag = &s[start..]; after_tag.starts_with('\n')`
(T7b48ee1135a2) → two sites: the slice (access, `slice`, `early_exit: none`, consumption
`view`; `start` derives from a byte position found by another site, so it is a held position:
`Δ{multi, equality}`) and `starts_with` over the `slice_view`. `let map = &fullmap[..cnt];`
with four uses, one passing `map.as_ptr()` to FFI (T335e1be70d1f, Tb1c2b587f839) → the slice
site plus one site per use; the `as_ptr` use is a `raw_view` site that escapes.

**W24 Escaping loop (R-SCOPE).** `for i in eachindex(CSs) calculateForces!(CSs, i) end`
(T0ddfcc25d5ac) → the loop positions `CSs` (R-EXCL-8: the index is passed with the source),
`escapes: true`, `passed_unknown`, `consumption: loop`, `required` a lower bound.

**W25 Continued cursor (R-PASS-3a).** `while (it != e && isspace(*it)) ++it; for (; it != e;
++it) out.push_back(*it);` (T89646a234b99) → two loop sites; the first `early_exit: data`,
`Δ{sequenced}`; the second `Δ{finite, sequenced}` and `continues` = the first; no `multi`, no
`equality`, no retraversal group.

**W26 Re-run inner loop over another source (R-PASS-2 P4).** `for (auto& a : A) for (auto&
b : B) n += (a == b);` (T8f814e37ed17) → two sites; the inner one over `B` is `Δ{restartable,
finite}`, `rerun: true`; the outer over `A` `Δ{finite}`.

**W27 Order of positional and enumerative outputs (R-ORDER principle).** Julia `w = v .+ 1`
→ broadcast, `v` `Δ{finite}` (O2). `w = map(x -> x + 1, v)` → eager `map`, `Δ{finite,
sequenced}` (O4). `last(split(s, ","))` and Swift `s.split(separator: ",").last`
(T844e651b2628) → pipeline `split, back`: `Δ{finite, sequenced}` (O5 through the eager split).
`v.back()` alone → access, `none` (O3).

**W28 Element-type generics (R-CTX-GENERIC).** Rust `fn f<G: Genome>(pop: &Vec<Individual<G>>)
{ for ind in pop { … } }` (T9be34736e7e5) and Swift `func f<T: Real>(_ data: [T])`
(T0fe6adef88b3) → not generic definitions: class `contiguous_growable`, no `declared`.

**W29 External receiver (R-STATUS-3).** `args.push_back(x)` on a Poco `Process::Args`
(T3e74686e7715, a library type the tables list as `contiguous_growable`) → site. `msg->data.c_str()`
with `msg` of a ROS message type the tables do not list (Tdb6d404f38a4) → `undetermined`,
`status_basis: external_type`. `fn.contains(f)` with `fn` declared `boost::function<int()>`
(T3692d27dc18a; listed as a non-sequence) → `not_site`.

**W30 Strings (R-CANON-20/21/22, R-SCOPE-TEXT).** Julia `prefix * "rgb"` (Tee9667bdaac1) →
`concat` (eager), one source `prefix` (the literal is a constant operand), `text_op: false`.
`strip(x)` → `trim` (lazy, a `SubString`), `Δ{finite, sequenced}`, `text_op: true`.
`s.addingPercentEncoding(withAllowedCharacters: ..)` (T86f07e206c83) → `flat_map` (eager),
`text_op: true`.

## 6. Labelling without a compiler, and what each analyzer level reports

### 6.1 Labellers

A labeller reads the file and **must** open other files of the same repository when a
rule needs a declaration that is there (R-STATUS-3 lists the searches that come before an
`undetermined` answer); a labeller runs nothing and uses only the three sources of type
knowledge named at the top of this codebook. Labeller records use `analyzer.level: L`; their `resolution`
values are `L` or `unknown` only. Rules:

| Field | Record when the type or definition cannot be determined from what was read |
|---|---|
| anchor, kind, kind_family | always determinable (syntax) |
| site_status (v2) | R-STATUS-1 to R-STATUS-4, the same for every level (§6.2): `site`, `not_site` (§2, or the receiver is shown not to be a sequence), `undetermined` with `status_basis` and the four `status_checked` steps. **v1's asymmetry is removed**: v1 told labellers to drop an unconfirmed receiver and analyzers to keep it; in v2 both record `undetermined` |
| stages[].op | from the name and call shape after the receiver's status is decided |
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
| confidence, low_confidence_fields (v2) | `confidence` for the record; `low_confidence_fields` lists the field paths the labeller is unsure of (replaces the `low=` convention in `notes`) |
| retraversal_with, rerun (v2) | R-PASS-2 P1–P4, for every traversal site |
| access_class, args.k (v2) | R-ACCESS for every access site; `args.k` for every index stage |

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

### 6.2 What each level reports (v2, decision D-021)

Every level applies R-STATUS-1 to R-STATUS-4 with the information it has. What it cannot
see, it reports as `undetermined` (never as `site` or `not_site` by default):

| Level | Can carry out | Reports `site` when | Reports `not_site` when | Reports `undetermined` (basis) when |
|---|---|---|---|---|
| P0 (tokens) | R-STATUS-1.2 uses visible as tokens in the same function (a for-each over the same name, a `std::`/`Base.`-qualified sequence call on it, an integer-literal subscript), literal construction, §2 exclusions decidable from tokens (keywords, a definition of the called name in the same file) | a use or construction shows a sequence | an exclusion is decided from tokens | otherwise (`declaration_not_read`, or `external_*`/`generic_unconstrained` when the tokens show it) |
| P1 (syntax tree) | as P0, with scopes, so "same value" and "defined in this file" are exact | as P0 | as P0, and a callee defined in the same file (R-EXCL-7a) | as P0 |
| P2 (+ local types, tables) | R-STATUS-1.1 for declarations in the same file and table return types; the third-party table rows | the declared type is a listed sequence or a same-file sequence type | the declared type is a listed non-sequence, associative, or a same-file non-sequence type; a same-file callee | the type is declared in another file (`declaration_not_read`), is external and unlisted (`external_type`/`external_value`), or is an unconstrained generic without uses |
| P3 (front end, no build) | R-STATUS-1.1 with every declaration the front end resolves, including other repository files (`stage.decl`) | as P2, across files | as P2, and any call that resolves to a repository declaration (R-EXCL-7a) or to an unlisted third-party declaration (R-EXCL-11) | as P2 without `declaration_not_read`, except for files the front end could not process |
| F (build) | as P3 for every compiled file; instantiations | as P3 | as P3 | `external_*`, `generic_unconstrained` (definition record; instantiation records give the concrete types), `tuple_homogeneity`, `external_macro`; files outside the build are not analysed (a coverage figure, not a status) |
| L (labeller) | everything above for the whole repository by reading, plus the R-STATUS-3 checklist | as P3/F | as P3/F | only `external_type`, `external_value`, `generic_unconstrained`, `tuple_homogeneity`, `external_macro`, with all four `status_checked` steps |

Precision and recall against labels are reported with `undetermined` on either side as its
own category (schema §2.3 item 9).

## 7. Judgement-dependent cases (inputs to the inter-rater study)

These are the cases where I expect two careful labellers following this codebook to
disagree, or where the rule is a convention whose alternative is defensible. Each is
sampled deliberately in the double-labelled quarter of the main study (D-024). The column
"v2 status" says what the pilot changed; rows marked "settled" stay in the list so that
agreement on them is still measured.

| Id | Case | Rule applied | Why judgement remains | v2 status |
|---|---|---|---|---|
| J1 | Whether a loop body is order-insensitive | R-ORDER-3 | the closed list is mechanical, but floating point, user operators and logging calls invite exceptions | kept |
| J2 | Whether a find result is used "as a position" or "as a number" | R-RESULT | an index printed vs. later used in arithmetic that ends in an access | kept |
| J3 | Aliasing in loop bodies (same container through another name) | R-LINT L7 | not visible in the file | kept |
| J4 | Two-cursor patterns that are neither converging nor obviously read/write | R-PASS-4 | e.g. cursors moved by data-dependent rules | narrowed: secondary cursors (R-UNIT-3a) and constant-offset write-behind (R-PASS-4a) are now mechanical; data-dependent two-cursor rules remain |
| J5 | Chunks/groups "consumed once in order" vs retained | R-OP chunk | closure bodies may store chunks | kept |
| J6 | Data-dependent forward jumps (`i += len(token)`) | R-LOOP-2 | stepping costs the same as visiting only if work per element dominates | kept |
| J7 | In-place unstable sort's minimal capability | R-OP sort | no forward-iterator algorithm with O(n log n) worst case and O(log n) memory is assumed; the alternative is `multi` forward | kept |
| J8 | Substring search | R-OP search_subseq | depends on the library's algorithm (naive vs two-way vs KMP memory) | kept; v2 adds regex matching (R-SCOPE-TEXT) to it |
| J9 | Whether a callee is a "known library operation" (escapes) | R-SCOPE | wrappers, extension methods, re-exports | settled in v2 for the pilot's cases: known callees are the standard libraries, the tables and the ISO C library (R-SCOPE); repository functions are never sites (R-EXCL-7a); remaining judgement only for re-exports whose definition cannot be found |
| J10 | Parallel sites | R-PAR | convention; C++ parallel algorithms accept forward iterators | kept |
| J11 | Order requirement of `find` over hash containers | R-ORDER-1 | the code may not care which match it gets; the rule says `sequenced` | kept |
| J12 | Preconditions of hand-written algorithms (sortedness for two-pointer sum) | R-ORDER-4 | intent is not recorded; only library and idiom rows carry `sorted` | kept |
| J13 | Retraversal across branches (`if c { loop1 } else { loop2 }` on the same source) | R-PASS-2 | the rule groups them; one could argue only one path runs | kept as a convention; v2 makes the grouping a recorded step (R-PASS-2 P3) |
| J14 | Constant offset bound for buffering (`a[i+k]` with `k` a named constant vs a variable) | R-RW-7 | "compile-time constant" must be recognised; `const`/`constexpr`/`let K` vs runtime | settled in v2: `args.k` defines `constant` (compile-time value visible in the repository); R-RW-7 accepts `literal` and `constant` offsets |
| J15 | Whether a structural mutation inside a loop is "of the traversed source" when reached through a method call on an enclosing object | R-LOOP-5 | needs inter-procedural knowledge | kept |
| J16 | Whether a string operation is a text operation | R-SCOPE-TEXT | `split`, `join` on strings vs generic sequences | settled in v2: `text_op` is a closed list of ops (R-SCOPE-TEXT) |
| J17 | Whether a recursive function is structural recursion over a sequence | R-REC | helper indices passed instead of slices | kept |
| J18 | Fallback `required = used` when no rule applies | R-FALLBACK | every occurrence is a codebook gap | kept |
| J19 | Results that are keys of a map (Julia `findfirst` on a `Dict` returns a key; C++/Rust return `it->first`/`k`) | R-RESULT | keys are lookup values, not positions, so `scalar`; Julia treats them as indices | kept |
| J20 | `restartable` versus `multi` when an inner loop starts at a position computed by the outer loop (insertion sort) | R-RW-11 | rests on worst-case time; under expected-case time the record would be `multi` | kept |
| J21 | Whether a size query belongs to a site (absorbed) or is its own site | R-UNIT-5 | locals used for a bound and for arithmetic, sizes passed to helpers | settled in v2 by the three R-UNIT-5 cases |
| J22 | Access sites carry `order: none` | R-ORDER O3 | a convention: reading `v.back()` of a sequence whose order were different would give another element | kept; v2 states it as the positional case of the order principle |
| J23 | Positional element-wise outputs are order-free for all inputs, zip and broadcast partners included | R-ORDER O2 | permuting one lockstep input alone changes the pairs; the rule follows visit-order independence (both labellers, the engine and coordinator decision a) | kept |
| J24 | Selection by count or from an end makes a site `sequenced` even before an order-free terminal | R-ORDER O5 | both labellers recorded `none` for I66/I31/I103; v1 follows the literal v0 rule and R-REQ-0 (a different multiset reaches the fold) | kept |
| J25 | Inline generic lambdas take the stage's element class | R-CTX-GENERIC | both labellers applied the generic rule literally (class `unknown`) in v0 | kept |
| J26 | Semantic versus algorithmic `exact` in `required_min` | R-REQ-MIN M3 | the classification of a size need as part of the result or as speed only | kept |
| J27 | Whether a size-derived loop bound reaches the end of the source | R-LOOP-4 | needs reading the arithmetic (`rows * cols` covering the array) | narrowed in v2: bounds tied to the creation length are decided by R-LOOP-4.2; what remains is the closed list of derived bounds in R-LOOP-4.1 |
| J23b | Julia `map(f, v)` is `sequenced` while `f.(v)` is `none` (equal results for a `Vector`) | R-ORDER principle, O2/O4 | the split follows the library definitions (broadcast by index, map by iteration), not the computed value; the alternative records both `sequenced` (new container) | new in v2 (pilot: julia L1-p2 1, L2-p1 G2) |
| J28 | Computed-index access on a fixed-size source still records `random` | R-ACC-6 | asymptotics are vacuous for a constant length; `structure.extent` lets analyses drop such sites | new in v2 (rust L1-p1 15, L2-p2 4) |
| J29 | An integer subscript of a receiver of unknown type shows a sequence | R-STATUS-1.2(c) | an integer-keyed dictionary is also subscripted by integers; the convention follows the dominant meaning of positional subscripts in all four languages | new in v2 (rust L2-p1 G-pixel-index) |
| J30 | R-DISJ order access > size > number of axes > direction | R-DISJ | incomparable alternatives have no natural order; the order reproduces the v1 table rows | new in v2 (julia adjudication note) |
| J31 | Assertion failures and aborts are not early exits | R-EXIT | a test that stops at the first failing element does stop the traversal; the rule follows R-REQ-0's exclusion of safety checks | new in v2 (rust L1-p1 9, L2-p1 G-assert-panic; C-ASSERTEXIT) |
| J32 | Element and pattern variables of a for-each loop count as loop variables for R-UNIT-3 | R-UNIT-3a | v1 read only positional induction variables (rust adjudication item 5); the v2 test is one syntactic check | new in v2 |
| J33 | The R-EXCL-3 boundary by structure class and element unit | R-EXCL-3 | `v.to_vec()` is excluded while `v.iter().cloned().collect()` is a `collect`, although both copy | new in v2 (swift CB-excl3-vs-collect) |
| J34 | All branches of conditional compilation are recorded | R-CTX-COND | one build compiles only one branch; the population is the source text | new in v2 (swift L1-p2 G6) |
| J35 | Unlisted external macros are `undetermined` in Julia but user code in C++, Rust and Swift | R-CTX-MACRO | follows how each language passes macro arguments; a Rust DSL macro not in the tables is mis-recorded until it is listed | new in v2 (julia L1-p2 9, L2-p2) |
| J36 | A library O(1) specialisation (a broadcast over a range returns a range) is recorded as the generic operation | R-OP | the library's algorithm decides time (R-REQ-0), but recognising specialisations needs types and library knowledge a labeller lacks | new in v2 (julia L1-p2 11) |
| J37 | Writes through elements that are references to objects are not mutations of the source | R-MUT (v2) | the object is reachable through the container; the rule follows where the storage is | new in v2 (swift adjudication 9, 22, 23) |
| J38 | A continued cursor is not a held position | R-PASS-3a | needs reading the control flow between the two loops (nothing else reads at the position) | new in v2 (cpp L1-p2 G10, L2-p2 2) |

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
8. **(v2)** Julia's natural form of I80 is a broadcast (`v .+ 1`, positional: `none`, O2); the
   other languages' forms are eager maps (enumerative: `sequenced`, O4). The difference is in
   the code (J23b).
9. **(v2)** Rust `str::split` is a `DoubleEndedIterator`, so `s.split(',').last()` needs
   `Δ{reverse_only, finite, sequenced}` of `s`; Swift `split` returns an array and Julia
   `split` a vector (eager), which absorb the reversal: `Δ{finite, sequenced}` (I126).
10. **(v2)** Rust `S: AsRef<[T]>` is converted to a concrete slice by `as_ref()` (concrete
    source, I140); the generic form of I94 in Rust uses an iterator constraint instead.
11. **(v2)** Raw-pointer sources (`raw_buffer`) exist in C++ and Swift (`UnsafePointer`); the
    Rust and Julia forms of I112 take a slice or vector parameter with a separate length,
    whose class differs while the bound rule gives the same `early_exit: count`.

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
- Version 2: the pilot's labellers' notes (`pilot/labels/pilot-sites/*/L?/part?/gaps.md`), the
  adjudication notes and decisions (`pilot/analysis/adjudication/*/`), the error analyses
  (`pilot/analysis/error-analysis/*.md` and `*/cases.jsonl`), the engine builder's open views
  (`analyzers/common/codebook-issues.md` §C, §G3) and decisions D-017 to D-024
  (`reports/decisions.md`). Task ids (`T…`) cited in rules and examples refer to
  `pilot/labels/pilot-sites/<language>/tasks.jsonl`.
