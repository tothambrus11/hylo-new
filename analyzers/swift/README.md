# Swift analyzers (front ends P1, P2, P3, F; P0 by delegation)

Status: repaired and frozen for the main study, 2026-12-06 (front end 0.2.0). Contract: `analyzers/README.md`.
Facts format: IR 2 (`analyzers/common/ir.md` §16). The shared engine (`analyzers/common/engine/`) turns the facts into
records; nothing here makes a codebook decision.

| Path | What |
|---|---|
| `analyze` | the contract's command line (all levels); thin shell around `swiftfe/analyze.py` |
| `p1/`, `p2/`, `p3/`, `full/` | per-level entry points (`analyze --level …`); P0 is `analyze --level P0` (shared `analyzers/common/p0`) |
| `swiftfe/expr.py` | expression model over the tree-sitter tree (fixes two tree-sitter-swift parse errors, below) |
| `swiftfe/syntax.py`, `swiftfe/loops.py` | P1/P2 front end: candidate sites, values, chains, loops, recursion, results |
| `swiftfe/swtypes.py` | type spellings: `[T]` → `Array<T>`, element types |
| `swiftfe/compiler.py` | P3/F enrichment from the compiler's typed AST (JSON), instantiations (F) |
| `swiftfe/driver.py` | P3 (no build) and F (the project's own build) drivers, build outcome classification |
| `swiftfe/platform.py` | build platform by imports (decision D-009) |
| `requirements.txt` | pinned Python packages (tree-sitter 0.27.0, tree-sitter-swift 0.7.4) |
| `tests/` | unit tests (`python3 -m unittest discover -s analyzers/swift/tests`) |
| `tools/conformance_report.py` | runs every level on the corpus, writes `conformance-results.md` |
| `conformance/` | the corpus's P2, P3 and F facts (inputs for engine issues) |
| `conformance-results.md`, `pilot-runs/` | results (conformance; per-repository costs and pairwise comparison) |
| `ir-requests.md`, `engine-issues.md` | x_ fields the IR lacks; engine disagreements with facts and expected records |
| `../../ci/swift/` | macOS CI workflow and scripts (F for Apple-platform units), local pilot runner |

## Repair round (D-023), front end 0.2.0

Fixed, each with a regression test from its pilot case (`tests/test_repairs.py`): FE-literal-subscript (integer
literal subscripts and `at:` positions in the index normal form with `k`), FE-interpolation-missing,
FE-call-in-loop-condition-missing (`!a.f(x)` mis-parse re-associated), FE-loop-in-closure-missing (the function
failed on `if let x = x`; type inference now guards self-reference), FE-p2-dict-constructor-type,
FE-p2-dict-literal-type, FE-static-member, FE-optional-binding-type, FE-p2-cast-type, FE-p2-constructor-type,
FE-p2-member-chain-type, FE-seq-arg-not-value, FE-receiver-operator-not-split, FE-no-binding-member (binding id
and `declared_in: other_file`; at P3/F the implicit `self` node no longer gives the member its type),
FE-site-result-as-position, FE-free-func-as-method, FE-result-use-member, FE-exit-dependence (do/catch),
FE-recursion-derivation-not-absorbed, FE-type-canonical-tuple, FE-f-dump-coverage (per-file `x_typechecked`,
`typed_share`/`reach` in run.json; at F untyped files are `analysed: false, reason: not_in_build` and give no
sites). Also fixed on the way: end-relative indices (`a[a.count - 1]`) lost their `base: end`.

IR 2 facts: `function` facts (func/init/deinit/subscript, computed properties and their accessor blocks,
closures; ids equal site `function.id`), file `analysed`/`reason`/`code_lines_rle`/`line_count`/`size_bytes`,
run `repo_has_c_files`, status facts (`binding.declared_in`/`decl_at`, type `origin`/`decl_at`/`defines`/`tuple`/
`element_is_reference`/`extent`, value `from_call`/`sequence_uses`/`searched`, same-file `stage.decl` at P1/P2,
compiler `decl.kind`/`owner`/`module`), index `k`/`constant`/`names`/`key`/`value`, `literal_kind`,
`context.conditional` (every `#if` branch at P1), `result.zero_test`, recursion `params`/`exits`, loop-local
substitution (`let k = r * cols + c`), header subscripts by an outer index, element variables used as indices
(`indirect`), string `+`/`+=` and `String(decoding:)` candidates. Not emitted: `binding.init.length`, bound
`tokens`, `secondary`, `continues`, `drains`/`condition_tests_empty`, `guard`/`last_element_test`,
`implicit_conversion`, `through`, stage `pattern` and `*` (Swift has no array destructuring or dereference
syntax), `context.compiled` at P3/F.

Robustness: files above 1 MB and generated files (the engine's own R-CTX-GEN decision) are skipped and recorded;
one hard limit per unit (P1+P2 5 min via an alarm, P3 15 min including the syntax part, F build 20 min);
a file whose analysis raises is recorded (`reason: parse_failure`); after a tree-sitter parse error the erroneous
stretch is cut at top-level declarations and each piece is re-parsed alone with the rest blanked (offsets kept),
the remaining error pieces are counted (`x_parse_error_regions`). Platform rule (D-009 as frozen by D-023):
imports inside `#if` branches that test `canImport`/`os`/`targetEnvironment`/`arch` do not send a unit to macOS;
manifests below the repository root count (and F builds the shallowest one).

Main-study walk: `run_units.py` (`walk`, `retry`, `refacts`, `report`, `pilot`); results in
`main-study/runs/swift/`. Table additions (`spec/tables/swift.additions.json`): `+=` (append), `split` (eager),
`merge` (set_algebra in place).

## Design

One fact file per run. Every object in it carries the lowest level whose information was
needed to observe it (`lvl`, ir.md §3), so the engine can be run at any level up to the one the
front end ran at, and a P2 record never uses more than a P2 front end could see.

**P1 (syntax tree, one file).** tree-sitter-swift 0.7.4 (the same parsing technology as the other
languages' P1). Candidates: every `for`/`while`/`repeat` statement (outermost; nested loops inside),
every maximal method/call chain that contains a name from the table's `operations` or
`collisions` lists, every subscript, constructors spelled like containers with an unlabelled
argument (`Array(x)`, `[Int](x)`, `Set(x)`), and structural recursion (a function calling itself
with an argument derived from a parameter: `s.dropFirst()`, `s[..<mid]`). Observed without name
resolution: stage names, receivers (`stage:n` or a value), argument shapes and labels, closure
shapes (`binop`, `key_compare`, `predicate`, …), trailing closures, optional chaining, what the
result is used for (bound/returned/passed/compared/absence test/…), uses of locals bound to a
chain (`binding.uses`), loop induction variables normalised relative to a source (`0..<a.count`,
`a.indices`, `a.indices.reversed()`, `stride(from:to:by:)`, `while i < a.count`, converging
pairs, binary-search midpoints, read/write cursors), accesses in the index normal form, calls on
sources in loop bodies, exits, and body effects. Absorption decisions are left to the engine
except one that ir.md §10 assigns to the front end: reads of the head, size tests and derivations
of a recursion parameter get no separate facts.

**P2 (adds, from the same file).** Declared types of parameters, locals and stored properties
(also from other extensions of the type in the same file), literal and constructor types, the
type of `self` in extensions, element types derived from them, generic parameters (`<C: P>`,
`where` clauses, `some P`/`any P` parameters; a value whose declared type mentions a generic
parameter gets `generic_param`), imports (`x_imports`), and the table's `library_returns`
(`a..<b`, `1...`, `stride`, `zip`, `x.indices` on arrays, `readLine()`). The accumulator type of a
loop update (`var s = 0`) is P2, so the whole effect is P2 as ir.md §7.6 prescribes (see
ir-requests.md on what this costs P1).

**P3 and F (one compiler front end, driven two ways).** The syntax facts keep the byte span of
every value expression and every stage name token; the compiler's typed AST is matched to them by
byte offset, and each match adds a `types` entry (`via: compiler`), a stage `decl`
(`qualified`, `origin` std/repo/dependency) and a stage `result_type`, all with `lvl` P3 or F.
F also adds `instantiations` for sites in generic functions (one entry per distinct tuple of
concrete type arguments seen at call sites in the repository, from the AST's substitution maps).

### Choice of compiler interface

Mechanism: `swift-frontend -frontend -dump-ast -dump-ast-format json` (Swift 6.3.2 on Linux;
Xcode 26.6's Swift 6.3.3 on macOS), batches of `-primary-file`s per module, types demangled with
`swift-demangle --compact`. The typed-AST column was verified in this session on the corpus and
the pilot units (`swiftfe/compiler.py`, unit test `CompilerTest`); the other columns are from
knowledge of those interfaces and were **not** re-checked here (unverified):

| Need | Typed AST (JSON) | Index store (`-index-store-path`) | SourceKit requests | SwiftSyntax |
|---|---|---|---|---|
| overload resolved per call | yes: `decl_usr` of the `declref_expr`/`member_ref_expr` at the name token | yes (USR per occurrence) | yes (cursor info per position) | no |
| protocol extension method vs requirement vs concrete method | yes: e.g. `(extension in Swift):Swift.Sequence.reduce` vs `Swift.Optional.map` | yes | yes | no |
| concrete or generic type of each receiver and intermediate stage | yes: every expression node has its type (`LazyFilterSequence<Array<Int>>`, archetypes for generic parameters) | no expression types | per position, one request each | no |
| closures | closure expressions with types and parameter types | references only | per position | syntax only |
| generic instantiations | substitution maps on every reference (`C → Array<Int>`) | no | no | no |
| works without a successful build | yes (errors become `error_expr` / `<<error type>>`; P3) | only when compilation succeeds | needs compile arguments | yes |

The JSON format is not promised stable ("no format is guaranteed stable across different
compiler versions", `swiftc -frontend -help`, verified); the front end therefore records the
toolchain version in run.json and was tested with 6.3.2/6.3.3 only. Byte offsets in the JSON are
UTF-8 byte offsets of token starts, the same unit as the anchors (schema §2.1); the `end` of a
range is the start of its last token.

### P3 driving (no project build)

The checkout's Swift files are copied into the scratch directory; imports of modules that are not
available (on Linux: Apple-only frameworks, dependencies, and the repository's own other targets)
are replaced by spaces of the same length, so offsets and anchors do not change. Files are
grouped into modules (SwiftPM target directories; otherwise app code and test code; files with
top-level code such as `main.swift`, `LinuxMain.swift` and playground pages alone in script
mode) and type-checked against the standard library and the toolchain's core libraries only.
Errors are tolerated, counted and the first one recorded (`compiler_errors`,
`compiler_first_error`); the outcome is `ok` when no file had errors, else `partial`. P3 runs no
project code and uses no network.

### F driving (the project's own build)

The checkout is copied into the scratch directory and built there:

- SwiftPM (Linux, and macOS for packages without iOS-only imports): `swift build -v --build-tests`
  (fallback without tests: outcome `partial`), dependencies fetched (network recorded).
- Apple-platform units on macOS (D-009: any Apple-only import): packages with iOS-only imports
  through `xcodebuild` in package mode (a root `.xcodeproj` in the copy is moved aside so that the
  package is built), Xcode-only units through `xcodebuild` on the top-most workspace or project;
  schemes from `xcodebuild -list -json`, library/app schemes first, destination
  `generic/platform=iOS Simulator` unless the scheme or the imports say macOS/tvOS/watchOS, code
  signing off; example apps in nested Xcode projects of a package are built as well.
- Every `swiftc` driver invocation in the verbose log (`swift build -v`, `builtin-SwiftDriver --`
  lines of xcodebuild) is replayed in frontend mode with `-dump-ast -dump-ast-format json`,
  keeping the build's module name, search paths (`-I`, `-F`), SDK, target, Swift version,
  defines, feature flags and plugin paths, and reading the source list from the response file.
  Modules whose sources lie outside the checkout (dependencies) are not dumped.

Build outcome (closed list of the contract): `ok`, `partial` (tests or a nested example app did
not build), `dependency-failure`, `toolchain-mismatch` (e.g. `SWIFT_VERSION '3.0' is
unsupported`), `platform-unsupported` (the unit needs macOS and the run is on Linux),
`build-script-failure`, `timeout`, `other`; the first error line is kept. F runs project code
(build plugins, macros, run-script phases) and says so in run.json (`project_code_run: true`).

### The hard cases (what was observed)

- **Trailing closures** are explicit in the tree; they are reported as closure arguments with
  `trailing_closure: true`. Labels of second and later trailing closures are not recorded.
- **tree-sitter-swift parse errors** (observed in 0.7.4, worked around in `expr.py`, unit tests
  `ExprTest`): a call or subscript suffix after a binary operator is attached to the whole binary
  expression (`s.first! + f(x)` parses as `(s.first! + f)(x)`, `a * x[i]` as `(a * x)[i]`), and
  `j > 0 && a[j - 1] > key` parses as `j > (0 && …)`. The builder re-associates suffixes onto the
  right-most operand and re-parses operator chains with Swift's precedence groups. Without these
  fixes the insertion-sort and recursion idioms produced wrong facts.
- **Optional chaining** (`o?.map {…}`): the stage runs on the unwrapped value. P1 marks it
  (`x_optional_chain`), P2 gives the receiver the unwrapped declared type, P3/F the unwrapped
  compiler type.
- **`.map` on an Optional versus on a Sequence**: indistinguishable at P1 (`o.map {…}` and
  `a.map {…}` are the same syntax), so the trap I85 yields a false site at P0 and P1. From P2 on,
  a declared `Int?` receiver makes the engine apply R-EXCL-2; at P3/F the declaration is resolved
  (`Swift.Optional.map` versus `(extension in Swift):Swift.Sequence.map`), which also covers
  receivers without a declaration in the file. The same holds for keyed subscripts on
  dictionaries (I86) and for `reversed()` (lazy on a `BidirectionalCollection`, eager otherwise:
  only the compiler knows the receiver's protocol; the engine now uses the resolved declaration,
  engine-issues.md E11).

## Limits

- P1/P2 lexical scoping is simple (a name resolves to the latest declaration before the use in
  the function, then to stored properties of the enclosing type in the same file, then to
  file-level globals); shadowing inside nested closures can mis-attribute bindings.
- Index normal form: offsets by non-constant expressions (`a[i + k]`) are `unknown`; loop
  induction is not tracked through `defer`, labelled `break`/`continue` or `switch` fall-through.
- Recursion: only direct self-calls with an argument derived from a parameter.
- P3 on Linux cannot type code that uses Apple frameworks (their imports are blanked, so their
  types are errors); cross-target references inside a repository are unresolved at P3.
- F on macOS: xcodebuild projects with several apps or custom configurations get at most three
  scheme attempts; signing, provisioning and run-script phases that need secrets fail as
  `build-script-failure`. Explicitly built module maps of Xcode 26 are not replayed (the replay
  builds implicit modules into its own module cache), which works for the pilot units but may
  differ from the build for unusual projects.
- The compiler's JSON format may change between Swift versions (see above).

## Install and run from a clean machine

Linux (x86_64), Python 3.11+ and git:

```
python3 -m venv /path/venv && /path/venv/bin/pip install -r analyzers/swift/requirements.txt
# P3 and F only: a Swift toolchain (tested: 6.3.2 from download.swift.org, swift-6.3.2-RELEASE-ubuntu24.04)
export SWIFT_TOOLCHAIN_BIN=/path/to/swift/usr/bin PATH=$SWIFT_TOOLCHAIN_BIN:$PATH
export SWIFTFE_VENV=/path/venv
analyzers/swift/analyze --level P2 --repo /path/checkout --out records.jsonl --run-meta run.json \
    [--repo-id URL --commit SHA] [--work /scratch/dir] [--allow-network]
```

Every level: `P0` (shared lexical front end), `P1`, `P2`, `P3`, `F`. The work directory must be
outside the checkout (default: next to `--out`); nothing is written inside the checkout. The
facts are kept next to the records (`<out>.facts.jsonl`, or `--facts-out`). Options for CI:
`--facts-only` (front end only) and `--from-facts FILE --front-stats FILE` (engine only, merging
the runner's statistics into run.json). `--synth-package` builds a directory of loose files
without a manifest as one SwiftPM target (used for the conformance corpus at F).

macOS: Xcode 26 (tested 26.6 with Swift 6.3.3 on the `macos-26` runner image); the same commands.

Tests: `pip install -r analyzers/swift/tests/requirements.txt`, then
`python3 -m unittest discover -s analyzers/swift/tests -v` (56 tests; the compiler tests need a
toolchain and is skipped otherwise). Conformance: `python3 analyzers/swift/tools/conformance_report.py --work /scratch/conf --venv /path/venv`.

## Through CI (Apple-platform units)

Workflow `ci/swift/swift-analyzer-ci.yml` (copy at `.github/workflows/swift-analyzer-ci.yml` of
the CI branch) runs `ci/swift/run_unit.sh` for each pinned unit on `macos-26`, one job per unit,
at most five at once, 28-minute job limit, and uploads `swift-F-<key>` artifacts with the facts,
the front end's statistics, run.json, the tail of the build log and the runner's environment. To
re-run:

1. Put the workflow at `.github/workflows/swift-analyzer-ci.yml` on a branch whose name matches
   its `on.push.branches` (currently `claude/collection-usage-research-swift-ci`; change that
   line when merging into another branch), together with `analyzers/swift/` and
   `spec/tables/swift*.json` (`analyzers/common/` is not needed on the runner).
2. Edit the matrix (units and pinned SHAs; `ci/swift/units.json` lists the same units) and push.
3. When the run has finished: `ci/swift/collect.sh <run-id> <records-dir> analyzers/swift/pilot-runs`
   downloads the artifacts with `gh api` and runs the shared engine locally
   (`analyze --from-facts`), writing `pilot-runs/<key>/F.run.json`.

Units that build on Linux are run locally with `ci/swift/pilot_local.sh <key> <checkout> <url> <sha>
<records-dir> analyzers/swift/pilot-runs [levels]`.
