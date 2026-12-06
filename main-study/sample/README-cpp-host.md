# Main-study sample: C++ (all frame domains) and the A and H components of Rust, Swift and Julia

**Status: final** (2026-12-06), after decisions D-026 (pilot exclusions) and D-027 (H2
supplementary). Drawn under `main-study/sampling-plan.md` §4 and §9, decisions D-008 to D-010,
D-012, D-017 to D-027, and `sampling/design.md` v3. The registry and take-all components of
Rust, Swift and Julia are the design owner's files in this directory, not described here.

## Files

| File | Content |
|---|---|
| `cpp-takeall.csv` | C++ take-all stratum (33), written whole, `pi_i = 1` |
| `cpp-R.csv`, `cpp-D.csv`, `cpp-A.csv`, `cpp-H.csv` | C++ primary strata R, D, A, H1 |
| `cpp-H2.csv` | C++ H2, **supplementary** (frame domain `H2`, `supplementary = 1`) |
| `cpp-U.csv` | C++ language-unknown check stratum (20 planned) |
| `cpp-CHK.csv` | C++ C-labelled check stratum (20 planned) |
| `rust-A.csv`, `rust-H.csv`, `swift-A.csv`, `swift-H.csv`, `julia-A.csv`, `julia-H.csv` | A and H1 strata |

Scripts: `sampling/scripts/cpp/draw_main.py` (C++), `sampling/scripts/host/draw_main_ha.py`
(Rust/Swift/Julia A and H1), `sampling/scripts/host/h2_sample.py` (H2 measurement),
`sampling/scripts/host/check_main.py` (URL check, pins, Swift import scan),
`sampling/scripts/host/summarize_main.py` (table below), shared `sampling/scripts/main_common.py`
on top of `common.py`.

