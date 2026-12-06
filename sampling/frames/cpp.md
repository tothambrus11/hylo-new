# C++ sampling frame (D3), provisional

Status: **provisional, pilot frame**. Snapshot date (freeze date): **2026-12-06**.
Aligned with `sampling/design.md` v1 (frame domains, priority rule, PRN draw, tiers,
eligibility ids E1–E12). Where this file goes beyond or departs from the design, it
says so under "Deviations for the design owner". Items from
`prior-work/methods-lessons.md` are cited by id (F1–F12, M10, S1, risk 3/4).

Scripts: `sampling/scripts/cpp/` (`build_frames.py`, `fetch_api_sources.py`,
`dependents.py`, `union_frame.py`, `draw_pilot.py`) and `sampling/scripts/host/`
(`clickhouse.py`, `fetch_flathub.py`). Bulk data (≈300 MB, not in the repository):
`/home/user/research-work/sampling-cpp/` (`data/` inputs, `frames/*.tsv` per source,
`union.tsv`, `dependents.tsv`, `host_Cpp.tsv`).

## 1. Why no single source works

C++ has no central registry, so every source selects a different slice of the
ecosystem. The numbers below are from the sources as built here (section 2); the
star figures use the ClickHouse GitHub `repos` snapshot (stars as of mid-2022, see
`host-level.md` §2.1), restricted to repositories classified C++.

| Source | C++ repos (screen) | median stars | ≥100 stars | ≥1000 stars | median creation year |
|---|---|---|---|---|---|
| awesome-cpp (curated list) | 650 | 769 | 88% | 43% | 2015 |
| Homebrew core | 966 | 632 | 85% | 39% | 2015 |
| Conan Center Index | 1,229 | 414 | 75% | 29% | 2016 |
| vcpkg | 1,437 | 316 | 68% | 24% | 2016 |
| Spack | 1,833 | 146 | 55% | 23% | 2016 |
| Debian stable (Homepage on a forge) | 998 | 138 | 53% | 19% | 2015 |
| osgameclones (games) | 859 | 56 | 41% | 10% | 2015 |
| ROS 2 Jazzy | 236 | 39 | 28% | 5% | 2017 |
| Arduino library index | 10,563 | 9 | 13% | 1% | 2018 |
| **Host-level baseline**: all non-fork C++ repos in the snapshot | 364,176 | 3 | 3.8% | 0.5% | 2018 |

Medians are over the repos found in the 2022 snapshot (between 4 and 3,342 per source;
JOSS too few to show). **Verified** (computed in this session from the files listed).
Every package-manager source is one to two orders of magnitude more popular than the
host-level C++ population; the curated list and Homebrew are the most
popularity-selected; Arduino is the only package source near the long tail. This is the
quantitative form of bias B4/B6 for C++ and supports F2, F6 and risk 3.

## 2. Sources evaluated

Columns: **Enumerate** (how, reproducibly), **Size** (entries / with a forge URL),
**Metadata**, **Resolve** (to repository and pinned commit), **C++ share** (of entries
classified C or C++; classification in §4), **Build info** (what build knowledge comes
with an entry; decides how many units the full analyzer can reach, F6, S1, M10),
**Bias**.

### 2.1 General package managers (frame domain R)

**vcpkg ports.** Enumerate: shallow clone of `github.com/microsoft/vcpkg` at
`0e54c56a29db185d784a3afeb864b8ca822c1866` (2026-12-06), one directory per port in
`ports/`; `vcpkg.json` (name, version, description, homepage, license, dependencies,
`supports`) and `portfile.cmake`. Size: 2,929 ports; 2,462 with a repository resolved
from `vcpkg_from_github(REPO …)`, `vcpkg_from_gitlab`, `vcpkg_from_git`; 2,369 distinct
repos after canonicalisation. Resolve: `REPO` plus the `REF` (tag or SHA) pinned by the
port; the port's REF is a release, not the default-branch head (design §2.3 pins the
head; record both). C++ share 77% (1,437 C++ vs 428 C; 454 unknown, 50 other).
Build info: **a recipe known to build** on vcpkg's CI triplets (x64 Linux/Windows/macOS
at least, **unverified** list), dependencies resolved, CMake-based; compile commands
can be obtained by building the port with `CMAKE_EXPORT_COMPILE_COMMANDS`. Bias:
portable, reusable libraries that someone took the trouble to package; Windows- and
CMake-friendly; heavy multiplicity (≈170 Boost ports, ≈60 Qt ports each a separate
repository unit; design B8). No applications by construction (a few tools).

