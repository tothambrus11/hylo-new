# Rust build environment for the pilot (P3 and F)

Fixed before the pilot runs (2026-12-06), as `pilot/run-protocol.md` section 3 requires.
Every step below is generic: the same commands for every unit, no per-unit fixes
(decision D-012). The implementation is `analyzers/rust/analyze` and
`analyzers/rust/frontend/build.py`.

## 1. Toolchain and components

| Item | Version / source |
|---|---|
| rustc, cargo | 1.97.0 stable (`rustc 1.97.0 (2d8144b78 2026-07-07)`, commit 2d8144b7880597b6e6d3dfd63a9a9efae3f533d3; `cargo 1.97.0 (c980f4866 2026-06-30)`), rustup toolchain `stable-x86_64-unknown-linux-gnu`, host `x86_64-unknown-linux-gnu` |
| components | `rustc`, `cargo`, `rust-std`, `rust-src`, `clippy` (0.1.97), `rustfmt`, `rustc-dev` and `llvm-tools` (added for the driver) |
| driver | `rsfacts-driver` (`analyzers/rust/driver/`), linked against the 1.97.0 compiler crates (`rustc-dev`); built once with `RUSTC_BOOTSTRAP=1` (only to compile `#![feature(rustc_private)]`; never set when analysing a unit) |
| Python | 3.13, venv with `tree-sitter==0.27.0`, `tree-sitter-rust==0.24.2` (`analyzers/rust/requirements.txt`) |
| other targets | none installed (no cross-compilation targets, no `wasm32`, no Windows/macOS targets) |
| system packages | none added for Rust: whatever the shared machine provides (C compiler gcc/clang 18, cmake, pkg-config if present). `-sys` crates that need libraries not on the machine fail in their build scripts, and that is recorded (`build-script-failure`) |

`RUSTUP_TOOLCHAIN=stable` is set for every cargo and rustc call, so a `rust-toolchain` file in
the analysed code never makes rustup switch or download a toolchain (section 4).

## 2. P3 (no build)

On a copy of the checkout (`<work>/runs/<id>/src`, with `.git`, without `target/`):

1. `cargo metadata --no-deps --offline --format-version 1` (reads manifests only; no
   resolution, no network). Without a manifest: every `.rs` file not declared by another
   file's `mod x;` is a root, edition 2021.
2. For every target except build scripts (`custom-build`): `rsfacts-driver` with
   `--edition` of the target, `--crate-type lib|bin|proc-macro`, `--cfg feature="…"` for the
   package's default features (closed under feature implications within the package),
   `--extern proc_macro` for procedural-macro crates, `--cap-lints allow`; libraries a second
   time with `--test`. No `--extern` for dependencies (they are missing by definition), no
   build scripts, no procedural macros, no network.
3. Errors are tolerated: facts are extracted after expansion, type-checking each body on
   demand; bodies whose type checking aborts are skipped and counted.
4. `clippy-driver` with the same flags and `--force-warn clippy::needless_range_loop` on the
   roots that type-checked without errors.
5. Limit: 10 minutes (extraction) per unit.

## 3. F (the project's own build)

On a fresh copy (same as above), with a separate target directory
(`<work>/runs/<id>/target`, deleted at the end; the checkout is never written to):

1. **Workspace handling**: the manifest at the unit's root is used as cargo finds it (a
   workspace root builds every member; a member-only root builds that package; a root
   without `Cargo.toml` but with loose `.rs` files gets a synthetic workspace with one
   library package per root file, edition 2021). Units whose manifest is not at the root
   (e.g. `src-tauri/Cargo.toml` inside an application) are built only if cargo finds a
   manifest at the root; otherwise the outcome is `other` ("no Cargo.toml at the root") —
   the generic rule does not search subdirectories.
2. **Dependency resolution, online**: `cargo fetch` (crates.io through the agent proxy);
   an existing `Cargo.lock` is respected, otherwise cargo resolves the newest compatible
   versions and writes the lock file into the copy. Git dependencies are fetched by cargo
   if reachable. Submodules are **not** fetched (protocol section 1 allows it; the generic
   rule does not), so a build that needs a submodule fails and is recorded.
3. `cargo check --workspace --all-targets --message-format json -j 2` with
   `RUSTC_WORKSPACE_WRAPPER=rsfacts-driver` (facts for workspace members; dependencies are
   compiled by plain rustc 1.97.0), **default features** only (no `--all-features`),
   `CARGO_INCREMENTAL=0`. **Build scripts and procedural macros run** (the project's and its
   dependencies'), recorded in `run.json` (`project_code_run`, `network`).
4. `cargo clippy --workspace --all-targets -j 2 -- --force-warn clippy::needless_range_loop`
   in the same target directory (baseline proxy `x_needless_range_loop`).
5. Limits: 20 minutes for fetch + check (the build), 10 minutes for the Clippy pass; on
   timeout the process group is killed and the outcome is `timeout`.
6. Outcome (closed list of `analyzers/README.md`): `ok`, `partial` (errors in some workspace
   members or targets), `dependency-failure`, `toolchain-mismatch`, `platform-unsupported`,
   `build-script-failure`, `timeout`, `other`, with the first error message; rules in
   `frontend/build.py::classify`. Level-F facts (`facts.jsonl.gz`) are stored only for `ok`
   and `partial`; for any other outcome what the driver extracted goes to
   `partial-facts.jsonl.gz` and is not presented as level F.

## 4. Crates that declare a toolchain or use nightly features

The driver is built on stable 1.97.0, so it can only analyse code that stable 1.97.0
compiles. Rule, applied mechanically:

| Declaration | Rule | Outcome |
|---|---|---|
| `rust-toolchain` / `rust-toolchain.toml` naming `nightly…`, `beta…` (with or without a date) | not built | `toolchain-mismatch` (first error: the declared channel) |
| a `rust-toolchain` file naming a release newer than 1.97 | not built | `toolchain-mismatch` |
| a `rust-toolchain` file naming `stable` or a release ≤ 1.97 | built with 1.97.0 (stable is backward compatible) | as the build ends; the declaration is recorded in `run.json` (`declared_toolchain`) |
| `#![feature(…)]` in a crate, or use of an unstable library API, without a toolchain file | built; rustc 1.97.0 rejects it (E0554, E0658) | `toolchain-mismatch` |
| `rust-version` in `Cargo.toml` newer than 1.97 | built; cargo refuses | `toolchain-mismatch` |

The rule applies to F. P3 runs the driver on every unit regardless (errors tolerated), and the
P3 run records the declared toolchain too.
