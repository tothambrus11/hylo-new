# Swift pilot runs (protocol `pilot/run-protocol.md`)

Date 2026-12-06. Units: the 40 Swift rows of `pilot/units.csv`. Per-unit results:
`units-status.csv` (columns as protocol §5, plus `frame_domain`, `phase2_candidate`,
`build_platform`, `apple_imports`, `F_where`, `F_ci_job_minutes`). Facts (not records) for the
coordinator's central engine run (D-014) are under
`/home/user/research-work/pilot-runs/swift/<slug>/<LEVEL>/{facts.jsonl.gz, run.json, build.log}`;
every one of the 166 facts files validates against `analyzers/common/ir.schema.json`
(`ci/swift/validate_facts.py`: 0 invalid facts).

## Environment

`analyzers/swift/build-env.md` (written before the builds): Linux Ubuntu 24.04.5 with Swift
6.3.2; macOS 26.7.2 runner (`macos-26`, arm64) with Xcode 26.6 / Swift 6.3.3. Front end
`analyzers/swift` at CI branch `claude/collection-usage-research-swift-ci` commit `b7737df`
for the F runs (CI run 47600937869), the same code as the local runs except the repair noted
below (branch now at `5d05c95`, identical to `analyzers/swift/`). Build platform by imports (D-009).

## Results

**Checkout:** 40/40 `OK` (shallow fetch of the pinned commit; no submodules).
**Eligibility:** 37 `OK`, 3 `INEL-E4` (fewer than 300 Swift lines after E7:
`selligentmarketingcloud/mobilesdk-ios` 26 lines, `divadretlaw/cfilewrapper` 242, `trondkjeldas/knxapp`
101). By domain: R 19/20, A 10/10, H 8/10 eligible. No E12, no E3 (Jaccard ≥ 0.8) case. E1 not
tested. Platform (D-009) of the 37 eligible: 29 macOS, 8 Linux.

**Levels:** P0–P3 on all 37 eligible units (locally, Linux); F on the 18 eligible phase-2 units
(16 on the macOS runners, 2 on Linux).

| Level | units | wall s median / max | CPU s median / max | peak MB median / max | candidate sites |
|---|---|---|---|---|---|
| P0 | 37 | 0.1 / 8.5 | 0.1 / 6.2 | 32 / 35 | 56,146 |
| P1 | 37 | 0.1 / 12.9 | 0.2 / 12.3 | 35 / 675 | 42,046 |
| P2 | 37 | 0.1 / 12.5 | 0.1 / 11.8 | 35 / 675 | 42,046 (same facts file shape; P2 objects added) |
| P3 | 37 | 2.1 / 1643 | 1.6 / 2044 | 150 / 3713 | 42,046 |
| F | 18 | 109 / 346 | 76 / 206 | 1130 / 2378 | 7,970 |

P3 outcome is `partial` for all 37: every unit has type errors once unavailable modules (Apple
frameworks, dependencies, other targets of the repository) are blanked; P3 is not a build. The
maximum is `jpurnell/businessmath` (441,750 lines, 1,543 files: 27 minutes, 3.7 GB).
F wall/CPU/memory for the macOS units are the runner's (front end plus build).

**F build outcomes** (built = `ok` or `partial`):

| Group | ok | partial | dependency-failure | toolchain-mismatch | build-script-failure | built |
|---|---|---|---|---|---|---|
| R | 3 | 2 | 1 | 0 | 3 | 5 / 9 |
| A | 1 | 2 | 0 | 1 | 1 | 3 / 5 |
| H | 2 | 1 | 0 | 1 | 0 | 3 / 4 |
| macOS runner | 6 | 5 | 1 | 2 | 2 | 11 / 16 |
| Linux | 0 | 0 | 0 | 0 | 2 | 0 / 2 |
| **all** | 6 | 5 | 1 | 2 | 4 | **11 / 18 (61%)** |

Failures: `vapor/http` (a dependency pinned to branch `master` that no longer exists),
`instant-solutions/istimeline` and `chadkeck/natural-language-clock` (`SWIFT_VERSION` 3.0 / unset,
rejected by Xcode 26), `kasei/kineo` and `keithpitsui/paversparsec` (compile errors with Swift
6.3.2 on Linux; both are SwiftPM packages without Apple imports), `william-weng/wwswiftui_charts`
(`import SwiftUICore`, rejected by Xcode 26), `oblador/hush` (a run-script phase fails). `partial`:
the preferred scheme failed and another built (`superhighfives/pika`: only its local package was
compiled, and no file of it could be replayed, so F facts equal P2 there;
`nathantannar4/parse-dashboard-for-ios`), or a nested example app or test target did not build.

**CI:** 16 jobs per run, at most 5 at once, 30-minute limit (none hit). Job-minutes per unit in
`units-status.csv` (`F_ci_job_minutes`, final run): 35.5 macOS job-minutes for the final run
47600937869; two earlier full runs of the same matrix (47599080937: 37.0, 47600129224: 37.6) were
superseded (see deviations). Total for the pilot: **110.1 macOS job-minutes** (plus 35 minutes of
development runs on 5 units earlier the same day).

**Sizes:** bulk output `/home/user/research-work/pilot-runs/swift/` 24.5 MB (facts gzipped, logs,
run.json); checkouts `/home/user/research-work/pilot-units/swift/` 840 MB.

## Deviations from the protocol and things that did not fit Swift

1. **Rules refined during the runs, then everything affected re-run.** The first CI run showed
   two generic defects: dependency-resolution and `SWIFT_VERSION` errors were misclassified, and
   the scheme order picked a package dependency's scheme (pika). The second run showed that the
   main app's scheme should come first and that a later scheme's success after the preferred one
   failed must be `partial`. Each refinement is a rule in `build-env.md` (no per-unit fix); all 16
   macOS units were re-run with the final rules, so every F result comes from one code version.
   The two Linux F units ran before the refinements; the refined rules concern xcodebuild and
   dependency messages only and do not apply to them.
2. **One serialisation bug repaired in stored facts.** The front end wrote an internal marker as
   `values[].element_of: "loop-element"` (invalid against the schema). Fixed in
   `swiftfe/syntax.py`; the stored facts were repaired by deleting exactly those values
   (`ci/swift/patch_element_of.py`, 1,440 values), which is byte-for-byte what the fixed front end
   writes. Re-running P3 for all units would have taken over an hour.
3. **Extraction limit.** P3 on businessmath (27 min) and macursor (19 min) exceeded the
   protocol's 10 minutes for extraction: the limit is applied per compiler batch (30 files,
   10 minutes), not per unit. F extraction stayed within limits.
4. **D-009 is conservative for conditional imports.** The import scan does not evaluate
   `#if os(...)`/`#if canImport(...)`; units such as `vapor/http` (Apple imports only under `#if`)
   are sent to macOS. Their F result is still meaningful (they build on macOS), but the platform
   column overstates the Apple-only share.
5. **Lines** are physical lines of `.swift` files; vendored and generated shares use the shared
   engine's context rules on the front end's file facts (`ci/swift/pilot_protocol.py`).
6. **Build logs**: P3 `build.log` lists per-module batches and first errors (no build happens);
   F logs from the runner are complete (gzipped in the artifact, unpacked in the layout).

Scripts: `ci/swift/pilot_protocol.py` (checkout, eligibility, local levels), `collect_pilot.py`
(CI artifacts into the layout, job-minutes), `status.py` (`units-status.csv`), `summarize.py`
(figures above), `validate_facts.py`.
