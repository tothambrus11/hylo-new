# Main-study units after the walk: inclusion probabilities and weights

Produced by `sampling/scripts/finalise_units.py` for languages: cpp, rust, swift, julia. Output `main-study/units-final.csv` (823 eligible, checked-out units). Re-run with `--languages rust,swift,julia,cpp` when the C++ walk is final.

## Rules

- **Outcome classes.** `OK` = eligible respondent. `INEL-E3/E4/E12` = ineligible. `NR-clone`
  for a repository that failed twice with an authentication prompt or as a non-repository
  (deleted, private, not git) = **ineligible under E10** (a dead link is outside the
  population, design section 5 E10). The walks retried once at the end of the walk rather
  than after 24 hours (walk deviation): a repository that was only briefly unavailable would
  be misclassified as ineligible; with deleted/private repositories this is unlikely, and the
  sensitivity column "Nhat if unreachable were eligible" shows the alternative (unreachable
  units as eligible non-respondents). **Size-capped** units (source above 300 MB: Rust
  `NR-clone` with a size note, Swift `NP-size`, Julia `NR-size`) exist and pass every
  eligibility rule, so they are **eligible non-respondents**, absorbed by the weighting-class
  adjustment within their stratum (design 6.4). This assumes they resemble the stratum's
  respondents, which is doubtful for size-related outcomes (see flags).
- **Estimated eligible size** (plan section 9, design 6.4): `Nhat_h = N_h (P_h - I_h)/P_h`,
  `P_h` = units walked, `I_h` = ineligible (INEL and unreachable); exact `P_h - I_h` when the
  whole stratum was walked. `SE(Nhat_h) = N_h sqrt(phat(1-phat)/(P_h-1) (1-P_h/N_h))`.
- **Inclusion probability** `pi_i = r_h / Nhat_h` (`r_h` = realised eligible respondents),
  `w_i = 1/pi_i`; take-all `pi_i = 1`; within a stratum all respondents share one weight, and
  the weights sum to `Nhat_h`.
- **Full-level arm**: OK units numbered in rank order; number `s` in the arm if slot `s` is
  selected (`sample/full-arm-slots.csv`); if `r_h < n_h`, the `ceil(r_h/2)` slots with the
  smallest slot PRN among `1..r_h` (equivalently: the selected slots among `1..r_h`, trimmed
  or topped up in PRN order); take-all: the pre-drawn flag. `pi_full_i = pi_i x arm_h / r_h`.
- **L_i** = lines of the unit's language after E7 (vendored/generated removed), physical
  lines, from the status tables (`lines_after_e7`; C++ `kept_lines`). **D_i** = owner-filtered
  dependents from the main registry frames via the component files (Swift: not
  owner-filtered, bias B38); 0 outside registries and take-all.
- **Kish design effect** `n sum w^2 / (sum w)^2` over the primary population (take-all plus
  primary strata; supplementary H2 and check strata excluded), with and without the take-all
  units; the plan's allocation design effect (1.18 to 1.36) was computed without take-all.

## cpp

