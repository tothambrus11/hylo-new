# Main-study sample: C++ (all frame domains) and the A and H components of Rust, Swift and Julia

Drawn 2026-12-06 under `main-study/sampling-plan.md` §4 and §9, decisions D-008, D-009,
D-010, D-012 and D-017 to D-025, and `sampling/design.md` v3. The registry (R) and
take-all components of Rust, Swift and Julia are the design owner's files in this directory
(`{rust,swift,julia}-R.csv`, `-takeall.csv`), not described here.

## Files and how they were produced

| File | Content | Script |
|---|---|---|
| `cpp-takeall.csv` | C++ take-all stratum, written whole | `sampling/scripts/cpp/draw_main.py` |
| `cpp-R.csv`, `cpp-D.csv`, `cpp-A.csv`, `cpp-H.csv` (H1 tiers + H2), `cpp-U.csv` | C++ strata in PRN order with reserve | same |
| `{rust,swift,julia}-A.csv`, `{rust,swift,julia}-H.csv` | A and H1 strata in PRN order with reserve | `sampling/scripts/host/draw_main_ha.py` |
| H2 measurement | creation-event sample, 1,000 names | `sampling/scripts/host/h2_sample.py` |
| URL check, pins, Swift import scan | ranks up to ceil(1.5 n_h); take-all whole | `sampling/scripts/host/check_main.py` |
| per-stratum table below | | `sampling/scripts/host/summarize_main.py` |

Shared helpers: `sampling/scripts/main_common.py` (seed, power allocation, pilot exclusion,
schema) on top of `common.py` (`canonical_url`, `prn`, `E6_PATTERN`). All rows use the
common schema of design §6.5 plus `x_` columns; `provisional = no`.

**Seed** `MAIN-2026-12-06` (from the brief; plan §9 names the form `D3-main-<freeze date>`,
see deviation 1). Unit PRN `common.prn(seed, language, canonical_url)`
= `sha256("MAIN-2026-12-06|<lang>|<url>")/2^256`. H2 name PRN `common.prn(seed, "h2", url)`.

**Frame freeze date 2026-12-06.** The frames are those built on 2026-12-06 for the pilot
(`sampling/frames/cpp.md`, `host-level.md`, `applications.md`); same day, so no re-snapshot
was made. Input hashes (SHA-256; bulk files under `/home/user/research-work/`):

