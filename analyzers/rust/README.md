# Rust analyzers (P0–F)

Front ends for Rust that write the site facts of `analyzers/common/ir.md` (IR 2 since the D-023 repair,
front end 0.2.0; section "Main-study repair" below); the shared
engine (`analyzers/common/engine/`) turns them into records. Everything here reports
observations; no codebook decision is made in this directory (contract:
`analyzers/README.md`).

| Path | Content |
|---|---|
| `analyze` | the contract's command line for all levels (`--level {P0,P1,P2,P3,F} --repo DIR --out records.jsonl --run-meta run.json`) |
| `p0/ p1/ p2/ p3/ full/analyze` | the same wrapper with the level fixed (separate entry points per the layout of `analyzers/README.md`) |
| `frontend/` | Python front end: `walker.py` (sites, values, chains, results), `loops.py` (loops, induction variables, accesses, exits, effects, recursion), `scope.py` (functions, local bindings), `ts.py` (tree-sitter, position-preserving re-parse of macro arguments and `macro_rules!` bodies), `rtypes.py` (type spellings), `oracle.py` (compiler facts), `build.py` (crate discovery, cargo, Clippy, build outcomes), `files.py`, `__main__.py` (front-end CLI) |
| `driver/` | `rsfacts-driver`, a rustc driver (compiler-internal interfaces of rustc 1.97.0) that writes the compiler facts used at P3 and F |
| `tests/test_frontend.py` | unit tests of the front end's own logic |
| `run_conformance.sh`, `run_pilot.sh` | the acceptance runs |
| `run_units.py` | the main-study walk (checkout, eligibility, replacement, P1/P2 facts, `main-study/runs/rust/units-status.csv`) |
| `rerun_pilot_syntax.py` | in-sample check: P1/P2 on the pilot checkouts into `/home/user/research-work/pilot-runs-v2/rust/` |
| `tests/test_regressions.py` | one regression test per repaired front-end defect, each from its real pilot case |
| `conformance-results.md` | per-level results on `spec/conformance/rust/` and the cause of every failure |
| `pilot-runs/<unit>/<level>.run.json`, `pilot-runs/README.md` | the pilot runs: cost per repository and level, build outcomes, pairwise comparison of levels |
| `ir-requests.md`, `engine-issues.md` | `x_` fields emitted and why; engine defects found, with facts and expected records |
| `requirements.txt` | pinned Python packages (`tree-sitter==0.27.0`, `tree-sitter-rust==0.24.2`) |
| `../../spec/tables/rust.additions.json` | table additions (scalar spellings `{integer}`/`{float}`, library return types), each with status and source |

## Main-study repair (D-023), front end 0.2.0

The front-end fix list of `pilot/analysis/error-analysis/rust.md` and every case with cause `FE` in
`rust/cases.jsonl`, each with a regression test from its real case (`tests/test_regressions.py`):