**Random selection, confirmed.** PRN = `common.prn("MAIN-2026-12-06", language, canonical_url)`
(`sha256("MAIN-2026-12-06|<lang>|<url>")/2^256`), URLs canonicalised with
`common.canonical_url`, coursework rule `common.E6_PATTERN` on names only. Within every stratum
the units are written **in PRN order** with `stratum_rank` and a reserve of 3 × n_h (the whole
stratum if smaller); the walk takes the first eligible, reachable units in that order and
replaces ineligible ones by the next. **No systematic draw** is used (D-026). Take-all strata
are written whole. Columns: the common schema of design §6.5, then `pilot_overlap`,
`supplementary`, then `x_` columns; `provisional = no`. `pi_i = n_h / N_h` before the walk
(plan §9 corrects `N_h` by the walk's eligible share).

**Frame freeze date 2026-12-06** (the frames built that day; no re-snapshot). Input hashes
(SHA-256; files under `/home/user/research-work/`):

| Input | SHA-256 |
|---|---|
| `sampling-cpp/union.tsv` (C++ union, repository units) | `dac036ad95c8b8c9970544375d26e43e76a79a92737a1b275423907a55906938` |
| `sampling-cpp/dependents.tsv` | `aba3201bb94446128f163dd03512b3723a685d0ba68dedf94093d96dece7b4c4` |
| `sampling-cpp/host_Cpp.tsv` (H1) | `afa68f096c6e94cc6b0132dc8cd0ed8ac15eb4309ba90b05aaae356912faf12e` |
| `sampling-cpp/host_Rust.tsv` | `814112d57e496a3c25e91f51f72b80211e9a115334369ae8b34ad89bc3bbe9cc` |
| `sampling-cpp/host_Swift.tsv` | `cc1bb5c904cf290d435257da7d508474c3e730121562c0466c0c1fe3b640a9b0` |
| `sampling-cpp/host_Julia.tsv` | `0b02d3b330ea13e6fd8879f8d4639723f4576c415093510eebcb6f49c1dc0782` |
| `sampling-cpp/main/h2_sample.tsv` (H2) | `8a93cd8590166b7d7e93a984c0c705b136180e50665a4b3bcc4680030542112d` |
| `sampling-cpp/main/{rust,swift,julia}-A-frame.tsv` | in each row's `frame_file_sha256` |
| registry frames (priority rule) `sampling/frames/{rust,swift,julia}-frame.csv` | `6c353a22…`, `758448b9…`, `f7c99d46…` |
| raw C++/application inputs | `sampling-cpp/data/raw/SHA256SUMS` |
| `pilot/units.csv` (exclusion list, 160 units) | read at draw time |

Output hashes (first 8 hex): cpp-A `e030c201`, cpp-CHK `26855dd3`, cpp-D `184f61fb`, cpp-H
`564cf8ea`, cpp-H2 `946a535a`, cpp-R `855841f1`, cpp-U `883ee500`, cpp-takeall `1c9e809e`,
rust-A `20020291`, rust-H `900604ae`, swift-A `a770439c`, swift-H `dbc41a0a`, julia-A
`33907a15`, julia-H `36b4c063`.

## Rules applied before the draw

- **Pilot units (D-026):** the 160 units of `pilot/units.csv` are removed by canonical URL.
  Units listed only in provisional or reserve pilot draws are re-admitted at their own PRN
  positions. Processed pilot units falling in the C++ take-all stratum stay as certainty units
  with `pilot_overlap = 1`: **`gitlab.com/libeigen/eigen`, `github.com/hdfgroup/hdf5`,
  `github.com/boostorg/filesystem`, `github.com/google/snappy`**. Removed elsewhere (C++): A 26,
  D 8, H1 10, R outside the take-all 8 (counts in `draw_cpp.log`).
- **Coursework rule on names only** (D-008): repository name and package / application names.
- **Language screen** (D-010): units labelled C, C-declared or another language removed (C-labelled
  ones form the CHK pool); unknown language → U pool.
- **C/C++ conflict rule (accepted by the coordinator):** where the sources declare both C and
  C++ (one source declares C++, another C only; 72 C++ union units, e.g. zlib, zstd, libexpat with
  Spack `cxx` and Conan C-only), the host's language label decides: 51 → C (CHK pool), 7 → C++,
  4 → other language, 10 without a label stay C++. The 72 units are those with both `c` and `cpp`
  in `union.tsv`'s `decl` column.
- E1 forks, E5 (last push before the stability date), E11 language implementations, the curated
  app lists' own repositories.

## C++ take-all (plan §4.2), on repository units

Registry packages aggregated to repository units by canonical URL; `D_i` = distinct (registry,
dependent) pairs, same-owner dependents excluded. 1,833 R units (including the processed pilot
units, which are frame units), total D 2,452. **K50 = 48 repository units** (the plan's 107 was
on packages). Cap `int(0.15 × (194 + 30)) = 33` binds: **K = 33, holding 42.6% of D** (plan
30%); largest unit 4.5% of D. Ties by PRN.

## Composition

Allocation: the plan's table 4.1 for every primary stratum; C++ H goes to H1 in full
(5/17/56/58, D-027); C++ total 227 primary units + 18 supplementary H2 + U 20 + CHK 20.
Rust, Swift, Julia: the plan's A and H rows; strata smaller than planned are taken whole.

| file | stratum | N_h | n_h | rows | checked | E10 precheck | Swift imports (scanned) |
|---|---|---|---|---|---|---|---|
| cpp-takeall.csv | TA\|D | 33 | 33 | 33 | 33 | 0 |  |
| cpp-R.csv | R\|T1 | 18 | 5 | 15 | 8 | 0 |  |
| cpp-R.csv | R\|T2 | 162 | 5 | 15 | 8 | 0 |  |
| cpp-R.csv | R\|T3 | 720 | 5 | 15 | 8 | 0 |  |
| cpp-R.csv | R\|T4 | 900 | 5 | 15 | 8 | 0 |  |
| cpp-D.csv | D\|arduino | 10449 | 8 | 24 | 12 | 1 |  |
| cpp-D.csv | D\|ros2-jazzy | 200 | 5 | 15 | 8 | 0 |  |
| cpp-D.csv | D\|spack | 1403 | 5 | 15 | 8 | 0 |  |
| cpp-A.csv | A\|T1 | 29 | 5 | 15 | 8 | 0 |  |
| cpp-A.csv | A\|T2 | 255 | 5 | 15 | 8 | 0 |  |
| cpp-A.csv | A\|T3 | 1139 | 5 | 15 | 8 | 0 |  |
| cpp-A.csv | A\|T4 | 1410 | 5 | 15 | 8 | 1 |  |
| cpp-H.csv | H1\|T1 | 3445 | 5 | 15 | 8 | 0 |  |
| cpp-H.csv | H1\|T2 | 32010 | 17 | 51 | 26 | 0 |  |
| cpp-H.csv | H1\|T3 | 148109 | 56 | 168 | 84 | 2 |  |
| cpp-H.csv | H1\|T4 | 160912 | 58 | 174 | 87 | 6 |  |
| cpp-H2.csv | H2\|all | 3118018 | 18 | 18 | 18 | 2 |  |
| cpp-U.csv | U\|unknown | 9881 | 20 | 60 | 30 | 2 |  |
| cpp-CHK.csv | CHK\|c-labelled | 3865 | 20 | 60 | 30 | 3 |  |
| rust-A.csv | A\|T1 | 3 | 3 | 3 | 3 | 0 |  |
| rust-A.csv | A\|T2 | 25 | 5 | 15 | 8 | 0 |  |
| rust-A.csv | A\|T3 | 65 | 5 | 15 | 8 | 0 |  |
| rust-A.csv | A\|T4 | 178 | 5 | 15 | 8 | 0 |  |
| rust-H.csv | H1\|T1 | 410 | 5 | 15 | 8 | 0 |  |
| rust-H.csv | H1\|T2 | 3737 | 5 | 15 | 8 | 0 |  |
| rust-H.csv | H1\|T3 | 20162 | 15 | 45 | 23 | 1 |  |
| rust-H.csv | H1\|T4 | 16528 | 12 | 36 | 18 | 2 |  |
| swift-A.csv | A\|T1 | 18 | 5 | 15 | 8 | 0 | none 2, unconditional 6 |
| swift-A.csv | A\|T2 | 158 | 5 | 15 | 8 | 0 | none(no-swift-files) 1, unconditional 7 |
| swift-A.csv | A\|T3 | 623 | 5 | 15 | 8 | 0 | unconditional 8 |
| swift-A.csv | A\|T4 | 956 | 5 | 15 | 8 | 0 | unconditional 8 |
| swift-H.csv | H1\|T1 | 727 | 5 | 15 | 8 | 0 | none 1, unconditional 7 |
| swift-H.csv | H1\|T2 | 6591 | 16 | 48 | 24 | 1 | none 2, unconditional 21 |
| swift-H.csv | H1\|T3 | 32737 | 52 | 156 | 78 | 3 | none 4, unconditional 71 |
| swift-H.csv | H1\|T4 | 32400 | 52 | 156 | 78 | 8 | none 3, unconditional 67 |
| julia-A.csv | A\|T1 | 1 | 1 | 1 | 1 | 0 |  |
| julia-A.csv | A\|T2 | 5 | 5 | 5 | 5 | 0 |  |
| julia-A.csv | A\|T3 | 7 | 5 | 7 | 7 | 0 |  |
| julia-A.csv | A\|T4 | 28 | 5 | 15 | 8 | 1 |  |
| julia-H.csv | H1\|T1 | 52 | 5 | 15 | 8 | 0 |  |
| julia-H.csv | H1\|T2 | 478 | 5 | 15 | 8 | 0 |  |
| julia-H.csv | H1\|T3 | 2649 | 17 | 51 | 26 | 1 |  |
| julia-H.csv | H1\|T4 | 2016 | 14 | 42 | 21 | 0 |  |

Rows up to rank ceil(1.5 n_h) (take-all: all) carry `head_sha` (provisional pin: `git ls-remote`
HEAD) and `url_check`; failures have outcome `INEL-E10-precheck` and are replaced in the walk.
All other rows are `PENDING`.

## Sampled positions changed by D-026 and D-027 (ranks ≤ n_h, against the first main draw)

- **C++ take-all:** in eigen, hdf5, boostorg/filesystem, snappy (processed pilot units, flagged);
  out boostorg/math, boostorg/variant, KhronosGroup/Vulkan-Headers, nemtrif/utfcpp (now just
  below the cut-off; they join R|T1, outside its sampled ranks).
- **C++ R|T1:** out boostorg/format, boostorg/iostreams, boostorg/random; in boostorg/container,
  boostorg/range, grpc/grpc (tier membership shifted by the take-all change).
  **R|T2:** out AcademySoftwareFoundation/Imath; in boostorg/iostreams.
- **C++ H1:** no unit left; the larger H1 allocation added the next units in PRN order
  (T2 +2, T3 +9, T4 +7; listed in `cpp-H.csv` at ranks 16-17, 48-56, 52-58).
- **C++ H2:** same 18 units, moved to `cpp-H2.csv`.
- **C++ D, A, U and all Rust, Swift, Julia A and H1 strata:** no sampled position changed; the
  re-admitted pilot-walk units fell outside the sampled ranks (they change `N_h` by at most 1).
- **C++ CHK:** new stratum.

## H2: supplementary C++ stratum and measured coverage gap (D-027)

H2 = repositories created 2022-07-19 to 2025-09-30, sampled from GH Archive creation events
without a popularity condition. Effort about one hour; not extended (D-027). 1,000 created
names (250 per period: 2022H2, 2023, 2024, 2025Q1-3) from a 1/4096 SHA-256 subsample per period,
ordered by `prn(seed, "h2", url)`; resolved by ecosyste.ms or `git ls-remote` plus a blob-less
tree listing. 331 deleted or private, 61 empty, 608 with content; language of the 608: other 452,
no source files 123, C++ 19, C 8, Rust 3, Swift 3, Julia 0.

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| eligible units found (of 1,000 names) | 18 | 2 | 3 | 0 |
| estimated eligible H2 size | 3,118,018 | 316,460 | 383,611 | 0 |
| status | supplementary stratum, 18 units | coverage gap | coverage gap | coverage gap |

- **Estimated eligible size**: `Nhat = Σ_p U_p × e_p / n_p` over the four periods, `U_p` = distinct
  created names in GH Archive (ClickHouse `uniq`, approximate), `n_p` = 250 names resolved, `e_p` =
  eligible units of the language among them (C++: 4, 3, 3, 8). With 18 units its relative
  standard error is about 1/√18 ≈ 24% plus the variation between periods.
- The 18 C++ H2 units are walked and labelled like the others but enter only supplementary and
  sensitivity estimates (`supplementary = 1`). Inclusion probability `(250 / U_p) × (18 / 18)`;
  weights about 107,000 to 231,000. No reserve exists; 2 fail the URL check already.
- The size estimate implies that the star-gated H1 (344,476 eligible C++ units) covers roughly a
  tenth of C++ repositories created on GitHub; primary estimates describe the population R ∪ D ∪
  A ∪ H1, defined the same way in all four languages (D-027).

## Swift: Apple-only imports

Every Swift row up to rank ceil(1.5 n_h) that resolves: blob-less sparse checkout of `*.swift`,
every file scanned; `#if`/`#elseif`/`#else`/`#endif` nesting tracked, imports inside any
conditional block count as guarded (`x_apple_only_imports`: `unconditional:…`, `guarded-only:…`,
`none`). Of 208 scanned A and H units, 195 have an unconditional Apple-only import (macOS under
D-009), 12 none, 1 no Swift files; none is guarded-only. `#if` conditions are not evaluated.
Rows beyond rank 1.5 n_h are `not-scanned` and left to the checkout step.

## Deviations and recorded gaps

1. **Small application strata**: Rust A|T1 (N = 3) and Julia A|T1 (N = 1) are taken whole; Rust A
   totals 18 and Julia A 16 instead of 20; Julia A|T2 (5) and A|T3 (7 for 5) are whole or nearly
   whole. Not reallocated.
2. **C++ take-all** holds 42.6% of D at the cap of 33, not the plan's 30%.
3. **H2** is supplementary for C++ and a measured coverage gap for Rust, Swift and Julia (D-027).
4. **C/C++ conflict rule** as above (accepted).
5. **Tarball-only C++ registry packages** (no forge URL) remain outside the frame (accepted
   coverage gap): vcpkg 466 ports, Conan 325 recipes (215 with a minimum C++ standard), Spack
   3,910 packages of any language (799 declaring a C++ compiler).
6. **Check strata**: U (N = 9,881) and CHK (N = 3,865) are 20 units each, 60 written, 30 checked;
   classified after drawing, kept and weighted if C++ ≥ `L_min`, otherwise `INEL-E12`.
7. C++ tiers use `common.assign_tiers` (R: D_i with stars as tie-breaker; A, H1: 2022 stars).
