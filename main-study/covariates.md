# Repository-level covariates for the main study

Status: collected 2026-12-06, blind to labels and analyzer output (nothing under
`main-study/labels*`, `main-records`, `main-regions`, `main-runs` or the labellers'
work area was opened). Table: `main-study/covariates.csv`, 823 rows, one per unit of
`main-study/units-final.csv`. Scripts: `main-study/covariates/`. Use: exploratory
covariate breakdowns only (preregistration §7.6). All rules below were written into
the scripts before their output was looked at; three later changes are listed in §9.

## 1. Pipeline and regeneration

```
python3 main-study/covariates/history.py <k> 4   # k = 0..3, history-only clones (shards)
python3 main-study/covariates/checkout.py        # build files, deps, platform, era, lib/app, size
python3 main-study/covariates/domain.py          # rule-table domain + text sheets
python3 main-study/covariates/fetch_owners.py    # repos.ecosyste.ms owner records (private)
python3 main-study/covariates/orgtype.py         # organisation type
python3 main-study/covariates/refs.py            # expert reference lists (private)
python3 main-study/covariates/link.py            # expert flags (private match table)
python3 main-study/covariates/assemble.py        # -> main-study/covariates.csv
python3 main-study/covariates/coverage.py        # coverage table of §8
```

Intermediate repository-level files go to `/home/user/research-work/covariates-work/`;
person-level files (owner records, contributor names/addresses, reference lists,
match tables) went only to `/home/user/research-work/covariates-private/`, which was
deleted at the end. Re-running `refs.py`/`link.py`/`fetch_owners.py` needs the
sources of §6 to be fetched again into that directory. Hand-made inputs that are
committed: `covariates/data/domain_judgement.csv` (judgement domain for the units the
rule table leaves `unknown`), `covariates/data/domain_double_labels.csv` (the 60-unit
double labelling), `covariates/data/orgtype_judgement.csv` (organisation type for
organisation accounts the rules leave open, keyed by a 16-hex SHA-256 prefix of
`host/owner`, no names).

## 2. Checkout covariates (`checkout.py`), exact rules

Files are listed by walking the checkout; directories starting with `.` and the
vendored/build names `third_party thirdparty third-party 3rdparty 3rd_party 3rd-party
vendor vendored external externals extern deps _deps node_modules Pods Carthage build
subprojects contrib submodules dependencies` (case-insensitive) are never entered.
"Auxiliary" paths are those with a component `test(s) testing unittest(s) example(s)
sample(s) demo(s) bench(es|mark(s)) doc(s) documentation tools scripts fuzz* playground*
tutorial(s)`.