**Conan Center Index.** Enumerate: shallow clone of
`github.com/conan-io/conan-center-index` at `85067200eada12bf8163bdac01f923cdc3c74adf`;
`recipes/<name>/config.yml` (versions → folder), `conandata.yml` (source URLs per
version), `conanfile.py`. Size: 1,986 recipe directories, 1,984 parsed, 1,659 with a
forge URL (from the source archive URL, else homepage), 1,640 distinct repos.
Metadata: license, topics, homepage and two fields no other C++ source has:
`package_type` (library 1,093, header-library 532, application 81, static 71,
shared 42, build-scripts 8; **verified** counts by `rg` over the recipes) and
language signals: `check_min_cppstd` in 1,027 recipes (minimum standard 11: 377,
14: 135, 17: 335, 20: 116, 23: 9, 26: 1), recipes that delete
`compiler.libcxx`/`cppstd` (C-only signal) 517, and the newer `languages =`
attribute in only 100 recipes (83 C, 8 C++, 9 both). Resolve: archive URL of the newest
version (a release tarball, often `github.com/<o>/<r>/archive/<tag>`). C++ share 77%.
Build info: **recipe known to build** on Conan's CI for its configuration matrix
(**unverified** details). Bias: like vcpkg, plus a header-only share of ≈27%
(expert-library heavy: header-only generic libraries are exactly the "modern C++"
pole). 759 repos are in both Conan and vcpkg.

**Dependents for tiers** (`dependents.py`): vcpkg `dependencies` without `host`
entries and without `vcpkg-*` helpers; Conan `self.requires(...)`; dependents with the
same repository owner excluded (otherwise Boost's internal dependencies fill the head
tier). Top: zlib (189 vcpkg / 180 Conan dependents), openssl, boost. Eligible R units: 1,893; tier cut-offs (design §4.6) D ≥ 27 (T1), ≥ 3 (T2), > 0 (T3); 1,361 of 1,893 eligible R
units have D = 0 (T4).

### 2.2 Domain and ecosystem catalogues (frame domain D)

**Spack** (HPC/scientific). Enumerate: shallow clone of `github.com/spack/spack-packages`
at `ddbf8301d314a84c323d1f7bc926fcd416abd3ab`; `repos/spack_repo/builtin/packages/*/package.py`
(9,179 packages; `packages.spack.io/data/packages.json` has names and descriptions only).
Metadata: homepage, `git`/`url`, base class (CMakePackage, MakefilePackage, …),
variants, and — the best language signal of any source — explicit compiler-language
dependencies `depends_on("c")`, `depends_on("cxx")`, `depends_on("fortran")`: cxx in
2,706 packages, c without cxx in 1,871, none (mostly Python/R/Perl) in 4,526.
Resolve: `git` attribute or URL → 4,964 repos. C++ share 67%. Build info: **a build
recipe** with dependency DAG (spack builds from source on many compilers; not every
package is CI-tested, **unverified**). Bias: science/HPC, Fortran-adjacent, often
C-with-classes or MPI code from national labs and universities; large old code bases.
A genuinely different population from R (only 344 overlap with vcpkg).

