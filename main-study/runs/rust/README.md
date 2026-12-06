# Rust main-study walk (P1 and P2)

Produced 2026-12-06 by `analyzers/rust/run_units.py` (front end 0.2.0, IR 2) over the Rust rows of
`main-study/units.csv`, following `main-study/sampling-plan.md` §4.3, `main-study/sample/README.md` ("Walk") and the
eligibility rules of `pilot/run-protocol.md` §2. `units-status.csv` beside this file has one row per processed unit
(stratum, rank, outcome code, pin, Rust lines and files, vendored and generated line shares, lines after E7, and per
level outcome, wall/CPU seconds, peak memory, files seen/analysed/failed/skipped, candidate sites, function facts, IR
validation errors). Front ends write facts only: the coordinator runs the frozen engine centrally. The full level was
not run.

## Procedure

- Strata in the order take-all (`TA`), then the others by name; inside a stratum by `stratum_rank` until `n_h_planned`
  units are `OK`; `TA` (and `A|T1`, listed whole) processed whole, never replaced.
- Checkout: `git fetch --depth 1 origin <pin>` into an empty repository (fallback: shallow clone of HEAD, accepted only
  if HEAD is the pin); no submodules; `.git` removed afterwards (source only). Registry units (`crate:`): the
  `.crate` from static.crates.io (or the sampling team's cache), SHA-256 checked against the pin, unpacked.
- Outcomes: `OK`; `INEL-E12` (no `.rs` file), `INEL-E4` (fewer than 300 Rust lines after E7), `INEL-E3`
  (near-duplicate, Jaccard ≥ 0.8 of normalised file hashes, against every unit checked out earlier in this walk);
  `NR-clone` for a fetch that failed at the walk and again at the end-of-walk retry, and for a source tree above
  300 MB (column `note`). E1 not tested (`e1_forks`). Ineligible and size-capped checkouts are deleted; `OK`
  checkouts are kept for the full level.
- Levels: `analyze --level P1|P2 --facts-dir` into `/home/user/research-work/main-runs/rust/<slug>/<LEVEL>/`
  (`facts.jsonl.gz`, `run.json`); P1 and P2 share one 5-minute budget per unit; every facts file validated against
  `analyzers/common/ir.schema.json` (IR 2).

## Counts per stratum

| stratum | planned n_h | listed | walked | OK (eligible, checked out) | INEL-E12 | INEL-E4 | INEL-E3 | unreachable (NR-clone) | size-capped (> 300 MB) | OK-SURPLUS | retried |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TA | 28 | 28 | 28 | 28 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| A|T1 | 3 | 3 | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| A|T2 | 5 | 15 | 7 | 5 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| A|T3 | 5 | 15 | 7 | 5 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| A|T4 | 5 | 15 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| H1|T1 | 5 | 15 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| H1|T2 | 5 | 15 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| H1|T3 | 15 | 45 | 26 | 15 | 1 | 9 | 0 | 1 | 0 | 0 | 1 |
| H1|T4 | 12 | 36 | 21 | 12 | 0 | 7 | 0 | 2 | 0 | 0 | 2 |
| R|T1 | 5 | 20 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| R|T2 | 14 | 56 | 15 | 14 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| R|T3 | 42 | 168 | 52 | 42 | 0 | 4 | 0 | 6 | 0 | 0 | 6 |
| R|T4 | 50 | 200 | 95 | 50 | 2 | 28 | 0 | 14 | 1 | 0 | 14 |
| all | 194 | | 274 | 194 | 3 | 53 | 0 | 23 | 1 | 0 | 23 |

All 194 planned units are `OK` (every stratum reached its `n_h`; no stratum ran out of listed ranks; no `PILOT`
unit occurred). 274 units walked in total; 56 ineligible by rule (E12 3, E4 53, E3 0), 23 unreachable, 1
size-capped. Every one of the 23 unreachable units failed with an authentication prompt (deleted or private
repository; one `gitcode.com` host error) at the walk and again at the retry. Nobody retried successfully, so no
`OK-SURPLUS` occurred.

## Size, time and disk

- `OK` units: 194, 7,989,694 lines of Rust in 22,915 files (7,303,061 after E7), 982.6 MB of source.
- P1: 194 runs, all with facts; wall time median 0.44 s, maximum 118 s, total 533 s; 663,213 candidate sites,
  445,549 function facts. P2: 194 runs; median 0.47 s, maximum 143 s, total 627 s; 663,299 candidate sites. The
  largest unit (craftowen/krill, 1,769 files) used 261 s of the 300 s P1+P2 budget; no file reached the time
  limit; 0 files failed in the final runs; 0 facts invalid. Files skipped by rule: generated (R-CTX-GEN) in 23
  units, 1 MB cap in 2 units (6 files), both recorded as `file` facts with `analysed: false` and `reason`.
- Walk wall time 54 minutes (machine shared with three other teams), plus about 25 minutes for re-running the levels
  (deviation 6).
- Disk: checkouts `/home/user/research-work/main-units/rust` 1.7 GB, facts and run metadata
  `/home/user/research-work/main-runs/rust` 152 MB. No `target` directory is created at P1/P2.

## Deviations

1. **E10 not testable.** The design's E10 needs two failures 24 h apart; the walk retries a failed fetch once at the
   end of the walk (minutes later), then records `NR-clone` (as instructed for the main study). A later 24-hour
   retry could recode the 23 units; they were replaced in the walk either way.
2. **No provisional pin for 21 units** (rows beyond the URL-checked ranks): repositories were pinned to the remote
   HEAD at the walk, registry units to the frame's default version with the checksum from the crates.io index
   (`checkout_note` says which).
3. **Size cap on files: 1 MB** (main-study instruction and `build-env.md` §5), while `sampling/design.md` v4 and
   `region-frame.md` §1 mention 3 MB for the reference frame builder. Files flagged generated are skipped by the
   front end (region frame §1.1); this removes the conformance corpus's generated-file idiom I99.
4. **Size-capped unit coded `NR-clone`** (design §6.4 lists size limits under `NR-clone`) with the note "source above
   300 MB"; counted separately above.
5. **E3 reference set** is the units checked out earlier in this walk (all strata, in the walk order above), the
   main-study analogue of the pilot rule; results therefore depend on the stratum order. No E3 case occurred.
6. **Front end changed during the walk.** The IR 2 correction (`code_lines_rle`, `reason`) and the coordinator's
   notice on status facts came while the walk ran; after it, P1 and P2 were re-run on every `OK` unit with the final
   front end (`run_units.py --rerun-levels`), so all stored facts come from one front-end version (0.2.0, final
   code). A crash on `let _ = ..` in loop bodies (5 + 4 files of two units) found in the walk was fixed and those
   units re-run.
7. **Pilot exclusions** were checked against `pilot/units.csv` (`PILOT` outcome); none occurred, as expected from
   `pilot-exclusions.txt`.
8. Eligibility uses the shared lexical front end's file facts and the engine's context rules exactly as the pilot
   did (`run_pilot_protocol.py`); vendored/generated shares are reported per unit in `units-status.csv`.
