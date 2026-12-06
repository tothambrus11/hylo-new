# Swift: main-study walk (P1 and P2 facts)

Run 2026-12-06 with `analyzers/swift/run_units.py` (walk, retry, refacts, report) on the Swift rows of
`main-study/units.csv` (618 rows, 13 strata). Front end: `swift-syntax-fe 0.2.0` (repair round, IR 2), facts
only; the coordinator runs the frozen engine (`2.0.0+2026-12-06.fa4ee22d8619`) centrally. Per-unit rows:
`units-status.csv` (one row per processed unit). Bulk output:

```
/home/user/research-work/main-units/swift/<slug>/                     source only (.git removed)
/home/user/research-work/main-runs/swift/<slug>/{P1,P2}/facts.jsonl.gz, run.json
/home/user/research-work/main-swift/walk-state.json, walk.log, walk-counts.json   (state, log, counts)
```

## Counts per stratum

| stratum | N_h | planned | listed | processed | eligible (OK) | INEL-E4 | INEL-E3 | NR-clone | NP-size | source MB |
|---|---|---|---|---|---|---|---|---|---|---|
| A\|T1 | 18 | 5 | 15 | 5 | 5 | 0 | 0 | 0 | 0 | 15.0 |
| A\|T2 | 158 | 5 | 15 | 5 | 5 | 0 | 0 | 0 | 0 | 72.7 |
| A\|T3 | 623 | 5 | 15 | 8 | 5 | 3 | 0 | 0 | 0 | 105.7 |
| A\|T4 | 956 | 5 | 15 | 5 | 5 | 0 | 0 | 0 | 0 | 95.0 |
| H1\|T1 | 727 | 5 | 15 | 5 | 5 | 0 | 0 | 0 | 0 | 74.2 |
| H1\|T2 | 6591 | 16 | 48 | 21 | 16 | 3 | 0 | 1 | 1 | 106.7 |
| H1\|T3 | 32737 | 52 | 156 | 72 | 52 | 17 | 0 | 3 | 0 | 318.0 |
| H1\|T4 | 32400 | 52 | 156 | 77 | 52 | 17 | 0 | 8 | 0 | 863.8 |
| R\|T1 | 104 | 5 | 20 | 5 | 5 | 0 | 0 | 0 | 0 | 3.7 |
| R\|T2 | 1132 | 5 | 20 | 6 | 5 | 1 | 0 | 0 | 0 | 4.2 |
| R\|T3 | 5083 | 13 | 52 | 15 | 13 | 2 | 0 | 0 | 0 | 45.0 |
| R\|T4 | 6302 | 15 | 60 | 20 | 15 | 5 | 0 | 0 | 0 | 32.6 |
| TA (take-all) | 31 | 31 | 31 | 31 | 30 | 1 | 0 | 0 | 0 | 181.0 |
| **total** | | **214** | | **275** | **213** | **49** | **0** | **12** | **1** | **1,918** |

- Every non-take-all stratum reached its planned size within the listed ranks; no extension from the frame was
  needed. Take-all: 30 of 31 (`apple/swift-nio-zlib-support`, 23 Swift lines: INEL-E4, recorded, not replaced).
- Replacements: 61 (49 ineligible, 12 unreachable, 1 size-capped). All ineligibility is E4 (< 300 Swift lines after
  E7); no unit had zero Swift files (E12) and no near-duplicate was found within a stratum (E3).
- Unreachable: 12 units (all "Authentication failed", i.e. deleted or private), each retried once after the walk
  and recorded `NR-clone`; no retry succeeded, so no stratum's sample had to be recomputed (`SURPLUS` unused).
- Size cap (300 MB of source): 1 unit (`mengzhihun6/jgtaomall`, H1|T2 rank 19, 465 MB), recorded `NP-size`, deleted
  and replaced.
- Eligible units: 213, 2.46 million Swift lines, 14,279 Swift files; platform for the full level: macOS 166, Linux 47
  (24 Linux units have Apple imports only inside `canImport`/`os` branches). Full-level arm membership
  (`full_arm`, slots of `full-arm-slots.csv` applied to the walk order; take-all: `full_arm_provisional`): 112 units.
- P1/P2: 213 of 213 `ok` (no unit reached the 5-minute limit; slowest 47 s), 73,031 candidate site facts (72,564
  at P1), 92 files not analysed as generated, 0 above the 1 MB file cap, 0 front-end failures.

## Cost

Walk wall time about 80 s (4 strata in parallel) plus the retry; fetch 139 s and P1/P2 506 s summed over units
(P1/P2 run again once after the last front-end fix with `refacts`, same checkouts, 2 min). Disk: 2.0 GB of source
(1.9 GB eligible units; ineligible, unreachable and size-capped checkouts deleted), 31 MB of facts. No build
directories were created (P1/P2 do not build).

## Deviations and interpretations

1. **One front-end run for P1 and P2.** The facts carry `lvl`; the same `facts.jsonl.gz` is stored under `P1/` and
   `P2/` with a `run.json` each (as in the pilot); the engine at `--level P1` deletes the P2 objects.
2. **E3 within the stratum.** Near-duplicates were tested against eligible units earlier in the same stratum's
   walk (strata were walked in parallel and are independent samples). A post-hoc check across all 213 eligible
   units found no pair at Jaccard >= 0.8 (highest 0.64); pilot units were not compared (D-026 excludes only the
   pilot units themselves).
3. **Pins.** All 213 eligible units were fetched at their `provisional_pin`. Units without a pin would have been
   fetched at the remote HEAD (recorded in `pin_source`); this occurred only for the 12 unreachable units.
4. **E7 detector**: the shared engine's R-CTX-VENDOR/R-CTX-GEN rules (`engine/context.py`) applied to the Swift
   front end's lexical file facts (head comments, path, `.gyb` siblings), as in the pilot; line counts are physical
   lines (pilot definition); in-scope code lines are also recorded (`swift_code_lines`).
5. **Not written back to `units.csv`** (owned by the sampling team): outcomes, the OK numbering and the
   full-arm flags are in `units-status.csv`; `pi_i`/`w_i` can be computed from the counts above (plan §9).
6. Submodules not fetched; LFS objects not downloaded (pointer files kept). E1 (forks) not tested.
7. The full level was not run and CI was not used (as instructed).