| stratum | role | N_h | planned n_h | listed | walked | outcomes | realised n_h | Nhat_h (elig.) | SE | Nhat if unreachable were eligible | w_i | arm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A\|T1 | primary | 29 | 5 | 15 | 5 | OK 5 | 5 | 29.0 | 0.0* | 29.0 | 5.80 | 3 |
| A\|T2 | primary | 255 | 5 | 15 | 6 | NP-size 1, OK 5 | 5 | 255.0 | 0.0* | 255.0 | 51.00 | 3 |
| A\|T3 | primary | 1,139 | 5 | 15 | 5 | OK 5 | 5 | 1139.0 | 0.0* | 1139.0 | 227.80 | 3 |
| A\|T4 | primary | 1,410 | 5 | 15 | 7 | INEL-E12 1, NR-clone 1, OK 5 | 5 | 1007.1 | 259.4 | 1208.6 | 201.43 | 3 |
| CHK\|c-labelled | check | 3,865 | 20 | 60 | 60 | INEL-E12 36, INEL-E4 4, NP-size 1, NR-clone 5, OK 14 | 14 | 966.2 | 216.2 | 1288.3 | 69.02 | 7 |
| D\|arduino | primary | 10,449 | 8 | 24 | 9 | INEL-E4 1, OK 8 | 8 | 9288.0 | 1160.5 | 9288.0 | 1161.00 | 4 |
| D\|ros2-jazzy | primary | 200 | 5 | 15 | 5 | OK 5 | 5 | 200.0 | 0.0* | 200.0 | 40.00 | 3 |
| D\|spack | primary | 1,403 | 5 | 15 | 5 | OK 5 | 5 | 1403.0 | 0.0* | 1403.0 | 280.60 | 3 |
| H1\|T1 | primary | 3,445 | 5 | 15 | 5 | OK 5 | 5 | 3445.0 | 0.0* | 3445.0 | 689.00 | 3 |
| H1\|T2 | primary | 32,010 | 17 | 51 | 21 | INEL-E4 4, OK 17 | 17 | 25912.9 | 2809.7 | 25912.9 | 1524.29 | 9 |
| H1\|T3 | primary | 148,109 | 56 | 168 | 68 | INEL-E4 10, NP-size 1, NR-clone 1, OK 56 | 56 | 124150.2 | 6661.5 | 126328.3 | 2216.97 | 28 |
| H1\|T4 | primary | 160,912 | 58 | 174 | 82 | INEL-E4 14, NP-size 4, NR-clone 6, OK 58 | 58 | 121665.2 | 7676.0 | 133439.2 | 2097.68 | 29 |
| H2\|all | supplementary | 3,118,018 | 18 | 18 | 18 | INEL-E4 5, NP-size 1, NR-clone 2, OK 10 | 10 | 1905455.4 | 368659.8 | 2251901.9 | 190545.54 | 5 |
| R\|T1 | primary | 18 | 5 | 15 | 5 | OK 5 | 5 | 18.0 | 0.0* | 18.0 | 3.60 | 3 |
| R\|T2 | primary | 162 | 5 | 15 | 5 | OK 5 | 5 | 162.0 | 0.0* | 162.0 | 32.40 | 3 |
| R\|T3 | primary | 720 | 5 | 15 | 5 | OK 5 | 5 | 720.0 | 0.0* | 720.0 | 144.00 | 3 |
| R\|T4 | primary | 900 | 5 | 15 | 5 | OK 5 | 5 | 900.0 | 0.0* | 900.0 | 180.00 | 3 |
| TA\|D | take-all | 33 | 33 | 33 | 33 | OK 33 | 33 | 33.0 | 0.0 | 33.0 | 1.00 | 17 |
| U\|unknown | check | 9,881 | 20 | 60 | 60 | INEL-E12 47, INEL-E4 1, NP-size 1, NR-clone 4, OK 7 | 7 | 1317.5 | 436.0 | 1976.2 | 188.21 | 4 |

