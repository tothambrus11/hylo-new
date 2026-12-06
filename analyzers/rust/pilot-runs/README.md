# Pilot runs of the Rust analyzers (all levels)

Five units of `pilot/units.csv` (language rust), chosen to differ in kind: a widely used
library crate with a procedural-macro package (rust-bitfield, R stratum T1), two applications
(sad, A T2; gir, A T3 and the largest, 126 files), a small host-level repository
(content-aware-resize, H T2) and a registry-tarball unit without repository
(datex-crypto-facade, R T3; `.crate` from static.crates.io, SHA-256 checked against
`x_tarball_pin`). Checkouts: `GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1`, HEAD verified equal to
`head_sha`. Command: `analyzers/rust/run_pilot.sh` (per level `analyze --level L --repo DIR
--repo-id URL --commit SHA`). Each `<unit>/<level>.run.json` here is the run's metadata; records
and facts stayed in scratch (`/home/user/research-work/analyzers-rust/pilot-out/`).
Machine: 4 cores shared with other teams, `-j 2`, 20-minute limit; engine of 2026-12-06 02:30.
Dependency downloads were cached in `~/.cargo/registry` from earlier runs of the same units;
compilation was not cached (target directory deleted after every run).

## Cost and outcome per repository and level

| Unit | Level | Build outcome | Wall s | CPU s | Peak MB | Files seen/analysed/failed | Candidate facts | Records | Compiler crates | First error |
|---|---|---|---|---|---|---|---|---|---|---|
| rust-bitfield | P0 | n/a (no build) | 0.29 | 0.28 | 29.5 | 6/6/0 | – | 131 | – |  |
| rust-bitfield | P1 | n/a (no build) | 0.4 | 0.4 | 29.5 | 6/6/0 | 38 | 19 | – |  |
| rust-bitfield | P2 | n/a (no build) | 0.41 | 0.4 | 29.4 | 6/6/0 | 38 | 19 | – |  |
| rust-bitfield | P3 | dependency-failure | 1.9 | 1.87 | 132.4 | 6/6/0 | 38 | 19 | 8 | cannot find module or crate `syn` in this scope |
| rust-bitfield | F | ok | 6.99 | 8.12 | 233.9 | 6/6/0 | 38 | 19 | 9 |  |
| sad | P0 | n/a (no build) | 0.44 | 0.29 | 29.4 | 11/11/0 | – | 115 | – |  |
| sad | P1 | n/a (no build) | 0.32 | 0.31 | 29.3 | 11/11/0 | 144 | 99 | – |  |
| sad | P2 | n/a (no build) | 0.34 | 0.34 | 29.5 | 11/11/0 | 144 | 96 | – |  |
| sad | P3 | other | 0.69 | 0.68 | 137.5 | 11/11/0 | 144 | 96 | 1 | environment variable `SAD_ARGV_UUID` not defined at compile time |
| sad | F | toolchain-mismatch | 14.64 | 18.04 | 341.4 | 11/11/0 | 144 | 87 | 3 | error[E0658]: use of unstable library feature `result_option_map_or_default` |
| gir | P0 | n/a (no build) | 1.17 | 1.13 | 44.8 | 126/126/0 | – | 2022 | – |  |
| gir | P1 | n/a (no build) | 2.14 | 2.13 | 52.0 | 126/126/0 | 2456 | 1703 | – |  |
| gir | P2 | n/a (no build) | 2.62 | 2.62 | 53.7 | 126/126/0 | 2456 | 1662 | – |  |
| gir | P3 | other | 11.52 | 11.47 | 241.3 | 126/126/0 | 2456 | 1556 | 3 | file not found for module `gir_version` |
| gir | F | ok | 42.95 | 36.06 | 353.0 | 126/126/0 | 2456 | 1454 | 5 |  |
| content-aware-resize | P0 | n/a (no build) | 0.27 | 0.24 | 29.3 | 2/2/0 | – | 50 | – |  |
| content-aware-resize | P1 | n/a (no build) | 0.25 | 0.24 | 29.4 | 2/2/0 | 42 | 41 | – |  |
| content-aware-resize | P2 | n/a (no build) | 0.27 | 0.27 | 29.5 | 2/2/0 | 42 | 41 | – |  |
| content-aware-resize | P3 | dependency-failure | 0.42 | 0.41 | 58.4 | 2/2/0 | 42 | 41 | 0 | can't find crate for `image` |
| content-aware-resize | F | dependency-failure | 1.2 | 0.66 | 37.7 | 2/2/0 | 42 | 41 | 0 | error: failed to download `nalgebra v0.5.1` |
| datex-crypto-facade | P0 | n/a (no build) | 0.22 | 0.21 | 29.5 | 3/3/0 | – | 9 | – |  |
| datex-crypto-facade | P1 | n/a (no build) | 0.23 | 0.23 | 29.6 | 3/3/0 | 9 | 6 | – |  |
| datex-crypto-facade | P2 | n/a (no build) | 0.24 | 0.24 | 29.5 | 3/3/0 | 9 | 6 | – |  |
| datex-crypto-facade | P3 | dependency-failure | 0.55 | 0.48 | 109.7 | 3/3/0 | 9 | 6 | 2 | unresolved import `bs58` |
| datex-crypto-facade | F | toolchain-mismatch | 0.89 | 0.89 | 116.5 | 3/3/0 | 9 | 6 | 2 | error[E0554]: `#![feature]` may not be used on the stable release channel |