| Column | Rule |
|---|---|
| `build_systems` | `;`-list of: `cargo` (a `Cargo.toml`), `swiftpm` (`Package.swift`), `xcode` (a `*.xcodeproj`/`*.xcworkspace` directory), `cocoapods` (`Podfile` or `*.podspec`), `julia-project` (`Project.toml`/`JuliaProject.toml`), `cmake` (`CMakeLists.txt`), `meson` (`meson.build`), `bazel` (`BUILD.bazel`, `WORKSPACE[.bazel]`, `MODULE.bazel`, or `BUILD` together with a `.bzl` file), `autotools` (`configure.ac`, `configure.in` or `Makefile.am`), `make` (`Makefile`/`makefile`/`GNUmakefile` and no autotools file), `other` (any of `build_other`); `none` if nothing. Anywhere in the walked tree, including auxiliary paths. |
| `build_other` | `qmake` (`*.pro`), `premake`, `scons`, `xmake`, `zig`, `msbuild` (`*.sln`, `*.vcxproj`, `*.vcproj`), `gyp`, `buck`, `carthage` (`Cartfile`), `gradle`, `waf`, `ninja` (`build.ninja`). |
| `dep_itertools`, `dep_rayon` (Rust) | `direct`: the crate (or a `package =` rename to it) is a key of any `[dependencies]`, `[dev-dependencies]`, `[build-dependencies]`, `[target.*.…]` or `[workspace.dependencies]` table of any `Cargo.toml`; `lock-only`: not direct but a `name =` entry of a `Cargo.lock` (transitive); `no`. |
| `dep_swift_algorithms`, `dep_swift_collections` (Swift) | `direct`: URL path segment `/swift-algorithms` resp. `/swift-collections` in a `Package.swift` or an Xcode `project.pbxproj` package reference; `lock-only`: only in a `Package.resolved`; `no`. |
| `dep_transducers` (Julia) | `direct`: `Transducers` in `[deps]`, `[weakdeps]` or `[extras]` of a `Project.toml`; `lock-only`: a `[[deps.Transducers]]`/`[[Transducers]]` entry in a `Manifest.toml`; `no`. |
| `dep_boost`, `dep_rangev3`, `dep_abseil` (C++) | `direct`: named in a build or package file (CMake, Meson, Make, autotools, qmake, Bazel, premake, xmake, SCons, Conan, vcpkg, MSBuild): `find_package(Boost`, `Boost::`, `dependency('boost')`, `-lboost_`, quoted `"boost…"`/`boost-…` package names; `find_package(range-v3`, `range-v3::`, `range-v3`/`range_v3`/`rangev3`; `find_package(absl`, `absl::`, `abseil`, `com_google_absl`, `abseil-cpp`. `include-only`: no build-file mention but a non-vendored source file includes `<boost/…>`, `<range/v3/…>`, `"absl/…"`; `no`. |
| other languages | `na` for the dependency columns of another language. |
| `plat_apple_imports` | number of non-vendored source files of the unit's language (plus `.m/.mm/.h` for Swift) that `import` (Swift) or `#import/#include <X/…>` (C/C++/ObjC) one of 70 Apple-only frameworks (UIKit, AppKit, SwiftUI, Cocoa, Combine, CoreData, Metal, … full list `APPLE_FW` in the script; Foundation and CoreFoundation are not counted). For Rust: 1 if a manifest depends on `objc`, `objc2`, `cocoa`, `core-foundation`, `core-graphics`, `objc-foundation`, `block2`, `icrate`, `metal` or `core-text`, else 0. First 20,000 source files only. |
| `plat_os_conditional` | 1 if any source file has OS-conditional code: Rust `cfg(…target_os|windows|unix|target_family|target_vendor…)` / `cfg!`; Swift `#if … os(` or `canImport(`; Julia `Sys.iswindows/isapple/islinux/isunix/isbsd`, `Sys.KERNEL`; C++ `#if/#ifdef/#elif` on `_WIN32 _WIN64 WIN32 _MSC_VER __APPLE__ __linux__ __unix__ __ANDROID__ __FreeBSD__ TARGET_OS_*`. |
| `plat_windows_build` | 1 if a `*.sln`, `*.vcxproj` or `*.vcproj` exists. |
| `platform_class` | `windows-only` if `plat_windows_build` = 1 and no cross-platform build system (cmake, meson, bazel, make, autotools, cargo, swiftpm, julia-project, qmake, premake, scons, xmake, zig, gyp); else `apple-only` if `plat_apple_imports` > 0 and no file mentions a non-Apple OS guard (`os(Linux|Windows|Android|FreeBSD|WASI)`, `canImport(Glibc|Musl|WinSDK|Android|FoundationNetworking)`, `__linux__`, `_WIN32`, `target_os = "linux|windows|android"`, `Sys.iswindows/islinux`); else `unspecific`. |
| `lang_era` | Rust: the edition (below). Swift: era of `swift_tools_version` (`<5.0`, `5.0-5.4`, `5.5-5.8`, `5.9-5.10`, `6.x`, design 4.4), else era of `swift_xcode_version`, else `unknown`. Julia: era of `julia_compat_lb` (`0.x`, `1.0-1.5`, `1.6-1.9`, `1.10+`). C++: `cxx_standard`. |
| `lang_era_source` | Swift only: `Package.swift` or `xcode SWIFT_VERSION` (empty when unknown); `manifest` for the other languages. |
| `rust_edition` | Root `Cargo.toml` `[package] edition` (`edition.workspace = true` resolved from `[workspace.package]`; a `[package]` without `edition` = `2015`); for a virtual workspace `[workspace.package] edition`; otherwise the modal edition of non-auxiliary member manifests (ties: newest). |
| `rust_version` | `rust-version` (MSRV) from the same manifest(s) (lowest if several); `none` if absent. |
| `swift_tools_version` | `// swift-tools-version:X.Y` in the first 400 bytes of the root `Package.swift` (else the shallowest one). |
| `swift_xcode_version` | Only when there is no tools version: highest `SWIFT_VERSION = N` build setting in non-auxiliary `project.pbxproj` files (a language mode, not a tools version; added after the first run, §9). |
| `julia_compat_lb` | Lowest version admitted by `[compat] julia` in the root `Project.toml` (else the shallowest), ignoring `<` clauses; `major.minor`. |
| `cxx_standard` | Highest standard requested anywhere in the build files: `CMAKE_CXX_STANDARD N`, `CXX_STANDARD N`, `cxx_std_N`, `-std=c++NN/gnu++NN` (0x=11, 1y=14, 1z=17, 2a=20, 2b=23, 2c=26), `/std:c++NN` (`latest` = 23), Meson `cpp_std`, qmake `CONFIG += c++NN`, premake `cppdialect`, xmake `set_languages`; values `98/03, 11, 14, 17, 20, 23, 26`, else `unknown`. |
| `size_class` | From `L_i`: `S` < 2,000; `M` 2,000-20,000; `L` 20,001-200,000; `XL` > 200,000 (design 4.3). |
| `lib_app_manifest` | `library` / `application` / `mixed` (both signals) / `research` / `unknown`. Rust, non-auxiliary manifests with `[package]`: library if `[lib]` or `src/lib.rs`; application if `[[bin]]`, `src/main.rs` or `src/bin/`. Swift: library if `.library(` in `Package.swift`, a framework/static/dynamic library product type in a non-auxiliary `project.pbxproj`, or a `*.podspec`; application if `.executable(`/`.executableTarget(` or an application/app-extension/tool/watch-app product type. Julia: library if a non-auxiliary `Project.toml` has `name`, `uuid` and `src/<name>.jl`; application if it has `[apps]` or a source file uses `@main`; research if neither and there is an `.ipynb` or a top-level `notebooks`, `paper` or `analysis` directory. C++: library if a non-auxiliary `CMakeLists.txt`/`meson.build`/`BUILD`/`*.pro` declares `add_library`, `library(`/`static_library(`/`shared_library(`, `cc_library` or `TEMPLATE = lib` for a target whose name does not contain test/example/bench/demo/sample/fuzz; application likewise for `add_executable`, `executable(`, `cc_binary`, `TEMPLATE = app`, or a non-auxiliary source with a `main`/`WinMain` definition; with neither, header-only sources count as library. This is the manifest signal of design 4.2, not a labeller's final call. |

