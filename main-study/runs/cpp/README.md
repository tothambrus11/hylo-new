# Main-study runs, C++: walk and syntax-level facts (P1, P2)

Run 2026-12-06 by the C++ front-end team with `analyzers/cpp/run_units.py` (front end `cpp-frontend` 0.3.2, IR 2;
decisions D-023 to D-027; `main-study/sampling-plan.md` 4.3; `pilot/run-protocol.md` sections 1-2 with the v2 language
rule). The engine was **not** run here: front ends write facts only, the coordinator runs the frozen engine centrally.
The full level was not run (to be asked separately).

* `units-status.csv`: one row per processed unit (stratum, rank, outcome, pin, lines and files of C++, vendored and
  generated line shares, E3 similarity, and per level P1/P2 outcome, wall and CPU seconds, peak memory, files seen /
  analysed / not analysed, candidate sites). `summary.json`: the counts below.
* Bulk output: `/home/user/research-work/main-units/cpp/<slug>/` (source only, `.git` removed),
  `/home/user/research-work/main-runs/cpp/<slug>/<P1|P2>/{facts.jsonl.gz,run.json}`; per-unit walk state in
  `/home/user/research-work/main-cpp/state/<slug>.json`, log `/home/user/research-work/main-cpp/walk.log`.

## Walk per stratum

Outcome codes: OK (eligible, checked out, analysed), INEL-E12 (no C++ file by R-LANG), INEL-E4 (fewer than 300
non-blank C++ lines outside vendored and generated files), INEL-E3 (near-duplicate of an earlier eligible unit),
NR-clone (unreachable after one retry at the end), NP-size (source above 300 MiB: not processed, replaced).

| Stratum | n_h planned | mode | listed | walked | eligible (OK) | E12 | E4 | E3 | unreachable | size-capped | source MiB of OK units |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TA|D | 33 | whole | 33 | 33 | 33 | 0 | 0 | 0 | 0 | 0 | 1044 |
| R|T1 | 5 | walked | 15 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 92 |
| R|T2 | 5 | walked | 15 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 30 |
| R|T3 | 5 | walked | 15 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 48 |
| R|T4 | 5 | walked | 15 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 278 |
| D|arduino | 8 | walked | 24 | 9 | 8 | 0 | 1 | 0 | 0 | 0 | 7 |
| D|ros2-jazzy | 5 | walked | 15 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 2 |
| D|spack | 5 | walked | 15 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 87 |
| A|T1 | 5 | walked | 15 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 236 |
| A|T2 | 5 | walked | 15 | 6 | 5 | 0 | 0 | 0 | 0 | 1 | 125 |
| A|T3 | 5 | walked | 15 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 291 |
| A|T4 | 5 | walked | 15 | 7 | 5 | 1 | 0 | 0 | 1 | 0 | 11 |
| H1|T1 | 5 | walked | 15 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 349 |
| H1|T2 | 17 | walked | 51 | 21 | 17 | 0 | 4 | 0 | 0 | 0 | 322 |
| H1|T3 | 56 | walked | 168 | 68 | 56 | 0 | 10 | 0 | 1 | 1 | 1111 |
| H1|T4 | 58 | walked | 174 | 82 | 58 | 0 | 14 | 0 | 6 | 4 | 766 |
| H2|all | 18 | whole | 18 | 18 | 10 | 0 | 5 | 0 | 2 | 1 | 3 |
| U|unknown | 20 | whole | 60 | 60 | 7 | 47 | 1 | 0 | 4 | 1 | 70 |
| CHK|c-labelled | 20 | whole | 60 | 60 | 14 | 36 | 4 | 0 | 5 | 1 | 320 |
| **total** | 227 primary + 18 H2 + 20 U + 20 CHK | | 753 | 409 | 258 | 84 | 39 | 0 | 19 | 9 | 5193 |

Every walked stratum reached its planned n_h (no shortfall, no surplus after retries). Replacements in walked strata:
A|T2 1 (size), A|T4 2 (E12, unreachable), D|arduino 1 (E4), H1|T2 4 (E4), H1|T3 12 (E4 10, unreachable 1, size 1),
H1|T4 24 (E4 14, unreachable 6, size 4). The eligible primary units are 227 (take-all 33 including the 4 flagged pilot
units eigen, hdf5, boostorg/filesystem, snappy; R 20; D 18; A 20; H1 136); supplementary H2 10 of 18; check strata U 7
of 60 and CHK 14 of 60 (of their first 20 ranks: U 4 OK, 14 E12, 2 unreachable; CHK 5 OK, 11 E12, 2 E4, 2 unreachable).
E1 (forks) was not tested (no host API in this session).

