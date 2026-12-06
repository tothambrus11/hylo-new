# D3 Sampling design (all four languages)

Status: **version 4** (2026-12-06), governing the main-study draw. This document governs the
frames for C++, Rust, Swift and Julia (`frames/*.md`) and every draw from them.
Changes after the pilot are recorded in the change log at the end; nothing below may
be changed after the main-study draw without a logged deviation.

Notation: `U` population of repositories, `s` sample, `h` stratum, `N_h` frame units
in stratum `h`, `n_h` sampled, `pi_i` inclusion probability, `w_i = 1/pi_i`.
For a repository `i`: `n_i` traversal sites (as defined in `spec/`), `y_i` sites with
the property of interest, `p_i = y_i / n_i`, `L_i` lines of in-scope code (definition
in section 4.3), `D_i` dependents (section 1.3).

---

## 1. Target population and estimands

### 1.1 Populations (target, frame, sampled)

- **Target population** for language `X`: all source code in `X` that is maintained
  or used as of the freeze date, written by anyone. This is what we would like to
  describe, and it includes closed-source industrial code.
- **Inferential population** (what the study can actually claim to describe): every
  **publicly readable repository at a pinned commit** on the freeze date that passes
  the eligibility rules of section 5, contains at least the minimum in-scope `X`
  code, and is reachable through at least one of the frame sources of section 3.
  Closed source is out of reach; this is the "open source is not industry" limit in
  `PLAN.md` D3 and bias B1 below.
- **Sampled population**: the inferential population minus units that are
  unreachable at clone time (recorded, section 6.5).

Freeze date for the pilot frames: the snapshot date stamped in each `frames/*.md`
(2026-12-06 for Rust, Swift, Julia). The main study re-snapshots and records a new
freeze date.

### 1.2 Estimands

Every headline quantity is reported under three weightings, side by side, because
they answer different questions and can disagree sharply.

| Weighting | Estimand | Question it answers | Estimator (Hajek / ratio form) |
|---|---|---|---|
| per repository | `theta_R = (1/N) sum_U p_i` (over repos with `n_i > 0`) | "What does a typical *project* look like?" Every project counts once, so the long tail of small projects dominates. | `sum_s w_i p_i / sum_s w_i` |
| per line of code | `theta_L = sum_U L_i p_i / sum_U L_i` | "What does a typical *line of code someone wrote* look like?" Large code bases dominate. | `sum_s w_i L_i p_i / sum_s w_i L_i` |
| per dependents/downloads | `theta_D = sum_U D_i p_i / sum_U D_i` | "What does the code that *other code relies on* look like?" A handful of foundational libraries dominate; applications get weight 0 by definition. | `sum_s w_i D_i p_i / sum_s w_i D_i` |

A fourth, the **pooled per-site** share `theta_S = sum_U y_i / sum_U n_i`, is reported
as a secondary estimand because it is what a naive pooled analysis computes; it
weights repositories by their site count, which is close to `theta_L` but not equal.
Density estimands (sites per KLOC, `sum y_i / sum L_i`) use the same weights.

Variance: stratified (with-replacement approximation within stratum, finite
population correction where `n_h/N_h > 0.05`), linearisation for ratios, and a
cluster bootstrap over repositories within strata as a check. Site-level models are
hierarchical (sites within repositories); the design weights enter as repository
weights (`PLAN.md` D7).

### 1.3 Definition of `D_i` (dependents) and downloads