| Input | SHA-256 |
|---|---|
| `sampling-cpp/union.tsv` (C++ union, repository units) | `dac036ad95c8b8c9970544375d26e43e76a79a92737a1b275423907a55906938` |
| `sampling-cpp/dependents.tsv` | `aba3201bb94446128f163dd03512b3723a685d0ba68dedf94093d96dece7b4c4` |
| `sampling-cpp/host_Cpp.tsv` (H1 C++) | `afa68f096c6e94cc6b0132dc8cd0ed8ac15eb4309ba90b05aaae356912faf12e` |
| `sampling-cpp/host_Rust.tsv` | `814112d57e496a3c25e91f51f72b80211e9a115334369ae8b34ad89bc3bbe9cc` |
| `sampling-cpp/host_Swift.tsv` | `cc1bb5c904cf290d435257da7d508474c3e730121562c0466c0c1fe3b640a9b0` |
| `sampling-cpp/host_Julia.tsv` | `0b02d3b330ea13e6fd8879f8d4639723f4576c415093510eebcb6f49c1dc0782` |
| `sampling-cpp/main/h2_sample.tsv` (H2) | `8a93cd8590166b7d7e93a984c0c705b136180e50665a4b3bcc4680030542112d` |
| `sampling-cpp/main/{rust,swift,julia}-A-frame.tsv` | `e089cf72…`, `23a10acc…`, `3431d57b…` (full hashes in each row's `frame_file_sha256`) |
| registry frames used for priority (`sampling/frames/{rust,swift,julia}-frame.csv`) | `6c353a22…`, `758448b9…`, `f7c99d46…` |
| raw C++/application inputs | `sampling-cpp/data/raw/SHA256SUMS` |

Output hashes (this build): `cpp-A` `7dfac5a6…`, `cpp-D` `5ac19d70…`, `cpp-H` `7c0ded3c…`,
`cpp-R` `d9d8c6e3…`, `cpp-U` `002b28ef…`, `cpp-takeall` `86f32d80…`, `rust-A` `fd15c6fe…`,
`rust-H` `10a58ba6…`, `swift-A` `5dd11277…`, `swift-H` `83f40841…`, `julia-A` `9617dbec…`,
`julia-H` `9f1274cb…`.

## Rules applied before the draw

- **Pilot units removed** by canonical URL: every row of `pilot/units.csv` and every row of
  `sampling/pilot-sample/*.csv` (the whole pilot walk, including INEL, check-stratum and
  registry rows beyond the first five per tier): 243 keys. The design owner's
  `pilot-exclusions.txt` has the 160 `units.csv` keys only; mine is a superset (83 more).
  C++ removed: R 14, D 10, A 42, H1 11.
- **E6-v2 on names only** (D-008): repository name and package / application names.
- **Language screen** (D-010): units labelled C, C-declared or another language removed;
  unknown language → C++ U stratum. New: where sources **conflict** (one declares C++, another
  C only; 72 C++ union units, e.g. zlib, zstd, libexpat with Spack `cxx` and Conan C-only), the
  GitHub label decides (51 → C, 7 → C++, 4 → other, 10 without label stay C++). Without this
  rule zlib (373 dependents) and other C libraries headed the C++ take-all stratum.
- E1 forks, E5 (last push before the stability date), E11 language implementations,
  list self-references (the iOS/macOS app lists' own repositories).

## C++ take-all (plan §4.2), recomputed on repository units

Registry packages aggregated to repository units by canonical URL; `D_i` = distinct
(registry, dependent) pairs over the unit's packages, same-owner dependents excluded.
Eligible R units 1,828, total D 2,270. **K50 = 52 repository units** (the plan's 107 was on
packages). Cap `int(0.15 × (194 + 30)) = 33` (the plan's formula, `sampling_plan.py` l.342)
binds: **K = 33, holding 41.0% of D** (plan: 30%); largest unit 4.9% of D (nlohmann/json, 111
dependents). Ties by PRN. Pilot R units with high D (hdf5, eigen, libjpeg-turbo, snappy, boost
filesystem) are excluded from the take-all by the pilot rule; their pilot data could be
joined if the analysis wants them.

## Composition (planned n_h; rows written; URL checks)

Allocation of C++'s non-take-all part (227 − 33 = 194): power q = 0.75, at least 5,
`n_h ≤ N_h`, recomputed on the main frame (`main_common.power_allocation`); it reproduces
the plan's table except H (plan 5/17/56/58, after the H1/H2 split 5/15/47/51 + H2 18).
Rust, Swift and Julia A and H1 use the plan's table directly.

| file | stratum | N_h | n_h | rows | checked | E10 precheck | Swift imports (scanned) |
|---|---|---|---|---|---|---|---|
| cpp-takeall.csv | TA\|D | 33 | 33 | 33 | 33 | 0 |  |
| cpp-R.csv | R\|T1 | 18 | 5 | 15 | 8 | 0 |  |
| cpp-R.csv | R\|T2 | 162 | 5 | 15 | 8 | 0 |  |
| cpp-R.csv | R\|T3 | 719 | 5 | 15 | 8 | 0 |  |
| cpp-R.csv | R\|T4 | 896 | 5 | 15 | 8 | 0 |  |
| cpp-D.csv | D\|arduino | 10449 | 8 | 24 | 12 | 1 |  |
| cpp-D.csv | D\|ros2-jazzy | 200 | 5 | 15 | 8 | 0 |  |
| cpp-D.csv | D\|spack | 1403 | 5 | 15 | 8 | 0 |  |
| cpp-A.csv | A\|T1 | 29 | 5 | 15 | 8 | 0 |  |
| cpp-A.csv | A\|T2 | 255 | 5 | 15 | 8 | 0 |  |
| cpp-A.csv | A\|T3 | 1139 | 5 | 15 | 8 | 0 |  |
| cpp-A.csv | A\|T4 | 1410 | 5 | 15 | 8 | 1 |  |
| cpp-H.csv | H1\|T1 | 3445 | 5 | 15 | 8 | 0 |  |
| cpp-H.csv | H1\|T2 | 32010 | 15 | 45 | 23 | 0 |  |
| cpp-H.csv | H1\|T3 | 148109 | 47 | 141 | 71 | 2 |  |
| cpp-H.csv | H1\|T4 | 160911 | 51 | 153 | 77 | 6 |  |
| cpp-H.csv | H2\|all | 3118018 (est.) | 18 | 18 | 18 | 2 |  |
| cpp-U.csv | U\|unknown | 9872 | 20 | 60 | 30 | 2 |  |
| rust-A.csv | A\|T1 | 3 | 3 | 3 | 3 | 0 |  |
| rust-A.csv | A\|T2 | 24 | 5 | 15 | 8 | 0 |  |
| rust-A.csv | A\|T3 | 66 | 5 | 15 | 8 | 0 |  |
| rust-A.csv | A\|T4 | 177 | 5 | 15 | 8 | 0 |  |
| rust-H.csv | H1\|T1 | 410 | 5 | 15 | 8 | 0 |  |
| rust-H.csv | H1\|T2 | 3737 | 5 | 15 | 8 | 0 |  |
| rust-H.csv | H1\|T3 | 20162 | 15 | 45 | 23 | 1 |  |
| rust-H.csv | H1\|T4 | 16528 | 12 | 36 | 18 | 2 |  |
| swift-A.csv | A\|T1 | 18 | 5 | 15 | 8 | 0 | none 2, unconditional 6 |
| swift-A.csv | A\|T2 | 158 | 5 | 15 | 8 | 0 | no Swift files 1, unconditional 7 |
| swift-A.csv | A\|T3 | 623 | 5 | 15 | 8 | 0 | unconditional 8 |
| swift-A.csv | A\|T4 | 956 | 5 | 15 | 8 | 0 | unconditional 8 |
| swift-H.csv | H1\|T1 | 727 | 5 | 15 | 8 | 0 | none 1, unconditional 7 |
| swift-H.csv | H1\|T2 | 6591 | 16 | 48 | 24 | 1 | none 2, unconditional 21 |
| swift-H.csv | H1\|T3 | 32736 | 52 | 156 | 78 | 3 | none 4, unconditional 71 |
| swift-H.csv | H1\|T4 | 32400 | 52 | 156 | 78 | 8 | none 3, unconditional 67 |
| julia-A.csv | A\|T1 | 1 | 1 | 1 | 1 | 0 |  |
| julia-A.csv | A\|T2 | 5 | 5 | 5 | 5 | 0 |  |
| julia-A.csv | A\|T3 | 7 | 5 | 7 | 7 | 0 |  |
| julia-A.csv | A\|T4 | 28 | 5 | 15 | 8 | 1 |  |
| julia-H.csv | H1\|T1 | 52 | 5 | 15 | 8 | 0 |  |
| julia-H.csv | H1\|T2 | 478 | 5 | 15 | 8 | 0 |  |
| julia-H.csv | H1\|T3 | 2649 | 17 | 51 | 26 | 1 |  |
| julia-H.csv | H1\|T4 | 2016 | 14 | 42 | 21 | 0 |  |

Planned totals: C++ 227 (take-all 33, R 20, D 18, A 20, H1 118, H2 18) plus U 20; Rust A 18,
H 37; Swift A 20, H 125; Julia A 16, H 41.

- Rows: PRN order, `stratum_rank`, first 3 n_h (whole stratum if smaller); `pi_i = n_h/N_h`
  before the walk (plan §9 corrects N_h by the walk's eligible share); take-all `pi_i = 1`.
- Checked rows (rank ≤ ceil(1.5 n_h); take-all all) carry `head_sha` (provisional pin, `git
  ls-remote` HEAD) and `url_check`; failures have outcome `INEL-E10-precheck` and are replaced
  in the walk. All other rows are `PENDING`.

## H2 (repositories created 2022-07-19 to 2025-09-30)

Effort: about one hour. 1,000 created names (250 per period: 2022H2, 2023, 2024, 2025Q1-3)
from a 1/4096 SHA-256 subsample of GH Archive creation events, ordered by PRN; each resolved by
ecosyste.ms or, if absent, `git ls-remote` plus a blob-less tree listing. Statuses: 331 deleted
or private, 61 empty, 608 with content. Language of the 608: other languages 452, no source
files 123, **C++ 19, C 8, Rust 3, Swift 3, Julia 0**.

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| eligible units found (of 1,000 names) | 18 | 2 | 3 | 0 |
| yield per 1,000 created names | 18 | 2 | 3 | 0 |
| estimated eligible H2 frame size | 3.1 million | 0.32 million | 0.38 million | – |
| result | **H2 drawn**: 18 units | coverage gap | coverage gap | coverage gap |

- C++: the plan's proportional split (N_H1 344,475 : Nhat_H2 3.1 million) would give H2 about
  123 of H's 136 units, but only the 18 eligible units resolved within the effort exist; all 18
  are taken (n_H2 = 18, no reserve; 2 fail the URL check already), H1 gets 118. Inclusion
  probability of an H2 unit = (250 / U_period) × (18 / 18); weights about 107,000 to 231,000.
- Rust, Swift (fewer than 5 eligible) and Julia (none) record H2 as a **coverage gap** (B35):
  repositories created after 2022-07 enter their samples only through R and A.
- **Consequence for estimation (for the design owner).** H2's estimated C++ frame is about 9
  times H1 (H1 is the ≥1-star snapshot), so under per-repository weighting the 18 H2 units carry
  most of C++'s weight; they are typical long-tail repositories (small projects, exercises:
  e.g. `lab_7`, `sorting`, `calculater_cpp`, which pass E6-v2 because the pattern needs a word
  boundary). The C++ per-repository estimate will be dominated by H2 and its variance by 16 to
  18 units. Options: extend H2 (about 55 names resolved per eligible C++ unit; 100 more units
  ≈ 5,500 lookups, about 2 to 3 hours at the shared ecosyste.ms limit), or report C++ with and
  without H2.

## Swift: Apple-only imports

Scanned for every Swift row up to rank ceil(1.5 n_h) that resolves: blob-less, sparse checkout
of `*.swift`, every file scanned; `#if`/`#elseif`/`#else`/`#endif` nesting tracked, so an
import inside any conditional block counts as guarded (`x_apple_only_imports`:
`unconditional:…`, `guarded-only:…`, `none`). Of 208 scanned A and H units, 195 have an
unconditional Apple-only import (macOS under D-009), 12 none, 1 no Swift files; **none was
guarded-only**. The scan does not evaluate `#if` conditions (an import under `#if os(Linux)
… #else import UIKit` counts as guarded). Rows beyond 1.5 n_h are `not-scanned` and left to the
checkout step.

## Deviations from the plan and the brief, with reasons

1. **Seed** `MAIN-2026-12-06` as the brief says, not `D3-main-<freeze date>` (plan §9).
2. **Rust A|T1 (N = 3) and Julia A|T1 (N = 1)** are smaller than the plan's 5: taken whole
   (plan §4.1 certainty rule); Rust A totals 18 and Julia A 16 instead of 20. Julia A|T2 (5) and
   A|T3 (7) are whole or nearly whole. Not reallocated.
3. **C++ take-all** K = 33 by the cap; on repository units it holds 41% of D, not the plan's 30%.
4. **H split** (C++): H2 limited to the 18 eligible units found, far below its proportional
   share (see H2). H1 tiers re-allocated by the power rule to 118.
5. **C/C++ declaration conflicts** resolved by the GitHub label (new rule, above).
6. **Pilot exclusion** covers the whole pilot walk (243 keys), wider than the design owner's
   160; the components may differ on 83 keys only where those units recur in R strata.
7. C++ tiers now use `common.assign_tiers` (D_i with stars as tie-breaker in R; stars in A, H1),
   unlike the pilot's C++ cut-off function.
8. The C++ U stratum's `N_h` (9,872) is the unknown-language pool after the pilot removal; 20
   units are planned, 60 written, 30 checked.
9. Tarball-only C++ registry packages are still not frame units (no forge URL): design R4
   asked for `registry-tarball` units; not implemented here.