Primary population (take-all + primary strata): realised 227 units (plan 227); weights 1.00 to 2216.97; Kish design effect of the weights 1.57 including take-all, 1.35 excluding take-all (plan's allocation deff 1.36, computed without take-all); sum of weights 290327.
Sensitivity (unreachable units as eligible non-respondents): Kish deff 1.58, sum of weights 304481.

`*` SE shown as 0 because no ineligible unit was observed among the units walked; the true uncertainty of the eligible share is not zero (rule of three: eligible share at least 1 - 3/P_h in such strata at 95%).

Flags:

- A|T2: 1 size-capped unit(s) (source 1361 MB) treated as eligible non-respondents; their weight is carried by the stratum's respondents, whose source totals 125 MB: per-repository estimates assume the capped units resemble the respondents; per-line estimates miss their lines entirely (their checkout size is 92% of the stratum's walked eligible checkout size; checkout size includes non-code assets, so this bounds the effect rather than measuring a line share)
- CHK|c-labelled: check stratum processed whole by design and not replaced (realised 14 eligible of 60 walked; planned n_h 20 is not a target)
- CHK|c-labelled: 1 size-capped unit(s) (source 732 MB) treated as eligible non-respondents; their weight is carried by the stratum's respondents, whose source totals 320 MB: per-repository estimates assume the capped units resemble the respondents; per-line estimates miss their lines entirely (their checkout size is 70% of the stratum's walked eligible checkout size; checkout size includes non-code assets, so this bounds the effect rather than measuring a line share)
- H1|T3: 1 size-capped unit(s) (source 427 MB) treated as eligible non-respondents; their weight is carried by the stratum's respondents, whose source totals 1111 MB: per-repository estimates assume the capped units resemble the respondents; per-line estimates miss their lines entirely (their checkout size is 28% of the stratum's walked eligible checkout size; checkout size includes non-code assets, so this bounds the effect rather than measuring a line share)
- H1|T4: 4 size-capped unit(s) (source 308, 476, 423, 823 MB) treated as eligible non-respondents; their weight is carried by the stratum's respondents, whose source totals 765 MB: per-repository estimates assume the capped units resemble the respondents; per-line estimates miss their lines entirely (their checkout size is 73% of the stratum's walked eligible checkout size; checkout size includes non-code assets, so this bounds the effect rather than measuring a line share)
- H2|all: supplementary stratum processed whole by design and not replaced (realised 10 eligible of 18 walked; planned n_h 18 is not a target)
- H2|all: 1 size-capped unit(s) (source 339 MB) treated as eligible non-respondents; their weight is carried by the stratum's respondents, whose source totals 3 MB: per-repository estimates assume the capped units resemble the respondents; per-line estimates miss their lines entirely (their checkout size is 99% of the stratum's walked eligible checkout size; checkout size includes non-code assets, so this bounds the effect rather than measuring a line share)
- U|unknown: check stratum processed whole by design and not replaced (realised 7 eligible of 60 walked; planned n_h 20 is not a target)
- U|unknown: 1 size-capped unit(s) (source 351 MB) treated as eligible non-respondents; their weight is carried by the stratum's respondents, whose source totals 70 MB: per-repository estimates assume the capped units resemble the respondents; per-line estimates miss their lines entirely (their checkout size is 83% of the stratum's walked eligible checkout size; checkout size includes non-code assets, so this bounds the effect rather than measuring a line share)

## rust

| stratum | role | N_h | planned n_h | listed | walked | outcomes | realised n_h | Nhat_h (elig.) | SE | Nhat if unreachable were eligible | w_i | arm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A\|T1 | primary | 3 | 3 | 3 | 3 | OK 3 | 3 | 3.0 | 0.0 | 3.0 | 1.00 | 2 |
| A\|T2 | primary | 25 | 5 | 15 | 7 | INEL-E4 2, OK 5 | 5 | 17.9 | 3.9 | 17.9 | 3.57 | 3 |
| A\|T3 | primary | 65 | 5 | 15 | 7 | INEL-E4 2, OK 5 | 5 | 46.4 | 11.3 | 46.4 | 9.29 | 3 |
| A\|T4 | primary | 178 | 5 | 15 | 5 | OK 5 | 5 | 178.0 | 0.0* | 178.0 | 35.60 | 3 |
| H1\|T1 | primary | 410 | 5 | 15 | 5 | OK 5 | 5 | 410.0 | 0.0* | 410.0 | 82.00 | 3 |
| H1\|T2 | primary | 3,737 | 5 | 15 | 5 | OK 5 | 5 | 3737.0 | 0.0* | 3737.0 | 747.40 | 3 |
| H1\|T3 | primary | 20,162 | 15 | 45 | 26 | INEL-E12 1, INEL-E4 9, NR-clone 1, OK 15 | 15 | 11631.9 | 1990.9 | 12407.4 | 775.46 | 8 |
| H1\|T4 | primary | 16,528 | 12 | 36 | 21 | INEL-E4 7, NR-clone 2, OK 12 | 12 | 9444.6 | 1827.8 | 11018.7 | 787.05 | 6 |
| R\|T1 | primary | 2,039 | 5 | 20 | 5 | OK 5 | 5 | 2039.0 | 0.0* | 2039.0 | 407.80 | 3 |
| R\|T2 | primary | 18,639 | 14 | 56 | 15 | INEL-E4 1, OK 14 | 14 | 17396.4 | 1242.1 | 17396.4 | 1242.60 | 7 |
| R\|T3 | primary | 82,862 | 42 | 168 | 52 | INEL-E4 4, NR-clone 6, OK 42 | 42 | 66927.0 | 4571.5 | 76488.0 | 1593.50 | 21 |
| R\|T4 | primary | 103,578 | 50 | 200 | 95 | INEL-E12 2, INEL-E4 28, NR-clone 15, OK 50 | 50 | 55605.0 | 5324.7 | 70869.2 | 1112.10 | 25 |
| TA | take-all | 28 | 28 | 28 | 28 | OK 28 | 28 | 28.0 | 0.0 | 28.0 | 1.00 | 14 |