- **Cross-language standard: `D_i` = number of distinct registry packages whose
  latest non-yanked release declares a direct (non-dev, non-build) dependency on any
  package hosted in repository `i`, excluding dependents whose repository has the
  same owner as `i`** (owner = host plus first path segment of the canonical URL;
  ruling R4 in section 12). Same-owner reuse (Boost's internal libraries, a SciML or
  RustCrypto organisation's own packages) is internal, not ecosystem reliance. The
  count including same-owner dependents is kept as a covariate. For Swift the
  ecosyste.ms counts cannot be filtered by owner (no dependent lists were fetched),
  which is recorded as a limitation. All three registries with a dependency graph
  (crates.io, Julia General, and for Swift the dependency data on
  packages.ecosyste.ms) support it. For C++, Conan and vcpkg recipes give a
  (much smaller) graph; repositories outside every registry get `D_i = 0`.
- **Language-specific sensitivity: downloads** (crates.io 90-day downloads; Julia
  package-server request counts if obtainable; none for Swift). Never compared
  across languages because download counting differs by client (CI, mirrors, bots).
- Both are extremely heavy-tailed, so `theta_D` is dominated by the top 1% of
  libraries. The main study therefore uses a **take-all (certainty) stratum** of the
  top `K` repositories by `D_i` (section 6.3); the pilot does not.
- `theta_D` is only defined over the part of the population that has a registry;
  repositories from application and host-level sources contribute `D_i = 0`. This is
  a definition, not an error, and is stated with every `theta_D` result.

---

## 2. Unit of sampling

**The unit is a repository at a pinned commit.** Rules:

1. **Canonical identity.** URLs are canonicalised (`scripts/common.py:canonical_url`):
   lower-case host and owner/name, strip `.git`, trailing `/`, `www.`, `/tree/...`
   suffixes and fragments; `http` to `https`; `git@host:` to `https://host/`. The
   canonical URL is the frame key. Redirects discovered at clone time (renamed or
   transferred repositories) merge units; the merge is logged.
2. **One repository hosting many registry packages** (Cargo workspaces publishing
   many crates, Julia monorepos with subdirectory packages, Swift repos with several
   products). All packages map to one frame unit; package-level attributes are
   aggregated: downloads summed, `D_i` = distinct dependents of the union, first
   release = earliest, last release = latest, categories/keywords = union, package
   count recorded. Without this, a repository publishing 80 crates would have 80
   times the selection probability of a single-crate repository (bias B8).
3. **Pinned commit.** The commit is the default-branch head at clone time, and the
   clone happens as soon as possible after the freeze date; the SHA and commit date
   are recorded in the sample file. Registry packages without a repository URL use the
   **source archive of the latest release** as the unit (`frame_source = registry-tarball`;
   for crates.io this is the `.crate` file), identified by package and version.
4. **Multi-language repositories.** Eligible if in-scope `X` code is at least
   `L_min` lines (section 5, rule E4). Only `X` files are analysed. The `X` share of
   all code is recorded as a covariate. A repository can belong to the frames of two
   languages; it is then an independent unit in each language's sample.
5. **Monorepos and very large repositories.** If in-scope `X` code exceeds
   `L_cap = 500,000` lines, the repository is analysed by **second-stage
   subsampling**: its top-level packages/modules (Cargo workspace members, SwiftPM
   targets, Julia subpackages, CMake targets or top-level source directories for
   C++) are listed, and a seeded simple random sample of them is analysed until
   `L_cap` lines are covered. Second-stage weights (`M_i / m_i` by module count) are
   recorded. Below the cap, everything is analysed.
6. **Workspaces with many packages** below the cap are analysed whole; the workspace
   is one unit.
7. **Language implementations** (`rust-lang/rust`, `swiftlang/swift`,
   `JuliaLang/julia`, LLVM `libc++`, GCC `libstdc++`, MSVC STL) are excluded from
   the probability sample and analysed as **named reference cases**, reported
   separately. They define the protocols and would be extreme, influential
   observations in a small sample.

---

## 3. Frames: a union of sources per language

Each language's frame is the union of several sources. To keep inclusion
probabilities simple, sources are made **disjoint by a priority rule** before drawing:
a unit belongs to the *first* source in the language's priority list in which it
appears, and its membership in the other sources is recorded as covariates
(`in_registry`, `in_hostlist`, `in_applist`). The disjoint source part ("frame
domain") is an explicit stratum (section 4). This avoids multiplicity adjustment and
keeps `pi_i` exactly computable from the frame.

Priority order (all languages): **registry > application sources > host-level
listing**. Rationale: registry metadata is richest, application lists carry the
library/application signal, the host-level listing is the catch-all.

| Source type | Rust | Swift | Julia | C++ |
|---|---|---|---|---|
| Package registry | crates.io dump | Swift Package Index list | General registry | Conan Center, vcpkg (see `frames/cpp.md`) |
| Application sources | see `frames/applications.md` (distribution packages, curated app lists, research-software indexes) | same; open-source iOS/macOS app lists | same; research code | same |
| Host-level listing | see `frames/host-level.md` | same | same | same |

### Coverage bias per source type

- **Package registries** cover reusable, open-source libraries whose authors chose
  to publish. **Missing:** applications and services (rarely published as packages:
  web back ends, iOS apps, games, internal tools), closed source entirely, research
  code (scripts, notebooks, paper artefacts), embedded firmware (vendored, not
  published), code in monorepos that publish nothing, and in C++ almost everything
  (no central registry). **Over-represented:** small utility libraries, name
  squatting and placeholders (crates.io), libraries by authors active in the
  ecosystem's community (more likely expert-written). Registries are where
  ecosystem-idiomatic, "library-grade" code concentrates; a registry-only sample
  would overstate generic, abstraction-heavy code (bias B6).
- **Swift Package Index** is narrower still: only SwiftPM packages that someone
  submitted, so it misses CocoaPods/Carthage-era code and nearly all application
  code (most Swift code is iOS/macOS applications in Xcode projects). It is also a
  **build-filtered frame**: its inclusion rules require Swift 5.0 or later, a valid
  `Package.swift` at the root, a semantic-version tag, and "The packages must all
  compile without errors" (PackageList `README.md`, requirements list, commit
  `54914a26`; **verified**; methods-lessons F4). A Swift sample drawn from SPI alone
  therefore inherits a buildability filter, which is exactly the selection effect
  D5 wants to measure (bias B28). It is complemented, never replaced, by (i) the
  host-level Swift listing (Software Heritage origins / forge listing, not star-gated,
  `frames/host-level.md`), which includes code that does not build, and (ii)
  application sources (open-source iOS/macOS app lists, `frames/applications.md`).
  The build filter is then *measured*: build success rate in the SPI stratum versus
  the host-level stratum, and proxy metrics compared between them. Caveat: SPI's
  "compiles" means compiles at submission on SPI's builders; packages that later
  broke stay listed, so the filter is partial (an assumption to check in the pilot,
  **unverified**).
- **No source may be star-gated** (methods-lessons F2, F3), with one recorded
  exception for the pilot (ruling R2, section 12: the host-level snapshot appears to
  require at least one star): GHS and SEART-style
  services index only repositories with at least 10 stars and are not used as
  frames; the registry frames here contain every registered package regardless of
  stars, and the long-tail stratum `T4` is drawn from them and from the host-level
  listing, never from a star-filtered index.
- **Julia General** covers registered packages; much Julia code is unregistered
  research code, scripts and notebooks.
- **Application sources** (distribution packages, curated lists) are biased toward
  successful, packaged, popular end-user tools and toward Linux.
- **Host-level listings** reach unpublished code but include massive amounts of
  coursework, forks, abandoned experiments and mirrors; the eligibility rules exist
  mostly for this source. Without the GitHub API the listing depends on secondary
  indexes (Software Heritage, ecosyste.ms), whose own crawl coverage is a bias.
- All sources: **GitHub-centric** (bias B10), **public only** (B1),
  **currently existing only** (B3).

---

## 4. Stratification variables and covariates

Variables used **for selection** (strata) must be known for every frame unit *before*
drawing; the others are recorded covariates measured after drawing. Strata must
never be derived from the outcome (protocol usage), to avoid selection on the
dependent variable.

| Variable | Role in pilot | Role in main study |
|---|---|---|
| Frame domain (registry / application / host-level) | explicit stratum | explicit stratum |
| Popularity tier (4 levels, incl. long tail) | explicit stratum | explicit stratum (+ take-all) |
| Provisional domain label | implicit stratum (sort order) | explicit if pilot shows labels are reliable (kappa >= 0.6 against human labels), else implicit |
| Size class | implicit stratum where a pre-clone proxy exists (Rust); else covariate | same |
| Age / language-version era | covariate (pilot); | implicit stratum if pilot shows it predicts the outcome |
| Library vs application | coincides largely with frame domain; final label is a covariate | same |
| Organisation type | covariate | covariate (possibly post-stratification) |
| Expert-involvement flag | covariate | covariate |
| Industry of owning organisation | covariate (company-owned only) | covariate |

**Implicit stratification**: within each explicit stratum, frame units are sorted by
(provisional domain, size proxy, PRN) and a systematic sample is taken with a seeded
random start. Inclusion probability is still exactly `n_h / N_h`; balance on domain
and size is improved without creating cells of 0 or 1 units. For the pilot draw
(small `n`), the PRN-order rule of section 6.2 is used instead and domain balance is
checked afterwards.

### 4.1 Domain taxonomy (fixed, 11 + unclassified, all languages)

| Code | Domain | Includes | Typical signals |
|---|---|---|---|
| `core` | General-purpose libraries | data structures, algorithms, collections, iterators, text/strings, error handling, concurrency primitives, language-extension utilities, date/time | categories `data-structures`, `algorithms`, `rust-patterns`, `text-processing`, `concurrency`, `no-std` (alone) |
| `systems` | Systems, embedded, hardware | OS, kernels, drivers, embedded/firmware, memory allocators, FFI bindings to system libraries, virtualisation | `embedded`, `hardware-support`, `os`, `no-std::no-alloc`, `-sys` crates, `external-ffi-bindings` |
| `net` | Networking, web, distributed | HTTP, web frameworks, network protocols, RPC, async I/O runtimes, cloud and service clients, distributed systems | `web-programming`, `network-programming`, `asynchronous`, `api-bindings` (web APIs), `email` |
| `data` | Data storage and formats | databases, storage engines, serialisation, file formats, compression, encoding, parsers for data formats | `database`, `database-implementations`, `encoding`, `parser-implementations`, `compression`, `filesystem` |
| `science` | Scientific and numerical computing | linear algebra, numerics, simulation, HPC, physics/chemistry/biology/geo, optimisation, differential equations | `science`, `mathematics`, `simulation`; most of Julia |
| `ml` | Machine learning and data analysis | ML frameworks and models, statistics, data frames, analytics, NLP | `science::ml`, `machine-learning`, dataframes, statistics |
| `devtools` | Developer and language tooling | compilers, interpreters, language parsers, build and package tools, linters, formatters, testing, benchmarking, macros/code generation, debugging, CLI frameworks | `development-tools*`, `compilers`, `parsing`, `command-line-interface`, `config`, `template-engine` |
| `media` | Graphics, UI, games, multimedia | GUI toolkits, iOS UI components, rendering, games and game engines, audio/video, image processing, visualisation/plotting | `gui`, `graphics`, `game-development`, `game-engines`, `multimedia*`, `rendering*`, `visualization` |
| `security` | Security and cryptography | cryptographic primitives, TLS, authentication, security tooling | `cryptography`, `authentication` |
| `fin` | Finance and blockchain | cryptocurrency, blockchain, smart contracts, trading, payments, accounting | `cryptography::cryptocurrencies`, `finance` |
| `vertical` | Industry-specific applications | health, commerce, education, automotive, robotics, aerospace, logistics, productivity and other end-user application domains | `aerospace`, `automotive`(none), `science::robotics`, `science::bioinformatics` (no: `science`), end-user apps |
| `unknown` | Unclassified | no usable signal | — |

Rules for ambiguous cases (part of the codebook): a crypto library used by a
blockchain project is `security`, a blockchain node is `fin`; a parser for a
programming language is `devtools`, a parser for a data format is `data`; a plotting
library is `media`; a robotics control stack is `vertical`; an async runtime is
`net`; a generic numerical array library is `science`.

**Domain is a technical domain, not an industry.** Industry is recorded separately
for company-owned repositories as a coarse sector (software/internet, finance,
telecom, automotive/aerospace, health/biotech, games/media, hardware/semiconductors,
consulting, other), from the owning organisation's public description, by the same
two-labeller procedure. Slicing "by industry" in the owner's sense must use this
covariate, and its coverage (company-owned repositories only) must be stated.

**Labelling procedure.**
1. *Provisional label (whole frame, mechanical)*: a versioned rule table
   (`scripts/domain_rules.py`) maps registry categories, keywords, topics and
   description words to a domain, first match wins in a fixed precedence (`fin`,
   `security`, `ml`, `science`, `media`, `systems`, `data`, `net`, `devtools`,
   `vertical`, `core`). The rule id that fired is stored. These labels are used only
   for (implicit) stratification; weights stay valid regardless of label accuracy
   because selection depends only on the stored label.
2. *Final label (sampled units only)*: two labellers independently assign one
   primary and optionally one secondary domain from the README, description and
   top-level source layout, following the codebook rules above; disagreements are
   adjudicated by a third person; Cohen's kappa is reported. Analysis uses final
   labels. The confusion matrix provisional-vs-final is a pilot output.

### 4.2 Library versus application

- **Definition.** *Library*: the primary artefact is meant to be depended on by other
  code. *Application*: the primary artefact is an executable, service, app or
  script collection meant to be run. *Mixed*: both, substantively (e.g. a CLI tool
  that also publishes its core as a library). *Research/analysis code* is a fourth
  value (scripts, notebooks, paper artefacts).
- **Measurement.** Pre-clone: frame domain (registry implies library-leaning);
  Rust: `bin_names` of the latest version non-empty and `D_i = 0` suggests
  application; Swift: executable products (not available in the list; from
  `Package.swift` after clone); Julia: registered packages are libraries by
  construction (apps are rare). Post-clone: manifest targets (Cargo `[lib]`/`[[bin]]`,
  SwiftPM product types or `.xcodeproj` app targets, Julia `Project.toml` with or
  without a module, CMake `add_library`/`add_executable`), then the labeller's final
  call.

### 4.3 Size

- `L_i` = non-blank, non-comment lines of `X` source, excluding tests, examples,
  benchmarks, vendored and generated files (definitions in `spec/` codebook), counted
  by one pinned counting tool at the pinned commit. Test code is counted separately
  (`L_test_i`) and analysed as a separate scope (bias B13).
- Classes: `S` < 2,000; `M` 2,000 to 20,000; `L` 20,000 to 200,000; `XL` > 200,000.
- Pre-clone proxy: Rust: compressed `.crate` size of the latest version (dump
  `versions.crate_size`); others: none reliable (the GitHub repository size includes
  history and assets), so size is a covariate there.

### 4.4 Age and language-version era

- *Age*: first registry release date (Rust: dump `versions.created_at`; Julia:
  first commit adding the package's `Versions.toml` in the General history, left-censored
  at 2018-02-21 when General was populated; Swift: ecosyste.ms first release, 90%
  complete. ecosyste.ms dates for Julia are unreliable and not used, see
  `frames/julia.md`) or, without a registry, the first commit date
  (needs history; a shallow clone gives only the pinned commit's date, so first
  commit comes from Software Heritage visit data or a `--filter=blob:none` clone).
- *Activity*: date of the pinned commit; last release date.
- *Language-version era*, recorded from manifests at the pinned commit:
  Rust `edition` (2015/2018/2021/2024) and `rust-version` (MSRV);
  Swift `swift-tools-version` in `Package.swift` (eras: <5.0, 5.0-5.4, 5.5-5.8
  (concurrency), 5.9-5.10 (macros), 6.x);
  Julia lower bound of the `julia` compat entry (eras: 0.x, 1.0-1.5, 1.6-1.9 (LTS 1.6),
  1.10+);
  C++ `CMAKE_CXX_STANDARD` / `-std=` / `cxx_std_NN` (98/03, 11, 14, 17, 20, 23).
  Where the registry already records it (crates.io `versions.edition`,
  `versions.rust_version`; Julia `Compat.toml`), it is available pre-clone.

### 4.5 Organisation type

Values: `company`, `foundation-or-community-org` (non-profit, open-source
foundations, language organisations, volunteer GitHub organisations), `academic`
(university, research institute, government lab), `government`, `individual`.
Measurement: owner is a user account or an organisation (packages.ecosyste.ms
`repo_metadata.owner` / repos.ecosyste.ms owner record; without either, the URL alone
cannot tell); organisation accounts are then classified by two labellers from the
organisation's name, website and description, with lists of known foundations and
academic domains (`.edu`, `.ac.*`) as aids. Covariate only.

### 4.6 Popularity tier

- Popularity score `P_i` per language, the best available usage measure:
  Rust: crates.io downloads in the last 90 days (tie-break: all-time downloads);
  Julia: distinct non-CI client addresses in the package-server statistics
  (tie-break: stars); Swift: number of dependent repositories on
  packages.ecosyste.ms (no download counts exist; tie-break: stars). The measure is
  recorded per language in `frames/<lang>.md`.
- Units are ranked lexicographically by (primary, tie-break), descending. Tiers by
  rank percentile **within the frame domain**: `T1 head` top 1%; `T2` 1% to 10%;
  `T3` 10% to 50%; `T4 long tail` bottom 50%. Exact ties take the best rank of
  their group.
- Stars enter only as a tie-breaker, i.e. as a stratification variable among units
  with equal usage, never as a gate (methods-lessons F2). This matters for Swift,
  where 83% of SPI packages have zero recorded dependent repositories, so the
  T3/T4 boundary there is set by stars. **Deliberate deviation to note**: F2 allows
  stars "as a stratification variable at most"; this is that case, and the
  alternative (one undivided zero-usage stratum holding 83% of the frame) would
  leave the T3/T4 contrast undefined for Swift.
- The long tail is an explicit stratum so that never-depended-on, rarely downloaded
  code is guaranteed in the sample.

---

## 5. Eligibility rules (fixed in advance)

Each rule has an id; every excluded or ineligible unit is recorded with the id. "Pre"
rules are applied mechanically to the frame from metadata; "post" rules are applied
to sampled units after cloning and lead to replacement (section 6.4).

| Id | Rule | When | Mechanical test | Reasoning |
|---|---|---|---|---|
| E1 | Exclude forks | pre (host frames), post (all) | ecosyste.ms `fork` flag; registry-declared repositories are kept even if forks, flag recorded | forks duplicate upstream code; a registry-published fork is a distinct published artefact |
| E2 | Merge mirrors and renamed repos | pre + post | canonical URL equality; redirect target at clone; known mirror hosts map to upstream | one unit per code base |
| E3 | Remove near-duplicate repositories | post | Jaccard similarity of the sets of normalised-content hashes of `X` files >= 0.8 with a unit earlier in draw order (or with a reference case) | whole-repository copies, templates and re-uploads would double-count (see 5.1 for file level) |
| E4 | Minimum size | post (pre proxy for Rust: `crate_size` < 1 KB excluded as placeholder) | `L_i >= L_min = 300` | below this there are almost no traversal sites; removes placeholders and name squatting |
| E5 | Minimum relevance in time | pre where dated, else post | last release or pinned-commit date on or after the language's stability date: Rust 2015-05-15 (1.0), Swift 2016-09-13 (Swift 3), Julia 2018-08-08 (1.0), C++ 2011-09-01 (C++11 published) | pre-stability code uses obsolete protocol designs; old but still-used code stays (no "recently active" rule, which would bias toward new code) |
| E6 | Exclude tutorials, coursework, exercise solutions, book companion code | pre, all frame domains, **on names only** (v4, D-008: repository name, i.e. the last path segment of the canonical URL, and registry package names; not owner names, not descriptions; `common.py:e6_names`, pattern E6-v2) + post (labeller confirms) | E6-v2 pattern: v1 list plus the C++ additions with word boundaries; `solutions` only after an exercise word or as `solutions to`. Applied to descriptions it removed real libraries (description "Efficient Learning of ..."), hence names only | not production code; counted |
| E7 | Generated or vendored code | post, file level | codebook detector (generated headers, `linguist-generated`, `vendor/`, `third_party/`, `*.pb.*`, bindgen output); if the rest is `< L_min`, ineligible | protocol usage of generators is not human usage |
| E8 | Archived repositories are **kept** | — | flag recorded | archived code is still depended on; excluding it adds temporal bias |
| E9 | Yanked / withdrawn packages | pre | all versions yanked (Rust); registry-deleted | not available for use |
| E10 | Unreachable | post | clone fails twice, 24 h apart, with 404/403/auth | dead links are out of the population (recorded; survivorship bias B3) |
| E11 | Language implementations | pre | fixed list (section 2.7) | named reference cases |
| E12 | Non-`X` repository | pre (only for units *positively* classified as another language, R4) + post | pre: a declared language (registry membership, catalogue language field) or, failing that, the GitHub label says another language; units of unknown language stay in the frame in their own stratum and are screened after drawing; post: `X` code below `L_min` | registry metadata and GitHub labels can be wrong; unknown-language units must not vanish silently |

Language is attributed **per file**, never from the repository's language label
(methods-lessons F11). v4 (D-023): the frozen extension table (including the rule for
C/C++ `.h` headers), a file-size cap (files above 1 MB are not analysed and hold no regions; an
earlier draft said 3 MB, corrected at the freeze, `main-study/preregistration.md` 0.5), per-unit time limits and manifest search below the
repository root are part of the frozen phase-1 procedure, documented with each
language's `build-env.md`.

### 5.1 Deduplication and vendored code (three levels; methods-lessons F9)

Duplicates and vendored copies can dominate per-line weights (one vendored LLVM can
outweigh a whole stratum), so the rule is stated in advance and results are
**reported with and without** duplicates.

1. **Project families (history level).** Forks (E1) and mirrors/renames (E2).
   Registry-declared forks stay as units but carry `fork = true`.
2. **Whole-repository copies.** E3 (>= 0.8 Jaccard on normalised file hashes) against
   every unit earlier in draw order and against the reference cases.
3. **File level, including vendored third-party code.** Every in-scope file gets a
   normalised-content hash (comments and whitespace stripped). A file is
   *vendored* if it lies under a vendoring path (`vendor/`, `third_party/`,
   `3rdparty/`, `external/`, `deps/`, `extern/`, git submodules, Swift
   `Pods/` and `Carthage/Checkouts/`, Julia `deps/` build trees) or its hash also
   occurs in an upstream project known to the frame (any registry package's source
   archive, or a reference case). A file is a *cross-sample duplicate* if its hash
   occurs in more than one sampled repository; it is kept in the earliest unit by
   draw order (or in its identified upstream) and flagged elsewhere.
   - **Primary analysis**: vendored files excluded; cross-sample duplicates counted
     once. `L_i` and site counts use this deduplicated scope.
   - **Sensitivity analysis**: everything included (`L_i^raw`, raw site counts).
   Both versions of all three weightings are reported; their difference is itself
   a reported quantity, per language and per weighting.
   The share of vendored and duplicated lines per repository is recorded as a
   covariate.

An "is this software?" screen (methods-lessons F7) is implemented as E4 + E6 + E12 and
the labeller's confirmation; in registry frames it rarely fires, in the host-level
frame it is the main filter. Its error is estimated from the pilot by having the
labellers judge every processed unit, ineligible ones included (confusion between
mechanical and labeller decision, reported per frame domain).

---

## 6. Selection procedure

### 6.1 Frame preparation (mechanical, scripted)
1. Snapshot every source; record date, URL and content hash of each input.
2. Canonicalise URLs, aggregate packages into repository units (section 2.2).
3. Apply pre-rules (E1, E2, E5, E6, E9, E11); count exclusions per rule.
4. Assign frame domain, popularity tier, provisional domain, size proxy.
5. Write the frame as a CSV under `/home/user/research-work/sampling/frames/`
   with its SHA-256 recorded in `frames/<lang>.md`.

### 6.2 Seeded random order (permanent random numbers)
Each unit gets a permanent random number
`u_i = int(sha256(f"{seed}|{language}|{canonical_url}"))/2**256`.
Within each stratum, units are ordered by `u_i`. Taking the first `n_h` units in
this order is a simple random sample without replacement of size `n_h` from
stratum `h`, so `pi_i = n_h / N_h`. Hash-based PRNs make the draw reproducible from
the frame alone, independent of row order, and stable when the frame is refreshed
(a unit keeps its number), which allows coordination between pilot and main sample.
Seeds: pilot `D3-pilot-2026-12-06`; main study `MAIN-2026-12-06` (v4; the
coordinator's instruction, which differs from the pattern `D3-main-<freeze date>` in
`main-study/sampling-plan.md` §9; see `main-study/sample/README.md`). All salted
stages use `common.prn(seed, language, key, salt)` =
`sha256(f"{seed}|{salt}|{language}|{key}")`.

### 6.3 Allocation
- **Pilot**: equal allocation across popularity tiers within the registry frame
  domain (10 per tier for 40 units), because the pilot's job is to estimate
  within-stratum variances in every tier, including the head. Domain balance is
  checked, not forced. The provisional draws in `pilot-sample/{rust,swift,julia}.csv`
  are the **registry component** only (40 per language, `draw_sample.py draw ...
  --check`, seed `D3-pilot-2026-12-06`). PLAN.md's 30-40 repositories per language in
  total must also cover the host-level and application frame domains; because the
  draw is PRN-ordered, taking the first `k` rows per tier of these files is still a
  valid stratified random sample, so the coordinator can shrink the registry share
  (for example to 6 per tier, 24 units) without redrawing.
- **Main study** (v4; `main-study/sampling-plan.md` §4 governs, decision D-025):
  (a) **take-all stratum**: registry units ranked by owner-filtered `D_i` (1.3), ties
  by PRN; `K` = the smallest number holding 50% of total `D`, capped at 15% of the
  language's labelled sample: C++ 33 (to be recomputed on repository units), Rust 28,
  Swift 31, Julia 25. Take-all units leave their tier strata; `pi_i = 1`; they are not
  walked (an ineligible take-all unit is recorded and not replaced). The take-all
  stratum is formed on the whole eligible frame: a unit the pilot processed that falls
  in it stays as a certainty unit, flagged `pilot_overlap = 1` (coordinator ruling;
  leaving it out would put a hole in the per-dependents estimand; its main-study labels
  come from freshly sampled regions; a sensitivity analysis drops flagged units).
  (b) **power allocation** over the remaining strata, `n_h` proportional to
  `N_h^0.75` (q = 0.75, not the v1 provisional q = 0.5, and not the 50/25/25 split over
  frame domains, which would triple the C++ and Swift variance of the per-repository
  estimand), at least 5 per stratum, `n_h <= N_h`; strata smaller than their
  allocation are taken whole. The allocation table per stratum and language is the
  plan's §4.1 table (labelled eligible repositories): R T1-T4 Rust 5/14/42/50, Swift
  5/5/13/15, Julia 5/9/29/34, C++ 5/5/5/5; D (C++) arduino 8, ros2 5, spack 5; A 5 per
  tier; H C++ 5/17/56/58, Rust 5/5/15/12, Swift 5/16/52/52, Julia 5/5/17/14; totals
  C++ 227, Rust 196, Swift 214, Julia 163. **D-027**: the primary population of every
  language is R, D, A and the 2022 host-level snapshot H1; the whole H allocation goes to
  H1. C++ H2 (repositories created 2022-07 to 2025-09, about 3.1 million estimated eligible
  against 18 sampled) is a **supplementary** stratum (`supplementary = 1`): walked and
  labelled, reported on its own and in a sensitivity analysis, never in the primary
  estimates; Rust, Swift and Julia have no H2 (yields 2, 3 and 0 eligible per 1,000
  creation events). Repositories created after mid-2022 outside registries, catalogues and
  application sources are therefore outside the primary population (B33-B35).
  (c) Within a stratum the order is the PRN order (simple random sampling). The plan's
  "systematic draw over the implicit sort" (provisional domain, first-release year) is
  **not** used: replacing an ineligible unit by "the next unit" breaks a systematic
  interval, and the coordinator asked for PRN-ordered lists with reserves (ruling
  accepted). **The implicit stratification by provisional domain (and by first-release
  year for Rust) of section 4 is therefore not applied in the main study**; domain
  balance is checked after the draw and reported in `main-study/sample/README.md`.

### 6.4 Walking the order: replacements and ineligibles
For each stratum, units are processed in PRN order. Each processed unit receives one
outcome code, recorded in the sample file and never deleted:

| Code | Meaning | Counts toward `n_h`? | Replaced? |
|---|---|---|---|
| `OK` | eligible, cloned, analysed | yes | no |
| `INEL-Ek` | ineligible under rule Ek | no | yes, next in order |
| `NR-clone` | eligible but clone failed (size limit, LFS, timeout) | no | yes, next in order |
| `BUILD-FAIL` | phase-2 build failed | yes (it is an outcome) | **no** |
| `PILOT` | unit was in the pilot (main study only) | no | yes |

The sample files list, per stratum, the units in PRN order up to rank
`4 n_h` (the `n_h` planned units plus a reserve of `3 n_h`, or the whole stratum if
smaller), so the walk needs no new draw. The take-all stratum is not walked.

Because ineligible units are replaced by the next unit in random order, the
eligible sample is a simple random sample of the eligible units in the stratum and
`pi_i = n_h / N_h^elig`, with `N_h^elig = N_h * (eligible processed / processed)`
estimated from the walk (its variance is propagated). Non-response (`NR-clone`) is
treated by a within-stratum weighting-class adjustment and reported per stratum; it
is assumed missing at random within stratum, an assumption checked by comparing
frame metadata of responders and non-responders.

### 6.5 What every sample row must carry (common schema, ruling R6)
All four `pilot-sample/*.csv` files use these core columns, in this order and with
these meanings; language-specific extras follow, prefixed `x_`:

| Column | Meaning |
|---|---|
| `provisional` | `yes` until the main-study draw |
| `language` | `cpp`, `rust`, `swift` or `julia` (the same id as in the PRN key) |
| `frame_domain` | `R` general registry, `D` domain catalogue, `A` application source, `H` host-level, `U` language-unknown check stratum |
| `frame_source` | the source that owns the unit under the priority rule |
| `all_sources` | every source listing the unit, `,`-separated |
| `unit_key` | canonical URL (`common.py:canonical_url`) or `crate:<name>` style key for tarball units |
| `repository_url` | canonical URL, empty for tarball units |
| `package_names` | registry package names, `;`-separated |
| `stratum` | explicit stratum, `frame_domain|value` (for example `R|T2`, `D|spack`) |
| `tier` | popularity tier T1-T4 (also recorded where it is not the stratum) |
| `popularity_measure`, `popularity_value` | measure used for the tier and its value |
| `domain_prov` | provisional domain (rules-v1) |
| `era` | language-version era where known pre-clone |
| `lib_app_hint` | pre-clone library/application hint |
| `N_h`, `n_h` | eligible frame units and sample size in the stratum |
| `pi_i`, `w_i` | inclusion probability and weight (empty for non-selected rows) |
| `prn` | permanent random number, 12 decimals |
| `seed` | seed string |
| `stratum_rank` | rank of the unit in PRN order within the stratum |
| `draw_order` | processing order across the whole file |
| `outcome` | `SELECTED`, `INEL-Ek`, `NR-clone`, ... (6.4) |
| `head_sha` | full commit SHA of HEAD at the URL check (provisional pin) |
| `url_check` | raw result of the URL check |
| `frame_file_sha256` | hash of the frame file drawn from |

The pinned SHA and commit date at clone time are added when the unit is cloned.

Main-study sample files (v4) use the same core columns with `provisional = no`,
`outcome = PENDING` until the walk, `n_h` = planned size, `pi_i` and `w_i` empty until
the walk (take-all: 1), and these extras after the core: `takeall` (0/1),
`pilot_overlap` (0/1, take-all units the pilot processed), `supplementary` (0/1, C++ H2,
D-027),
`full_arm_provisional` (1 if the row's rank is a full-arm slot, see 7.1),
`D_i`, `check_rank_limit` (URL checked up to this rank), then `x_` columns
(`x_tarball_pin` = `name@version sha256=<.crate hash>` for registry-tarball units).

---

## 7. Phases, labelling design and the full-level arm (v4)

v4 follows decisions D-018 to D-024 and `main-study/sampling-plan.md` §5, §7, §8. **The
headline estimates come from labels** (D-018); analyzer output is used only to
stratify regions and as an auxiliary in a model-assisted estimator. The v3 site
samples A and B are replaced by the region design below (D-019).

### 7.1 Repository phases

- **Phase 1 (every sampled repository)**: clone at the pin, per-file language
  attribution with the frozen extension table, a file-size cap, per-unit time limits,
  manifest search below the repository root (D-023), deduplication (5.1), size count,
  the frozen syntax-level proxy (needed for the region frame), and eligibility.
- **Swift build platform** (D-009, replacing ruling R3's rule): a Swift unit is built
  on macOS (this repository's CI runner, macOS 26.7, Swift 6.3.3, Xcode 26.6) whenever
  an Apple-only framework import (UIKit, AppKit, SwiftUI, Combine, and the other
  frameworks in the frozen list) is found in its in-scope sources, **whether or not it
  has a `Package.swift`**. Conditional compilation is honoured: an import inside a
  `#if canImport(X)`, `#if os(...)` or `#if targetEnvironment(...)` branch whose
  condition is false on Linux does not count, so a package that guards its UIKit
  import builds on Linux. Otherwise Linux. The platform used is a covariate. The
  manifest-based v3 rule sent 14 of 28 Apple-dependent pilot units to Linux, where
  they cannot build (`pilot/README.md`).
- **Full-level comparison arm** (D-022): in every stratum a random half of the
  labelled repositories (`ceil(n_h/2)`) runs the full level under the frozen generic
  build procedure; build failures are outcomes, never replaced; no headline estimate
  uses it. Because the labelled units of a stratum are known only after the walk, the
  half is drawn now as **slots**: among slot numbers `1..n_h` the `ceil(n_h/2)` with the
  smallest `prn(seed, language, f"{stratum}|slot{s}", salt="full")`; the unit that
  fills slot `s` (the `s`-th eligible, cloned unit in walk order) is in the arm. For the
  take-all stratum (fixed membership) the `ceil(K/2)` units with the smallest
  `prn(seed, language, url, salt="full")`. Inclusion probability
  `pi_i * ceil(n_h/2) / n_h`. Slot selection is independent of the units, so the arm
  is a simple random sample of half of the labelled units; it differs from the plan's
  unit-keyed PRN only in being fixable before any clone, as the coordinator required.
- **Comparisons** by build status (of the arm) use labels, which exist for every
  repository.

### 7.2 Regions: the labelled units (D-019, sampling plan §5)

- **Region frame** (`main-study/region-frame.md`): outermost function regions
  (functions over 200 code lines split into parts) and 50-code-line blocks of the
  remaining top-level code, built on the frozen proxy before any region is drawn.
- **Proxy strata** per repository: R (a predicted traversal site of class multipass or
  bidirectional), T (otherwise a predicted traversal site), Q = A u N (predicted access
  sites only, or none).
- **Three regions per repository**, one simple random draw per stratum by smallest
  `prn(seed, language, f"{url}|{region_id}", salt="region")`; if R is empty its slot
  goes to T (then Q); if T is empty, to Q (then R); a repository with fewer than three
  regions is labelled whole. `pi_r|i = m_g / M_g` (`m_g` = 1, or 2 where a slot moved);
  every site in a sampled region is labelled; `pi_j = pi_i pi_r|i`.
- Totals: C++ 681, Rust 588, Swift 642, Julia 489 regions (2,400).

### 7.3 Labelling (D-024)

- **Single labelling, with a double-labelled quarter**: every region is labelled once;
  in each language the 25% of regions with the smallest
  `prn(seed, language, f"{url}|{region_id}", salt="double")` are labelled by a second,
  independent labeller and adjudicated; adjudicated labels replace the single label;
  the pairs feed the label-error sensitivity analysis. 3,000 tasks in all.
- Labellers see no strata or proxy output; batches are a seeded shuffle; isolated
  directories and the independence audit (D-016) per batch. Agreement statistics as in
  methods-lessons S9. Labellers are automated agents; a human check of a sample is
  still owed (D-002).
- **Estimation**: per-repository, per-line and per-dependents estimators of
  `main-study/sampling-plan.md` §9 (ratio estimators over `phat_i = Yhat_i/Nhat_i` with
  region expansion), model-assisted variant with the region proxy counts as
  auxiliaries; undetermined candidates excluded and, as a bound, included (D-021);
  repository-level linearisation with Rao-Wu bootstrap as a check.

---

## 8. Bias register

Direction is the probable effect on the headline outcomes: share of sites using
higher capability levels (random access, bidirectional), share of library/pipeline
style versus hand-written loops, and the provided-versus-needed gap. "Up" means the
sample probably shows more advanced/generic protocol use than the target population.

| # | Bias | Probable direction | Mitigation / measurement |
|---|---|---|---|
| B1 | **Public-only coverage** (closed industrial code missing) | up: open source over-represents libraries and enthusiasts; industrial code is likelier conservative | cannot be fixed; state limit; compare company-owned public repos with others as a weak proxy; industry covariate |
| B2 | **Registry coverage**: libraries over applications | up (library code is more generic) | application and host-level frame domains; lib/app covariate; report by lib/app |
| B3 | **Survivorship**: only code still online on the freeze date | up or unknown (abandoned code removed) | E8 keeps archived; record dead-link rate per stratum (E10); Software Heritage archive could recover deleted repos as a sensitivity check |
| B4 | **Popularity**: selecting by stars/downloads favours polished, expert code | up | explicit long-tail stratum, tiers as strata with weights; never sample by stars alone |
| B5 | **Buildability**: full analysis only on code that builds | probably up (well-maintained code builds) | build attempt on every unit, failure recorded as outcome; labels drawn from all repositories regardless of build status (7.2); estimates reported by build status |
| B6 | **Expert-author skew**: registry and popular code written by protocol experts | up | expert-involvement covariate; report with and without flagged repos; long tail |
| B7 | **Corporate open-source skew**: companies open-source infrastructure, not product code | domain-dependent | org-type and industry covariates; report by org type |
| B8 | **Multiplicity**: many packages per repository, same repo in many sources | up for workspace-heavy expert projects | aggregation to repository unit; disjoint frame domains |
| B9 | **Duplication**: forks, vendored copies, templates | toward whatever is copied | E1-E3, E7 |
| B10 | **Platform**: GitHub-centric frames; Linux-only builds | GitHub: unknown; Linux builds bias Swift against Apple-only apps (down for UI-heavy code) | record host; Swift Apple-only projects via macOS CI; platform-specificity covariate |
| B11 | **Temporal**: snapshot at one date; old code underweighted by activity rules | language-specific | no recency rule (E5 uses only stability dates); era covariate; report by era |
| B12 | **Language-version**: newer protocol features only in newer code | up in active repos | era recorded pre-clone where possible; stratify implicitly on era in main study if predictive |
| B13 | **Test code**: tests use collections differently (literals, small loops) | either | test code a separate scope, reported separately and in combination |
| B14 | **Generated code**: bindings, protobufs, macros' output | depends on generator | E7 file-level exclusion; macro expansion counted separately in the full analyzer |
| B15 | **Domain composition of registries** (e.g. crates.io's crypto/blockchain share, Julia's science share) | domain-specific | domain labels; report by domain; post-stratify to a common domain mix for cross-language comparison as a sensitivity analysis |
| B16 | **Cross-language comparability**: the four frames reach different strata of their ecosystems (C++ has no registry; Swift index is small; Julia is mostly science) | confounds language with domain and author type | compare within domain and lib/app strata; same eligibility rules and size floors |
| B17 | **Placeholder / name squatting packages** (crates.io) | dilutes per-repository estimates toward zero sites | E4, E9, pre-clone size proxy |
| B18 | **Label error** in provisional domain/size/era | affects efficiency only, not validity of weights | provisional-vs-final confusion matrix |
| B19 | **Non-response** (clone failures, huge repositories) | up if large monorepos fail | `NR` codes, weighting-class adjustment, second-stage subsampling for large repos |
| B20 | **Second-stage subsampling** inside huge repositories | small; variance | recorded second-stage weights |
| B21 | **Analyzer coverage differs by language/idiom** (macros in Rust, Julia dynamic dispatch) | site detection, not sampling; interacts with B5 | validation (D5): precision/recall per stratum, differential-error tests |
| B22 | **Ecosystem tooling defaults** (registry admission rules, CI-based indexing) | up (maintained, conventional layout) | recorded per frame |
| B23 | **Researcher degrees of freedom** in strata and rules | any | this document frozen before the main draw; deviations logged |
| B24 | **Download inflation** by CI and bots | affects tiering only | downloads only for tiering and a sensitivity weighting; `D_i` is the standard |
| B25 | **Record-linkage error** in the expert flag | attenuates covariate effects (false negatives) or creates spurious ones (false positives) | precision measured by hand verification; report flag effects with error bounds |
| B26 | **Selection on outcome** (strata related to protocol usage) | any | strata limited to metadata unrelated to code content |
| B27 | **Prolific-owner clustering**: a few owners publish hundreds of small or generated packages (SPI: one Google organisation 238 generated API clients, one individual 158 packages; crates.io: single SDK repositories with 400-700 crates are aggregated to one unit, but many separate repos per owner are not) | toward the style of those owners | owner recorded for every unit; owner concentration and an owner-clustered design effect reported; no per-owner cap in selection (it would make `pi_i` depend on the draw) |
| B28 | **Build-filtered frame** (SPI admits only packages that compiled at submission; methods-lessons F4) | probably up (well-maintained, conventional code) and hides the build-failure share | host-level Swift stratum as a complement; build rate and proxy metrics compared between SPI and host-level strata |
| B29 | **Star gating** in third-party indexes (GHS, SEART: >= 10 stars; methods-lessons F2, F3) | up (popular, engineered) | not used as frames; long tail from ungated registries and Software Heritage |
| B30 | **Recent publishing surge** (crates.io: about 35% of eligible units first published in 2026; Swift and Julia smaller) | toward whatever the newcomers write; possibly machine-generated code | first-release year recorded; per-repository estimates reported by first-release year; consider it as an implicit stratum in the main study |
| B31 | **Vendored and cross-sample duplicate files** dominating per-LOC weights (methods-lessons F9, risk 4) | toward the vendored libraries' style | rule 5.1; report with and without |
| B32 | **Label sample covers only proxy-detected sites** | overstates precision, hides misses | Sample B (random regions) for recall |
| B33 | **Host-level snapshot age**: the ClickHouse GitHub `repos` table ends 2022-07 | toward older code and older language versions in `H`; nothing created after mid-2022 | creation-event stratum `H2` for 2022-07..2025-09 (R2); registry/application domains for later code; era covariate |
| B34 | **Host-level star gate**: the snapshot appears to contain only repositories with at least one star (inferred, host-level.md 2.1) | up (excludes the never-starred majority, about 80-90% of created repositories) | `H2` creation-event stratum is not star-gated; report `H` and `H2` separately; share of never-starred units passing E4/E6 reported |
| B35 | **GH Archive lost repository-creation events after 2025-09** (host-level.md 2.2); since D-027 also: post-2022 non-registry repositories are outside the primary population in every language | repositories created after mid-2022 outside `R`, `D`, `A` unreachable in the primary estimates; toward older code | stated as a population limit; C++ H2 supplementary stratum measures the difference for C++ only |
| B36 | **Owner-filtered dependents** | lowers `D_i` for organisations that build on their own libraries | count with same-owner dependents kept as covariate; `theta_D` reported with both |
| B38 | **Swift dependents not owner-filtered** (accepted limit): ecosyste.ms gives dependent counts, not lists, so same-owner reuse is included in Swift `D_i`, unlike Rust, Julia and C++ | inflates `D_i` for prolific Swift owners (e.g. organisations whose packages depend on each other); affects the Swift take-all membership and `theta_D` | stated with every Swift per-dependents result; cross-language `theta_D` comparisons flagged |
| B37 | **Pre-draw language screen** drops repos labelled with another language that still contain substantial `X` code (C-primary repos with C++ parts) and, if applied to unknowns, everything off GitHub or after 2022 | down for mixed/systems code | only positive other-language classifications are excluded pre-draw; unknown-language units form stratum `U` (R5); a check sample of other-language-labelled units measures the loss |

---

## 9. Covariate plan

| Covariate | Source (pre-clone) | Source (post-clone) | Notes |
|---|---|---|---|
| frame domain, source memberships | frame | — | |
| popularity: downloads, `D_i`, stars | registry dump; ecosyste.ms (`downloads`, `dependent_packages_count`, `repo_metadata.stargazers_count`) | — | GitHub API unavailable |
| domain (provisional / final) | rule table | labellers | |
| library/application | registry hints | manifests + labellers | |
| size `L_i`, `L_test_i`, file counts | Rust `crate_size` proxy | counter | |
| first release, last release | registry dates (Rust), ecosyste.ms (Swift, Julia) | pinned-commit date | |
| first commit, history length | Software Heritage visits / partial clone | | |
| language version era | Rust dump, Julia `Compat.toml` | manifests | |
| contributor count, commit count | ecosyste.ms `repo_metadata` if present | partial clone `git shortlog` (blob-less) | |
| organisation type | ecosyste.ms owner record | labellers | |
| industry (company-owned) | — | labellers | |
| build system | — | manifests (Cargo, SwiftPM/Xcode, Pkg, CMake/Meson/Bazel/Make) | |
| key dependencies (itertools, rayon, swift-algorithms, swift-collections, Transducers.jl, range-v3, Boost, Abseil, ...) | registry dependency lists | manifests/lockfiles | |
| platform-specificity | — | manifests (Apple frameworks, `cfg(target_os)`), CI config | |
| archived, fork flags | ecosyste.ms | — | |
| expert-involvement flag | — | linkage (9.1) | repository-level only |

### 9.1 Expert-involvement flag

Definition: the repository's **main contributors** (the smallest set of authors
covering 50% of commits touching `X` files in the last three years before the pinned
commit, at most 5 people; from a blob-less clone) include at least one person who is
(a) a member of the language's governing teams or standards committee,
(b) an author of an accepted language proposal, or (c) a speaker at a major
conference of the language in 2015-2026. Three sub-flags are stored separately
(`flag_committee`, `flag_proposal`, `flag_speaker`) plus the linkage confidence.

Candidate sources (to verify before use; status **unverified**):
- Rust: `rust-lang/team` repository (`people/*.toml` with GitHub handles); RFC
  authors from `rust-lang/rfcs` history; RustConf, EuroRust, RustNation programme
  pages.
- Swift: `swiftlang/swift-evolution` proposal headers (authors with GitHub links);
  swift.org workgroup pages; ServerSide.swift, try! Swift, Swift Heroes programmes.
- Julia: JuliaCon programmes (pretalx exports, recorded speaker names); Julia
  committers; Julep authors.
- C++: WG21 paper author lists (open-std.org paper index); CppCon, C++Now, Meeting
  C++, ACCU programmes.

Linkage and expected error: sources with GitHub handles (Rust teams, Swift Evolution)
link to commit authors with high precision but miss authors who commit under another
address (false negatives). Name-only sources (conference programmes, WG21 papers)
link by normalised full name to git author names: common names give false positives,
transliteration and nicknames give false negatives; matching one person across
email aliases is itself error-prone. Precision is measured by hand-verifying a random
sample of matches (target >= 0.9 before use); recall is estimated on the
handle-bearing subset. Expect the speaker flag to be the noisiest.

Privacy: person-level match tables exist only transiently under
`/home/user/research-work/`, are never committed, and are deleted after the
repository-level flags are computed; only the flags and confidence are stored.

---

## 10. Pilot versus main study

**The pilot is for** (a) failure discovery (clone, build, analyzer, eligibility
rules, labelling procedure) and (b) estimating the quantities needed to size the
main study:
1. within-stratum standard deviation `S_h` of each primary repository-level metric
   (capability shares, gap share, sites per KLOC), per language and tier;
2. intra-repository correlation of site-level outcomes (design effect for
   site-level and per-LOC estimates);
3. eligibility rate and clone non-response rate per stratum;
4. build success rate per stratum and the time cost per unit for phase 1 and
   phase 2;
5. proxy and full-analyzer agreement with the labels, by build status;
6. provisional-label accuracy (domain, lib/app) per popularity tier, and labeller agreement (S9);
7. expert-flag linkage precision;
8. the share of total `D` in the top `K` (to set the take-all stratum);
9. labeller agreement per class, proxy and full-analyzer error by build status, and
   labelling cost per site (to size phase 3 against phase 2, S2);
10. vendored and duplicate line shares, and how much the with/without-duplicates
   estimates differ per weighting.

Main sample size per language and estimand:
`n = (sum_h W_h S_h)^2 / (e^2 / z^2 + sum_h W_h S_h^2 / N)`, inflated by the design
effect for ratio estimands, divided by (eligibility rate x response rate), with
`e` the target half-width fixed in the pre-registration.

Pilot practice (D-012): pilot units were not replaced when ineligible, so the pilot
estimates eligibility rates directly (registry: Rust 14 of 20, Swift 19 of 20, Julia 18
of 20 eligible, all others E4 minimum size, `pilot/runs/<language>/units-status.csv`).

**Keeping the pilot out of the confirmatory sample.** All units the pilot actually
processed (the rows of `pilot/units.csv`: cloned, screened, analysed or labelled) are
listed by canonical URL and removed from the main frame's tier strata before the main
draw; units that only appeared in provisional draws and were never cloned are not
removed (coordinator ruling); pilot units in a take-all stratum stay, flagged
`pilot_overlap`. A pilot unit that recurs under a new URL gets outcome `PILOT`. The main study uses a new seed. Because the pilot is a random
subset, the reduced frame remains representative; the excluded units are reported.
Codebook, eligibility rules and analyzers are frozen after the pilot and before the
main draw. Pilot results are exploratory only.

---

## 11. Relation to the prior-work lessons

`prior-work/methods-lessons.md` items this design relies on: F1 (populations written
down, section 1.1), F2/F3 (no star gating; stars only as tie-break, 4.6 and 3),
F4 (SPI is build-filtered; host-level complement, 3 and B28), F5 (dated snapshots,
Software Heritage for the host-level listing, 6.1), F7 (is-this-software screen with
measured error, 5.1), F8 (domain labels only as implicit strata until their accuracy
per popularity tier is measured; 4.1, 10), F9 (three-level deduplication with and
without, 5.1), F10 (stratified random sampling with weights, 6), F11 (per-file
language attribution, 5), F12 (open source is not industry, 1.1 and B1), S1 (labels
as reference standard, 7), S2 (Tenenbein allocation, 7.1), S3/S4 (stratified
correction, PPI, 7.2), S5/S7 (labels spread over repositories, rare classes
oversampled, 7.2), S9 (agreement statistics, 7.2), S11 (build outcomes, 7.1).
Points where this design goes beyond or differs from the lessons, with reasons:
- Stars as a tie-breaker for Swift and Julia tiers (4.6): permitted by F2, but it
  means the Swift T3/T4 boundary is a star boundary; flagged here for review.
- F8 accuracy is to be measured per popularity tier: the pilot's equal allocation
  across tiers (6.3) gives 10 units per tier per language for that, which is thin;
  domain-label accuracy per tier is therefore pooled across languages in the pilot.
- F6 (C++ solved-build strata) is the colleague's frame; the same "report per
  stratum" rule applies to the SPI stratum of Swift and is adopted for all
  registry strata.

## 12. Rulings on the C++, host-level and application frames (v3)

Read: `frames/cpp.md`, `frames/host-level.md`, `frames/applications.md`,
`pilot-sample/cpp.csv`, `scripts/cpp/draw_pilot.py`, `scripts/cpp/dependents.py`.
Each ruling applies to all four languages unless it says why not.

**R1. Frame domain `D` (domain catalogue) is adopted for every language.** Codes
`R` general registry, `D` domain catalogue, `A` application source, `H` host-level,
priority `R > D > A > H`. A catalogue belongs in `D` (not `R`) when it lists a
domain-specific population that would swamp or be swamped by the general registry
under equal-probability selection (C++: Arduino's 10,465 units against 1,893 in
Conan/vcpkg). In `D` the explicit stratum is the catalogue source; popularity tier is
recorded. For Rust, Swift and Julia no such catalogue was found, so `D` is empty:
crates.io, SPI and General are general registries, and Julia's domain organisations
(SciML, JuliaGPU) are inside General rather than separate catalogues. Research-software
catalogues (JOSS, RSD, ASCL) stay in `A` as applications.md proposes, with Julia's
`A` domain defined as research/analysis code. A future embedded-Rust or ROS-Rust
catalogue would go to `D`.

**R2. Host-level frame for all four languages.** Pilot: the ClickHouse playground
GitHub `repos` table (snapshot to 2022-07, language label, non-fork, valid dates;
host-level.md 2.1), tiers by stars because no usage measure exists there. This
source appears to require at least one star, so it breaks the no-star-gate rule of
section 3; that is accepted for the pilot only and recorded as B33/B34. Main study:
`H` is split into `H1` (the snapshot, star-tiered) and `H2` (a hash-subsample of GH
Archive repository-creation events 2011-01..2025-09 per creation year, resolved with
ecosyste.ms and `git ls-remote` plus a blob-less tree listing for language, no
popularity condition, inclusion probability `N/U_y` per year, host-level.md 2.2).
Repositories created after 2022-07 enter through `H2` up to 2025-09; after 2025-09
only through `R`, `D` and `A` (B35). `H2` yields are low (about one C++ repository per
150 created names, far fewer for Rust, Swift and Julia), so for Julia and Swift `H2`
may be infeasible at useful sizes; the pilot measures yield per language. Software
Heritage random origins are used for the non-GitHub coverage check (B10).

**R3. Swift platform.** Adopted in 7.1: per-unit platform rule, macOS CI for the
roughly 80% of Swift units that need an Apple platform; proxies run on Linux for
all units.

**R4. C++ rule changes.**
- *Coursework list*: adopted as E6-v2 for all languages, with word boundaries and
  `solutions` restricted (the C++ list's bare `solutions` and `course` would also
  match "enterprise solutions" and "discourse"). E6 applies to every frame domain,
  including registries (the C++ draw applied it only to `H` and `A`; crates.io alone
  has 1,736 coursework-like units). In the pilot, labellers review a random 30
  E6-excluded units per language to estimate the false-positive rate.
  The C++ frame should switch to `common.py:E6_PATTERN`.
- *Same-owner dependents excluded from `D_i`*: adopted for all languages (1.3);
  implemented in `build_rust_frame.py` and `build_julia_frame.py`; for Julia it moved
  about 1,700 units to `D_i = 0`. Swift cannot apply it (B36). Tiers for Rust, Swift and
  Julia use downloads or dependent repositories, not `D_i`, so the draws are unaffected.
- *Pre-draw language screen*: adopted only for positive other-language
  classifications (E12 row); declared language (registry membership, catalogue
  language fields such as Spack `depends_on("cxx")`) beats the GitHub label. Units
  of unknown language are **not** excluded: they go to a check stratum (R5).
- *PRN key*: one convention, `sha256(f"{seed}|{language}|{canonical_url}")` with
  language ids `cpp`, `rust`, `swift`, `julia`; with a salt,
  `sha256(f"{seed}|{salt}|{language}|{key}")` (`common.py:prn`). The C++ draw used
  `"cpp"` and no salt, so its PRNs already match; `draw_pilot.py`'s salted form
  (`{salt}{LANG}` without a separator) differs and must not be used.
- *Canonicalisation*: one function, `common.py:canonical_url`; the C++ scripts
  should import it. Comparison on the 46,817 C++ union URLs: on the 45,023 code-host
  URLs the two functions differ for 24, all GitLab-instance archive or release URLs
  that `common.py` reduces to the repository and the C++ function does not (one
  framagit case went the other way and was fixed in `common.py`). No unit in
  `pilot-sample/cpp.csv` changes. The canonical URL is an identity key only; fetches
  use the original URL. In the Rust frame one crate's key changes with the fix.
- *Redraws*: the provisional draws need **no redraw for these reasons**: PRN keys
  agree, no sampled C++ URL changes, and the Rust, Swift and Julia frames were rebuilt
  with E6-v2 and the owner rule and redrawn: Swift and Julia selected exactly the
  same 40 units as before; the Rust result is in `frames/rust.md`. The C++ frame
  should be rebuilt with E6-v2 and `common.py` before the main study; if the coordinator
  wants the C++ pilot to follow E6-v2 exactly, the C++ draw is re-run, which changes
  only units newly matching or no longer matching E6.
- *Tarball-only packages* (no forge URL: about 470 vcpkg, 325 Conan, 3,900 Spack
  entries) must become `registry-tarball` units (2.3), as in the Rust frame, not drop
  out.

**R5. Loss from unclassifiable units.** Units not on GitHub or created after 2022
could not be classified by language from the 2022 snapshot and were dropped from the
C++ pilot draw. Ruling: they form frame domain `U` (language unknown) per language,
from which a small seeded sample (pilot: 10 per language where `U` is non-empty) is
drawn, classified after drawing (ecosyste.ms lookup or blob-less tree listing),
and either kept (`X` code at least `L_min`) or recorded `INEL-E12`. This gives the
eligible share of `U` with a confidence interval, hence the size of the loss, and
units kept from `U` enter estimates with their weights. Likewise a check sample of
10 units positively labelled C (`c-gh`, `c-declared`) measures how much C++ the
language screen drops (B37). For Rust, Swift and Julia `U` is empty in the registry
domain (the registry declares the language).

**R6. Common pilot-sample schema.** Defined in 6.5 and already used by
`pilot-sample/{rust,swift,julia}.csv`. Differences in `pilot-sample/cpp.csv` that the
C++ file must change:

| `cpp.csv` now | Required |
|---|---|
| `language` = `C++` | `cpp` |
| (missing) | `unit_key` (= canonical URL), `tier`, `domain_prov`, `era`, `lib_app_hint`, `draw_order` (across the file), `url_check`, `frame_file_sha256` (`;`-separated if several frame files) |
| `package_or_project_names` | `package_names` |
| `stratum_popularity_or_source` (`T1`, `spack`, ...) | `stratum` as `frame_domain|value` (`R|T1`, `D|spack`) plus `tier` |
| `draw_order_in_stratum` | `stratum_rank` |
| `head_sha_ls_remote` | `head_sha` |
| `domain_hint` (e.g. `hpc/scientific`) | `domain_prov` in the 4.1 codes (`science`, ...) |
| `min_cppstd_declared` | `era` |
| `lang_class`, `gh_language_2022`, `pkg_types`, `in_awesome_cpp` | keep as `x_lang_class`, `x_gh_language_2022`, `x_pkg_types`, `x_in_awesome_cpp` |
| `prn` 12 decimals, `pi_i`, `w_i`, `N_h`, `n_h`, `seed`, `outcome`, `frame_domain`, `frame_source`, `all_sources`, `repository_url`, `popularity_measure`, `popularity_value`, `provisional` | unchanged |

Column order: core columns first in the 6.5 order.

## Change log
- v1 (2026-12-06): first version, written before the frames were finished; the
  numbers in section 6.3 and the size threshold are provisional.
- v2 (2026-12-06): after the prior-work scan and revised D5: SPI recorded as
  build-filtered (3, B28); no-star-gating rule (3, 4.6); popularity tiers use a
  lexicographic tie-breaker (4.6); per-file language attribution and three-level
  deduplication with and without (5, 5.1); section 7 rewritten: labels are the
  reference standard, build attempt on every unit, site-level samples A and B with
  inclusion probabilities (7.2); biases B27-B32; section 11.
- v3 (2026-12-06): rulings on the C++, host-level and application frames (section 12):
  frame domain `D` for all languages, host-level `H1`/`H2`, Swift platform rule,
  E6-v2, same-owner rule for `D_i`, pre-draw language screen only for positive
  classifications, unknown-language stratum `U`, one canonicalisation and PRN key,
  common pilot-sample schema (6.5); biases B33-B37.
- v4 (2026-12-06): main-study version. Allocation from `main-study/sampling-plan.md`
  §4 (take-all by owner-filtered `D_i`, K = 33/28/31/25; power allocation q = 0.75,
  at least 5 per stratum; per-stratum table) replaces the v1-v3 provisional allocation
  (6.3); PRN order within strata instead of a systematic draw over the implicit sort,
  with reserve lists to rank 4 n_h (6.3, 6.4); main seed `MAIN-2026-12-06` (6.2); E6 on
  names only (D-008); Swift platform by Apple-only imports honouring conditional
  compilation (D-009); per-file language attribution, file-size cap, time limits and
  manifest search frozen (D-023); section 7 replaced: labels are the estimates (D-018),
  three regions per repository from proxy strata R, T, Q (D-019), single labelling
  with a double-labelled quarter (D-024), full-level arm as a random half drawn by
  slots (D-022); main-study columns of 6.5. Coordinator rulings after the first main
  draw: pilot exclusion limited to `pilot/units.csv`; take-all formed on the whole
  frame with `pilot_overlap`; implicit stratification not applied; B38.
  D-027 (after the colleague's H2 measurement): primary population = R, D, A, H1 in every
  language; C++ H2 supplementary (`supplementary = 1`); whole H allocation to H1 (6.3,
  B35). C++ U and CHK are check strata (`check_stratum = 1` in `main-study/units.csv`).
