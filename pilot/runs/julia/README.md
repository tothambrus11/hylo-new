# Julia pilot runs (pilot/run-protocol.md)

Run on 2026-12-06 by `analyzers/julia/tools/pilot_protocol.py` (checkout, eligibility, P0-P3, F) and summarised by
`analyzers/julia/tools/pilot_report.py` (writes `units-status.csv`). Facts only: the shared engine is run centrally
(decision D-014). Every stored facts file (147 files: 34 units x P0-P3, 11 at F) validates against
`analyzers/common/ir.schema.json` (0 invalid lines; result in each `run.json` → `facts_validation`).

## Environment

Julia 1.13.4, Python 3.13 with tree-sitter 0.27.0 / tree-sitter-julia 0.23.1; one shared, initially empty depot
(`/home/user/research-work/analyzers-julia/pilot-depot`); the generic procedure of `analyzers/julia/build-env.md`
(written before the runs). Front-end code: `analyzers/julia/` with the IR-v1 field spellings (`method_table`, boxed
`var_type`, stage `mode`, `comprehension_of`, `file.imports`, `subscripts`, body-call `syntax`).

## Units

| Outcome | Units |
|---|---|
| checkout OK (pinned commit verified) | 39 of 39 |
| eligible | 34 |
| INEL-E12 (no `.jl` file) | 1 (kharchenkolab/baysor) |
| INEL-E4 (< 300 lines after E7) | 4 (MixedModelsDatasets.jl 274, JuliaProjectFormatter.jl 217, julia-dash 30, DProfile.jl 117) |
| INEL-E3 (near duplicate) | 0 |
| E1 (forks) | not tested (no host API) |

Vendored and generated line shares are 0 for every unit under the codebook's path and head-comment rules. Ineligible
units were not replaced (D-012). Two eligible phase-2 candidates are ineligible (JuliaProjectFormatter.jl, DProfile.jl),
so F was attempted on 18 units.

## F outcomes by frame domain (18 attempts)

| Domain | ok | partial | timeout | toolchain-mismatch | other | loaded and tested (ok + partial) |
|---|---|---|---|---|---|---|
| R (registry, 9) | 6 | 1 | 1 | 0 | 1 | 7 / 9 |
| A (application/research, 5) | 2 | 1 | 0 | 0 | 2 | 3 / 5 |
| H (host listing, 4) | 0 | 1 | 0 | 2 | 1 | 1 / 4 |
| all | 8 | 3 | 1 | 2 | 4 | 11 / 18 (61 %) |

Causes: `partial` = tests failed (XLSX.jl; TrainRuns.jl and NoisySignalIntegration.jl use test packages, DataFrames and
Distributions, that their Project files do not declare); `timeout` = ONNXNaiveNASflux.jl (715 s of precompilation of
the Flux stack, then the tests did not finish within 20 minutes); `toolchain-mismatch` = the resolver reports
unsatisfiable requirements under Julia 1.13 (JuliaTutorialsTemplate: Pluto; LTVModels.jl: FillArrays); `other` =
Qaintmodels.jl and Metatheory.jl fail to precompile under Julia 1.13, Makie.jl is a monorepository whose root is not a
package (the packages live in subdirectories), topo_1D_PhC is a script collection with neither environment nor tests
(nothing the generic procedure may load). No F facts file exists for these seven units (protocol: F facts only for
`ok`/`partial`).

## Resolved, abstract and unreached sites

Per unit, share of the unit's candidate sites (definitions in `analyzers/julia/README.md`):

| Level | units | resolved: median (min-max) | abstract: median (min-max) | unreached: median (min-max) |
|---|---|---|---|---|
| F, units loaded and tested | 11 | 0.13 (0.04-0.83) | 0.14 (0.00-0.47) | 0.62 (0.05-0.91) |
| F, all 18 attempts (no F facts = all unreached) | 18 | 0.08 (0-0.83) | 0.11 (0-0.47) | 0.74 (0.05-1.00) |
| P3 | 33 | 0.00 (0-0.29) | 0.29 (0-0.70) | 0.68 (0.30-1.00) |

Per-unit figures are in `units-status.csv` (`F_resolved`, `F_abstract`, `F_unreached`, `P3_*`) and in each `run.json`
(`types`). Most resolved sites in packages are generic definitions resolved through instantiations.

## Time per level (wall-clock seconds of the whole level run, per unit)

| Level | n | median | max | total |
|---|---|---|---|---|
| P0 (shared lexical front end) | 34 | 0.14 | 2160 (TabulatedQuadratureRules.jl: a 6.7 MB data file) | 2289 |
| P1 | 34 | 0.29 | 33 (Makie.jl) | 92 |
| P2 | 34 | 0.27 | 34 | 94 |
| P3 | 34 | 5.97 | 66 | 359 |
| F | 18 | 29.2 | 1202 (timeout) | 2670 |
| F without its precompilation | 18 | 15.2 | 487 | 1212 |

Of the 2670 F seconds, 1458 were `Pkg.precompile` (precompilation of dependencies and their workloads) and 138
resolution/download. With the shared depot each dependency version is precompiled once, by the first unit in
`units.csv` order that needs it, so later units' F times are lower than a standalone run would be; the split is per
unit in `units-status.csv` (`F_resolve_s`, `F_precompile_s`, `F_load_test_s`). The first unit also carried the registry
download (ColorTypes.jl first attempt: 228 s resolve, 235 s precompile; `run.first-attempt.json`).

## Sizes

Bulk output (`/home/user/research-work/pilot-runs/julia/`: gzipped facts, `run.json`, `build.log`): 15.3 MB (17 MB on
disk). Not part of the output but kept until the end of the pilot: checkouts 625 MB, shared depot 2.7 GB, scratch
work directories 85 MB.

## Deviations from the protocol and things that did not fit Julia

1. **E7 detector**: file facts (path, comments of the first 20 lines) were computed lexically by the pilot script with
   the same rule as the shared P0 front end, then passed to the engine's own context functions (`vendored`,
   `generated`); running the full P0 front end for this step took over 30 minutes on one unit. E3 compares units in
   `units.csv` row order (the frames have separate draw orders).
2. **Two F re-runs after a procedure fix**: the first two F attempts (ColorTypes.jl, Requires.jl) ran the test suite
   in a sandbox module instead of `Main`; ColorTypes.jl then failed 63 type-printing tests (`Gray{FixedPointNumbers.N0f8}`
   versus `Gray{N0f8}`). The procedure was changed for all units (tests run in `Main`, as `Pkg.test` does) and both
   units re-run; the first attempts are kept as `F/run.first-attempt.json`. All later units ran with the fixed procedure.
3. **Jobs**: P0-P3 (one job) ran alongside F (one job), so at most two jobs; each F job used one precompile worker.
4. **P0 cost** is that of the shared front end (one unit: 36 minutes); P1-P3 skip files over 2 MB (counted as failed
   files: 3 of 1356 files).
5. **Units vs packages**: the protocol's unit is a repository; a Julia monorepository (Makie.jl) has several packages
   in subdirectories and none at the root, so the generic F procedure finds nothing to load. A rule for
   subdirectory packages would be needed for the main study.
6. **Undeclared test dependencies** (TrainRuns.jl, NoisySignalIntegration.jl) make tests fail under a clean, rule-based
   environment although they may pass in the authors' global environment; recorded as `partial`, not fixed (D-012).
7. **Scripts**: a unit without a Project file and without tests has no F (outcome `other`); its sites are all unreached.