**ROS 2 (Jazzy) distribution.** Enumerate: `raw.githubusercontent.com/ros/rosdistro/master/jazzy/distribution.yaml`
(one file); 859 repositories with source URL and branch. C++ share 96% of classified,
but 477 of 852 are not in the 2022 snapshot (newer or non-GitHub). Build info:
**buildfarm-built** (colcon/ament-cmake), Linux only. Bias: robotics; applications and
libraries mixed; many company/university labs; conservative C++14/17. Other ROS
distributions (Humble, Rolling) are equally enumerable.

**Arduino library index.** Enumerate: `downloads.arduino.cc/libraries/library_index.json`
(62 MB, all versions; 57,022 release entries, 10,577 libraries). Metadata: author,
maintainer, category, architectures, repository (always present; 10,490 on GitHub).
C++ by construction (Arduino sketches and libraries are compiled as C++, **secondary**
knowledge, not checked against Arduino documentation in this session); the 2022
GitHub label of these repos is C++ for most, C for some. Build info: **none beyond
"compiles with arduino-cli for one board"**, no compile database; flags are fixed by
the board core (gnu++11/17 depending on core, **unverified**). Bias: embedded
hobbyist and vendor (Adafruit, SparkFun) code; small, conservative, macro- and
pointer-heavy; long tail (median 9 stars). Dominates any union by count (10,465 of
the 12,080 eligible D units), so it must be its own stratum (§5).

**PlatformIO registry.** Enumerate: `api.registry.platformio.org/v3/search?query=type:library`
(16,992 libraries listed while paging; the API reported a total of 18,819; JSONL in
`data/raw/platformio_libs.jsonl`). The search result has no repository URL
(`repository_url` null); resolving needs one request per package, not done. Large
overlap with Arduino expected. **Evaluated, not included** in the pilot frame.

**Zephyr modules.** `zephyr/west.yml` (one file) lists ≈80 module repositories;
almost all C (**unverified**, from module names). Not included; C++ firmware is better
reached through PlatformIO/Arduino and the host level.

**KDE** (GUI applications and Qt libraries). Enumerate: GitLab API of
`invent.kde.org`, groups frameworks, plasma, pim, games, utilities, graphics, education,
sdk, network, multimedia, office, system, libraries, accessibility, sysadmin,
plasma-mobile, maui (`/groups/<g>/projects?include_subgroups=true`): 671 projects;
per-project languages from `/projects/<id>/languages` (571 with ≥ 10% C++).
Popularity: invent star counts are tiny; the GitHub mirror `github.com/KDE/<name>` is
used for stars. Build info: **KDE CI** (`.kde-ci.yml`, Craft) and distribution
packages; CMake with ECM. Bias: Qt-style C++ (own containers, signals/slots, macros),
community foundation, mostly applications. Placed in A, not D (see §3).

### 2.3 Application and project catalogues (frame domain A)

**Homebrew core.** `formulae.brew.sh/api/formula.json` (one file, 8,759 formulae).
Metadata: desc, license, homepage, stable/head URL, build and runtime dependencies,
bottles (pre-built binaries ⇒ builds on macOS CI). 6,345 repos; C++ 966 of 2,100
classified C/C++ (46%). Build info: **formula known to build** on macOS (and Linux
for most). Bias: the most popularity-selected source after the curated list (Homebrew's
acceptance rules require notability, **secondary**); CLI tools and libraries, Unix
culture.

**Debian stable source packages.** `deb.debian.org/debian/dists/stable/main/source/Sources.xz`
(37,652 source packages). Metadata: Homepage, Vcs-Git (packaging repo on salsa, not
upstream), Build-Depends, Section. Upstream repo resolvable from Homepage for 16,714
(15,863 distinct); `debian/upstream/metadata` would give more (not fetched). No language
field; debtags (`implemented-in::c++`) would give one but `debtags.debian.org` timed out
from here. Classified C/C++ 2,569, of which C++ 998 (39%: Debian is C-heavy).
Build info: **builds on Debian buildds with full build logs**; build flags visible in
logs (Debian Code Search at `codesearch.debian.net` is reachable for whole-archive
regex queries, e.g. counting `-std=c++` in `debian/rules`). Bias: mature, packaged,
Linux; old code bases (median creation year 2015) — the main source of conservative,
long-lived C++.

