# Pilot run protocol (all languages)

One procedure for running the analyzers on the pilot units in `pilot/units.csv`, so
that outcomes and costs are comparable across languages. It implements
`sampling/design.md` sections 5, 6.4 and 7.1 for the pilot.

## 1. Checkout

- Each unit is fetched at its pinned commit (`head_sha`) into
  `/home/user/research-work/pilot-units/<language>/<slug>/`, where `<slug>` is
  `owner__repo` for repositories and `crate__name` for registry tarballs (downloaded,
  checked against the recorded SHA-256, unpacked).
- Submodules are not fetched at checkout. The full analyzer may fetch them in a
  copy, as part of the build, and records that it did.
- Outcome codes are those of design section 6.4: `OK`, `NR-clone`, `INEL-E<k>`.

## 2. Eligibility after checkout

Applied mechanically, in this order; the first failing rule gives the outcome.

| Rule | Test in the pilot |
|---|---|
| E12 | no file of the unit's language by the per-file extension rule |
| E7 | lines in vendored or generated files are excluded from the unit's size (detector: the codebook's context rules, as implemented by the shared lexical front end's file facts) |
| E4 | at least 300 lines of the unit's language remain after E7 |
| E3 | near-duplicate of a pilot unit earlier in draw order (Jaccard similarity of normalised file-content hashes at least 0.8) |

E1 (forks) cannot be tested without the host's API and is recorded as not tested.
**Ineligible pilot units are not replaced** (decision D-012): the pilot's purpose
includes estimating the eligibility rate. Record for every unit: lines of the unit's
language, number of files, and the vendored and generated line shares.

## 3. Build environment for P3 and F

- Each language documents its environment in `analyzers/<language>/build-env.md`
  **before** running builds: toolchain versions and, where the language needs them,
  a fixed list of system packages installed once for all units.
- Build steps are generic and rule-based: the project's own build system with default
  options; for a unit that comes from a package registry with a build recipe, that
  recipe; dependency resolution by the language's package manager. **No per-unit
  manual fixes.** A unit that does not build under the generic procedure is a build
  failure, and that is the measurement.
- Limits: 20 minutes per unit for the build, 10 minutes for extraction, at most two
  parallel jobs on the shared machine.
- Swift units that need an Apple platform (decided by imports, decision D-009) run
  their full analysis on the macOS runners.

## 4. What is run

| Level | Units |
|---|---|
| P0, P1, P2, P3 | every eligible unit |
| F | eligible units with `phase2_candidate = 1`; each attempt is recorded, including failures |

Front ends write **facts**, not records. The shared engine is run centrally by the
coordinator over all facts once it is at spec version 1, so that every unit and
level is processed by the same engine version.

## 5. Outputs

Bulk output, outside the repository:

```
/home/user/research-work/pilot-runs/<language>/<slug>/<LEVEL>/facts.jsonl.gz
/home/user/research-work/pilot-runs/<language>/<slug>/<LEVEL>/run.json
/home/user/research-work/pilot-runs/<language>/<slug>/<LEVEL>/build.log   (P3 and F)
```

Committed summary, `pilot/runs/<language>/units-status.csv`, one row per unit:
`unit_key`, `slug`, checkout outcome, pinned commit, lines and files of the unit's
language, vendored and generated line shares, eligibility outcome; then per level:
attempted, outcome (for P3 and F the build outcome from the analyzer contract's
closed list, with the first error message), wall-clock seconds, CPU seconds, peak
memory, files seen, analysed and failed, and the number of candidate sites.

`pilot/runs/<language>/README.md` states the environment, every deviation from this
protocol, and the total size of the bulk output.