## 3. Domain (`domain.py`, hand files in `covariates/data/`)

- `domain_rule`, `domain_rule_id`, `domain_rule_source`: the design's rule table
  `sampling/scripts/domain_rules.py` (rules-v1, unchanged) applied to the sources in
  this order, first source that yields a domain wins: crates.io categories; registry
  keywords/topics; registry description; README first paragraph (first blank-line
  block of the root README that, after stripping markup, has at least 6 words and is
  not a heading, badge, image or table line); package or repository name; top-level
  directory names minus a fixed list of structural names (`src`, `tests`, `docs`,
  `examples`, …, `STRUCTURAL` in the script). Registry fields come from the frame files
  (`rust-frame.csv`, `swift-frame.csv`, `julia-frame.csv`); C++ and host-level units
  have none.
- `domain_frame`: the stratification label `domain_prov` of the sample files, for
  reference (it used registry/host metadata only).
- `domain_judgement`, `domain_judgement_confidence` (`high`/`medium`/`low`),
  `domain_judgement_basis` (`readme`, `description`, `name` (name and directory
  names), `knowledge` (reviewer's knowledge of the project), `none`): filled only for
  the units where `domain_rule` is `unknown`, by one reviewer reading the same text
  sheet (name, registry description and keywords, README first paragraph or, if
  empty, the first 260 characters of the README, top-level directories), following
  the codebook rules of design 4.1.
- `domain_covariate`: `domain_rule` if not `unknown`, else `domain_judgement`.
- Double labelling: 60 units drawn with `random.Random('COV-DOMAIN-DOUBLE-2026-12-06')`
  from all 823; each labelled from the text sheet (no rule label shown) in pass 1 and
  again in pass 2 with a different order and identifiers, without opening pass 1.
  Result in §7.

## 4. Organisation type (`fetch_owners.py`, `orgtype.py`)

Owner record: repos.ecosyste.ms `/hosts/<GitHub|GitLab.com|codeberg.org>/owners/<owner>`
(the source design 4.5 names; GitHub pages and API are not reachable from here).
`org_type` ∈ {`individual`, `company`, `foundation-or-community-org`, `academic`,
`unknown`}; `academic` includes research institutes and government laboratories
(design 4.5 lists `government` separately; no unit needed it). Rules R0-R9, first
match wins, are in the header of `orgtype.py`: R0 no record → `unknown`; R1 user
account → `individual`; R2 known lists (language organisations, large companies,
research institutions); R3 academic web/e-mail domains; R4 legal-form tokens →
company; R5 foundation/community words or `Julia…` organisation names → community;
R6 academic words; R7 company words; R8 hand judgement of the remaining organisation
records (`data/orgtype_judgement.csv`); R9 `unknown`. `org_type_basis` records which
of `no-owner-record`, `owner-account-user`, `known-list`, `org-domain`,
`org-description`, `reviewer-judgement`, `org-no-signal` applied. The README was not
used in the end (owner records sufficed for the rule set).

## 5. Age and activity (`history.py`)

Units processed in the order of the permutation `sha256("COV-2026-12-06|" + unit_key)`,
4 shards in parallel; per unit `git clone --bare --filter=tree:0 <url>`, killed at
300 s or 300 MB; if the pinned commit is not in the clone, `git fetch --filter=tree:0
origin <pin>`. Clones deleted immediately after extraction.

| Column | Rule |
|---|---|
| `hist_status` | `ok`, or `unknown:<reason>` (`no-repository` for registry-tarball units `crate:…`, `clone-timeout`, `clone-toolarge`, `clone-fail`, `pin-missing-*`). |
| `pin_date` | committer date (UTC) of the pinned commit. |
| `first_commit_date` | earliest author date (UTC) among the root commits reachable from the pin. |
| `commits_3y` | non-merge commits reachable from the pin with committer date in (pin − 1095 days, pin]; all files. |
| `authors_3y` | distinct author identities among those commits; identity = lower-cased e-mail, e-mails sharing an identical normalised author name (accents stripped, lower case, letters only) merged. No `.mailmap` (blobs are not fetched). |
| `main_contributors_n` | size of the main-contributor set: identities sorted by commits (desc), smallest prefix reaching ≥ 50% of `commits_3y`, capped at 5. |

## 6. Expert-involvement flag (`refs.py`, `link.py`)

### 6.1 Which candidate sources of design 9.1 are usable from here (verified 2026-12-06)

| Language | Sub-flag | Candidate (design 9.1) | Status | Used as |
|---|---|---|---|---|
| Rust | committee | `rust-lang/team` | git clone works | members, leads and alumni of every team file (current and `archive/`), except `kind = "marker-team"`; handle, name and e-mail from `people/*.toml` (524 people) |
| Rust | proposal | RFC authors, `rust-lang/rfcs` | git clone works | for each RFC in `text/`, the `RFC PR` number mapped to the PR author handle in the merge commit subject `Merge pull request #N from <handle>/…` (123 people; RFCs merged otherwise are missed) |
| Rust | speaker | RustConf, EuroRust, RustNation | RustConf 2024 speaker page and rustconf.com fetchable; EuroRust 2022-2025 home pages fetchable (speaker links); RustNation page fetchable but not parsed | name strings from those pages (79) |
| Swift | committee | swift.org workgroup pages | github.com pages blocked; `swiftlang/swift-org-website` git clone works | `_data/core_team*`, `*-workgroup/{members,emeriti}`, `*-steering-group/members` (124, handle + name) |
| Swift | proposal | `swiftlang/swift-evolution` headers | git clone works | authors with GitHub links of proposals whose status contains Implemented or Accepted (189) |
| Swift | speaker | ServerSide.swift, try! Swift, Swift Heroes | serversideswift.info speaker page fetchable (current edition only); others not tried for lack of time | name strings (43) |
| Julia | committee | "Julia committers" | no public roster; proxy: authors of GitHub pull-request merge commits in `JuliaLang/julia` since 2015 (people with merge rights) from a tree-less clone | name + e-mail (94) |
| Julia | proposal | Julep authors | `JuliaLang/Juleps` git clone works (github.com pages blocked) | authors of all Juleps (6; Juleps have no accepted status) |
| Julia | speaker | JuliaCon programmes | pretalx JSON exports for 2020-2026 (`juliacon2020`, `2021`, `-2022`, `2023`, `2024`, `-2025`, `-2026`); 2015-2019 not on pretalx, not used | speaker public names (1,143) |
| C++ | committee | WG21 roster | not public; isocpp.org committee page returns 403 | **not available: `flag_committee` = `unknown` for all C++ units** |
| C++ | proposal | WG21 paper index | `wg21.link/index.json` fetchable (29,422 entries) | authors of all N- and P-papers (1,341 names); acceptance is not recorded there, so this is "author of a WG21 paper", broader than "accepted proposal" |
| C++ | speaker | CppCon, C++Now, Meeting C++, ACCU | cppcon20XX.sched.com 403; `CppCon/CppCon2015..2025` presentation repositories clonable (file names); schedule.cppnow.org fetchable but not parsed; Meeting C++ speaker URLs 404 | names in CppCon material file names of the form `… - Name - CppCon YYYY` or `Name - …` (231) |

### 6.2 Linkage rules (fixed before running)

A main contributor (§5) of a unit of language X is compared with the lists of X only:
(1) GitHub handle from a noreply address equals a list handle; (2) exact e-mail equals
a list e-mail; (3) author name that is a single token equals a list handle; (4)
normalised full name (≥ 2 tokens; also compared with one-letter tokens removed)
equals a list name. Methods 1-2 = confidence `high`, 3 = `medium`, 4 = `low`.
Sub-flag = 1 if any main contributor links, 0 otherwise, `unknown` when history is
unknown or the source is unavailable (C++ committee). `flag_expert_any` = 1 if any
sub-flag is 1, 0 if none is 1 and at least one is 0, else `unknown`.
`linkage_confidence` = strongest method among the unit's positive links, `none`
when there is none, `unknown` when history is unknown. Handle-bearing sources are also
linked by full name (method 4) because commit authors' handles are known only from
noreply addresses (GitHub user pages and API are blocked); this departs from "by
handle where the source has handles" and is visible in `linkage_confidence`.

EXPERT_RESULTS_PLACEHOLDER