| Defect (cases) | Cause found | Fix |
|---|---|---|
| F-MACROLINE (T0511207788ae, T559fe42b7616) | the re-parse wrapper `fn __rsf(){` overwrote the first line break when line 1 is shorter than 11 bytes, so every node of a re-parsed macro argument (and `macro_rules!` body) was one line early | `ts.place_prefix` writes the wrapper tokens without touching line breaks |
| F-BINDID (T013c4a9effa2, T9fb9cf74c580, Tf8d85d22e1eb) | ids were already unique per declaration (`fn#name~k`), but values were deduplicated **by spelling** inside a site, so two `s` locals in one loop were one value; the shadowing cases also lacked the `collect` init through a turbofish and the use of a lazy binding as the base of an inlined argument pipeline | values keyed by spelling + declaration; `binding.init` reads `collect::<T>()` (with `of`); argument-pipeline bases are linked uses |
| F-SAMEFILE (T6e2fce3a74a6, Te2733f65d131, Te2e000de97b9) | P2 knew only free-function returns and `self` fields | same-file method returns (`self.m()`, `x.m()` on a same-file struct, `Type::m()`), fields of non-self values of same-file structs; stage `result_type` and `decl` (origin `repo`, path, line) |
| F-TUPLEFIELD (Te560cc121e00) | tuple-struct fields not collected | fields `0`, `1`, … |
| F-TEMPTYPE (T76393dd45bcd, Tdb0aa481a3cd) | `None`/`Some`/`Ok` and `alloc::vec!` untyped | constructor types; path-qualified `vec!` |
| F-CONSTRANGE (Tb465164f9084, Tc7ffc33cb6f7) | a named `const` range was a variable index | same-file `const` ranges are reported as range arguments with `k: constant` |
| F-SCALAREXPR (Ted5422058a83) | arithmetic receivers not scalar | `is_scalar` for numeric operators, casts to primitives, primitive constants |
| F-SUBSCRECV (Tadfc693886b1) | a subscript that is the receiver of a method chain was left to the chain, which is no candidate when no stage is a table name | such subscripts are sites of their own |
| F-IFLET (T5af01582e3e4) | range-subscript bounds were not position uses; range subscripts were absorbed into loops as accesses | bounds of range subscripts are `position_arg` uses; range subscripts in loop bodies are body sites (v2 R-UNIT-3a) |
| F-FIELDWRITE (Tf0c00321f3ec) | `a[i].f = x` not an assignment target | `result.use: assignment_target` (+ `x_field_write`), stage `mode: write` |
| F-LOOPSRC (T2c6f3acf698e) | `TcpListener::bind(..).unwrap()` untyped, `incoming()` unknown | unwrap/expect/`?` peeled from typed initialisers; receiver-typed library returns; table rows (additions) |
| F-INDEXNORM (T3c7b0aaa61a6) | `w * i + w - 1` was `unknown` | variable stride with a loop-invariant variable offset keeps the strided term (`x_offset: variable`) |

Also fixed while doing this: function items nested in function bodies were never analysed (their
sites were lost); they are now walked with their own function id and parent.

**IR 2 facts** (ir.md §16, including the same-day correction): `run.ir_version "2"`,
`repo_has_c_files`; a `file` fact for every file of the R-LANG table (non-Rust files `analysed: false,
reason: outside_population`, `.h` with `cpp_only_token`), with `code_lines_rle`, `line_count`, `size_bytes`,
`analysed`/`reason`; a `function` fact for every function, method, nested function, closure and
`macro_rules!` definition (start/end, kind, parent, outermost; site `function.id` resolves to it); site
status facts (`binding.declared_in`/`decl_at`, type `origin`/`module`/`decl_at`/`defines`, value
`from_call`/`sequence_uses`/`searched`, stage `decl` with `kind`, `path`, `line`, `owner`, `mutating`,
origin `third_party` + `module` at P3/F); index kind `k` (`literal`/`constant`/`variable`) in the index
normal form of subscripts, `constant`/`names`, `key` for literal string keys, `value` for variable indices;
size locals substituted (`let n = v.len(); v[n - 1]` is end-relative); `context.conditional` under
`#[cfg(..)]`; string `+`/`+=` operator sites (R-CANON-20); slice-pattern destructuring (stage syntax
`pattern`, R-UNIT-11). `code_role`, `vendored`, `generated` are not front-end facts (ir.md §16.4: the engine
derives them and writes them into the frame output); the walk's eligibility uses the engine's own context
functions, as in the pilot.

**Robustness and frozen rules** are in `build-env.md` sections 3.1, 4 and 5: 1 MB file cap, generated files
skipped, unparsable files recorded, 5 min for P1+P2, 15 min P3, 20 min F, manifest search below the root,
the pinned-toolchain rule, per-file semantic reach.

