# Rust pilot runs

Produced 2026-12-06 by `analyzers/rust/run_pilot_protocol.py`, following
`pilot/run-protocol.md` and decisions D-012 (no replacement of ineligible units, no per-unit
build fixes) and D-014 (front ends store facts; the coordinator runs the engine centrally).
`units-status.csv` beside this file has one row per unit with the columns the protocol lists
(per level: attempted, outcome, first error, wall/CPU seconds, peak memory, files
seen/analysed/failed, candidate sites), plus the stored facts file name and its count of facts
invalid against `analyzers/common/ir.schema.json` (0 everywhere).

## Environment

`analyzers/rust/build-env.md` (written before the runs): rustc/cargo 1.97.0 stable with
`rustc-dev` and `clippy`; `rsfacts-driver` on the same compiler; tree-sitter 0.27.0 with
tree-sitter-rust 0.24.2; no extra system packages; 4 cores shared with three other teams,
`-j 2`, units run one at a time. P3: driver on every crate root with guessed flags, no
dependencies, no build scripts or procedural macros, 10-minute limit. F: `cargo fetch` +
`cargo check --workspace --all-targets` with the driver as `RUSTC_WORKSPACE_WRAPPER` (default
features, build scripts and procedural macros run, online dependency resolution, separate target
directory deleted after each unit), 20-minute limit, then `cargo clippy` for the
`needless_range_loop` baseline (10-minute limit). Toolchain rule: a `rust-toolchain` file naming
nightly/beta or a release newer than 1.97 is `toolchain-mismatch` without a build; nightly
features without such a file fail in rustc and are classified the same way.

## Results

Units: 40

| Frame domain | units | checkout OK | NR-clone | eligible | INEL-E12 | INEL-E4 | INEL-E3 |
|---|---|---|---|---|---|---|---|
| A | 10 | 10 | 0 | 10 | 0 | 0 | 0 |
| H | 10 | 10 | 0 | 8 | 0 | 2 | 0 |
| R | 20 | 20 | 0 | 14 | 0 | 6 | 0 |
| all | 40 | 40 | 0 | 32 | 0 | 8 | 0 |

F build outcomes (eligible units with phase2_candidate = 1):

| Frame domain | attempted | build-script-failure | dependency-failure | ok | other | partial | toolchain-mismatch | success rate (ok + partial) |
|---|---|---|---|---|---|---|---|---|
| A | 5 | 2 | 0 | 2 | 1 | 0 | 0 | 2/5 (40%) |
| H | 5 | 0 | 1 | 1 | 0 | 1 | 2 | 2/5 (40%) |
| R | 6 | 0 | 0 | 4 | 0 | 1 | 1 | 5/6 (83%) |
| all | 16 | 2 | 1 | 7 | 1 | 2 | 3 | 9/16 (56%) |

P3 outcomes: dependency-failure 19, partial 7, other 6

| Level | runs | wall s median | wall s max | CPU s median | peak MB median | peak MB max | candidate sites (sum) | invalid facts |
|---|---|---|---|---|---|---|---|---|
| P0 | 32 | 0.5 | 6.4 | 0.3 | 33 | 33 | 70040 | 0 |
| P1 | 32 | 0.6 | 15.4 | 0.3 | 33 | 66 | 55995 | 0 |
| P2 | 32 | 0.6 | 16.4 | 0.4 | 33 | 66 | 55995 | 0 |
| P3 | 32 | 2.5 | 97.8 | 1.5 | 134 | 682 | 55995 | 0 |
| F | 16 | 38.5 | 257.2 | 24.9 | 309 | 559 | 35319 | 0 |

Bulk output `/home/user/research-work/pilot-runs/rust`: 39M (38576697 bytes); checkouts `/home/user/research-work/pilot-units/rust`: 856M.

Wall-clock times include, for F, the Clippy pass. Peak memory is the largest single process
(getrusage), not the sum of parallel compiler jobs. Candidate sites are the site facts written
by the front end (before the engine's exclusions); P1–P3 report the same candidate set (types
change records, not candidacy); F's sum covers only the 16 phase-2 units.