- **rust-bitfield**: https://github.com/dzamlo/rust-bitfield @ 61ab07f5; R T1 library (macros), 2 packages incl. a proc-macro crate.
- **sad**: https://github.com/ms-jpq/sad @ e3c319d5; A T2 application (CLI), build script.
- **gir**: https://github.com/gtk-rs/gir @ 14e107b7; A T3 application (code generator), 126 files, build script reads .git.
- **content-aware-resize**: https://github.com/martinhath/content-aware-resize @ 0bf25b6a; H T2 small host-level repository (image processing).
- **datex-crypto-facade**: crate:datex-crypto-facade@0.0.4 (registry tarball, sha256 337cd47b…); R T3 library, unpacked .crate without repository.

P0–P2 take 0.2–2.6 s per unit and under 55 MB; P3 0.4–11.5 s and up to 241 MB (one rustc
per crate root, lib roots twice for `--test`); F 0.9–43 s and up to 353 MB for these small
units (dominated by compiling dependencies with `cargo check`).

## Where F did not build, and why

| Unit | F outcome | Cause (from the build log in `F.run.json`) |
|---|---|---|
| sad | toolchain-mismatch | the crate uses `Option::map_or_default`, an unstable library feature in rustc 1.97.0 (E0658); dependencies and the build script built. The driver still extracted the bodies that type-check (3 crates of facts). |
| content-aware-resize | dependency-failure | cargo 1.97 rejects the manifest of the pinned dependency `nalgebra 0.5.1` ("dependency (quickcheck) specified without providing a local path, Git repository, version"); nothing compiled, so F records equal P2's. |
| datex-crypto-facade | toolchain-mismatch | `#![feature]` on the stable channel (E0554): the crate needs a nightly compiler. |
| rust-bitfield, gir | ok | gir's build script reads `.git/HEAD` and writes `src/gir_version.rs`: it builds only because the build copy keeps `.git` (and never in the checkout). |

P3 never builds by design (no dependencies, build scripts or procedural macros): every unit
with dependencies reports unresolved crates; sad's `env!` of a build-script variable and
gir's `mod gir_version;` (a file the build script generates, a fatal error that stops rustc
before type checking of that crate) are recorded as `other`. The driver extracts from every
crate that reaches type checking, error types included (compiler crates column).

## Pairwise comparison of levels (`compare.py pairwise`, the five units pooled)

The F reference contains, for content-aware-resize and datex-crypto-facade, records built
without compiler facts (their builds failed), so "F" here is "the best facts available".

Detection (scope `all`, pooled over the five units; reference first):

