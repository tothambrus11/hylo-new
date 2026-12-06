# Pilot units (D3 → D4/D5), provisional

`units.csv` lists the 160 repositories selected for the pilot across C++, Rust, Swift and
Julia, one row per unit, under `sampling/design.md` **v3** (sections 6.2–6.5, 7.1,
10, 12). Produced 2026-12-06. Every row is `provisional = yes`.

## How it was produced

Seed: `D3-pilot-2026-12-06`. PRN `common.prn(seed, language, unit_key)` =
`sha256("seed|language|unit_key")/2^256`; phase-2 PRN with salt `phase2`
(`sha256("seed|phase2|language|unit_key")`). URL canonicalisation and the coursework
rule from `sampling/scripts/common.py` (`canonical_url`, `E6_PATTERN` = E6-v2).
Scripts run with `python3 -I`; bulk data under `/home/user/research-work/`.

| Step | Script | Output |
|---|---|---|
| C++ frames, union, dependents | `sampling/scripts/cpp/{build_frames,union_frame,dependents}.py` (see `sampling/frames/cpp.md`) | bulk: `sampling-cpp/union.tsv`, `dependents.tsv`, `host_Cpp.tsv` |
| C++ draw (R, D, A, H, U, CHK) | `sampling/scripts/cpp/draw_pilot.py` | `sampling/pilot-sample/cpp.csv` (pre-census copy: bulk `sampling-cpp/pilot/cpp-v3.csv`) |
| C++ check-stratum census | `sampling/scripts/host/tree_census.py` (blob-less tree listing, file counts by extension) | column `x_check_census` in `cpp.csv` |
| Rust/Swift/Julia registry component | colleague's `sampling/scripts/draw_sample.py` (not redrawn) | `sampling/pilot-sample/{rust,swift,julia}.csv` |
| Rust/Swift/Julia A and H components | `sampling/scripts/host/draw_ha.py <lang>` | `sampling/pilot-sample/{rust,swift,julia}-ha.csv` |
| Assembly, phase-2 flag, re-pin, Swift platform | `sampling/scripts/host/build_units.py` | `pilot/units.csv` |

Every unit's URL was re-checked with `git ls-remote` when `units.csv` was built;
`head_sha` is that HEAD (the pin) and `x_head_sha_at_draw` the HEAD at draw time
(identical for all 157 git units). The three Rust registry-tarball units
(`crate:libappindicator`, `crate:datex-crypto-facade`, `crate:rtaichi_attr`) have no
repository and no commit (design 2.3): they are pinned in `x_tarball_pin` by
name@version and the SHA-256 of the downloaded `.crate` (HTTP 200 on static.crates.io).

### Frame file hashes (SHA-256)

| File | SHA-256 |
|---|---|
| C++ `union.tsv` | `dac036ad95c8b8c9970544375d26e43e76a79a92737a1b275423907a55906938` |
| C++ `dependents.tsv` | `aba3201bb94446128f163dd03512b3723a685d0ba68dedf94093d96dece7b4c4` |
| host `host_Cpp.tsv` | `afa68f096c6e94cc6b0132dc8cd0ed8ac15eb4309ba90b05aaae356912faf12e` |
| host `host_Rust.tsv` | `814112d57e496a3c25e91f51f72b80211e9a115334369ae8b34ad89bc3bbe9cc` |
| host `host_Swift.tsv` | `cc1bb5c904cf290d435257da7d508474c3e730121562c0466c0c1fe3b640a9b0` |
| host `host_Julia.tsv` | `0b02d3b330ea13e6fd8879f8d4639723f4576c415093510eebcb6f49c1dc0782` |
| A frame `rust-A-frame.tsv` | `e089cf72f910b5a4e4d0caef1683e40f10bb76b15b43264c12b56d9452e8e029` |
| A frame `swift-A-frame.tsv` | `23a10acc47260ed78816c6984f7898ac04ab6e4a3ed21af2f23be672ff9cc633` |
| A frame `julia-A-frame.tsv` | `3431d57b707c610b3b0a8a80e5d2678a3a58d9eba50c5f7ade6d66815c73c487` |
| registry frames | as in each row's `frame_file_sha256` and `sampling/frames/{rust,swift,julia}.md` |
| raw C++/app inputs | `/home/user/research-work/sampling-cpp/data/raw/SHA256SUMS` |
| `units.csv` (this build) | `6edfdae93f0ae3817f6505021da5245dff94eb862e65a9b24ecaba6067545253` |

## Composition

| Language | R | D | A | H | U (kept) | Total | Phase-2 candidates |
|---|---|---|---|---|---|---|---|
| cpp | 12 | 8 | 10 | 10 | 1 | 41 | 21 (R 6, D 4, A 5, H 5, U 1) |
| rust | 20 | – | 10 | 10 | – | 40 | 20 (10/5/5) |
| swift | 20 | – | 10 | 10 | – | 40 | 20 (10/5/5) |
| julia | 20 | – | 9 | 10 | – | 39 | 20 (10/5/5) |
| **all** | 72 | 8 | 39 | 40 | 1 | 160 | 81 |

