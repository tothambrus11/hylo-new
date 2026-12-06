# C++ pilot run (2026-12-06)

Procedure: `pilot/run-protocol.md`, decisions D-012 and D-014. Scripts: `analyzers/cpp/pilot-runs/checkout_units.py`
(checkout), `analyzers/cpp/pilot-runs/pilot_cpp.py` (screening, P0-P3, F), `analyzers/cpp/pilot-runs/summarize_pilot.py`
(this summary and `units-status.csv`). Front end `cpp-frontend` 0.2.0 (P0: the shared lexical front end). Facts
only; the shared engine was not run here (D-014).

## Environment

`analyzers/cpp/build-env.md`, fixed before the builds: Ubuntu 24.04, clang 18.1.3 / libclang 18 / clang-tidy
18.1.3, CMake 3.28.3, Ninja 1.11.1, Meson 1.3.2, GNU Make 4.3, Autotools, Conan 2.32.0, vcpkg (frame snapshot),
and a fixed list of 62 system packages derived from the C++ registry frames' dependents table (every package with
at least 19 dependents, mapped to Ubuntu development packages). Limits: 20 min per build, 10 min for the compiler
pass and 10 min for fact extraction, two slots (an F task takes both and builds with `-j2`).

## Outcomes

| | Units |
|---|---|
| In units.csv (language cpp) | 41 |
| Checkout `OK` (pinned commit verified) | 41 (`NR-clone`: 0) |
| Eligible | 37 |
| `INEL-E4` (< 300 C++ lines) | 4: pypa/auditwheel (69), gypsyrobot/cutebuzzersounds (192), ats527/c-works (103), bennyplo/arduino_mobile_robot_arm (204) |
| `INEL-E7`, `INEL-E3`, `INEL-E12` | 0 |
| E1 (forks) | not tested (no host API), as the protocol says |

Eligible by frame domain: R 12/12, D 6/8, A 10/10, H 8/10, U 1/1. Eligible units hold 2.41 million non-blank C++
lines after removing vendored and generated files.

Every level ran on every eligible unit (P0-P3: 37 each; F: 19 eligible phase-2 candidates). All 167 facts files
validate against `analyzers/common/ir.schema.json` (three filament files after the post-run correction listed
under deviations).

### F build outcomes by frame domain

| Domain | F attempts | Built (`ok`) | Other outcomes |
|---|---|---|---|
| R (registries) | 6 | 3 (google/snappy, daniele77/cli, libeigen/eigen) | 2 `dependency-failure` (boostorg/filesystem, suitesparse), 1 `other` (stbrumme/hash-library: no top-level build system) |
| D (domain catalogues) | 3 | 0 | 3 `other` (two Arduino libraries, one ROS 2 package: no CMake/Meson/Make at the top) |
| A (applications) | 5 | 0 | 4 `dependency-failure` (openage, openmbu, spaceclones, bitriot: SDL2, Python dev, pkg-config modules outside the package list), 1 `other` (phonics: no build system) |
| H (host-level) | 4 | 0 | 1 `dependency-failure` (timerrunnner: KDE/KF5), 3 `other` (no build system) |
| U | 1 | 0 | 1 `other` (snapcraft: builds no C++ unit) |
| **Total** | **19** | **3 (16%)** | 7 `dependency-failure`, 9 `other` |

Registry recipes: tried first for all 6 registry units; none produced the build. Conan recipes for snappy and
hash-library failed because their version-specific patches do not apply to the pinned commit; the Eigen and cli
recipes compile nothing of the checkout (header-only packaging); the vcpkg dependency step for boost-filesystem
failed on a 403 for source downloads from GitHub archives; suitesparse's own ports are the unit itself, and the
ordinary build lacks BLAS/LAPACK. The three successful builds came from the ordinary CMake sequence (cli after its
test/example options, since Boost is now installed; snappy with fetched submodules).

P3 (no build) outcome as defined in `analyzers/cpp/README.md` (ok = every unit parsed without error): 2 `ok`,
16 `partial`, 19 `other` (every translation unit had at least one error, typically a generated or dependency
header that guessed flags cannot find). 8 P3 runs reached the 10-minute compiler-pass budget.

### Cost per level (37 eligible units; F: 19)

| Level | Wall s median | Wall s max | CPU s median | Peak memory max (MB) |
|---|---|---|---|---|
| P0 | 0.5 | 217 | 0.2 | 180 |
| P1 | 0.6 | 611 (google/filament, extraction budget reached) | 0.5 | 1 874 |
| P2 | 0.6 | 614 (google/filament, budget reached) | 0.5 | 1 966 |
| P3 | 45.7 | 1 333 | 22.2 | 1 298 |
| F | 0.6 (most attempts stop at configure) | 1 200 (libeigen/eigen: build plus 10-min compiler pass) | 0.6 | 7 904 (eigen) |

Total size of the bulk output (`/home/user/research-work/pilot-runs/cpp/`): **75 316 539 bytes (72 MiB)**,
of which almost all is gzip-compressed facts. Checkouts (`/home/user/research-work/pilot-units/cpp/`, not part of
the output): 4.6 GB.

## Deviations from the protocol and things that did not fit C++

1. **Per-file extension rule.** The protocol points to an extension table in the codebook that does not exist.
   Screening counted C++ sources (`.cpp .cc .cxx .c++ .C .cp .ino`), C++-only header extensions, and `.h`
   headers only if they contain a C++-only token (`namespace`, `template<`, a class with a body or base, `std::`,
   access specifiers); `.c` files are C. Lines are non-blank lines. The analyzers themselves still read every
   `.h` file.
2. **E7 detector.** Vendored and generated files were decided with the engine's own context rules
   (`analyzers/common/engine/context.py`, read-only import) applied to the front end's `file` facts; design 5.1
   lists `3rdparty/` as a vendoring path, which the engine's rule does not.
3. **E3** used normalised-content hashes of non-vendored, non-generated C++ files; no pair reached 0.8.
4. **Time limits.** The 10-minute extraction limit was applied separately to the compiler pass (P3/F) and to
   fact extraction (P1-F); when it is reached, the remaining files are counted as not analysed in run.json
   (`extraction_budget_exhausted`). This affected google/filament at P1 and P2 and 8 units at P3.
5. **Registry recipes do not build pinned commits.** Conan Center recipes carry version-specific patches and
   download a release; applied to the pinned commit their patches fail, and header-only recipes compile nothing.
   The protocol's "the recipe, since it is known to build" does not hold for a commit that is not a release; the
   ordinary sequence was used after the recipe attempt, and both attempts are in run.json.
6. **Many C++ units have no build the generic procedure can run**: Arduino libraries, ROS 2 packages (colcon),
   qmake/Xcode/IDE projects, and loose source collections (9 of 19 F attempts end as `other`). For these units F
   is not available by construction, so the F subsample is selected towards CMake projects.
7. **Network.** vcpkg's source downloads from GitHub archives returned 403 through the proxy (an environment limit,
   not a unit property); Conan Center and git submodule fetches worked.
8. **Re-runs.** Front-end fixes made during the run (chains inside lambda bodies, size-derived loop bounds,
   registry outcome counting) led to re-running the affected outputs: P1/P2 for 18 units and F for the 6 registry
   units; every stored output is from front end 0.2.0 after those fixes. One fact in each of google/filament's
   P1, P2 and P3 files (a recursion whose offset is a floating-point literal, `k: null`) was rewritten to
   `derivation: {kind: other}` after the run, which is what the corrected front end emits; this is noted in those
   run.json files.
9. Peak memory is the larger of the wrapper process and its largest child (getrusage), not the sum.