F failures by cause: two `-sys` build scripts needing system libraries absent from the machine
(timvisee/prs: `pango-sys` via GTK; panbanda/higgs: `mlx-sys`, an Apple MLX binding); two
`rust-toolchain` files pinning 2021 nightlies (datahighway-dhx/node, orsetii/walnut) and one crate
using `#![feature]` (datex-crypto-facade), all `toolchain-mismatch`; a git dependency that no
longer resolves (arapat/sparrow, `metricslib`); AppFlowy, whose Rust workspace is not at the
repository root (`other`, by the generic rule). `partial`: dtolnay/linkme (a `no_std` test target
without a panic handler under `--all-targets`) and fky2015/multithread-cgi-server (a type error
in one target under rustc 1.97). Facts at F exist only for `ok`/`partial`; for the other seven
attempts what the driver extracted is stored as `partial-facts.jsonl.gz` and is not level F.

## Layout

```
/home/user/research-work/pilot-runs/rust/<slug>/<LEVEL>/facts.jsonl.gz       (P0–P3 always; F only for ok/partial)
/home/user/research-work/pilot-runs/rust/<slug>/F/partial-facts.jsonl.gz     (F failures, when the driver extracted anything)
/home/user/research-work/pilot-runs/rust/<slug>/<LEVEL>/run.json
/home/user/research-work/pilot-runs/rust/<slug>/{P3,F}/build.log
/home/user/research-work/pilot-units/rust/<slug>/                            (checkouts, kept)
```

Slugs: `owner__repo` from the repository URL; `crate__<name>` for the three registry tarballs.

## Deviations from the protocol and from what one might assume

1. **E1** (forks) not tested (no host API), as the protocol says.
2. **E7 detector**: the codebook's context rules as implemented in the shared engine
   (`engine.context.vendored`/`generated`) applied to the shared lexical front end's file facts;
   units with vendored lines: appflowy-io__appflowy 0.6%; with generated lines: meshtrade__protochain 39.1%, appflowy-io__appflowy 0.2%, nirlotan__glidedeck 5.4% (shares in the CSV); none of these changed an eligibility outcome.
   Lines are physical lines of `.rs` files (blank and comment lines included).
3. **E3**: Jaccard similarity of sets of SHA-1 hashes of `.rs` file contents with whitespace runs
   collapsed, against every earlier Rust unit in `units.csv` order; no near-duplicates found.
4. **Tarball units**: "pinned commit" is the `x_tarball_pin` (name@version and SHA-256); the
   tarball was downloaded from static.crates.io and its SHA-256 checked before unpacking.
5. **Submodules** are not fetched, also not by F (the generic rule does not).
6. **Workspaces not at the root** are not searched for (AppFlowy → `other`); this is a rule
   of the generic procedure and may understate buildability of application repositories.
7. **Toolchain declarations** cannot be honoured: the driver links one compiler (stable
   1.97.0), so units pinned to old nightlies are `toolchain-mismatch` by rule, not by attempt.
8. **Driver defect found and fixed during the run**: type-checking anonymous constants before
   analysis triggered an internal compiler error on one unit (vigna/card-est-array-rs, F
   `partial`); the driver now skips anonymous constants, and P3 and F were re-run for every
   unit with the fixed driver (the CSV and bulk output are from that re-run). A second defect
   (the driver discarded the compiler's exit status) was fixed before the pilot.
9. **One front-end run per level**: P1, P2 and P3 facts are written by separate runs, because
   some facts (callee `origin`, `result.element_refs`) have no level box in IR 1; each stored
   fact carries the level it needed, so a higher-level file can also be filtered down.
10. **Network**: checkouts (GitHub, static.crates.io) and F's `cargo fetch` (crates.io, git
    dependencies) used the network; P0–P3 did not. Downloaded crates are cached in
    `~/.cargo/registry` across units (shared with the other teams' tooling), so F times exclude
    most download time after the first use of a crate.
11. **Engine not run** here (D-014); the conformance results in `analyzers/rust/conformance-results.md`
    were taken with the spec-v1 engine for orientation only.

## Size of the bulk output

Facts, run metadata and build logs: 39 MB (38,576,697 bytes) under
`/home/user/research-work/pilot-runs/rust/`; checkouts 856 MB under
`/home/user/research-work/pilot-units/rust/`.