Primary population (take-all + primary strata): realised 194 units (plan 196); weights 1.00 to 1593.50; Kish design effect of the weights 1.45 including take-all, 1.24 excluding take-all (plan's allocation deff 1.25, computed without take-all); sum of weights 167464.
Sensitivity (unreachable units as eligible non-respondents): Kish deff 1.46, sum of weights 194639.

`*` SE shown as 0 because no ineligible unit was observed among the units walked; the true uncertainty of the eligible share is not zero (rule of three: eligible share at least 1 - 3/P_h in such strata at 95%).

Flags:

- R|T4: 1 size-capped unit(s) (source 697 MB) treated as eligible non-respondents; their weight is carried by the stratum's respondents, whose source totals 485 MB: per-repository estimates assume the capped units resemble the respondents; per-line estimates miss their lines entirely (their checkout size is 59% of the stratum's walked eligible checkout size; checkout size includes non-code assets, so this bounds the effect rather than measuring a line share)

## swift

| stratum | role | N_h | planned n_h | listed | walked | outcomes | realised n_h | Nhat_h (elig.) | SE | Nhat if unreachable were eligible | w_i | arm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A\|T1 | primary | 18 | 5 | 15 | 5 | OK 5 | 5 | 18.0 | 0.0* | 18.0 | 3.60 | 3 |
| A\|T2 | primary | 158 | 5 | 15 | 5 | OK 5 | 5 | 158.0 | 0.0* | 158.0 | 31.60 | 3 |
| A\|T3 | primary | 623 | 5 | 15 | 8 | INEL-E4 3, OK 5 | 5 | 389.4 | 113.3 | 389.4 | 77.88 | 3 |
| A\|T4 | primary | 956 | 5 | 15 | 5 | OK 5 | 5 | 956.0 | 0.0* | 956.0 | 191.20 | 3 |
| H1\|T1 | primary | 727 | 5 | 15 | 5 | OK 5 | 5 | 727.0 | 0.0* | 727.0 | 145.40 | 3 |
| H1\|T2 | primary | 6,591 | 16 | 48 | 21 | INEL-E4 3, NP-size 1, NR-clone 1, OK 16 | 16 | 5335.6 | 577.8 | 5649.4 | 333.47 | 8 |
| H1\|T3 | primary | 32,737 | 52 | 156 | 72 | INEL-E4 17, NR-clone 3, OK 52 | 52 | 23643.4 | 1738.3 | 25007.4 | 454.68 | 26 |
| H1\|T4 | primary | 32,400 | 52 | 156 | 77 | INEL-E4 17, NR-clone 8, OK 52 | 52 | 21880.5 | 1738.2 | 25246.8 | 420.78 | 26 |
| R\|T1 | primary | 104 | 5 | 20 | 5 | OK 5 | 5 | 104.0 | 0.0* | 104.0 | 20.80 | 3 |
| R\|T2 | primary | 1,132 | 5 | 20 | 6 | INEL-E4 1, OK 5 | 5 | 943.3 | 188.2 | 943.3 | 188.67 | 3 |
| R\|T3 | primary | 5,083 | 13 | 52 | 15 | INEL-E4 2, OK 13 | 13 | 4405.3 | 461.1 | 4405.3 | 338.87 | 7 |
| R\|T4 | primary | 6,302 | 15 | 60 | 20 | INEL-E4 5, OK 15 | 15 | 4726.5 | 625.0 | 4726.5 | 315.10 | 8 |
| TA | take-all | 31 | 31 | 31 | 31 | INEL-E4 1, OK 30 | 30 | 30.0 | 0.0 | 30.0 | 1.00 | 16 |

