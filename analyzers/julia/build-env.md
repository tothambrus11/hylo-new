# Build environment for the Julia pilot (P3 and F)

Written before the pilot runs (`pilot/run-protocol.md` section 3, decision D-012). Every step below is a rule applied
to every unit in the same way; there are no per-unit fixes.

## Toolchain

- Julia **1.13.4** (official generic Linux x86_64 build, `/home/user/research-work/toolchains/julia/bin/julia`), used
  with `--startup-file=no --history-file=no`. No other Julia version is installed; units are not run with the Julia
  version their manifest was written with.
- Python 3.13 with `tree-sitter 0.27.0`, `tree-sitter-julia 0.23.1` (`requirements.txt`) for the syntax front end that
  every level shares.
- No system packages are installed for Julia: binary dependencies come as Julia artifacts (`*_jll` packages) through the
  package server, as Pkg does by default.
- Package server: `pkg.julialang.org` (the default; reachable from this machine). Registry: General, as served by it.

## Depot policy

One depot for all pilot units: `JULIA_DEPOT_PATH=/home/user/research-work/analyzers-julia/pilot-depot`, created empty
before the first unit. Downloaded packages, artifacts and precompiled caches are shared, so the precompilation of a
dependency at a given version (and build configuration) is paid once, by the first unit that needs it; later units
that resolve to the same version reuse the cache. Consequences for the reported cost:

- per-unit F time depends on the order in which units are run (units are run in `units.csv` order, two at a time);
  the first users of large dependency stacks carry their precompilation, later units look cheap;
- therefore every F `run.json` reports the instantiate step split into `resolve_seconds` (resolution, download,
  artifact installation) and `precompile_seconds` (`Pkg.precompile`, which also runs the dependencies' precompile
  workloads), and `load_test_seconds` (loading, the unit's own compilation under coverage, the tests, the typed-fact
  collection) separately; the pilot summary reports time with and without the precompilation share;
- per-unit environments (the `Project.toml`/`Manifest.toml` the procedure creates) are deleted after each unit; the
  depot is kept until the end of the pilot and its size is reported.

## The generic F procedure (`analyze --level F`, `analyzers/julia/README.md`)

1. Copy the checkout to scratch without `.git` (nothing is written inside the checkout). Submodules are not fetched.
2. Classify the unit by its files:
   - **package**: `Project.toml` with `name` and `uuid` and `src/<name>.jl`;
   - **environment**: a `Project.toml` without that (an application or a script collection with an environment);
   - **no project**: no `Project.toml`.
3. Instantiate:
   - package: a fresh environment; `Pkg.develop(path = copy)`; the unit's test dependencies are added (`[extras]`
     listed in `[targets].test`, or the dependencies of `test/Project.toml`), plus `Test`; `Pkg.instantiate()`;
     `Pkg.precompile()`. A `Manifest.toml` committed in a package is **not** used: `develop` resolves the dependencies
     afresh from the `[compat]` bounds of the Project files, as `Pkg.test` does. If the bounds exclude Julia 1.13 (or
     no versions satisfy them) resolution fails and the outcome is `toolchain-mismatch` (resolver message names
     `julia`) or `dependency-failure`;
   - environment: `Pkg.instantiate()` on the unit's own `Project.toml` and `Manifest.toml`. If that fails (for example a
     manifest written by another Julia version whose pinned versions are not installable with 1.13, or a manifest that
     does not match the Project), the rule re-resolves once from the Project's compat bounds (`Pkg.resolve()`, then
     `Pkg.instantiate()`); `run.json` records `manifest_reresolved`. A failure after that is a `dependency-failure` or
     `toolchain-mismatch`;
   - no project: nothing to instantiate (the default environment: Base and the standard library).
4. Load and test, in one Julia process with `--threads=2 --code-coverage=@<copy> --trace-compile=…`, inside the
   20-minute limit that also covers step 3:
   - package: `using <name>` (outcome `other` with the error if loading fails), then the test suite;
   - the test suite is `test/runtests.jl`; for units that are not packages, `tests/runtests.jl` or a single
     `test(s)/runall*.jl` / `test(s)/run*test*.jl`; it runs with the unit's own test dependencies (step 3), in a sandbox
     module, with the test directory as working directory; a call to `exit` is intercepted;
   - test failures give outcome `partial` (package loaded, tests ran, not all passed); success `ok`.
5. Collect typed facts from the method table, join them to the syntactic facts (README "The join").

**F for a unit that is not a package.** If it has an environment or a test suite, steps 3-4 are applied to what
exists, and F's types come from the methods that the test suite defines and runs. A script collection with neither an
environment nor a test suite has nothing that the generic procedure may load (running scripts is not a test step and
would execute arbitrary programs with their inputs): outcome `other` ("nothing to load"), no F facts file, and every
site counts as unreached. A package without a test suite is still loaded; its types then come only from the method
instances its precompile workload compiled (outcome `ok`, `tests_ran: false`).

## Limits and processes

- 20 minutes per unit for instantiate + load + test + collection (`timeout` outcome otherwise); extraction (the join)
  is outside that limit and takes seconds.
- Two units at a time, each with `JULIA_NUM_PRECOMPILE_TASKS=1`: at most two Julia worker processes besides the two
  coordinating processes. Test suites that start Julia subprocesses themselves are project code and are not limited.
- Network: P3 none; F uses the package server for resolution and downloads (`network_used: true` in `run.json`).
- Project code run: P3 evaluates type and method definitions only; F loads the package and runs its tests
  (`project_code_executed` in `run.json`).

## P3 (same toolchain, no dependencies)

`typer.jl p3` with Julia 1.13.4, Base and the standard library only, no network, no environment; see README.
