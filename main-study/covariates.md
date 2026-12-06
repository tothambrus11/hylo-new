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

### 6.3 Results and checked precision

242 positive person-unit-subflag links (committee 79, proposal 79, speaker 84).
Precision check: seeded random sample of 40 links per sub-flag
(`random.Random('COV-PREC-2026-12-06-<flag>')`), each checked by hand. Evidence used,
since GitHub profile pages and API are blocked: identifier equality (noreply handle or
e-mail equal to the source's handle/e-mail), the contributor's e-mail local part or
the repository owner equal to the source handle, the handle appearing in the
checkout's README/manifests/CODEOWNERS, the speaker's own programme biography or talk
title matching the repository's project or the e-mail's employer, WG21 paper titles
matching the library, and, for the remaining few, the reviewer's knowledge of the
project's maintainers.

| Sub-flag | Links | Checked | Correct | Precision | Composition of the check sample |
|---|---|---|---|---|---|
| `flag_committee` | 79 | 40 | 40 | 1.00 | 16 e-mail, 3 handle, 1 name=handle, 20 full name; Rust 10, Swift 20, Julia 10 |
| `flag_proposal` | 79 | 40 | 40 | 1.00 | 9 e-mail, 7 handle, 24 full name; Rust 10, Swift 19, C++ 11 |
| `flag_speaker` | 84 | 40 | 40 | 1.00 | 40 full name; Julia 33, Swift 5, C++ 2 |

The per-item check record named people and was deleted with the private directory;
only these counts remain. All three sub-flags pass the 0.9 threshold, so none is marked `unreliable`. Caveats:
the sample is dominated by maintainers of prominent repositories with distinctive
names, where homonyms are rare; one item (a common name, corroborated only by employer
and topic) is the weakest; one reviewer did the check. Recall was not measured and is
certainly low and uneven (see §10, B25).

Repository-level result (share of units with history; value 1):

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| `flag_committee` | unknown | 23/180 | 22/213 | 21/158 |
| `flag_proposal` | 22/258 | 20/180 | 22/213 | 1/158 |
| `flag_speaker` | 4/258 | 0/180 | 11/213 | 57/158 |
| `flag_expert_any` | 23/258 | 23/180 | 30/213 | 61/158 |

The sub-flags are **not comparable across languages**: the sources differ in kind and
size (1,143 JuliaCon speaker names against 79 Rust and 43 Swift speaker strings; no C++
committee source; Julia "committee" is a merge-rights proxy).

## 7. Domain agreement

- Double labelling (60 units, two passes by the same reviewer): 59/60 identical primary
  labels, Cohen's kappa 0.98 (the one disagreement: a WSL virtual-machine CLI,
  devtools vs systems). This is **intra-rater** agreement, with both passes done on the
  same day; 13 of the 60 units had also been labelled in the judgement pass of the
  rule-unknown units, so memory inflates the figure. It is not the two-independent-
  labeller kappa of design 4.1 and should not be cited as such.
- Rule table against the reviewer's pass-1 label on the 47 of the 60 units where the
  rule table gives a domain: 26/47 agree (0.55). The rule-table label is a weak proxy
  for the reviewer's judgement; `domain_covariate` inherits that weakness for 79% of
  units.
- Rule table gives `unknown` for 169 units (21%; C++ 82, Swift 47, Rust 20, Julia 20);
  judgement labels for them: 162 assigned (confidence high 80, medium 61, low 21;
  `data/domain_judgement.csv`), 7 left `unknown`.

## 8. Coverage (share `unknown`/empty per column and language)

Columns not listed have no unknown values (`build_other`, dependency flags,
platform columns, `size_class`, `domain_rule_id/source`, `org_type_basis`).
Language-specific columns are `na` elsewhere.

| Column | C++ | Rust | Swift | Julia | All |
|---|---|---|---|---|---|
| `build_systems` = none | 0.19 | 0.01 | 0.01 | 0.11 | 0.08 |
| `lang_era` | 0.55 | 0.01 | 0.08 | 0.20 | 0.23 |
| `rust_edition` / `rust_version` | na | 0.01 | na | na | |
| `swift_tools_version` | na | na | 0.59 | na | (0.08 after Xcode fallback, `lang_era`) |
| `julia_compat_lb` | na | na | na | 0.20 | |
| `cxx_standard` | 0.55 | na | na | na | |
| `lib_app_manifest` | 0.20 | 0.01 | 0.05 | 0.12 | 0.10 |
| `domain_rule` | 0.32 | 0.10 | 0.22 | 0.13 | 0.21 |
| `domain_frame` (empty) | 0.52 | 0.16 | 0.43 | 0.27 | 0.36 |
| `domain_covariate` | 0.02 | 0.00 | 0.00 | 0.00 | 0.01 |
| `org_type` | 0.08 | 0.19 | 0.07 | 0.03 | 0.09 |
| history columns (`pin_date` … `main_contributors_n`) | 0.00 | 0.07 | 0.00 | 0.00 | 0.02 |
| `flag_committee` | 1.00 | 0.07 | 0.00 | 0.00 | 0.33 |
| `flag_proposal`, `flag_speaker`, `flag_expert_any`, `linkage_confidence` | 0.00 | 0.07 | 0.00 | 0.00 | 0.02 |

