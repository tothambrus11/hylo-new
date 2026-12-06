# Pilot runs of the Swift analyzer (cost per repository and level, pairwise comparison)

Units: eight Swift units of `pilot/units.csv` (pins = `head_sha`), chosen small so that every
level, including the macOS builds, fits the pilot's budget: three that build on Linux
(`rougeware/swift-range-tools`, `elegantchaos/coercion`, `drmohundro/swxmlhash`) and five that
need an Apple platform by decision D-009 (`dreymonde/time`, `maustinstar/swiftui-drawer`,
`aguilarpgc/timelapse`, `shagedorn/staterestorationdemo`, `instant-solutions/istimeline`).
Date 2026-12-06. Not a random sample: costs and agreement below describe these units only.

Files: `<unit>/<level>.run.json` (contract run metadata). For the five macOS units `F.run.json`
merges the front end's run on the `macos-26` runner (CI run 47597445176 on branch
`claude/collection-usage-research-swift-ci`, field `front_end_run`) with the engine run on Linux
(`ci/swift/collect.sh`); `F-linux.run.json` is the same unit's F attempt on Linux, which ends,
correctly, in `platform-unsupported`. P0–P3 of every unit ran on the Linux machine
(4 cores shared; Swift 6.3.2). Records and facts (bulk) are under
`/home/user/research-work/analyzers-swift/pilot/`.

## Cost and outcome per unit and level

Cells: wall-clock seconds / peak memory / records. F on CI: runner front end + build + local engine
(runner wall time including job setup is in `front_end_run.runner_wall_seconds_incl_setup`).

| Unit | platform (D-009) | files | P0 | P1 | P2 | P3 | F (where) | F build outcome | F records | P3 outcome |
|---|---|---|---|---|---|---|---|---|---|---|
| swift-range-tools | Linux | 6 | 0.1 s / 21 MB / 0 | 0.1 s / 20 MB / 0 | 0.1 s / 21 MB / 0 | 0.5 s / 125 MB / 0 | 6.3 s / 410 MB (local Linux) | partial | 0 | partial (24 errors) |
| coercion | Linux | 22 | 0.1 s / 20 MB / 32 | 0.1 s / 21 MB / 32 | 0.1 s / 21 MB / 5 | 0.5 s / 134 MB / 5 | 6.5 s / 427 MB (local Linux) | ok | 4 | partial (126 errors) |
| swxmlhash | Linux | 45 | 0.2 s / 21 MB / 433 | 0.2 s / 27 MB / 182 | 0.2 s / 27 MB / 182 | 7.8 s / 165 MB / 182 | 18.1 s / 409 MB (local Linux) | ok | 179 | partial (508 errors) |
| time | macOS (Darwin) | 15 | 0.1 s / 21 MB / 33 | 0.1 s / 22 MB / 32 | 0.1 s / 22 MB / 32 | 1.0 s / 143 MB / 32 | 29.5 s / 462 MB (CI macos-26) | ok | 32 | partial (86 errors) |
| swiftui-drawer | macOS (SwiftUI) | 9 | 0.1 s / 20 MB / 9 | 0.1 s / 20 MB / 9 | 0.1 s / 20 MB / 9 | 8.1 s / 186 MB / 9 | 114.9 s / 1304 MB (CI macos-26) | ok | 9 | partial (106 errors) |
| timelapse | macOS (UIKit) | 9 | 0.1 s / 20 MB / 5 | 0.1 s / 21 MB / 4 | 0.1 s / 20 MB / 4 | 0.6 s / 132 MB / 4 | 177.5 s / 1233 MB (CI macos-26) | ok | 4 | partial (79 errors) |
| staterestorationdemo | macOS (UIKit) | 4 | 0.1 s / 21 MB / 7 | 0.1 s / 21 MB / 6 | 0.1 s / 21 MB / 6 | 0.4 s / 110 MB / 6 | 107.3 s / 1078 MB (CI macos-26) | ok | 6 | partial (80 errors) |
| istimeline | macOS (UIKit) | 5 | 0.1 s / 20 MB / 13 | 0.1 s / 21 MB / 13 | 0.1 s / 21 MB / 13 | 11.0 s / 201 MB / 13 | 33.2 s / 157 MB (CI macos-26) | toolchain-mismatch: error: SWIFT_VERSION '3.0' is unsupported, supported version | 13 | partial (123 errors) |

Observations:

- P0–P2 cost about 0.1–0.2 s and 20–30 MB per unit; P3 0.4–11 s and 110–200 MB (one compiler
  front-end process per batch of 30 files, two in parallel); F 6–18 s on Linux and 30–180 s on the
  macOS runner, where xcodebuild dominates (1.1–1.3 GB peak).