**Flathub.** App ids from `flathub.org/api/v2/appstream` (3,425 apps); upstream resolved
from each app's manifest in `github.com/flathub/<id>` (last module's first git/archive
source, `scripts/host/fetch_flathub.py`): 3,159 with an upstream URL, 3,054 distinct,
but only 1,965 on GitHub; 2,163 are not classifiable by the GitHub snapshot (GNOME
GitLab, invent.kde.org, …). Metadata: runtime (freedesktop 1,410, GNOME 1,101, KDE 834),
buildsystem (simple 1,692, meson 713, cmake(-ninja) 708, autotools 149, qmake 73),
Rust SDK extension (455). Build info: **manifest known to build** on Flathub's
builders, sandboxed, Linux. Bias: desktop GUI applications; GNOME (C/Vala/Rust) and
KDE/Qt (C++); non-GitHub upstreams are lost by the GitHub-based language screen
(B10).

**osgameclones.** Shallow clone of `github.com/opengaming/osgameclones` at
`3a6994d85c9e007325a1040f439d778a7ca49a26`; `games/*.yaml` with `langs`, `repo`, `type`
(remake/clone/similar/tool), `development` status. 1,733 entries list C or C++ (859
C++). Build info: **nothing**. Bias: hobbyist and community game remakes; mixed
quality; strong representation of old, C-with-classes engines. Covers games, which no
package manager does.

**JOSS.** `joss.theoj.org/papers/published.json?page=N` (3,821 published papers;
languages are a comma-separated string, as reported by the repository host, so any C++
presence counts: 485 list C++, most as a minor language of a Python package). Build
info: **nothing** (review checks installability, **secondary**). Bias: research
software that wanted a citation; Python-dominated; small C++ cores.

**Other application sources evaluated, not built:** Research Software Directory
(`research-software-directory.org/api/v1/software`, 1,481 entries, languages per repo;
58 C++-primary), ASCL (`ascl.net/code/json`, 4,144 codes, 2,960 with a GitHub link, no
language field), Repology (`repology.org/api/v1`, cross-distribution project
matching, useful for deduplication and "packaged in N distributions" as a popularity
measure; reachable), Arch/AUR RPC (reachable, upstream URL only), Nixpkgs (not
attempted). F-Droid is Android (Java/Kotlin) and irrelevant for C++ apart from NDK
code.

### 2.4 Other domain sources: what is and is not reachable

| Domain | Source | Status |
|---|---|---|
| games | osgameclones (built); Flathub games; KDE games | built |
| embedded | Arduino (built), PlatformIO (listed, unresolved), Zephyr west.yml | partial |
| HPC/science | Spack (built), JOSS (built), RSD, ASCL | built/evaluated |
| robotics | ROS 2 rosdistro (built) | built |
| GUI apps | Flathub, KDE (built); Qt-project lists not attempted | built |
| databases | dbdb.io (Database of Databases, "written in" field; reachable, not scraped) | evaluated |
| finance/trading | no registry; only curated lists (awesome-quant), popularity-biased | not built |
| browsers / large corporate OSS | host-level snapshot filtered by owner (e.g. `google/`, `microsoft/`, `facebook/`) | possible via `repos`, not built |
| curated "modern C++" | awesome-cpp (built, covariate only) | built |

## 3. Union frame and frame domains

Disjoint by priority (design §3), with one C++-specific split: the registry domain is
divided into R (general package managers) and D (domain catalogues), because
otherwise Arduino (10k units) would swamp Conan/vcpkg (1.9k) under equal-probability
selection. Priority **R > D > A > H**:

