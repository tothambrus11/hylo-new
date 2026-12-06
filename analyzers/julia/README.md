# Julia analyzers (P0, P1, P2, P3, F)

Front ends for Julia under the shared analyzer contract (`analyzers/README.md`): they report **site facts**
(`analyzers/common/ir.md`, IR 2 since the repair round; see "Repair round" below) and the shared engine (`analyzers/common/engine`) turns them into records
(`spec/record.schema.json`). Nothing here applies the codebook. Status of factual claims about Julia follows
`CONVENTIONS.md`: **V** = verified in this work by a probe with Julia 1.13.4 (`tests/probes.jl`,
`tests/typer_smoke.jl`, or the commands quoted), **U** = unverified.

| Path | Content |
|---|---|
| `analyze` | the command line of the contract, all levels (Python 3.13) |
| `jfront/cst.py` | tree-sitter-julia parsing and tree helpers (the only parser-specific module) |
| `jfront/syntax.py` | the P1/P2 front end: one pass per file, facts of both levels, each object marked with its level |
| `jfront/jtypes.py`, `jfront/table.py` | P2 type spellings (canonical form, element type, concrete/abstract) and read-only table access |
| `jfront/repo.py` | file discovery, include graph, submodules, level filter, P0 rescue of parse-error regions |
| `typed/typer.jl` | the P3/F front end in Julia: typed facts keyed by file and line |
| `jfront/join.py` | joins typed facts to syntactic sites; counts resolved / abstract / unreached sites |
| `p1/` `p2/` `p3/` `full/` | entry points per level (thin wrappers around `analyze`) |
| `tests/` | unit tests (`run_tests.sh`), Julia probes, typer smoke test |
| `tools/` | pilot driver, parse-failure measurement |
| `ir-requests.md`, `engine-issues.md` | requests to the IR and issues found in the engine |
| `conformance-results.md` | conformance per level (compare.py), with the cause of every failure |
| `pilot-runs/` | `run.json` of every level on the pilot repositories, and the pairwise comparisons |

## Install and run from a clean machine

1. Python 3.13 and a virtual environment outside the repository (the analyzer re-executes itself with it):

   ```
   python3 -m venv /home/user/research-work/analyzers-julia/venv
   /home/user/research-work/analyzers-julia/venv/bin/pip install -r analyzers/julia/requirements.txt
   ```
   (`tree-sitter==0.27.0`, `tree-sitter-julia==0.23.1`, `jsonschema==4.26.0`; another venv path can be given in
   `JULIA_ANALYZER_PYTHON`.)
2. Julia 1.13.4 (P3 and F only), e.g. the generic Linux x86_64 tarball from `julialang-s3.julialang.org`, unpacked
   so that `/home/user/research-work/toolchains/julia/bin/julia` exists (or pass `--julia`). A depot outside the
   repository: `JULIA_DEPOT_PATH=/home/user/research-work/analyzers-julia/depot` (the default of `analyze`).
   F needs the Julia package server (`pkg.julialang.org`, reachable here) to instantiate environments.
3. Run a level:

   ```
   analyzers/julia/analyze --level {P0|P1|P2|P3|F} --repo <checkout> --out records.jsonl --run-meta run.json \
       [--repo-id URL] [--commit SHA] [--work SCRATCH] [--workload FILE] [--keep-work] [--timeout SECONDS]
   ```
   `--repo-id`/`--commit` default to the directory name and the commit read from `.git` (files are read; no git
   command is run). Scratch goes to `/home/user/research-work/analyzers-julia/runs/<id>-<level>`; the copied
   checkout and the per-repository environment are deleted at the end unless `--keep-work`. `--engine-only` re-runs
   only the engine on the facts of an earlier run and updates its `run.json`.
