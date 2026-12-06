# C++ analyzers: front ends P1, P2, P3 and F (plus P0 by delegation)

Status: front end 0.3.2 (repair round D-023, frozen with spec v2), 2026-12-06. Contract: `analyzers/README.md`;
facts format: `analyzers/common/ir.md` (IR 2, section 16); decisions: the shared engine in `analyzers/common/engine/`
(never this directory). What changed in the repair round: section 4.

| File | Purpose |
|---|---|
| `analyze` | the contract's command line for every level (P0 delegates to `analyzers/common/p0`) |
| `p1/analyze`, `p2/analyze`, `p3/analyze`, `full/analyze` | per-level entry points (same as `analyze --level ...`) |
| `cppfe/syntax.py` | the syntax-tree front end (tree-sitter): candidates, chains, loops, recursion, results, macro bodies; P2 types |
| `cppfe/clangsem.py` | the semantic oracle on libclang (Python bindings): declarations, types, macros, instantiations, clang-tidy verdicts |
| `cppfe/semantic.py` | how the Clang front end is driven: P3 (guessed flags, no build) and F (the project's build, compile database) |
| `cppfe/facts.py`, `cppfe/repo.py` | file discovery (R-LANG), lexical include graph, `file` and `function` facts, size cap, time limits, one facts file per level |
| `cppfe/filectx.py` | lexical per-file facts: language by R-LANG-1/2, code lines, codebook v2 path/head-comment context rules |
| `cppfe/preproc.py` | lexical conditional-compilation structure (F7, F-PREPROC parse variants), bare macro lines |
| `run_units.py` | the main-study walk (checkout, eligibility, replacement) and P1/P2 runs; the pilot in-sample rerun |
| `cppfe/run.py` | wrapper: front end, engine, `records.jsonl`, `run.json` |
| `cppfe/typespell.py`, `cppfe/table.py` | type spellings (canonical form, element type); read-only access to `spec/tables/cpp.json` (+ additions) |
| `tests/` | unit tests (`python -I -m unittest discover -s analyzers/cpp/tests`); `test_regressions.py`: one test per front-end defect of the pilot error analysis, from its real case |
| `conformance/run_conformance.sh` | every level on `spec/conformance/cpp`, compared with `compare.py` |
| `pilot-runs/` | `run.json` of every level on the pilot units, `run_pilot.sh`, the pairwise comparisons |
| `conformance-results.md`, `ir-requests.md`, `engine-issues.md` | results and the requests to the shared parts |
| `requirements.txt` | pinned Python packages |

## 1. Design

**One structure, several levels of type knowledge.** Every level from P1 to F uses the same
tree-sitter pass to find candidates and to describe their shape (stages in data-flow order,
receivers, argument kinds, closures, loop induction variables normalised against sources,
accesses, calls on sources, exits, effects, what results are bound to and how each later use
looks). The levels differ only in which typed facts are added:

* **P1** reads the concrete syntax tree of one file. It never looks at a declared type: the
  extractor is constructed with the level and the type code is not run below P2 (unit test
  `Loops.test_level_gating`). The spelled shape of a declarator (pointer or reference) is used,
  the type name is not.
* **P2** adds, from the same file only: declared types of parameters, locals, fields and globals
  (`types[].via = declaration`, `lvl: P2`), the file's `using namespace std`, `using std::x`,
  `using X = ...` and `typedef` (canonical spelling and the qualification of unqualified standard
  algorithms, `stage.decl` with `lvl: P2`), simple `auto` inference (copy of a declared variable,
  a constructor, a literal) and the table's `library_returns` (`std::views::iota(1)`).
  Accumulator types of loop effects (`var_type`) are P2 facts.
* **P3/F** add the compiler's view, keyed by source location: the declaration each name token
  refers to (`stage.decl`, qualified name and origin std/repo/dependency), the type of every
  declared variable and of every expression whose extent matches a syntax node (`via: compiler`),
  macro invocations whose arguments contain a site (`context.macro`), template instantiations (F),
  and the clang-tidy `modernize-loop-convert` verdict per `for` loop (`x_loop_convert`, see
  `ir-requests.md`). Compiler facts carry the run level (`P3` or `F`).

Every object carries `lvl` = the lowest level whose information it needed (ir.md section 3); a
facts file is produced per level, so the P1 file contains nothing above P1 and the engine's
level filter is a second guard, not the only one.

**Why the structure is syntactic at P3 and F too.** The contract asks for one compiler-based
front end shared by P3 and F; the brief asks for P1/P2 on tree-sitter. Taking the shape of every
fact from the same tree-sitter pass and only the types from Clang makes the levels differ *only*
in the facts their information allows, which is what the ladder is meant to measure (a P1/F
difference is then a difference of knowledge, not of two different parsers' opinions on loop
shape). The cost: code that exists only after macro expansion is not seen as code (except macro
bodies defined in the repository, which are parsed at their definition, `R-CTX-MACRO`), and an
expression the compiler sees with a different extent than tree-sitter gets no compiler type.

**Candidates.** As ir.md section 2 asks, the front end over-reports: every loop statement
(outermost; nested loops inside it), every call, method call or `views` pipe whose name is in
the table's `operations` or `collisions`, every subscript, every container construction from an
iterator pair or a view, and every structural recursion (a function calling itself with an
argument derived from a parameter: `subspan(1)`, `first(mid)`, `p + 1`). Subscripts and derefs
through induction variables, header pipelines and mutating calls on loop sources are absorbed
into the loop fact. Calls listed in `library_returns` (`std::views::iota`) are values, not stages.
Size queries are reported as their own candidates with the use of their result (`loop_bound`,
`ivar_init`, `index_expr`, `arg_with_raw_view`, ...), so absorption stays an engine decision.

### 1.1 The Clang interface: Python bindings of libclang 18

Choice: the Python bindings (`libclang` 18.1.1 from PyPI, loading the installed
`/usr/lib/llvm-18/lib/libclang.so.1`). Reasons, checked on this machine:

* **LibTooling is not available.** No Clang development headers or static libraries are installed
  (`/usr/lib/llvm-18/include` does not exist; no `RecursiveASTVisitor.h` anywhere on the
  filesystem; no `libclang*.a`). A LibTooling tool would need extra system packages that the other
  teams sharing the machine do not need.
* **The JSON AST dump does not scale.** `clang++ -std=c++23 -fsyntax-only -Xclang -ast-dump=json`
  on the 608-line `spec/conformance/cpp/idioms.cpp` writes 1 052 574 570 bytes in 4.4 s, almost all
  of it declarations from the standard headers, and it would have to be parsed again in Python.
* **The bindings answer exactly the questions the hybrid design asks.** Parsing `idioms.cpp`
  takes 2.3 s and indexing every repository cursor (4 260) 0.13 s; locations, referenced
  declarations, canonical types, macro instantiations (detailed preprocessing record) and the
  template a specialisation comes from (`clang_getSpecializedCursorTemplate`) are all exposed.

Known limit of the bindings: implicit template instantiations are not visited. Two facts that need them
are read instead from a **filtered JSON AST dump** of the one function concerned
(`clang++ -Xclang -ast-dump=json -Xclang -ast-dump-filter=<function>` with the unit's own arguments,
`Semantics.lambda_info`): the instantiated parameter types of a generic lambda (`[](auto c)` after
`views::chunk`) and the result types of lambdas, from which the element type of a `transform` view is
taken; elements of pass-through views (`filter`, `take`, `drop`, `reverse`, `common`, `all`, `stride`, ...)
are their source's element (`via: inference`, stage `result_type.element`). Function-template
specialisations referenced from repository code are reported as instantiations; for members of class
templates the compiler side now records the class's arguments, but the front end does not yet attach them
to sites (the method has no `generic_params` of its own), so they are not emitted. Parsing uses
`CXTranslationUnit_KeepGoing` (passed as `0x200`, not named in the bindings) so that a missing
header does not end a translation unit.

### 1.2 Header deduplication and translation units

Each repository file is read and turned into facts **once**, so a site in a header has one fact
and one anchor however many translation units include it. The compiler side is merged per
location: the first translation unit that supplies a declaration, type or macro for a location
wins (header sites are deduplicated by anchor; `R-CTX-HEADER`), instantiations are united over
all units and deduplicated by (template, type arguments). The `file` fact's `included_by` is the
lexical include graph (P0). At F, only files reached by at least one translation unit of the
compile database (the main file and its includes, `clang_getInclusions`) are analysed; the others
are counted in `run.json` as not reached and produce no F records. At P3 every source is a
translation unit and every header no source reaches is parsed on its own (`-x c++-header`).

### 1.3 Template definitions and instantiations

Sites in a template are recorded once, at the definition (the tree-sitter pass sees the template
text once); `function.generic_params` lists template parameters with their constraint as spelled
(`std::ranges::random_access_range`, `unconstrained`, `requires` clauses) and `auto` parameters;
type facts that mention a parameter carry `generic_param`. At F every call or reference in
repository code to a specialisation of a repository function template adds an entry to the
site's `instantiations` (type arguments as Clang spells them, the call as `at`, and the concrete
types of the site's values obtained by substituting the arguments into the declared types); the
engine turns each entry into an `instantiation` record (`R-CTX-GENERIC` 4). P1-P3 emit none.

### 1.4 Driving P3 and F

**P3 (no build).** Standard: the highest `CMAKE_CXX_STANDARD`, `cxx_std_NN`, `-std=c++NN` or
`cpp_std` found lexically in build files up to depth 2, else C++23 (as `gnu++NN`). Include path:
the repository root and every directory that holds a header, with their parents (capped at 400).
Errors are tolerated and counted (`run.json` `build`: translation units, units with errors, first
error). No project code is run and nothing is fetched. The P3 "build outcome" is `ok` when every
unit parsed without error, else `partial`.

**F (the project's build).** The pilot procedure, including the fixed list of system packages and the
registry-recipe step for Conan and vcpkg units, is in `build-env.md`. The checkout is copied (`.git` only when submodules must be fetched)
and built in the copy, never in the checkout: CMake (`-G Ninja -DCMAKE_EXPORT_COMPILE_COMMANDS=ON`,
clang/clang++), Meson, Make or Autotools (`./configure`, then `make`, with a compiler wrapper that
logs every invocation and is turned into a compile database). Git submodules are fetched with
`git submodule update --init --recursive --depth 1` in the copy (recorded as network use). A
header-only project whose default build compiles nothing is configured again with its own
`option(...)`s whose names mention TEST, EXAMPLE, SAMPLE or DEMO. Limits: two parallel jobs, 20
minutes per repository (`--build-timeout`), the build tree and the copy are deleted afterwards.
Every C++ translation unit of the database whose file belongs to the checkout is then parsed with
its own command (compiler, output and warning flags dropped), first configuration per file.
Outcome (closed list of the contract): `ok`, `partial` (the build returned an error, but
compile commands exist), `dependency-failure` (missing package, missing submodule, failed
download), `toolchain-mismatch`, `platform-unsupported`, `build-script-failure`, `timeout`,
`other` (no supported build system; or the build compiles no C++ unit); the classification is a
regular-expression reading of the build log and is approximate. **When no compile database
exists, F produces no records**: F records exist only where the project builds.

## 2. Install and run from a clean machine

Tested with Ubuntu 24.04 packages and Python 3.13.

```sh
# system tools (clang 18 for libclang, the resource headers, clang-tidy; build tools for F)
sudo apt-get install -y python3 python3-venv clang-18 libclang1-18 clang-tidy-18 cmake ninja-build make git
# Python packages, pinned
python3 -m venv /home/user/research-work/analyzers-cpp/venv
/home/user/research-work/analyzers-cpp/venv/bin/pip install -r analyzers/cpp/requirements.txt
# optional: another venv or libclang
export CPPFE_VENV=/path/to/venv            # default /home/user/research-work/analyzers-cpp/venv
export CPPFE_LIBCLANG=/usr/lib/llvm-18/lib/libclang.so.1
```

Every level, contract form (`--repo-id`/`--commit` default to the checkout's origin URL and the
commit read from `.git` files; no git command is run):

```sh
analyzers/cpp/analyze --level P0 --repo CHECKOUT --out p0.jsonl --run-meta p0.json
analyzers/cpp/analyze --level P1 --repo CHECKOUT --out p1.jsonl --run-meta p1.json
analyzers/cpp/analyze --level P2 --repo CHECKOUT --out p2.jsonl --run-meta p2.json
analyzers/cpp/analyze --level P3 --repo CHECKOUT --out p3.jsonl --run-meta p3.json
analyzers/cpp/analyze --level F  --repo CHECKOUT --out f.jsonl  --run-meta f.json [--jobs 2] [--build-timeout 1200]
```

Useful options: `--work DIR` keeps facts, logs and the build log; `--keep-facts FILE`;
`--facts-only` stores facts and run.json without running the engine (decision D-014; the pilot uses it);
`--extract-budget S` limits the compiler pass at P3/F (default 600 s); `--registry conan|vcpkg --packages
NAMES` tries the registry recipe first at F; `--compile-db FILE` gives F a compile database as the project's own means instead of a build
(used for the conformance corpus, which has no build system); `--no-tidy` skips the clang-tidy
baseline (it roughly doubles P3/F time).

* Tests: `/home/user/research-work/analyzers-cpp/venv/bin/python -I -m unittest discover -s analyzers/cpp/tests -v`
  (the libclang test is skipped when libclang cannot be loaded).
* Pilot (protocol `pilot/run-protocol.md`): `pilot-runs/checkout_units.py`, then `pilot-runs/pilot_cpp.py`;
  summary in `pilot/runs/cpp/`.
* Conformance: `analyzers/cpp/conformance/run_conformance.sh` (outputs in
  `/home/user/research-work/analyzers-cpp/conf`).
* Pilot: `analyzers/cpp/pilot-runs/run_pilot.sh NAME CHECKOUT URL`.

`run.json` holds: analyzer name and version, level, repository and commit, tool versions (Python,
tree-sitter, tree-sitter-cpp, libclang, clang, clang-tidy, cmake), start and end time, wall-clock
and CPU seconds (this process plus children), peak memory (largest of this process and its
largest child), files seen, analysed, failed and not reached, candidate facts, records, network
use and whether project code was executed, the engine's message, and for P3/F the `build` object
(outcome from the closed list, first error, translation units, commands with exit codes and times).

## 3. Limits (read before using the numbers)

* **P1 cannot name a source's structure** (no types), so the comparator, which requires
  `structure.class`, fails almost every conformance idiom at P1; this is the expected ceiling, not
  a bug. P2 already recovers most of F on code whose types are declared in the same file.
* Candidates are chosen by name. Project functions named like table operations (`split`,
  `find`, `insert` on project types) are candidates; the engine can exclude them only when the
  facts show the receiver is not a sequence or (P3/F) the declaration is the project's own.
* Loop analysis is pattern based: induction variables are variables of the `for` initialiser or
  update, variables compared in the condition and modified in the loop, and variables modified in
  the loop and used in an index or dereference; bounds and starts are normalised against the
  source they index (`a.size()`, `v.end()`, a local holding a size, `rbegin/rend`). Aliases,
  pointer arithmetic other than `++p`/`p + k`, `goto` loops and data-dependent cursors are
  described as far as the shapes allow and otherwise marked `var`, `data` or `unknown`.
* Macros: at P1/P2 only `assert` and function-like macros defined in the same file are known as
  macros; other invocations (`EXPECT_TRUE`, project macros from headers) are known only at P3/F.
  Unusual macro syntax (a macro used as a statement without `;`, `FOREACH(x, v) {`) can mislead
  tree-sitter locally.
* F misses instantiations of members of class templates (1.1) and element types of views other than those
  listed in 1.1; it parses each source in one configuration (the first in the compile database).
* The F build-outcome classification is a heuristic over the build log; network use by a build is
  reported from declared fetchers (FetchContent, ExternalProject, CPM, Conan, vcpkg) and fetched
  submodules, not monitored.
* The shared engine and the conformance expectations were changing while this was written; the
  figures in `conformance-results.md` and `pilot-runs/` are a snapshot (date and time in the
  files).
* Downloaded repositories are untrusted: P0-P2 run no project code and use no network; P3 runs no
  project code; F runs the project's own build scripts (CMake/Make/...) in a copy, which is
  recorded as `executed_project_code: true` in `run.json`.

## 4. Repair round (front end 0.3.2, IR 2; decision D-023)

Everything below was done in the one repair round before the main study and is frozen with spec v2.

### 4.1 Front-end defects of the pilot error analysis

Every defect of the "front end" list of `pilot/analysis/error-analysis/cpp.md` has a regression test built from its
real case in `tests/test_regressions.py` (task id and anchor in each test). Fixed:

| Defect | Fix (level) |
|---|---|
| F-INDVAR | a variable declared in the loop body, or one the body only assigns afresh (`lastjoy = open(i)`, `onOpen = NULL`), is not an induction variable; an accumulator updated by arithmetic on itself (`crc = (crc >> 8) ^ t[...]`) is not a cursor (P1) |
| F-DPROW | the constant outer subscript of `dp[0][i]` stays an access candidate of its own (P1) |
| F-SIZEOF | `sizeof(a)` and `sizeof(a)/sizeof(a[0])` are size queries (stage `sizeof`) and count as the source's size in indices: `name[sizeof(name) - 1]` is end-relative (P1) |
| F-FIELDWRITE | writes through a member of an element (`v[0].x = e`, `v.back().x += e`, also in loops) carry stage/access `mode` and `through: "field"` (P1) |
| F-ADDROF | `&v[0]`, `&v.front()`, `&*v.begin()` handed on as a pointer are a raw view (stage `&`, syntax `operator`, anchored at `[`) (P1) |
| F-SINK | an append under a body condition that reads the loop's elements is attached to the loop (`x_chosen_by_elements`) (P1) |
| F-TEMPTYPE | type of temporaries naming a standard type (`std::string("c")[1]`) and of braced literal lists (`std::initializer_list<int>`, extent) (P2) |
| F-NEWARR | `auto p = new int[100][200]` has type `int[100][200]` (extent 100) (P2) |
| F-SAMEFILE | member chains through classes defined in the same file (`m_imp->m_stack`, through smart pointers, members inside `#if` branches of the class body); bare macro lines at file scope (`CDT_ENSURE_PRECISE_MATH_FOR_CONSTRUCTIONS` before `namespace CDT {`) no longer swallow the rest of the file, so out-of-class template members get their parameter types (P1/P2) |
| F-ALIAS | pointer cursors through casts (`(const uint8_t*) this->p`), offsets and aliasing locals (`first_kw_arg = argnames + k`); single-assignment body locals linear in an induction variable (`__pyx_v_d = __pyx_t_13`) are substituted in indices and reported as loop `locals`; an index that reads an induction variable only through an element read (`t[(crc & 0xFF) ^ *p++]`) is `indirect` (P1) |
| F-INDEXNORM | casts in indices, `(i + 1) % v.size()` (`x_wrap`), loop-invariant additive offsets (`x_invariant_offset`), `erase(begin() + a, ...)` positions (P1) |
| F-PTRCHASE | `p = p->next` is a step (`delta: 1`, `x_step: "link"`); a pointer declared before the loop and stepped in the body is a cursor normalised against the storage it starts in (P1) |
| F-CALLIDX | `T(i, j)` on a variable is an element access (`syntax: call`, `subscripts` per argument, column-major linear `index`) and is absorbed into the loop (P1) |
| F-PREPROC | statements split across `#if/#else` branches: the first-branch parse variant is used when it has fewer errors, sites of the second branches are added from the second-branch variant (byte offsets unchanged; groups of at most 300 lines) (P1) |
| F-P3MEMBER | member expressions get the compiler's type; when the unit drops the expression (missing headers), the member's type comes from the referenced field declaration or from the base's class field table (P3/F) |
| F-P3DECAY | the inner (unconverted) expression's type wins over the implicit conversion with the same extent (arrays undecayed); types of invalid declarations are dropped (P3/F) |
| F-CONSTIDX | an index naming an enumerator or integral constant declared elsewhere is `k: constant` at P3/F; same-file constants (constexpr, const with constant initialiser, enumerators, integer macros, `sizeof`) at P1 |

Partly fixed: F-PTRCHASE on google/snappy `snappy.cc:999` (the cursor `ip` is now related to `input` in the inner
loops, but the outer `for (;;)` still has no induction variable because `ip` is attributed to the inner loops that
step it), F-ALIAS on stbrumme/hash-library `crc32.cpp:375` (the table lookup is now `indirect` and the cursor's source
is `current`, the pointer it aliases, not `currentChar` as labelled).

### 4.2 IR 2 facts (ir.md section 16)

* **Files (F1).** One `file` fact per examined file (every extension R-LANG-1 maps, plus `.h`): `language` by R-LANG-1
  and the `.h` rule of R-LANG-2 (C++-only token outside comments and strings, else `cpp` only if the repository has no
  `.c` file); `.c`, `.m`, `.mm` (Objective-C++), `.cu` are recorded with `analysed: false, reason: outside_population`
  and never parsed; `.ino` is C++. For C++ files: `code_lines_rle`, `line_count`, `size_bytes`, `cpp_only_token`
  (`.h`), `analysed`/`reason`, and the informative copies `x_code_role`, `x_vendored`, `x_generated` of the codebook
  v2 path and head-comment rules (ir.md 16.4 leaves these decisions to the engine). `run.repo_has_c_files`.
* **Functions (region frame).** One `function` fact per function, method, lambda (`closure`) and function-like macro
  body, whether or not it holds a candidate: id (the string sites carry in `function.id`), start (template header
  included) and end positions, kind, parent, `outermost`, `parent_type`, `generic_params`.
* **Site status (16.2).** `binding.declared_in`/`decl_at` (P1; undeclared names get `declared_in: not_found`, and at
  P3/F the compiler's declaration with `other_file`); type `origin` (`std`/`builtin`/`repo`/`third_party`), `decl_at`,
  `defines` (iteration protocol, integer subscript) for repository types, `extent`, `element_is_reference`;
  `value.from_call`, `value.sequence_uses` (for-each, std:: sequence-only call, integer-literal subscript of the same
  binding), `value.searched`; `stage.decl` for callees defined in the same file at P1 (R-EXCL-7a) and, at P3/F, with
  `path`/`line`, `module`, `kind`, `owner`, `mutating` from the compiler; unresolved overloaded calls in templates
  resolve to the overload set's first declaration.
* **Index kind (16.3).** `k` on every index normal form (`literal`, `constant` with `names`, `variable` when every name
  is a same-file variable or parameter; omitted when a name is declared elsewhere below P3), `key: string` for string
  literal subscripts.
* **Other v2 facts.** `context.conditional` (F7, include guards excepted), loop `locals` (R-UNIT-3b), element
  variables as loop variables in subscripts (R-UNIT-3a), `condition_tests_empty` (worklists), ivar bound `tokens` and
  `binding.init.length` (creation lengths, F2), `result.zero_test`, `result.use: guard` (F9), stage syntax `pattern`
  for structured bindings, `*` stages with an index argument for `*v.begin()`, `*std::prev(v.end())` and straight-line
  cursors (R-UNIT-10), string `+`/`+=` candidates (a string literal operand at P1, a same-file string type at P2), free
  calls receiving a loop source and position (R-EXCL-8). Not emitted: `context.compiled`, `implicit_conversion`,
  ivar `continues`, `secondary`, `drains`/`reslices`, recursion `params`/`exits`, `last_element_test`, operand kinds.

### 4.3 Robustness and limits for the main study

* Files above 1 MiB: `reason: size_cap`; files flagged generated by the head-comment or name rules:
  `reason: generated_excluded` (not parsed; the conformance idioms I99 and I178 in generated files therefore have no
  record by design).
* Hard time limits per unit and level: P1 and P2 together 300 s (`--level P1 --also-level P2 --time-limit 300`, one
  pass that writes both facts files; files past the deadline are recorded with `reason: time_limit`; a per-file alarm
  bounded by the deadline; `run_units.py` kills the process 60 s after the limit as a backstop); P3 900 s (compiler
  pass budget `min(600, limit - 120)`, then the facts deadline); F: 1200 s for the build (`--build-timeout`).
* A file whose extraction raises (or exceeds the per-file alarm) is recorded (`parse_failure` / `time_limit`); the run
  continues. A crash inside libclang itself (P3/F) can still end the process; `run_units.py` then records the level as
  not finished.
* P3/F record per file whether the compiler actually analysed it: `x_compiled` (reached by a translation unit without
  a fatal error) and `x_reached_by_unit`; `run.json` lists `files_compiled`.