- **R** conan ∪ vcpkg — 1,893 eligible units
- **D** spack, ros2-jazzy, arduino — 12,080 eligible (spack 1,411; arduino 10,465; ros2 204)
- **A** homebrew, debian-stable, flathub, osgameclones, kde, joss — 2,854 eligible
- **H** host-level snapshot (`host-level.md`) minus R/D/A — 335,369 eligible after E6
  (17,506 excluded) and E5 (3,323)
- awesome-cpp: covariate `in_awesome_cpp` only; never a selection route, because it is
  a popularity-curated list.

Deduplication: canonical URL (design §2.1, implemented locally in `draw_pilot.py` until
`scripts/common.py` exists); 46,817 distinct forge URLs across all sources. Overlap of
C++ units: 15,549 in one source, 922 in two, 743 in three or more (top pairs:
conan–vcpkg 759, homebrew–spack 438, homebrew–vcpkg 422). Not yet handled: renamed
repositories (resolve at clone time, E2), mirrors on different hosts (e.g.
`gitlab.com/libeigen/eigen` vs GitHub mirrors: needs Repology or SWH origin matching),
and repos whose package source is a tarball site (no forge URL: 467 vcpkg, 325 Conan,
≈3,900 Spack entries; these drop out of the frame here and should become
`registry-tarball` units per design §2.3 in the main study).

## 4. C versus C++ and mixed-language repositories

Pre-clone screen (`union_frame.py`, column `cls`; first rule that fires):
1. `cpp-declared`: a source declares C++ (Conan `check_min_cppstd` or `languages`
   with C++, Spack `depends_on("cxx")`, osgameclones/JOSS/KDE language lists with C++,
   Arduino);
2. `c-declared`: declared C only (Spack c without cxx; Conan removes `libcxx`/`cppstd`
   or `languages = "C"`; lists with C but not C++);
3. `cpp-gh` / `c-gh` / `other-gh`: GitHub primary language from the 2022 snapshot;
4. `unknown`.
Declared signals beat the GitHub label because GitHub's primary language is
byte-share-based and mislabels C++ libraries with large C test suites or C headers
(F11). Over the union: cpp-declared 14,553, cpp-gh 2,211, c-declared 2,365, c-gh 2,202,
other 15,419, unknown 10,067. The pilot draws only from `cpp-*`; this **drops C-primary
repos with substantial C++** and all `unknown` units (non-GitHub, post-2022). Both
losses must be measured: draw a small check sample from `c-*` and `unknown`, clone, and
count C++ lines.

Post-clone (decisive, design E4/E12): file-level census. `.cc .cpp .cxx .c++ .C .hpp
.hh .hxx .ipp .tpp .cppm .ixx` are C++. **`.h` is ambiguous** (F11): assign to C++ if
included from a C++ translation unit in the compile database; without one, if it
contains C++-only tokens (`template`, `namespace`, `class` with access specifiers,
`::`, `nullptr`, `constexpr`) outside comments, else C. Test the rule on a hand-labelled
set before use. A repository is in the C++ frame if C++ lines ≥ `L_min`; the C++ share
of all code is a covariate. `extern "C"` blocks and `.c` files are not analysed.

**Language standard and dialect** (design §4.4 era), recorded per unit:
- Declared: `CMAKE_CXX_STANDARD`, `target_compile_features(... cxx_std_NN)`,
  `set_property(... CXX_STANDARD)`, `-std=` / `/std:` in Makefiles, Meson
  `cpp_std`, Bazel `copts`, Conan `check_min_cppstd` (pre-clone for 959 R units),
  Spack `cxxstd` variants, Arduino core default.
- Effective: `-std=` in the compile database (when one exists).
- Used: feature census from the token/syntax rung (concepts/`requires`, `co_await`,
  `<ranges>`/`std::views`, structured bindings, `if constexpr`, `auto` in parameter
  lists, modules), giving a "lowest standard needed" estimate. Declared and used often
  disagree (a C++17 flag on C++03-style code); the disagreement is itself a covariate.