Eligible units: 74,566 C++ files, 24.6 million non-blank C++ lines.

## P1 and P2

258 eligible units, P1 and P2 facts produced in one pass per unit (`--level P1 --also-level P2`, hard limit 300 s for
both levels together; the facts deadline is set 100 s before the limit so that recording the remaining files and
writing both facts files fits; `run_units.py` kills a run 60 s after the limit as a backstop, which never happened in
the final pass). 250 units finished within the deadline; 8 reached it and have the remaining files recorded with
`reason: time_limit` (outcome `timeout`): abseil/abseil-cpp (193 of 863 files analysed), opencv/opencv (993/3154),
unicode-org/icu (1344/1409), ncbi/ncbi-cxx-toolkit-public (2734/6061), telegramdesktop/tdesktop (2269/3810),
coelckers/gzdoom (433/1951), zeldaret/tp (2726/2877), microsoft/win32metadata (1894/2722). Candidate site facts:
780,622 at P1, 788,415 at P2. Sum of pass wall time 4,282 s (about 37 min elapsed with two parallel units).
Every facts file sampled validates against `analyzers/common/ir.schema.json` and runs through the frozen engine
without internal errors.

## Cost

Walk (checkout and screen of 409 units, three parallel fetches): about 7 minutes. Final P1/P2 pass: about 37 minutes.
Disk: checkouts 5.7 GB (source only), facts and run metadata 181 MB, workspace 27 MB; size-capped units were fetched
once (largest transfer about 1.4 GB) and deleted.

## Deviations from the protocol and the plan

1. **Check strata processed whole means every listed row.** U and CHK list 60 rows each for 20 planned; following the
   brief ("check strata are processed whole") all 60 were processed and none replaced. The counts for the first 20
   ranks are given above, so either reading can be used.
2. **Pins.** Rows with a provisional pin were fetched at it (every such fetch succeeded at the pinned commit). Rows
   without a pin (beyond rank 1.5 n_h, 75 walked rows) were pinned to the remote HEAD at walk time (`pin_basis` in the
   CSV).
3. **Order of work.** The checkout and eligibility screen ran early in the session, in parallel with the front-end
   repairs (fetching does not depend on them); the screen applies the final rules (R-LANG with the `.h` rule;
   codebook v2 vendored/generated path and head-comment rules), only the comment scanner was later rewritten for
   speed (same rules). The P1/P2 facts were produced afterwards with the frozen front end 0.3.2.
4. **E4 counts non-blank lines** of C++ files outside vendored and generated files, as in the pilot (not the
   region frame's code lines, which are reported separately as `cpp_code_lines`).
5. **E3** compares with eligible units earlier in walk order across all C++ strata (take-all, R, D, A, H1, H2, U, CHK,
   then rank); the pilot units are not compared (they are excluded from the draw by D-026). No unit came close (all
   Jaccard values below 0.8).
6. **Size cap** is measured on the checked-out source after removing `.git` (300 MiB = 300 x 2^20 bytes); a fetch whose
   transfer exceeds 900 MiB would be aborted as size-capped (did not happen).
7. **Unreachable**: 19 URLs, retried once at the end: deleted or private GitHub repositories (authentication
   requests), and non-git URLs in U/CHK/A (SourceForge project pages, Aminet, release tarballs, a download page).
8. **Checkouts of ineligible and size-capped units were deleted** to save disk; their outcome, sizes and line counts are
   in the CSV.
9. **H2 (supplementary)**: 10 of 18 eligible under the protocol's E4 (5 below 300 lines, 2 unreachable, 1 size-capped);
   not replaced (no reserve; processed whole).
10. **P1 and P2 share one pass**: both `run.json` files report the same costs (`cost_note`), and files and functions
    are identical; P2 adds same-file declared types and table facts.
11. **Generated files are not analysed** (`reason: generated_excluded`, coordinator's robustness rule), files above
    1 MiB `size_cap`; both are recorded per file.
