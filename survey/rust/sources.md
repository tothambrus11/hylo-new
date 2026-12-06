# Pinned sources for the Rust survey (rust.md)

All accessed 2026-12-06. Clones live outside the repository under
`/home/user/research-work/survey-rust/` (shallow, depth 1).

| Source | Pin | How obtained |
|---|---|---|
| Rust standard library (`library/core`, `library/alloc`, `library/std`) | rustc 1.97.0, commit `2d8144b7880597b6e6d3dfd63a9a9efae3f533d3` (2026-07-07) | `rustup component add rust-src` for the installed stable toolchain; paths in rust.md are relative to `library/`, e.g. `core/src/iter/traits/marker.rs:66` |
| rs-stl | `3ae8e0f7c689bcfe855634a6b5adb5548026a621` (2026-02-25), crate `stl` 0.0.1 | `git clone --depth 1 https://github.com/RishabhRD/rs-stl` |
| rayon | `599425d4a4c64714632817f48496dbc53f656a90` (2026-10-27), version 1.12.0 | `git clone --depth 1 https://github.com/rayon-rs/rayon` |
| itertools | `bd1ca639233c70c009fb0ae2113e5af5bc7a0d47` (2026-12-03), version 0.15.0 | `git clone --depth 1 https://github.com/rust-itertools/itertools` |
| ndarray | `53df84ade302c5d4d49b91aa6e4a18d252d26cc2` (2026-10-22), version 0.17.2 | `git clone --depth 1 https://github.com/rust-ndarray/ndarray` |
| streaming-iterator | `src/lib.rs` from master; HEAD `69069dc9e46facef6caa79ee48e47420de92633d` | raw.githubusercontent.com |
| futures-core | `futures-core/src/stream.rs` from master; HEAD `831a78e179bccc8792934550dc2797eec9c7d74b` | raw.githubusercontent.com |
| lending-iterator | crate 0.1.7 | static.crates.io `.crate` archive (GitHub raw path returned 404) |
| Rust Reference | master; HEAD `8ae7bb4e14595acba232a957446c440066bafeb3` | raw.githubusercontent.com (`src/expressions/loop-expr.md`, `src/expressions/array-expr.md`) |
| RFCs | rust-lang/rfcs master; HEAD `3413cff9191dbc3d0f3853d2dca633a48aa26fc9` | raw.githubusercontent.com `text/0235-…`, `0216-…`, `1598-…`, `2570-…`, `2996-…`, `3513-…` |

Note: the "HEAD" SHAs for raw-fetched files were taken with `git ls-remote` within
minutes of the fetch; the fetched file and the SHA could in principle differ if a
commit landed in between.

Probes (compiled by us, no third-party code executed): `probe_traits.py`,
`probe_semantics.rs` in this directory. The rs-stl, rayon, itertools and ndarray
code was read, not built or run.