| ref vs test | ref records | test records | exact | precision | recall | library P/R | loop P/R | access P/R |
|---|---|---|---|---|---|---|---|---|
| F vs P3 | 1603 | 1718 | 1602 | 0.932 | 0.999 | 0.83/1.00 | 1.00/1.00 | 0.99/1.00 |
| F vs P2 | 1603 | 1824 | 1598 | 0.876 | 0.997 | 0.74/1.00 | 1.00/0.99 | 0.94/1.00 |
| F vs P1 | 1603 | 1868 | 1598 | 0.855 | 0.997 | 0.71/1.00 | 1.00/0.99 | 0.92/1.00 |
| F vs P0 | 1603 | 2327 | 1369 | 0.588 | 0.854 | 0.49/0.75 | 0.61/1.00 | 0.66/0.86 |
| P3 vs P2 | 1718 | 1824 | 1714 | 0.940 | 0.998 | 0.90/1.00 | 1.00/0.99 | 0.95/1.00 |
| P2 vs P1 | 1824 | 1868 | 1824 | 0.976 | 1.000 | 0.97/1.00 | 1.00/1.00 | 0.97/1.00 |
| P1 vs P0 | 1868 | 2327 | 1550 | 0.666 | 0.830 | 0.66/0.70 | 0.60/1.00 | 0.71/0.87 |

Field agreement over exact matches: raw agreement, with the share of `unknown` in the test output in brackets:

| Field | F vs P3 | F vs P2 | F vs P1 | F vs P0 | P3 vs P2 | P2 vs P1 | P1 vs P0 |
|---|---|---|---|---|---|---|---|
| `kind` | 1.00 (0%) | 0.97 (0%) | 0.96 (0%) | 0.67 (25%) | 0.97 (0%) | 0.99 (0%) | 0.74 (22%) |
| `stages.ops` | 0.99 (0%) | 0.98 (1%) | 0.96 (1%) | 0.87 (1%) | 0.98 (1%) | 0.99 (3%) | 0.89 (2%) |
| `consumption.mode` | 1.00 (5%) | 0.99 (5%) | 0.99 (5%) | 0.50 (54%) | 0.99 (5%) | 1.00 (6%) | 0.46 (58%) |
| `early_exit` | 1.00 (0%) | 1.00 (1%) | 0.99 (1%) | 0.73 (26%) | 1.00 (1%) | 1.00 (3%) | 0.76 (24%) |
| `escapes` | 1.00 (0%) | 0.99 (0%) | 0.99 (0%) | 0.00 (100%) | 0.99 (0%) | 1.00 (0%) | 0.00 (100%) |
| `sources.structure.class` | 0.95 (18%) | 0.58 (53%) | 0.14 (95%) | 0.15 (87%) | 0.66 (56%) | 0.61 (99%) | 1.00 (90%) |
| `sources.provided.access` | 0.95 (18%) | 0.59 (53%) | 0.14 (95%) | 0.15 (87%) | 0.66 (56%) | 0.61 (99%) | 1.00 (90%) |
| `sources.required.passes` | 0.98 (0%) | 0.97 (0%) | 0.97 (1%) | 0.64 (22%) | 0.99 (1%) | 1.00 (3%) | 0.64 (22%) |
| `sources.required.direction` | 1.00 (0%) | 1.00 (0%) | 0.99 (1%) | 0.74 (22%) | 1.00 (1%) | 1.00 (3%) | 0.77 (22%) |
| `sources.required.access` | 1.00 (0%) | 0.98 (1%) | 0.98 (1%) | 0.71 (22%) | 0.99 (1%) | 1.00 (3%) | 0.76 (22%) |
| `sources.required.size` | 1.00 (3%) | 0.99 (3%) | 0.99 (3%) | 0.69 (22%) | 0.99 (3%) | 0.99 (5%) | 0.70 (22%) |
| `sources.required.order` | 1.00 (0%) | 0.99 (0%) | 0.99 (1%) | 0.72 (23%) | 0.99 (1%) | 1.00 (3%) | 0.73 (22%) |
| `sources.required.mutation` | 1.00 (1%) | 1.00 (1%) | 0.99 (2%) | 0.75 (22%) | 1.00 (2%) | 1.00 (3%) | 0.77 (22%) |

Reading: detection is stable from P1 upward (recall ≥ 0.997 against F); the extra records
at P1/P2 are library candidates that types later exclude (`Option`/`Result` methods, keyed
map operations, user methods named like operations: library precision 0.71 at P1, 0.74 at
P2, 0.83 at P3). Requirement fields agree at 0.97–1.00 between P1 and F on matched records;
what changes with level is the source structure (unknown for 95 % of P1 sources, 53 % at P2,
18 % at P3 and 13 % at F, where the remainder are user-defined types, macro bodies and the two
failed builds). P0 (the shared
lexical front end) misses 15 % of F's sites and leaves `escapes` and most consumption modes
unknown. Full tables: `pairwise-*.md` beside this file.