4. Conformance (from the repository root), then the comparator:

   ```
   for L in P0 P1 P2 P3 F; do analyzers/julia/analyze --level $L --repo spec/conformance/julia --repo-id conformance \
       --commit 0000000000000000000000000000000000000000 --workload check.jl --out /tmp/$L.jsonl --run-meta /tmp/$L.json
     (cd analyzers/common && python3 -I compare.py conformance --lang julia --records /tmp/$L.jsonl --md /tmp/$L.md); done
   ```
   (`--workload check.jl`: the corpus is not a package; its own script that calls every idiom is its "test suite".)
5. Pilot: `analyzers/julia/tools/run_pilot.sh "P0 P1 P2 P3 F" name=url@sha ...` with shallow clones in
   `/home/user/research-work/analyzers-julia/clones/<name>`.
6. Tests: `analyzers/julia/tests/run_tests.sh` (54 Python unit tests, of which 29 in `tests/test_repair_v2.py` are the
   repair round's regression tests, 15 Julia probes, a typer smoke test).
7. Main-study walk: `analyzers/julia/run_units.py [--jobs 3]` (see "Main-study walk" below).

## Repair round (D-023, 2026-12-06)

The one repair round before the main study. Front end `julia-syntax 0.2.0`, analyzer `0.2.0`, IR 2.

**Defects of the error analysis fixed** (`pilot/analysis/error-analysis/julia.md`, "Front end" list; each has a regression
test in `tests/test_repair_v2.py` built from its pilot case):

| defect | fix |
|---|---|
| literal keys (`d[:x]`, `d["k"]`; front-end part of ENG-excl1-literal-key) | index `{key: symbol/string/char/other}` (IR 2 §16.3), never `{var: true}` |
| FE-typed-empty-literal (`CircuitGate[]`) | an empty bracket after an unbound CamelCase name is a typed empty literal (all-caps names such as `CACHE[]` stay subscripts); typed `Vector{T}` at P2 |
| FE-interpolation-missing | candidates inside `$( … )` of strings and commands |
| FE-vcat-literal (`[a; b]`) | candidate stage `vcat` (anchor `[`), slices inside flow into it |
| FE-julia-pattern-arg (`endswith(s, ".json")`) | literal pattern operands are values with a literal String/Char type, `literal_kind`, `operand_role: pattern` |
| FE-curried-predicate (`filter(endswith(".md"), xs)`) | function argument `curried: true`; the curried call keeps its own site with the pattern as a value |
| FE-loopvar-element-type | loop and comprehension variables get the element type of a declared/literal container (P2 inference) |
| FE-tuple-literal-type | Symbol literals and unbound type names are typed (`NTuple{4, Symbol}`, `NTuple{3, NTuple{2, DataType}}`), with `tuple` and `extent` |
| FE-comprehension-dims | one `for` clause with N bindings types the comprehension as an N-dimensional array |
| FE-numeric-juxtaposition (`6D`) | P2 scalar inference: range endpoints through undotted arithmetic, assignments of undotted arithmetic of numbers; `is_scalar` on a P2 value |
| FE-derived-induction (`i = n + 2 - it`; `mm, nn = k.I`) | single-assignment locals derived from induction variables are substituted in index normal forms and their accesses attached to the loop (loop `locals`); destructured induction variables are loop variables (`element.destructured`) |
| FE-index-nf-indirect-local (`a[ki+i]`, `ki = kdiag[i] - i`) | `{indirect: true}` |
| FE-index-nf-variable-base (`D[r-j+2]`) | `{terms: [{j, -1}], x_offset_vars: ["r"]}` |
| FE-bound-local-size (`ncols = length(colptr) - 1`) | bound `{end, of: colptr, offset: -1, via_local}` |
| FE-sink-derivation (`push!(out, f)` with `f` built from the element) | `args_from_elements` follows locals derived from the element over several statements |
| FE-held-position-destructure (`p, i = v[k]; popat!(w, i)`) | `position` argument pointing at the producing site |
| FE-user-def-shadow (`accumulate` defined in the file or imported from the package) | `stage.decl {origin: repo, path, line}` at P1 for own unqualified definitions (not Base extensions), at P2 for names imported from the repository's own packages (names of its `Project.toml` files) |
| FE-splat-not-traversal (`[read_types..., T]`) | candidate stage `vect` with a `splat` argument (R-CANON-19; table additions row `vect`) |
| FE-broadcast-arg-not-split (`all(y .== yg)`) | broadcast `result.use: iterated`, `result.site` = the consuming chain (merging is the engine's: engine-issues.md E12) |
| FE-comprehension-body-access | subscripts through integer-range comprehension variables are owned by the comprehension (`x_accesses`, ir-requests R13) |
| FE-fancy-index-source (`A[numbering, numbering]`) | partly: the index's value is reported (`index.value`), so its type (P2/F) is visible; making it a source is the engine's |
| FE-f-toplevel-untyped (F) | partly, see "Semantic levels" |

**New facts (IR 2 §16):** a `function` fact for every function-like definition (long and short form functions, macros,
anonymous functions, do-blocks; `start`, `end`, `kind`, `parent`, `outermost`, `parent_type`); per file `code_lines_rle`,
`line_count`, `size_bytes`, `analysed`, `reason`, and a file fact for every file of another language that R-LANG-1 names
(`reason: outside_population`, `.h` reported as `other` with a note), `run.repo_has_c_files`; site status facts
(`binding.declared_in`/`decl_at`, `sequence_uses`, `searched`, `from_call`, type `origin`/`module`/`decl_at`/`defines`/
`tuple`/`extent`, `stage.decl`, `macro.defined_in_repo` for arguments, `macro.expansion_time`); index kind (`k`,
`constant` + `names` for Julia `const` globals, `key`, `value`); and for other v2 rules string concatenation candidates
(`a * b` with a string literal operand at P1, a String-typed operand at P2), `ccall` arguments with
`implicit_conversion`, destructuring (`a, b = v`, stage syntax `pattern`), table globals (`ENV`, `LOAD_PATH`) and Base
field types (`Expr.args`) at P2. `code_role`, `vendored` and `generated` are not reported per file: ir.md §16.4 makes
them engine decisions (`python3 -m engine --frame`); region-frame.md §2 item 2 is satisfied through that.

**Robustness (D-023):** files above 1 MB (`size_cap`), files the shared engine's R-CTX-GEN rule marks generated, and
data-like files (at least 256 KB with at least 80 % digits, number punctuation and brackets among non-blank bytes) are
not analysed and are recorded (`reason`, `run.json → skipped_files`); P1 and P2 run as one pass with a 5-minute unit
limit and a 2-minute per-file limit (remaining files `reason: time_limit`); P3 has a 15-minute limit, F 20 minutes for
instantiate, load and test; a file whose analysis raises falls back to the shared lexical front end for the whole file
(`x_fallback`), and error regions of tree-sitter keep the earlier P0 rescue. `analyze --level P2 --p1-out F
--p1-run-meta R` writes the P1 facts of the same pass.

**Semantic levels (cheap items):** P3 and F record per Julia file whether the level reached it (`file.x_reached`); at F
an unreached file is `analysed: false, reason: not_in_build` and its sites are left out of the F facts (run.json
`types.sites_dropped_not_in_build`). F now types global variables after the test suite: the run-time types of globals the
suite left in `Main` (top-level script and test code outside `@testset`) and of the package modules' globals
(`const TEMP_CLEANUP = Dict(...)`), as `via: trace` type facts on values that name them (argtools: resolved share 9 % ->
20 %). Instantiation records are emitted as before (`instantiations`, F only). Not done, and why: locals of `@testset`
blocks and of other top-level `let`/`begin` bodies are gone when the suite ends; typing them needs either re-running the
test code wrapped in functions (changes what runs and doubles the test time) or an instrumented interpreter
(JuliaInterpreter, a dependency and roughly 10-100x slower); both are beyond a cheap fix. P3 (no dependencies) still types
only methods with concrete signatures.

## Main-study walk (`run_units.py`)

Processes the Julia rows of `main-study/units.csv` stratum by stratum in rank order until `n_h_planned` units are eligible
and checked out (take-all strata whole), as `sampling-plan.md` §4.3 prescribes: pin (the provisional pin, or the remote
HEAD by `git ls-remote` for rows the URL check did not reach), fetch at the pin with `git fetch --depth 1` into
`/home/user/research-work/main-units/julia/<slug>/`, `.git` removed (source only), 300 MB cap (`NR-size`), eligibility E12,
E7, E4, E3 of `pilot/run-protocol.md` §2 (E3 against units found eligible earlier in the walk), P1 and P2 from one pass,
facts and run.json in `/home/user/research-work/main-runs/julia/<slug>/<LEVEL>/`; ineligible, size-capped and
unreachable units are replaced by the next rank; unreachable units are retried once at the end. Batches never exceed
the number of units a stratum still needs, so no unit is processed beyond the walk. Status:
`main-study/runs/julia/units-status.csv`; summary: `main-study/runs/julia/README.md`.

## What each level means for Julia

| Level | Information used | Project code run | Network |
|---|---|---|---|
| P0 | the shared lexical front end (`analyzers/common/p0`), unchanged | none | none |
| P1 | the tree-sitter concrete syntax tree of one file | none | none |
| P2 | P1 + declared types of parameters, locals and fields in the same file, literal and constructor types, `using`/`import`, the table's library return types, and local inference from these (element types through indexing, accumulator types) | none | none |
| P3 | Julia's compiler with Base and the standard library only: the project's type and method **definitions** are evaluated in sandbox modules and every method is type-inferred with its declared signature | type and method definitions only | none |
| F | the package's environment instantiated, the package loaded, its test suite (or a stated workload) run; types from inference of the method instances compiled for it, plus coverage tracing | yes: load, precompile workload, tests | package server |

**P1** reports what the tree shows (ir.md §3): candidates (every loop statement, outermost per function; calls whose
name is in the table's `operations`/`collisions`, subscripts, `in`, pipes, `@view`; comprehensions and generators;
fused dot broadcasts and `@.`; structural recursion), stages in data-flow order with argument shapes (closures with
their shape, curried comparisons `>(0)`, keywords `init = 0`, literals, ranges in the §6.2 form with Julia's 1-based
inclusive bounds normalised to `start`/`end`), loop structure (for-each with header pipeline and element names;
integer ranges `eachindex(a)`, `axes(A, d)`, `1:length(a)`, `2:length(a)`, `1:3:length(a)`, `reverse(eachindex(a))`
as induction variables; while loops with induction variables from the condition and the body's updates; cursor
variables such as the write index of a compaction; `iterate` state loops; accesses in the §7.4 normal form, body calls
of mutators, exits with what their conditions read, effects), what happens to each result (bound and its later uses,
returned, passed with the callee, absence test, compared by order, loop bound, induction-variable initialiser, index
expression, argument next to a raw view, assignment target), and context (enclosing macros, `@testset`, macro bodies,
quoted code). An untyped argument is visible in the tree, so P1 already records it as a generic parameter (kind
`untyped`) and gives the value a type fact holding only `generic_param` (codebook R-CTX-GENERIC: an untyped Julia
argument makes the method a generic definition).

**P2** adds type facts with `lvl: P2`: declarations (`v::Vector{Int}` → canonical `Vector{Int64}`, element
`Int64`), literals (`[1, 2]`, `(1, 2.0, 3)` → `Tuple{Int64, Float64, Int64}`, `"s"`), constructors (`Int[]`,
`Dict{K,V}()`, structs of the same file), `library_returns` of the table (`eachline`, `Iterators.countfrom`, ranges
`a:b`, `eachindex`, `zeros`), struct field declarations of the same file (`obj.xs`), element types through scalar
indexing (`m[i]` of a `Vector{Vector{Int}}`), the container of an eager result (`collect`, comprehensions → a
`Vector`), and whether an annotation is concrete or abstract/parametric (generic parameter kind `abstract`; Base's
vocabulary in `jtypes.py`, checked against `isconcretetype` in `tests/probes.jl`, V). Scalar-typed values are
marked `is_scalar` on a value object of level P2 (ir.md §13.4). Accumulator types (`effect.var_type`) need P2 in
Julia, because `s = 0; s += x` stays an `Int` only if `x` is (dynamic typing); the effect object then carries
`lvl: P2` (ir-requests.md R2).

**P3** ("partial semantic: a compiler front end run without the project build"). Julia has no static type check and no
separate compiler front end; what can be done without the project's dependencies is to run Julia's own type inference on
the project's methods with only Base and the standard library loaded. `typer.jl p3` parses every file with Julia's
parser (`Meta.parseall`), follows `include` from the package entry file so that the package's files share one sandbox
module, evaluates only definitions — `struct`, `abstract type`, `primitive type`, `function`/short method definitions,
`const` literals, `module`, and `using`/`import` of standard-library modules — and skips everything else: top-level
statements, `@eval`, `@generated`, macros defined in the project and every definition that uses one, imports of
non-stdlib packages (names from them stay undefined, so definitions that need them fail and are counted). It then
infers every method so defined with its declared signature (type variables at their upper bounds). Concrete-signature
methods get exact compiler types; generic methods get only abstract types (counted as abstract; P3 runs nothing, so it
has no instantiations). Project code that runs at P3: the evaluation of type and method definitions (e.g. default
constructors), which `run.json` states.

**F** (contract: "the package is instantiated and loaded, and types come from inference over the methods reachable from
its tests and precompile workload, supplemented by tracing while the test suite runs"). `analyze --level F`:
1. copies the checkout to scratch (nothing is written inside the checkout; coverage files go into the copy);
2. instantiates a fresh environment: `Pkg.develop(path=copy)`, the test dependencies of `[extras]`/`[targets]` or
   `test/Project.toml`, `Pkg.instantiate`, `Pkg.precompile` (precompilation runs the package's precompile workload)
   with `JULIA_NUM_PRECOMPILE_TASKS=2` (at most two Julia worker processes); an application repository with a
   `Project.toml` but no package is instantiated as its own environment;
3. starts one Julia process (`--threads=2 --code-coverage=@copy --trace-compile=…`) that loads the package, runs
   `test/runtests.jl` (or `--workload`) inside a sandbox module (a call to `exit` is intercepted), and then reads
   from the global method table every method defined in a file of the copy — including the closures Julia generates for
   comprehensions and generators, which carry no line information and are placed at the call that receives them — with
   every method instance compiled for it (`Base.specializations`: the precompile workload and the tests), and the
   unoptimised typed code of each (`Base.code_typed_by_type(...; optimize=false, debuginfo=:source)`): slot types,
   every call with its argument and result types and the module of the method it dispatches to;
4. methods with a concrete declared signature that were never compiled are inferred statically and marked
   `source: static` (exact, since such a method can only be called with those types); generic methods that were never
   compiled stay without types (unreached);
5. for every concrete type seen, records method-table facts for R-PROV-JULIA (below);
6. parses the coverage files of the copy (tracing: which lines the test suite executed);
7. joins everything to the P2 facts, then runs the engine.
The whole cycle (instantiate, load, test, collect) has a 20-minute limit (P3: 15 minutes); outcomes use the contract's closed list
(`ok`; `partial` = loaded but tests failed; `dependency-failure`; `toolchain-mismatch`; `build-script-failure`;
`timeout`; `other`, e.g. nothing to load) with the first error, and `run.json` says that project code ran and the
network was used.

Why these definitions: they keep the ladder honest (P3 never sees a dependency or runs a test; F only reports types the
compiler derived for code that was really loaded), they make P3 and F one front end driven two ways as the contract
asks, and they turn Julia's lack of static types into a measured quantity rather than a silent gap: every site is
classified *resolved* (all its values have concrete compiler types, or it is a generic definition with at least one
concrete instantiation), *abstract* (inference covers the site but a value's type is a `Union`, `Any`, an abstract
type, or the site is a macro body whose types belong to the expansions), or *unreached* (no inferred method instance
covers it: generic methods never called, top-level code of scripts and tests, code in files that are not loaded).
`run.json` reports the counts and shares (`types.share_resolved`, `share_abstract`, `share_unreached`) and the share
of sites executed by the tests.

### Provided capability (R-PROV-JULIA)

The codebook prescribes method-table resolution, not traits. For every concrete type in the typed facts the typer
records, as `x_method_table` on the type fact (ir-requests.md R4): for `iterate(::T)`, `length`, `size`,
`getindex(::T, ::Int)`, `firstindex`, `lastindex`, `keys`, `eachindex`, `prevind(::T, ::Int)`,
`iterate(::Iterators.Reverse{T})`, `setindex!(::T, ::Any, ::Int)`, `push!`, `deleteat!(::T, ::Int)`, `pointer`,
`strides` whether a method exists and inference does not prove it to throw (`ok`), it exists but always throws
(`throws`, e.g. `iterate(::Iterators.Reverse{Set{Int}})`, V), or there is none (`nomethod`); the supertypes the
codebook names (`AbstractArray`, `AbstractVector`, `DenseArray`, `AbstractRange`, `AbstractString`, `AbstractDict`,
`AbstractSet`, `IO`, `Tuple`, `AbstractChannel`); `IteratorSize`; `eltype`; the defining module. These are facts; the
mapping to capability values is the engine's (with the per-type table, which wins).

### Generic definitions and instantiations

A method is generic if its signature is a `UnionAll` or any declared argument type is not concrete (Julia's
`isconcretetype`; untyped = `Any`). Its sites are reported once, with the declared constraints (P1/P2 facts) and no
concrete types on the definition; at F each distinct concrete specialisation compiled for it becomes one
`instantiations` entry (ir.md §5.5) with the concrete types of the site's values in that specialisation and the point
of instantiation (the call whose argument types equal the specialisation, found in the typed code of all methods;
absent when the caller is top-level code). Closures generated for comprehensions take the genericity of their
enclosing method; user lambdas and do-blocks with untyped arguments are generic definitions like any method.

## The join between typed code and syntactic sites

Julia's typed code carries file and line, not columns. The join key of a site is **(file, line span, name)**:

1. the *covering methods* of a site are the methods whose typed statements lie on the site's anchor line (or within its
   line span, `x_span`), innermost first (fewest lines: closures before the function around them); statements that
   the line table attributes to lines before the method's own definition line are dropped (macro expansions such as
   `@view` produce such entries, V);
2. among them, the method used is the one whose slots contain most of the site's variables;
3. a **variable** value (`v`, `xs`, a loop variable, a comprehension variable) takes the type of the slot of that name
   in each method instance;
4. an **expression** value takes the result type of the call, on the site's lines, whose callee is the expression's
   head (`eachline(io)` → `eachline`, `m[i]` → `getindex`, `a:b` → `:`, `(a, b)` → `tuple`);
5. a **stage** takes the result type and the dispatched method (`decl.qualified`, `decl.origin` = `std` for Base,
   Core and the standard library, `repo` for the analysed package, `dependency` otherwise) of the call on its anchor line
   whose callee is the stage's name (`[` → `getindex`/`setindex!`/`view`, `in`, comprehension clauses →
   `Generator`/`Filter`, …);
6. an accumulator effect without a P2 `var_type` takes its slot type (the effect object then has `lvl: F`).

A join is **ambiguous** when two candidates with different types remain (two methods with the same variables on one
line, two calls of the same function on one line); the first candidate is used and the case counted.
`run.json` → `types` reports `values_joined`, `values_ambiguous`, `values_unmatched`, `stages_joined`,
`stages_ambiguous`, `stages_unmatched` and `methods_ambiguous`. On the conformance corpus at F: 153 values joined
with a concrete type, 1 ambiguous value join, 9 values unmatched; 76 stages joined, 1 ambiguous, 22 unmatched (mostly
`@view`, comprehension clauses and operators whose lowered call has another name); 0 ambiguous method choices. The pilot
repositories' figures are in `pilot-runs/*/F.run.json` and in `pilot-runs/summary.md`.

## Parser (P1 technology) and its failure rate

P1 uses tree-sitter-julia 0.23.1 (the contract's common technology). Measured on 35 of the 40 Julia pilot units
(`tools/parse_rate.py`, 858 files, 196,953 lines; Makie.jl and RxInfer.jl not cloned for size; repositories and
per-file results in `pilot-runs/parse_rate.repos.txt` and `pilot-runs/parse_rate.json`; the clones were at their
default-branch heads on 2026-12-06, not necessarily the pinned commits), checked against
Julia's own parser (JuliaSyntax via `Meta.parseall`, `tools/julia_parse_check.jl`):

| Measure | Value |
|---|---|
| files Julia parses without error | 850 of 858 (8 are invalid or need newer syntax) |
| of those, files where tree-sitter has at least one ERROR/MISSING node | 37 (4.4 %), in 13 of 35 repositories |
| lines inside error nodes, on valid files | 1,229 of 195,000 (0.63 %) |
| top-level statements containing an error node | 124 of 24,715 (0.50 %) |

Typical failures: quoted keywords (`:where`, `:for` in `Expr(:for, …)`), a macro before `mutable struct`, full-width
spaces, `import .$(…)` inside `eval`. Error recovery is local, so the rest of a file is analysed. I judged the rate too
small to justify a second front end on Julia's parser (it would have to re-implement every fact) and added a cheaper
**fallback**: inside every error region the shared lexical front end's facts are used (P0 information only, marked
`x_fallback`), so detection does not lose those sites; their fields are as unknown as at P0. `run.json → parse`
lists every file with error nodes, so analyses can exclude or weight them.

## Run metadata (`run.json`)

`analyzer {name, version, level}`, `repo`, `commit`, `started`, `ended`, `wall_seconds`, `cpu_seconds` (this process
and its children), `peak_memory_mb` (largest resident set of this process or a child), `tools` (Python, tree-sitter,
grammar, Julia), `files {seen, analysed, failed}`, `parse`, `candidate_facts`, `records`, `engine`,
`project_code_executed`, `network_used`; for P3/F `build {outcome, first_error, environment_instantiated,
package_loaded, tests_ran, tests_passed, instantiate_seconds, load_test_seconds, test_seconds,
trace_compile_statements, typer_status}` and `types {sites, resolved, abstract, unreached, share_*, join counts,
instantiations, sites_executed}`.

## Results after the repair round (spec v2 corpus, engine 2.0.0+2026-12-06.fa4ee22d8619)

- Conformance (166 idioms, `conformance-results.md`): P0 6, P1 7, P2 118, P3 121, F 123 passed; below P2 idioms fail for
  want of types. Failing idioms P2-F: 37 engine rule or unemitted v2 fact, 6 traced engine issues (engine-issues.md
  E10-E16), 2 level, 2 suspected expected-record errors, 1 IR gap, 1 by the D-023 generated-file rule (I99).
- In-sample: P1 and P2 re-run on the 34 eligible pilot checkouts into `/home/user/research-work/pilot-runs-v2/julia/`
  (69,048 P2 candidate sites, 0 invalid facts). With the frozen engine, receivers resolve to `site` for most candidates
  (e.g. CSV.jl 2,945 site / 1,690 undetermined, topo_1D_PhC 1,809 / 132); `declaration_not_read` remains for receivers
  declared in other files (P2 reads one file).
- Main study: `main-study/runs/julia/`.
- Not done: v2 facts `secondary`, `continues`, `drains`/`reslices`, `last_element_test`/`zero_test`, recursion exits,
  `context.conditional`; dereference stages `*` do not arise in Julia (`r[]` is reported as a zero-argument subscript).

## Results (pilot, 2026-12-06; details in `conformance-results.md`, `pilot-runs/summary.md`, `pilot-runs/pairwise/`)

- Conformance (95 idioms): P0 1, P1 2, P2 89, P3 90, F 91 passed. Below P2 almost every idiom fails only because
  source classes are unknown without types (P1 agrees with the expected records on stages, kinds, consumption,
  required passes/direction/access/size in 99-100 % of matched records). The 4 F failures are suspected errors in the
  expected records; P2/P3 add the level limits (instantiations are F-only; the element type of
  `Iterators.partition`) and one open engine issue (E8).
- Pilot (StructUtils.jl, ResumableFunctions.jl, IQPwn, topo_1D_PhC; every level end to end): P0-P2 take under 4 s
  per repository, P3 5-8 s, F 3.5-225 s (about 3.5 minutes per package, almost all instantiation and precompilation of
  dependencies, repeated in each fresh environment). F loaded both packages and ran their test suites (StructUtils: one
  failing test in the first run, all passing in the second); IQPwn has no package but a standard-library test
  suite, which F ran; topo_1D_PhC is a collection of scripts with neither package, environment nor tests (`other`).
- Share of sites with resolved / abstract / unreached types at F: StructUtils 29 / 28 / 43 %, ResumableFunctions
  29 / 32 / 40 %, IQPwn 28 / 11 / 61 %, topo_1D_PhC 0 / 0 / 100 %; conformance 87 / 10 / 3 %. At P3: 0-1 % resolved
  on the pilot repositories (their methods are generic), 78 % on the corpus (concrete signatures). Nearly all resolved
  sites in the packages are generic definitions resolved through instantiations (StructUtils 117 of 123 site facts):
  site-level source classes are the same at P2, P3 and F, and F's extra information is in the instantiation records
  (StructUtils 246, ResumableFunctions 23, IQPwn 36). This is what R-CTX-GENERIC prescribes for Julia, and it means
  that for idiomatic Julia the type-resolved analysis reports concrete structures mostly per instantiation.

## Limits

- **Top-level code is unreached at F.** Julia infers methods, not top-level statements; scripts, `@testset` bodies and
  examples get no compiler types. For script repositories F therefore adds little beyond P2 (see `pilot-runs/`).
- **Generic methods** get types only through instantiations; their definition records keep the declared constraint
  (codebook R-CTX-GENERIC). Methods that the tests never call stay unreached.
- **Expressions** are joined by their head function name; values whose spelling has no call head (operators other than
  the listed ones, interpolations, macro-generated code) stay unmatched.
- **Macros**: sites in macro bodies are reported once at the definition and are never typed; code generated by macros
  of dependencies is invisible to P1/P2 and appears at F only through the lines of the call site.
- **P2 inference** is deliberately shallow (one assignment back, element types through indexing and element-preserving
  pipelines); anything more is P3's.
- **The callee origin** (`repo` when a function of that name is defined in the same file, `std` for names of the table
  and a fixed Base list) is reported at P1; it is a spelling-level observation, not name resolution, and can be wrong
  for shadowed names; F supplies the real `decl.origin`.
- **Julia 1-based assumptions**: literal bounds are normalised assuming `firstindex == 1` (`OffsetArrays` break this);
  F does not re-check them.
- The F cost depends on the depot cache: packages downloaded and precompiled for one repository are reused by the next
  (the depot is shared; per-repository environments are deleted).
- `x_*` fields are requests (ir-requests.md); the engine ignores them today.