Primary population (take-all + primary strata): realised 213 units (plan 214); weights 1.00 to 454.68; Kish design effect of the weights 1.34 including take-all, 1.15 excluding take-all (plan's allocation deff 1.18, computed without take-all); sum of weights 63317.
Sensitivity (unreachable units as eligible non-respondents): Kish deff 1.36, sum of weights 68361.

`*` SE shown as 0 because no ineligible unit was observed among the units walked; the true uncertainty of the eligible share is not zero (rule of three: eligible share at least 1 - 3/P_h in such strata at 95%).

Flags:

- H1|T2: 1 size-capped unit(s) (source 465 MB) treated as eligible non-respondents; their weight is carried by the stratum's respondents, whose source totals 107 MB: per-repository estimates assume the capped units resemble the respondents; per-line estimates miss their lines entirely (their checkout size is 81% of the stratum's walked eligible checkout size; checkout size includes non-code assets, so this bounds the effect rather than measuring a line share)
- TA: take-all census has 30 of 31 units (ineligible units not replaced)

## julia

| stratum | role | N_h | planned n_h | listed | walked | outcomes | realised n_h | Nhat_h (elig.) | SE | Nhat if unreachable were eligible | w_i | arm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A\|T1 | primary | 1 | 1 | 1 | 1 | OK 1 | 1 | 1.0 | 0.0 | 1.0 | 1.00 | 1 |
| A\|T2 | primary | 5 | 5 | 5 | 5 | NR-size 1, OK 4 | 4 | 5.0 | 0.0 | 5.0 | 1.25 | 2 |
| A\|T3 | primary | 7 | 5 | 7 | 5 | OK 5 | 5 | 7.0 | 0.0* | 7.0 | 1.40 | 3 |
| A\|T4 | primary | 28 | 5 | 15 | 6 | NR-clone 1, OK 5 | 5 | 23.3 | 4.1 | 28.0 | 4.67 | 3 |
| H1\|T1 | primary | 52 | 5 | 15 | 6 | INEL-E4 1, OK 5 | 5 | 43.3 | 8.2 | 43.3 | 8.67 | 3 |
| H1\|T2 | primary | 478 | 5 | 15 | 6 | INEL-E4 1, OK 5 | 5 | 398.3 | 79.2 | 398.3 | 79.67 | 3 |
| H1\|T3 | primary | 2,649 | 17 | 51 | 25 | INEL-E4 7, NR-clone 1, OK 17 | 17 | 1801.3 | 251.0 | 1907.3 | 105.96 | 9 |
| H1\|T4 | primary | 2,016 | 14 | 42 | 24 | INEL-E4 10, OK 14 | 14 | 1176.0 | 206.0 | 1176.0 | 84.00 | 7 |
| R\|T1 | primary | 100 | 5 | 20 | 6 | INEL-E4 1, OK 5 | 5 | 83.3 | 16.2 | 83.3 | 16.67 | 3 |
| R\|T2 | primary | 1,108 | 9 | 36 | 9 | OK 9 | 9 | 1108.0 | 0.0* | 1108.0 | 123.11 | 5 |
| R\|T3 | primary | 4,962 | 29 | 116 | 30 | INEL-E4 1, OK 29 | 29 | 4796.6 | 164.9 | 4796.6 | 165.40 | 15 |
| R\|T4 | primary | 6,201 | 34 | 136 | 40 | INEL-E4 6, OK 34 | 34 | 5270.8 | 353.4 | 5270.9 | 155.02 | 17 |
| TA | take-all | 25 | 25 | 25 | 25 | OK 25 | 25 | 25.0 | 0.0 | 25.0 | 1.00 | 13 |