- Dialect flags: `-fno-exceptions`, `-fno-rtti`, Qt (moc, `Q_OBJECT`, `foreach`),
  Arduino, CUDA (`.cu`), MSVC extensions, GNU extensions (`gnu++NN`), Unreal-style
  macro dialects. Record as flags; they change which protocols are available.

## 5. Vendored and duplicated code (F9, risk 4)

- Directory conventions: `third_party/`, `thirdparty/`, `3rdparty/`, `external/`,
  `extern/`, `vendor/`, `deps/`, `contrib/`, `submodules/`, `lib/<known-name>/`;
  git submodules (`.gitmodules`) are excluded at clone time (submodules are not
  fetched with `--depth 1` clones by default).
- Known-library fingerprints: a list of the most-vendored C++ code (Boost, Eigen,
  fmt, spdlog, nlohmann/json, Catch2, doctest, googletest, stb, Dear ImGui, pugixml,
  tinyxml2, rapidjson, sqlite amalgamation, glm, range-v3, abseil, protobuf runtime,
  LLVM ADT) identified by characteristic paths and file hashes taken from the R-domain
  checkouts of those same libraries (Conan/vcpkg give the exact release tarballs).
- File hashes: normalised-content SHA-256 (whitespace and comments stripped) for every
  C++ file; a file whose hash occurs in another unit earlier in draw order or in the
  fingerprint set is flagged `vendored-or-duplicate` and excluded from `L_i` and from
  site counts in the main analysis, with a sensitivity analysis that includes them.
- Whole-repository duplicates: design E3 (Jaccard ≥ 0.8 on file-hash sets).
- Single-header amalgamations (`*_all.hpp`, `single_include/`) are generated (E7).

## 6. Provisional pilot draw (`pilot-sample/cpp.csv`)

**Superseded (design v3):** the draw was re-run with `common.py`, E6-v2 in every
frame domain, the U and CHK check strata and the common schema; changed units and the
final composition are in `pilot/README.md`. The text below describes the first draw.

Frame snapshot hashes (SHA-256, files in the bulk directory): `union.tsv`
`dac036ad95c8b8c9970544375d26e43e76a79a92737a1b275423907a55906938`, `host_Cpp.tsv`
`afa68f096c6e94cc6b0132dc8cd0ed8ac15eb4309ba90b05aaae356912faf12e`, `dependents.tsv`
`aba3201bb94446128f163dd03512b3723a685d0ba68dedf94093d96dece7b4c4`; raw inputs in
`data/raw/SHA256SUMS`. The CSV marks every row `provisional = yes`.

Seed `D3-pilot-2026-12-06` (design §6.2), PRN `sha256("seed|cpp|canonical_url")`,
`draw_pilot.py`. Allocation of 40: R 12 (3 per D-tier), D 8 (spack 3, arduino 3,
ros2 2; explicit source strata), A 10 and H 10 (stars tiers, 2/2/3/3). Pre-rules
applied: language screen, E1, E5, E6 (H and A; design keyword list extended with
`exercise`, `cs\d{2,3}`, `dotfiles`, `solutions`, `koans`, `codeforces`,
`competitive-programming`, `lab\d`), E11. Every selected URL resolved with
`git ls-remote` (no clone); the head SHA at draw time is recorded as a provisional pin.
One unit failed resolution (`larshor/ekg_esp32`, recorded `INEL-E10`, replaced by the
next in PRN order). Selected by first source: H 10, conan 7, vcpkg 5, osgameclones 4,
spack 3, arduino 3, flathub 3, ros2 2, debian 1, kde 1, joss 1. The draw includes
expert-library units (eigen, hdf5, libjpeg-turbo, snappy, boost filesystem/function)
and conservative application code (game remakes, Flathub apps, Arduino libraries,
small host-level repos). `N_h`, `n_h`, `pi_i`, `w_i` per row; the H weights are huge
(up to ≈52,000), which is intended.