History: all 823 units were processed (no budget stop); 809 history fetches succeeded
(no timeout, size or pin failure); the 14 unknown are the Rust registry-tarball units
(`crate:…`) that have no repository. `org_type` unknown = no owner record (57 units: the 14 tarball units, owners answering
404 at repos.ecosyste.ms, and 2 owners not fetched) or organisation records with no
signal after hand review (20 units).

## 9. Changes made after a first run (before any use of the values)

1. `swift_xcode_version` fallback added after the first checkout run showed 125/213
   Swift units without `Package.swift` (Xcode-only); this is a coverage fix, decided
   from the unknown count, not from any value distribution.
2. Rule R5 of `orgtype.py` first tested only the login for the `Julia…` pattern; some
   records carry a lower-case login, so it now tests login or display name (bug fix).
3. Known errors of the mechanical organisation rules found when listing their output
   were **left in place** (no tuning): one community organisation classified `company`
   by the word "technologies"; one education non-profit classified `academic`; one
   organisation with an empty description classified `academic` from its record.

## 10. Known biases per covariate

- **Build systems**: presence anywhere in the tree, so examples and sub-projects
  count (`make` and `other` are over-counted, e.g. a Makefile used only for docs);
  vendored directories with non-standard names are not excluded.
- **Key dependencies**: manifests only; C++ dependencies installed system-wide and
  found by a plain `-I`/`-l` are seen only through `include-only`; header-only
  copies under non-standard paths count as use; `lock-only` mixes transitive use with
  stale lockfiles. The flags undercount Swift packages pulled in by Xcode only via
  CocoaPods/Carthage.
- **Platform**: Apple-framework detection is by import, so cross-platform Swift code
  that guards Apple imports with `#if canImport(UIKit)` but has no non-Apple guard is
  `apple-only`; C++ Windows-only projects with a CMake file are `unspecific`.
  Linux-only build environments of the main study (B10) interact with this column.
- **Era**: newest standard requested anywhere in the build files (a test target that
  asks for C++20 sets the unit to 20); 55% of C++ units request no standard (compiler
  default), which is not missing at random (older, Makefile-only, Arduino code).
  Swift `<5.0` is mostly Xcode `SWIFT_VERSION` 3/4 from old app projects, a language
  mode rather than a tools version. Julia compat lower bounds are often stale (set
  once, never raised), so they overstate age.
- **Library/application**: manifest signals only; workspaces with a CLI crate are
  `mixed` although the primary artefact may be one or the other; Xcode demo apps
  outside auxiliary directories make libraries `mixed`; registry Julia packages are
  `library` by construction. Not the labeller's final call of design 4.2.
- **Size class**: inherits all properties of `L_i` (excludes tests, generated,
  vendored code).
- **Domain**: the rule table matches generic words (e.g. "server", "client", "image")
  and agrees with judgement on only about half of the checked units; README-based
  labels depend on README quality, which correlates with popularity and
  organisation type; judgement labels come from one reviewer, with the intra-rater
  caveat of §7.
- **Organisation type**: owner account at the freeze date, not the authors'
  affiliation; company employees publishing under personal accounts count as
  `individual` (B7 direction: company share understated); volunteer organisations
  named after a person's project count as community; Julia organisations are
  community by rule; repos.ecosyste.ms records are partly stale (last sync dates vary).
- **History**: pinned-commit date is a committer date (rebases and squash merges move
  it); first-commit date is left-censored for imported/migrated histories and
  inflated by commits imported from older systems; author counts split people who
  use several names and addresses and merge different people who share a name;
  bot accounts count as authors.
- **Expert flag (B6, B25)**: false negatives dominate: contributor handles are known
  only from noreply addresses; speaker lists cover few events and years
  (JuliaCon 2020-2026, RustConf 2024-26, EuroRust 2022-25, one ServerSide.swift page,
  CppCon file names); RFCs not merged by GitHub merge commits are missed; Julia
  committee is a proxy; C++ proposal includes any WG21 paper author (false positives
  relative to "accepted proposal"); main contributors are computed over all files,
  so a multi-language repository can be flagged through work in another language.
  The flag is strongly correlated with take-all/T1 popularity and with organisation
  type, so its "effect" in §7.6 contrasts is confounded with both.

## 11. Departures from the brief and the design

- C++ `flag_committee` is `unknown` (no reachable roster). C++ `flag_proposal` uses all
  WG21 paper authors, not accepted proposals; Julia `flag_committee` uses PR mergers of
  `JuliaLang/julia`; Juleps have no acceptance status.
- Handle-bearing sources are linked by full name too (§6.2).
- Precision was checked on 40 links per sub-flag (120 in all), not 40 in total.
- Domain double labelling is intra-rater (one reviewer, two passes), not two
  independent labellers; no third-person adjudication.
- `org_type` folds government laboratories into `academic`; industry of company
  owners (design 4.1) was not collected.
- Organisation type came from repos.ecosyste.ms owner records, not from GitHub owner
  pages (blocked); READMEs were not needed.
- Commit counts exclude merge commits; no `.mailmap` resolution.
- First release dates and last release dates (design 9) were not added: they are
  already in the frame files (`first_release`, `last_release`) for registry units.