Primary population (take-all + primary strata): realised 158 units (plan 163); weights 1.00 to 165.40; Kish design effect of the weights 1.51 including take-all, 1.27 excluding take-all (plan's allocation deff 1.27, computed without take-all); sum of weights 14739.
Sensitivity (unreachable units as eligible non-respondents): Kish deff 1.50, sum of weights 14850.

`*` SE shown as 0 because no ineligible unit was observed among the units walked; the true uncertainty of the eligible share is not zero (rule of three: eligible share at least 1 - 3/P_h in such strata at 95%).

Flags:

- A|T1: only 1 eligible unit(s), but the stratum is a census (N_h = 1): no sampling variance; for variance software that needs two units per stratum, treat it as a certainty stratum
- A|T2: exhausted before n_h (realised 4 of 5; listed 5, walked 5)
- A|T2: 1 size-capped unit(s) (source 316 MB) treated as eligible non-respondents; their weight is carried by the stratum's respondents, whose source totals 29 MB: per-repository estimates assume the capped units resemble the respondents; per-line estimates miss their lines entirely (their checkout size is 92% of the stratum's walked eligible checkout size; checkout size includes non-code assets, so this bounds the effect rather than measuring a line share)

## Realised sizes against the plan (section 4.1)

| language | primary realised (incl. take-all) | plan | Kish deff of weights excl. take-all | plan deff | incl. take-all |
|---|---|---|---|---|---|
| cpp | 227 | 227 | 1.35 | 1.36 | 1.57 |
| rust | 194 | 196 | 1.24 | 1.25 | 1.45 |
| swift | 213 | 214 | 1.15 | 1.18 | 1.34 |
| julia | 158 | 163 | 1.27 | 1.27 | 1.51 |

Strata whose realised size differs from the plan, with the reason:

- cpp CHK|c-labelled: realised 14, plan 20: check stratum, all 60 listed rows processed, not replaced: 14 eligible
- cpp H2|all: realised 10, plan 18: supplementary stratum processed whole (no reserve): 10 eligible of 18
- cpp U|unknown: realised 7, plan 20: check stratum, all 60 listed rows processed, not replaced: 7 eligible
- rust A|T1: realised 3, plan 5: stratum has N_h = 3 < 5 planned; taken whole at the draw (all 3 eligible)
- swift TA: realised 30, plan 31: take-all census: apple/swift-nio-zlib-support INEL-E4 (23 Swift lines), not replaced
- julia A|T1: realised 1, plan 5: stratum has N_h = 1 < 5 planned; taken whole at the draw
- julia A|T2: realised 4, plan 5: N_h = 5, listed whole without reserve; rank 3 size-capped (316 MB), so r_h = 4

Full-level arm: applied by OK number as defined in `sample/README.md`. The Swift walk's `full_arm` column agrees on every unit; the Julia walk's agrees except in A|T2, where it flagged 3 of the 4 units (the selected slots among 1..4 without trimming); the README rule trims to ceil(4/2) = 2 in slot-PRN order, and this file follows the README.

## Units with partial syntax-level facts (time limit)

Kept in the sample (eligibility does not depend on facts); their region frames cover only the analysed files, so regions are drawn from that part and estimates for these units describe the analysed files only (a coverage gap within the unit, reported per unit):

| language | stratum | unit | files analysed / seen (P1) | L_i | w_i |
|---|---|---|---|---|---|
| cpp | A\|T1 | https://github.com/telegramdesktop/tdesktop | 2269 / 3810 | 1410604 | 5.8 |
| cpp | A\|T2 | https://github.com/coelckers/gzdoom | 433 / 1951 | 669280 | 51 |
| cpp | A\|T3 | https://github.com/zeldaret/tp | 2726 / 2877 | 989132 | 227.8 |
| cpp | H1\|T1 | https://github.com/microsoft/win32metadata | 1894 / 2722 | 4758341 | 689 |
| cpp | R\|T4 | https://github.com/ncbi/ncbi-cxx-toolkit-public | 2734 / 6061 | 2342226 | 180 |
| cpp | TA\|D | https://github.com/abseil/abseil-cpp | 193 / 863 | 261190 | 1 |
| cpp | TA\|D | https://github.com/opencv/opencv | 993 / 3154 | 1019664 | 1 |
| cpp | TA\|D | https://github.com/unicode-org/icu | 1344 / 1409 | 711183 | 1 |