Known weaknesses of this draw: tiers in A/D/H use 2022 stars (fallback, B4);
A-tier T1 has only 28 units (≥ 6,797 stars), so 2 of them is a large share; JOSS and
KDE units without GitHub stars fall to T4 by rule; post-2022 repositories exist only in
R/D/A, not in H.

## 7. Build information per source (for the two-phase design, S1, M10)

| Domain / source | Build information supplied | Expected full-analyzer reach |
|---|---|---|
| R vcpkg, Conan | recipe known to build on CI; dependencies solved | high (build the port with compile-commands export) |
| D Spack | build recipe and dependency DAG; not all CI-tested | medium (spack install is slow) |
| D ROS 2 | buildfarm-built; colcon/ament | medium–high on Linux |
| D Arduino | board/core only; no database | low without arduino-cli per board; proxies only |
| A Homebrew | formula known to build (macOS/Linux bottles) | high |
| A Debian | buildd logs, Build-Depends | high in a Debian container (`apt build-dep`) |
| A Flathub | manifest known to build (flatpak-builder) | medium (needs flatpak SDK) |
| A KDE | KDE CI / Craft | medium–high |
| A osgameclones, JOSS | none | low |
| H host-level | none | low (literature: naive C/C++ builds rarely succeed; methods-lessons §0.2) |

So the buildable subsample will be dominated by R and A packaged units; the
unbuildable share is concentrated in H, D-Arduino and osgameclones — exactly the
conservative-code strata. Human gold labels must be drawn across all strata (S1).

## 8. Biases observed (for the design owner)

| # | Bias | Direction |
|---|---|---|
| C1 | Package managers are 1–2 orders of magnitude more popular than host-level C++ (table §1) | up (expert/generic) |
| C2 | Conan header-only share ≈27%; header-only libraries are the generic-programming pole | up |
| C3 | vcpkg/Conan multiplicity (Boost, Qt split into many repos; boostorg alone ≈170 units) | up for Boost-style code |
| C4 | Arduino count dominance (10k units) under any equal-probability union | down (simple embedded C++) if unstratified |
| C5 | GitHub-only language screen drops non-GitHub upstreams (Flathub 2,163 unknown; GNOME/KDE GitLab) | GUI/desktop under-represented |
| C6 | 2022 snapshot: repositories created after mid-2022 only enter via R/D/A | toward older code in H; newer standards under-represented in H |
| C7 | Declared-C++ rules include any C++ presence (JOSS, osgameclones lists) | toward mixed-language units; corrected post-clone (E12) |
| C8 | C-primary repos with C++ parts excluded pre-clone (c-gh 2,202 + c-declared 2,365) | down for systems/embedded C++ |
| C9 | Tarball-only packages (no forge URL) drop out (≈470 vcpkg, 325 Conan, ≈3,900 Spack) | against old, non-GitHub projects (GNU-style, academic) |
| C10 | Buildability concentrated in packaged strata (§7) | full-analyzer results up |
| C11 | Homebrew/Debian notability rules | up (polished code) but old (conservative) — mixed |
| C12 | Curated lists (awesome-cpp) have the highest star medians; kept out of selection | up if used |

## 9. Deviations for the design owner

1. Split of the registry domain into R and D (§3), with source as the explicit stratum
   in D for the pilot instead of popularity tiers (tiers recorded as covariate).
2. Allocation 12/8/10/10 = registry-like 50%, application 25%, host 25% (matches design
   §6.3 if R+D count as registry).
3. E6 keyword list extended (§6); the last four added terms alone (`solutions`, `koans`,
   `codeforces`, `competitive-programming`) removed ≈3,200 H units; all additions need
   the design owner's approval.
4. `D_i` excludes same-owner dependents (§2.1).
5. Popularity measure: D_i in R; stars (2022 snapshot) elsewhere; KDE stars from the
   GitHub mirror.
6. Language screen before drawing uses `cls` ∈ {cpp-declared, cpp-gh}; design E12 is
   post-clone only.