Not fixed (not front-end defects, or outside the repair): the engine-side cases of the error analysis
(E-*), the codebook cases (C-*), labels (L-COL), and the INFO cases (types from other files at P2).

## Install and run from a clean machine

Requirements: Linux x86-64, Python 3.13, rustup. Commands as used on the coordinator's machine
(4 cores, 15 GB):

```sh
# 1. Rust 1.97.0 stable with the compiler's own crates (for the driver) and Clippy
rustup toolchain install 1.97.0 --profile minimal --component rustc-dev,clippy
rustup default 1.97.0          # the driver links against this exact compiler

# 2. Python environment for tree-sitter (P1-F); the wrapper re-executes itself under it
python3 -m venv /home/user/research-work/analyzers-rust/venv
/home/user/research-work/analyzers-rust/venv/bin/pip install -r analyzers/rust/requirements.txt

# 3. (optional) build the driver now; `analyze` builds it on first use at P3/F
RUSTC_BOOTSTRAP=1 CARGO_TARGET_DIR=/home/user/research-work/analyzers-rust/driver-target \
    cargo build --release -j 2 --manifest-path analyzers/rust/driver/Cargo.toml

# 4. any level
analyzers/rust/analyze --level P2 --repo /path/to/checkout --out records.jsonl --run-meta run.json \
    [--repo-id https://github.com/o/r] [--commit SHA] [--work DIR] [--keep-facts facts.jsonl] [--jobs 2] [--timeout 1200]

# 5. acceptance
analyzers/rust/run_conformance.sh        # all levels on spec/conformance/rust + compare.py
analyzers/rust/run_pilot.sh              # all levels on the pilot units (checkouts in scratch)
/home/user/research-work/analyzers-rust/venv/bin/python -m unittest discover -s analyzers/rust/tests -v
```

`--repo` may be a git checkout or an unpacked registry crate (`tar xzf name-version.crate`);
without `--repo-id/--commit` the wrapper reads `.git/HEAD` (without running git) or, for a
crate, `.cargo_vcs_info.json` and `Cargo.toml` (`crate:name@version`). Scratch output, the build
copy and the cargo target directory live under `--work` (default
`/home/user/research-work/analyzers-rust`); the copy and the target directory are deleted after
each run. Exit status is 0 when records were written, even when files or the build failed.

What each level runs, reads and may touch:

| Level | Runs | Project code executed | Network |
|---|---|---|---|
| P0 | shared lexical front end `analyzers/common/p0` (`--language rust`) | no | no |
| P1 | tree-sitter syntax front end, facts of one file at a time | no | no |
| P2 | P1 + declared types, `use` aliases, literal/constructor types, same-file function return types, table library returns | no | no |
| P3 | P2 + `rsfacts-driver` on every crate root of a copy with guessed flags (`--edition` and default features from the manifests, `--test` for unit tests), no `--extern` for dependencies, no build scripts, no procedural macros; errors tolerated; then `clippy-driver` with the same flags | no | no |
| F | P2 + `cargo fetch`, `cargo check --workspace --all-targets` on a copy with `RUSTC_WORKSPACE_WRAPPER=rsfacts-driver`, then `cargo clippy` (same target dir) | yes: build scripts and procedural macros of the project and its dependencies (recorded in `run.json`) | yes: crates.io downloads (recorded) |

A loose directory of `.rs` files without a manifest (the conformance corpus) is built at F
through a synthetic workspace written into the copy: one library package per root file
(roots = files no other file declares with `mod x;`), edition 2021.

`run.json` holds: analyzer name/version and level, tool versions (rustc with commit hash,
cargo, Clippy, Python, tree-sitter), start/end, wall and CPU seconds (this process plus waited
children), peak memory (maximum RSS of this process or of its largest descendant, from
`getrusage`; not the sum over parallel compiler processes), files seen/analysed/failed (with
the failing paths), candidate facts and records, front-end statistics (macro regions
re-parsed/failed, compiler crates and files, Clippy hits), network and project-code flags, the
build outcome from the contract's closed list with the first error, and a step log.

