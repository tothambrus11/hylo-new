# Adjudication items, rust

29 items (one per task with any disagreement), ordered by repository, file and line. Full content in `items.jsonl`; record decisions in `decisions.jsonl` (one line per item: `{"item_id", "choose": "L1"|"L2"|"custom", "status", "labels", "notes"}`) and run `python3 -I pilot/analysis/apply_adjudication.py rust`.

| # | item | sample | location | groups in dispute | first disputed fields |
|---|---|---|---|---|---|
| 1 | `rust-Tf2071d50536d` | A | `crate:datex-crypto-facade` `src/crypto.rs:41` | sources | sources.structure.class: contiguous_growable / unknown |
| 2 | `rust-T7b48ee1135a2` | A | `appflowy-io/appflowy` `frontend/rust-lib/flowy-ai/src/local_ai/completion/stream_interpreter.rs:393` | required, site fields | sources.required.passes: single / multi; sources.required.access: random / sequential; sources.required.position: none / equality |
| 3 | `rust-Tff7345ac5757` | A | `appflowy-io/appflowy` `frontend/rust-lib/flowy-database2/src/services/share/csv/import.rs:215` | detection | site?: nosite / site |
| 4 | `rust-T4e6d6c8e31b3` | B | `arapat/sparrow` `src/head/sampler/stratified_storage/mod.rs:251-300` | fields | sources.structure.class: hash_map / unknown; sources.structure.class: hash_map / unknown; consumption.mode: materialize / scalar |
| 5 | `rust-Tb0f42eabb029` | B | `bassrehab/red-queen` `crates/red-queen-core/src/evolution.rs:101-150` | detection, fields | site only in L2:  / ; site only in L2:  / ; sources.count: 3 / 2 |
| 6 | `rust-T9be34736e7e5` | A | `bassrehab/red-queen` `crates/red-queen-core/src/selection.rs:195` | required, site fields | sources.required.passes: restartable / single; required.all_axes: agree / differ; needed_class: multipass / single |
| 7 | `rust-Tce57e3d47afc` | A | `bassrehab/red-queen` `crates/red-queen-llm/src/fitness.rs:104` | required | sources.required.order: none / sequenced; required.all_axes: agree / differ |
| 8 | `rust-Tb465164f9084` | A | `dsprenkels/sss-cli` `src/bin/combine.rs:233` | kind/stages, sources | kind_family: library / access; kind: call / access; sources.structure.class: string / unknown |
| 9 | `rust-T4e68c6c9baa2` | A | `dsprenkels/sss-cli` `src/bin/split.rs:206` | detection | site?: nosite / site |
| 10 | `rust-Tc7ffc33cb6f7` | A | `dsprenkels/sss-cli` `src/bin/split.rs:319` | sources | sources.structure.class: string / unknown |
| 11 | `rust-Taeefc90d60ec` | A | `dtolnay/linkme` `impl/src/element.rs:40` | kind/stages | kind_family: access / library; kind: access / call |
| 12 | `rust-T63447b394c80` | A | `dtolnay/linkme` `tests/example.rs:28` | kind/stages | kind_family: library / access; kind: call / access |
| 13 | `rust-T75522bc73a45` | A | `dzamlo/rust-bitfield` `bitfield-macros/src/lib.rs:477` | kind/stages | stages.ops: flat_map / filter_map |
| 14 | `rust-T6d2b7444a9e4` | A | `dzamlo/rust-bitfield` `bitfield-macros/src/lib.rs:570` | kind/stages | stages.ops: flat_map / filter_map |
| 15 | `rust-Tc388b84175b6` | A | `fanjia1024/bpm-engine` `crates/server/rest/src/capabilities.rs:732` | required | sources.required.element: reference / value; required.all_axes: agree / differ |
| 16 | `rust-T06862bacbba9` | A | `fky2015/multithread-cgi-server` `src/filereader.rs:10` | required, site fields | sources.required.passes: single / restartable; sources.required.order: none / sequenced; required.all_axes: agree / differ |
| 17 | `rust-Tacdb86a67b8a` | A | `meshtrade/protochain` `app/solana/cmd/api/src/api/transaction/v1/service_impl/sign_transaction.rs:120` | sources | sources.structure.class: contiguous_growable / unknown |
| 18 | `rust-Tc7f85b2645df` | B | `ms-jpq/sad` `src/argparse.rs:51-100` | detection, fields | site only in L1:  / ; sources.required.element: reference / value; required.all_axes: agree / differ |
| 19 | `rust-T7513f36f137d` | A | `ms-jpq/sad` `src/argparse.rs:111` | detection | site?: nosite / site |
| 20 | `rust-Tbdf18cd49100` | B | `ms-jpq/sad` `src/input.rs:51-100` | detection | site only in L1:  /  |
| 21 | `rust-Td43da570c53f` | B | `mufeedvh/moonwalk` `src/core/logger.rs:51-100` | fields | sources.required.passes: single / restartable; required.all_axes: agree / differ; needed_class: single / multipass |
| 22 | `rust-Tb1c2b587f839` | A | `orsetii/walnut` `src/efi/memory.rs:188` | anchor, kind/stages, required, site fields, sources | anchor: same / different; kind_family: access / library; kind: access / pipeline |
| 23 | `rust-T9959d4910ff7` | B | `panbanda/higgs` `crates/higgs-models/src/qwen3_next/tests/bench_dispatch.rs:951-1000` | detection, fields | site only in L2:  / ; site only in L2:  / ; consumption.mode: position / lazy_escape |
| 24 | `rust-T00bdbcda5b57` | A | `rustdesk/rustdesk` `src/server/drm_capturer.rs:3537` | required, site fields | sources.required.passes: restartable / single; required.all_axes: agree / differ; needed_class: multipass / single |
| 25 | `rust-T2323df1b3376` | A | `timvisee/prs` `cli/src/util/select_basic.rs:36` | kind/stages, required, site fields, sources | kind: call / pipeline; stages.ops: sort / map/sort; sources.role: inout / input |
| 26 | `rust-T931207fdf027` | A | `trussed-dev/trussed-auth` `extension/src/lib.rs:121` | kind/stages | kind: pipeline / call; stages.ops: drop/copy / copy |
| 27 | `rust-T69b146b1b046` | B | `vigna/card-est-array-rs` `tests/test_hyperloglog8_counter.rs:201-250` | fields | sources.required.passes: restartable / single; required.all_axes: agree / differ; needed_class: multipass / single |
| 28 | `rust-Td7ea6150c2e3` | A | `zakarumych/gpu-descriptor` `gpu-descriptor/src/allocator.rs:228` | detection | site?: site / nosite |
| 29 | `rust-T07fcfd25ccf7` | A | `zu1k/copy-translator` `src/font.rs:17` | detection | site?: site / nosite |