Strata: R by popularity tier (C++: 3 per tier on registry dependents; Rust/Swift/Julia:
first 5 per tier of the existing draw, `n_h`, `pi_i`, `w_i` recomputed for `n_h = 5`);
D by catalogue (spack 3, arduino 3, ros2-jazzy 2); A and H by 2022-stars tier, T1 2,
T2 2, T3 3, T4 3. Phase 2: per (language, frame domain), `m = ceil(n/2)` units with the
smallest phase-2 PRN, chosen from keys alone before any clone or build;
`phase2_pi = pi_i * m / n`.

Check strata (C++ only, in `sampling/pilot-sample/cpp.csv`, not replaced):
- **U** (language unknown, N = 9,941): 10 drawn; census found C++ files in 1
  (`canonical/snapcraft`, 38 C++ files among 357 Python files; kept for the phase-1
  `L_min` test) and none in 9 (Rust 2, C 2, Python/other 5) → `INEL-E12`. Eligible
  share 1/10 (95% CI 0.3–45%).
- **CHK** (C-labelled, N = 3,819): 10 drawn; 0 of 10 contain any C++ file (95% upper
  bound 31%) → all `INEL-E12`. The pre-draw C screen drops little C++ at this sample
  size.
For Rust, Swift and Julia, `U` is empty in the registry domain (ruling R5). The A-domain
unknown-language pool is the same pool for every language and is measured by the C++ U
sample (2 of 10 were Rust, none Swift or Julia).

## Swift: Apple-platform need (columns `swift_needs_apple_platform`, `swift_platform_evidence`)

Evidence per unit: blob-less tree listing (`Package.swift`, `.xcodeproj`/`.xcworkspace`),
up to 20 PRN-chosen `.swift` files scanned for Apple-only framework imports (regex in
`scripts/host/swift_platform_probe.py`), and for registry units the Swift Package Index
platform badge. Values: `yes` (Apple-only import, or Xcode project without
`Package.swift`), `no` (SPI Linux build succeeded), `probably-yes` (SPI built, not on
Linux), `no?` (SwiftPM, no Apple-only import found, never built).

| Domain | yes | probably-yes | no | no? |
|---|---|---|---|---|
| R | 9 | 3 | 7 | 1 |
| A | 10 | 0 | 0 | 0 |
| H | 9 | 0 | 0 | 1 |
| total | 28 | 3 | 7 | 2 |

31 of 40 (78%) need an Apple platform, matching `frames/applications.md` §3.
`swift_build_platform_rule71` applies design 7.1's rule literally ("Linux if
Package.swift, SPI Linux build, or no Apple-only import"): it sends **14 of the 28 `yes`
units to Linux** because they have a `Package.swift` while importing UIKit/SwiftUI etc.;
those builds will fail on Linux. Proposed fix for the design owner: macOS whenever an
Apple-only import is found, regardless of `Package.swift`.

## Shortfalls and deviations from design.md

1. **Julia A: 9 instead of 10.** Stratum A|T1 has one eligible unit (`juliaplots/makie.jl`);
   no reallocation (brief: take what exists). The Julia A frame is thin because 233 of
   the 284 Julia research-software units (JOSS/RSD/Homebrew) are registered packages and
   belong to R by priority; 49 eligible remain.
2. **C++ redraw under E6-v2** (now applied in every frame domain, with `common.py`).
   Changed units: out `gegelati/gegelati` (D spack; E6-v2 `\blearning[-_ ]` matches the
   description "Efficient **Learning** of …", a false positive), out
   `iroboteducation/create3_examples` (D ros2; `-examples` name), out
   `huixiong806/riichi_mahjong` (H T3; displaced by a lower-PRN unit that E6-v1 had
   excluded); in `pypa/auditwheel` (D spack; a Python package whose Spack recipe
   declares a C++ compiler, likely `INEL-E12` at phase 1), in
   `robotis-git/turtlebot3_simulations` (D ros2), in
   `acm-vit/reverse-coding-2022-solutions` (H T3; E6-v2 restricts `solutions`, but this
   is contest solutions and a labeller should exclude it under E6). R and A units are
   unchanged. **E6-v2 applied to descriptions removes real libraries** ("machine learning
   framework" matches `learning `); recommend restricting `\blearning[-_ ]` to names.
3. C++ tiers keep the value-cut-off function of the first C++ draw rather than
   `common.assign_tiers` (to leave R strata as drawn); A and H for Rust/Swift/Julia use
   `common.assign_tiers` on stars.
4. CHK units carry `frame_domain` = their owning domain (R/D/A) and stratum
   `CHK|c-labelled`; design 6.5 lists no code for this check sample.
5. U and CHK units are not replaced when ineligible (they estimate an eligible share).
   The kept U unit is in `units.csv` and phase 2; CHK units are not in `units.csv`.
6. Phase 2 uses frame domain as the stratum (brief), not every phase-1 stratum with at
   least 2 per stratum as in design 7.1; `ceil` rounding gives C++ 21.
7. A and H tiers use 2022 stars, and the H source is star-gated (≥1 star, ruling R2,
   B33/B34). A units not on GitHub or created after 2022 have no stars and fall to T4.
8. Frame cleaning in `draw_ha.py`: the two curated app lists' own repositories were
   removed from A and H (they listed themselves; `dkhamsing/open-source-ios-apps` had
   been drawn into Swift A|T1 before the fix).
9. Rust tarball units have no commit pin (see above).