- **Build outcomes (F):** 7 of 8 built (`ok`; swift-range-tools `partial`: its test target did not
  build on Linux, the library did). `istimeline` cannot be built with any current toolchain: its
  project sets `SWIFT_VERSION '3.0'` (`toolchain-mismatch`, first error kept in run.json); its F
  records therefore come from the syntax facts only (resolution ≤ P2). Earlier CI rounds also
  showed why the build strategy matters: building `time` through its stale `.xcodeproj` failed
  (`Build input files cannot be found`), building it with SwiftPM succeeded; building `timelapse`
  with `swift build` on macOS compiled its UIKit code out (`#if canImport(UIKit)`), so iOS packages
  now go through `xcodebuild` and the package's example app is built as well.
- **P3 errors** are expected: imports of Apple frameworks, dependencies and other targets of the
  same repository are blanked, so their types are errors. Resolution suffers accordingly: on
  swxmlhash P3 resolved 55 of 309 stage declarations, F 292 of 294 (and 29 instantiation
  entries); on `time`, whose code uses only the standard library and Foundation, P3 and F resolve
  the same 28 of 31.
- No unit was big enough to hit the 20-minute limit; memory stayed under 0.5 GB on Linux.

## Pairwise comparison of the levels (compare.py pairwise, schema.md §2.3)

All eight units pooled; the left level is the reference. Detection by exact anchor; field cells
are raw agreement over exact matches with the test side's unknown share in brackets (`unknown`
counts as a category). Full reports (confusion matrices, kappa, AC1, per repository) are produced
by `analyzers/swift/tools/pairwise.sh` under `/home/user/research-work/analyzers-swift/pairwise/`.

| ref vs test | records ref / test | exact | precision | recall | kind | stages.ops | consumption.mode | early_exit | escapes | sources.structure.class | sources.provided.access | sources.required.passes | sources.required.access | sources.required.size | sources.required.order | needed_class |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F vs P0 | 246 / 532 | 222 | 0.417 | 0.902 | 0.56 (0.07) | 0.59 (0.00) | 0.18 (0.82) | 0.93 (0.07) | 0.00 (1.00) | 0.49 (0.98) | 0.49 (0.98) | 0.92 (0.07) | 0.90 (0.07) | 0.89 (0.07) | 0.89 (0.11) | 0.90 (0.07) |
| F vs P1 | 246 / 278 | 246 | 0.885 | 1.000 | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 0.48 (0.99) | 0.47 (0.99) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 0.99 (0.01) | 1.00 (0.00) |
| F vs P2 | 246 / 251 | 246 | 0.980 | 1.000 | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 0.76 (0.71) | 0.76 (0.70) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.01) | 1.00 (0.00) |
| F vs P3 | 246 / 251 | 246 | 0.980 | 1.000 | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 0.86 (0.62) | 0.86 (0.61) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.01) | 1.00 (0.00) |
| P1 vs P0 | 278 / 532 | 254 | 0.477 | 0.914 | 0.61 (0.06) | 0.64 (0.00) | 0.16 (0.84) | 0.94 (0.06) | 0.00 (1.00) | 1.00 (0.99) | 1.00 (0.99) | 0.93 (0.06) | 0.91 (0.06) | 0.90 (0.06) | 0.91 (0.10) | 0.91 (0.06) |
| P2 vs P1 | 251 / 278 | 251 | 0.903 | 1.000 | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 0.72 (0.99) | 0.71 (0.99) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 0.99 (0.01) | 1.00 (0.00) |
| P3 vs P2 | 251 / 251 | 251 | 1.000 | 1.000 | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 0.91 (0.72) | 0.91 (0.71) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.00) | 1.00 (0.01) | 1.00 (0.00) |

Reading:

- **Detection** is settled at P1: P1 finds every F site (recall 1.000) with 32 extra candidates
  (precision 0.885), which P2's types remove (0.980: five size/subscript records on values whose
  type P2 cannot see as non-sequences). P0 misses 10% of the F sites and more than doubles the
  count (precision 0.417).
- **Kinds, operations, consumption, early exit, escapes and required axes** agree with F at P1
  and above on these units (0.99–1.00): the decisions rest on syntax. P0 is far off.
- **Structure class and provided** are the fields that need types: agreement with F rises from
  0.48 (P1) to 0.76 (P2) to 0.86 (P3); F itself leaves 47% of sources `unknown` (user-defined
  types such as swxmlhash's `XMLIndexer`, which the table does not map), so these figures compare
  partly unknown with unknown.
- On the macOS units P3 on Linux is as good as P2 because the Apple-framework types are blanked;
  the F gain there comes only from the macOS build.