Build outcomes. F: `timeout` (20-minute limit on fetch+check+clippy), `toolchain-mismatch`
(`#![feature]` on stable, unstable library feature, required rustc newer), `build-script-failure`
(`failed to run custom build command`), `dependency-failure` (resolution, download or manifest
errors in dependencies, or errors only in non-member packages), `platform-unsupported` (first
error names an OS/target restriction), `partial` (errors in workspace members), `other`, `ok`.
P3 (no build by definition): `ok` when every root type-checks, `dependency-failure` when every
root fails and the first error is an unresolved crate/import/macro, `partial`, `other`.

## Design

**One walker for every level.** `frontend/walker.py` reads the concrete syntax tree of each
file (tree-sitter-rust 0.24.2; the same parsing technology as the other languages' P1) and
writes `file` and `site` facts. Each object carries the lowest level whose information it
needed (ir.md §3), and the front end is run once per level with everything above that level
left out, so a P1 file contains no P2 objects even where IR 1 lacks an object form
(`ir-requests.md` R2).

* P1 (syntax of one file): candidates are loops, maximal method chains and calls containing a
  name of the table's `operations` or `collisions` (rust.json + additions), subscripts, and
  structural recursion (a function calling itself with an argument derived from a parameter:
  `&s[1..]`, halves of `split_at`). Chains are listed in data-flow order with every stage as
  spelled (identity adaptors and `Option` tails included: whether `.copied()` after `.min()` is
  an iterator stage is the level's business, decided by the engine from types). Argument
  pipelines (`a.iter().zip(b.iter().rev())`) are inlined as stages. Local bindings are resolved
  lexically (let, parameters, patterns, closures), so `result.binding.uses` links a lazy
  pipeline bound to a local with the loops and chains that consume it, positions with the
  sites that use them (`position` arguments), size queries with the loops they bound
  (`loop_bound`, `ivar_init`, `index_expr`, `arg_with_raw_view`). Loops: one fact per
  outermost loop with nested loops inside; integer induction variables from `for i in a..b`
  (`.rev()`, `.step_by(k)`), from the comparisons of `while`/`loop` conditions and break tests,
  and cursors updated in the body and used as subscripts (`w` of a read/write compaction, `j` of
  a converging pair), each normalised relative to the source it indexes (`init`, `bound`,
  `updates`, midpoints `lo + (hi - lo) / 2`); accesses in index normal form attributed to the
  innermost loop that owns one of their induction variables (so `m[i]` of `m[i][j]` belongs to
  the outer loop); calls on sources; exits with what their guards read; other statements
  classified by shape (`update`/`assign`/`call`).
* P2 adds, in objects marked P2: declared types of parameters, locals and fields of the same
  file (struct field types through `impl` self types), same-file type aliases and `use`
  aliases, types of literals and constructors (`Vec::new()`, `vec![0.0; n]` → `Vec<{float}>`,
  `0..n` → `Range<{integer}>`), types copied by `clone`/`to_vec`, declared return types of
  same-file functions, element types of subscripts (`m[i]` of `Vec<Vec<i32>>`), closure
  parameters of `chunks`/`windows` (`&[T]`), accumulator types (annotation or literal:
  `{integer}`, `{float}`, rustc's own spelling), and the table's library returns
  (`receiver_is_iterator` after `iter()`/adaptors on a value of known std type, `Option`/`Result`
  results of `min`, `find`, `position`, `last`, `get`, `binary_search`, …; `io::Lines` from
  `lines()` on a `BufRead`).
* P3/F add the compiler facts of `rsfacts-driver`, matched to syntax nodes by spelling position
  (path, line, byte column of start and end): value and local types after inference
  (`via: compiler`), `Iterator::Item` as the element of iterator types, the resolved declaration
  of every method and path call (`decl.qualified`, origin std/repo/dependency, declaring trait),
  `receiver_is_iterator` from trait selection on the receiver type, the receiver type before
  auto-deref, collect targets (`result.into`, `element_refs`), file build roles from cargo target
  kinds, Clippy's `needless_range_loop` on each index loop (`x_needless_range_loop`, R-LINT
  baseline), and at F the instantiations of generic definitions.

**Choice of compiler interface.** A rustc driver (`driver/src/main.rs`, ~400 lines) linked
against the compiler crates of the installed **stable** 1.97.0 toolchain (component
`rustc-dev`; `RUSTC_BOOTSTRAP=1` only to compile the driver itself). Considered alternatives:
a pinned nightly driver (same interfaces, but cargo would have to build dependencies with the
nightly compiler, and projects would be checked by a different compiler than the one the
study uses) and rust-analyzer (as a library or through `scip`/`lsif` output). The driver was
chosen for what it resolves:

* *Method receivers through auto-deref and auto-ref*: `TypeckResults::type_dependent_def_id`
  gives the method the compiler selected after the autoderef loop, and
  `expr_ty`/`expr_ty_adjusted` give the receiver type before and after adjustment
  (`self.items.iter()` on a `Vec` field resolves to `core::slice::<impl [T]>::iter` with
  receiver `&Vec<T>` → `&[T]`).
* *Trait methods*: the selected item and its trait (`trait_of_assoc`, or the trait of the impl
  for methods implemented in a trait impl); whether a receiver implements `Iterator` by trait
  selection (`type_implements_trait`), and `<T as Iterator>::Item` by normalisation.
* *Macro expansions with spelling locations*: HIR spans are spelling locations; tokens from a
  macro argument keep their position at the invocation, tokens from a `macro_rules!` body their
  position in the definition, and `ExpnKind` says which macro (bang/attr/derive) or desugaring
  produced them. Facts are therefore matched to the syntax tree at the spelling location
  (R-ANCHOR-5). rust-analyzer has its own macro expander and needs a separate proc-macro
  server; its types are inferred by a different implementation than the compiler that builds
  the project, which would make F "every type resolved by an approximation of the compiler".
* *Generic definitions versus monomorphised uses*: type checking a generic body yields types
  in terms of its parameters (`S`, reported with `generic_param`), and every call of a generic
  function defined in the crate yields its concrete generic arguments (`node_args`), which
  become one `instantiations` entry per distinct tuple (generic-to-generic calls skipped).
* *P3 and F with one mechanism*: the same binary runs under cargo
  (`RUSTC_WORKSPACE_WRAPPER`, real flags, dependencies and build scripts) or directly with
  guessed flags. Extraction happens in the `after_expansion` callback, type-checking bodies on
  demand, so a crate with errors (missing dependencies at P3, a failing target at F) still yields
  the facts of every body that type-checks; a body whose type checking aborts the session is
  caught and counted (`failed_bodies` in the driver output).

**Macros.** Arguments of macro invocations (`assert!`, `vec!`, `println!`, user macros) are
token trees for tree-sitter; `ts.MacroArgs` re-parses them in a buffer of the file's length
with the same line breaks, blanking everything else, so every re-parsed node has the byte
position of its token; regions that do not parse as expressions are dropped and counted
(`macro_regions_failed`). Sites found there get `context.macro = {role: argument, name}`.
`macro_rules!` transcribers are re-parsed once per rule with `$x` re-spelled `_x` (same length)
and repetition markers blanked; their sites are emitted once, at the definition, with
`role: body`, `defined_in_repo: true`, metavariables spelled `$x`, and no type facts at any level
(the types of `$v` differ per invocation; IR request R18). Bodies of macros defined outside the
repository and output of derive/attribute/procedural macros are not reported (R-CTX-MACRO);
compiler facts at spans of generated code match no syntax node.

**Generics.** Type parameters, `where` bounds, `impl Trait` and `dyn Trait` parameters are
read from the syntax (`function.generic_params`); values whose declared or compiler type is a
parameter carry `generic_param`. At F, sites in generic functions carry `instantiations` with
the concrete types of those values (substituted into the declared spelling) and the anchor of
the call that caused them.

**Clippy baseline.** P3/F run `clippy-driver`/`cargo clippy` with
`--force-warn clippy::needless_range_loop` (crate-level `allow` would hide the conformance
corpus's index loops), map each primary span (the range of the `for` header) to the loop, and
record `x_needless_range_loop.fires` for every `for i in <range>` loop of a file Clippy
type-checked without errors; elsewhere the fact is omitted. On the corpus it fires on I48, both
loops of I56 and I63, and on none of the lockstep, strided, backward, neighbour or two-cursor
loops, matching codebook R-LINT L1–L8.

## Pilot protocol mode and spec v1

`analyze --facts-dir DIR` stores `facts.jsonl.gz` (and `build.log` at P3/F) without running the
engine (decision D-014); at F the facts file exists only for build outcomes `ok`/`partial`,
otherwise the driver's extraction is stored as `partial-facts.jsonl.gz`. `run_pilot_protocol.py`
implements `pilot/run-protocol.md` (checkout, eligibility, levels, IR validation, status CSV);
the environment is in `build-env.md`. Facts use the spec-v1 encodings of ir.md §15 (boxes for
`receiver_is_iterator`, `element_ref`, `var_type`; `decl.trait`, `compound_op`, stage `mode`,
`from_closure`, `state` cursors). A defect found while preparing the pilot and fixed before it:
the driver discarded the compiler's exit status, so under cargo a crate with errors looked
built (trial runs before 2026-12-06 03:00 may have reported `ok`/`partial` where compilation
had failed; their outcomes came from the error messages, not the exit status).

## Limits (known, not hidden)

* **Engine and expected records move.** Conformance numbers are a snapshot of the engine on
  2026-12-06; re-run `run_conformance.sh` after engine changes.
* **P3 loses whole crates on fatal front-end errors.** A parse error or a `mod x;` whose file a
  build script generates (gir) aborts rustc before expansion: no compiler facts for that crate
  (counted in `run.json` `frontend_stats.oracle_crates`).
* **P3 compiles every target alone**: sibling crates of a workspace are missing dependencies
  too; cfgs other than default features and `test` are not guessed; `env!` of build-script
  variables fails (sad).
* **F records when the build fails**: the facts are then those of P2 plus whatever the
  driver extracted; records are still written (labelled F, with lower resolutions) and the
  failure is the build outcome. content-aware-resize (manifest of an old dependency rejected by
  cargo 1.97) gives F records equal to P2's.
* **Candidate detection is by table names.** Chains on user methods named like operations are
  reported (the engine rejects collisions when types allow); traversals spelled with names
  outside the table (user iterator adaptors) are not candidates unless they are loops.
* **Loop analysis is syntactic.** Induction variables need a linear comparison or a range
  header; data-dependent cursors, aliases of a source (R-LINT L7) and accesses through method
  calls (`self.get(i)`) are not related to the loop's sources; loops inside closures are sites
  of the closure.
* **P2 inference is local and shallow**: no types across user method chains, no inference
  from later uses, no other files (by contract).
* **Instantiations** are recorded for direct calls of generic free functions and methods of
  the crate; generic `impl` blocks and trait-method dispatch to generic impls are not followed.
* **`receiver_is_iterator`, `element_ref`** have no level object in IR 1 (R2, R15).
* Doc comments (doctests) are not analysed (R-EXCL-10); files are read as bytes, so a BOM
  shifts columns on line 1; generated files that build scripts add to the copy are not analysed
  (the file list is the checkout's).
* Peak memory is the largest single process, not the sum over parallel `rustc` jobs.
