# Main-study units after the walk: inclusion probabilities and weights

Produced by `sampling/scripts/finalise_units.py` for languages: rust, swift, julia. Output `main-study/units-final.csv` (565 eligible, checked-out units). Rules and formulas: the script's docstring and the section "Rules" below.

## rust

| stratum | role | N_h | planned n_h | listed | walked | outcomes | realised n_h | Nhat_h (elig.) | SE | Nhat if unreachable were eligible | w_i | arm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A\|T1 | primary | 3 | 3 | 3 | 3 | OK 3 | 3 | 3.0 | 0.0 | 3.0 | 1.00 | 2 |
| A\|T2 | primary | 25 | 5 | 15 | 7 | INEL-E4 2, OK 5 | 5 | 17.9 | 3.9 | 17.9 | 3.57 | 3 |
| A\|T3 | primary | 65 | 5 | 15 | 7 | INEL-E4 2, OK 5 | 5 | 46.4 | 11.3 | 46.4 | 9.29 | 3 |
| A\|T4 | primary | 178 | 5 | 15 | 5 | OK 5 | 5 | 178.0 | 0.0 | 178.0 | 35.60 | 3 |
| H1\|T1 | primary | 410 | 5 | 15 | 5 | OK 5 | 5 | 410.0 | 0.0 | 410.0 | 82.00 | 3 |
| H1\|T2 | primary | 3,737 | 5 | 15 | 5 | OK 5 | 5 | 3737.0 | 0.0 | 3737.0 | 747.40 | 3 |
| H1\|T3 | primary | 20,162 | 15 | 45 | 26 | INEL-E12 1, INEL-E4 9, NR-clone 1, OK 15 | 15 | 11631.9 | 1990.9 | 12407.4 | 775.46 | 8 |
| H1\|T4 | primary | 16,528 | 12 | 36 | 21 | INEL-E4 7, NR-clone 2, OK 12 | 12 | 9444.6 | 1827.8 | 11018.7 | 787.05 | 6 |
| R\|T1 | primary | 2,039 | 5 | 20 | 5 | OK 5 | 5 | 2039.0 | 0.0 | 2039.0 | 407.80 | 3 |
| R\|T2 | primary | 18,639 | 14 | 56 | 15 | INEL-E4 1, OK 14 | 14 | 17396.4 | 1242.1 | 17396.4 | 1242.60 | 7 |
| R\|T3 | primary | 82,862 | 42 | 168 | 52 | INEL-E4 4, NR-clone 6, OK 42 | 42 | 66927.0 | 4571.5 | 76488.0 | 1593.50 | 21 |
| R\|T4 | primary | 103,578 | 50 | 200 | 95 | INEL-E12 2, INEL-E4 28, NR-clone 15, OK 50 | 50 | 55605.0 | 5324.7 | 70869.2 | 1112.10 | 25 |
| TA | take-all | 28 | 28 | 28 | 28 | OK 28 | 28 | 28.0 | 0.0 | 28.0 | 1.00 | 14 |

Primary population (take-all + primary strata): realised 194 units (plan 196); weights 1.00 to 1593.50; Kish design effect of the weights 1.45 including take-all, 1.24 excluding take-all (plan's allocation deff 1.25, computed without take-all); sum of weights 167464.
Sensitivity (unreachable units as eligible non-respondents): Kish deff 1.46, sum of weights 194639.

Flags:

- R|T4: 1 size-capped unit(s) (697 MB) treated as eligible non-respondents; their weight is carried by the stratum's respondents

## swift

| stratum | role | N_h | planned n_h | listed | walked | outcomes | realised n_h | Nhat_h (elig.) | SE | Nhat if unreachable were eligible | w_i | arm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A\|T1 | primary | 18 | 5 | 15 | 5 | OK 5 | 5 | 18.0 | 0.0 | 18.0 | 3.60 | 3 |
| A\|T2 | primary | 158 | 5 | 15 | 5 | OK 5 | 5 | 158.0 | 0.0 | 158.0 | 31.60 | 3 |
| A\|T3 | primary | 623 | 5 | 15 | 8 | INEL-E4 3, OK 5 | 5 | 389.4 | 113.3 | 389.4 | 77.88 | 3 |
| A\|T4 | primary | 956 | 5 | 15 | 5 | OK 5 | 5 | 956.0 | 0.0 | 956.0 | 191.20 | 3 |
| H1\|T1 | primary | 727 | 5 | 15 | 5 | OK 5 | 5 | 727.0 | 0.0 | 727.0 | 145.40 | 3 |
| H1\|T2 | primary | 6,591 | 16 | 48 | 21 | INEL-E4 3, NP-size 1, NR-clone 1, OK 16 | 16 | 5335.6 | 577.8 | 5649.4 | 333.47 | 8 |
| H1\|T3 | primary | 32,737 | 52 | 156 | 72 | INEL-E4 17, NR-clone 3, OK 52 | 52 | 23643.4 | 1738.3 | 25007.4 | 454.68 | 26 |
| H1\|T4 | primary | 32,400 | 52 | 156 | 77 | INEL-E4 17, NR-clone 8, OK 52 | 52 | 21880.5 | 1738.2 | 25246.8 | 420.78 | 26 |
| R\|T1 | primary | 104 | 5 | 20 | 5 | OK 5 | 5 | 104.0 | 0.0 | 104.0 | 20.80 | 3 |
| R\|T2 | primary | 1,132 | 5 | 20 | 6 | INEL-E4 1, OK 5 | 5 | 943.3 | 188.2 | 943.3 | 188.67 | 3 |
| R\|T3 | primary | 5,083 | 13 | 52 | 15 | INEL-E4 2, OK 13 | 13 | 4405.3 | 461.1 | 4405.3 | 338.87 | 7 |
| R\|T4 | primary | 6,302 | 15 | 60 | 20 | INEL-E4 5, OK 15 | 15 | 4726.5 | 625.0 | 4726.5 | 315.10 | 8 |
| TA | take-all | 31 | 31 | 31 | 31 | INEL-E4 1, OK 30 | 30 | 30.0 | 0.0 | 30.0 | 1.00 | 16 |

Primary population (take-all + primary strata): realised 213 units (plan 214); weights 1.00 to 454.68; Kish design effect of the weights 1.34 including take-all, 1.15 excluding take-all (plan's allocation deff 1.18, computed without take-all); sum of weights 63317.
Sensitivity (unreachable units as eligible non-respondents): Kish deff 1.36, sum of weights 68361.

Flags:

- H1|T2: 1 size-capped unit(s) (465 MB) treated as eligible non-respondents; their weight is carried by the stratum's respondents
- TA: take-all census has 30 of 31 units (ineligible units not replaced)

## julia

| stratum | role | N_h | planned n_h | listed | walked | outcomes | realised n_h | Nhat_h (elig.) | SE | Nhat if unreachable were eligible | w_i | arm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A\|T1 | primary | 1 | 1 | 1 | 1 | OK 1 | 1 | 1.0 | 0.0 | 1.0 | 1.00 | 1 |
| A\|T2 | primary | 5 | 5 | 5 | 5 | NR-size 1, OK 4 | 4 | 5.0 | 0.0 | 5.0 | 1.25 | 2 |
| A\|T3 | primary | 7 | 5 | 7 | 5 | OK 5 | 5 | 7.0 | 0.0 | 7.0 | 1.40 | 3 |
| A\|T4 | primary | 28 | 5 | 15 | 6 | NR-clone 1, OK 5 | 5 | 23.3 | 4.1 | 28.0 | 4.67 | 3 |
| H1\|T1 | primary | 52 | 5 | 15 | 6 | INEL-E4 1, OK 5 | 5 | 43.3 | 8.2 | 43.3 | 8.67 | 3 |
| H1\|T2 | primary | 478 | 5 | 15 | 6 | INEL-E4 1, OK 5 | 5 | 398.3 | 79.2 | 398.3 | 79.67 | 3 |
| H1\|T3 | primary | 2,649 | 17 | 51 | 25 | INEL-E4 7, NR-clone 1, OK 17 | 17 | 1801.3 | 251.0 | 1907.3 | 105.96 | 9 |
| H1\|T4 | primary | 2,016 | 14 | 42 | 24 | INEL-E4 10, OK 14 | 14 | 1176.0 | 206.0 | 1176.0 | 84.00 | 7 |
| R\|T1 | primary | 100 | 5 | 20 | 6 | INEL-E4 1, OK 5 | 5 | 83.3 | 16.2 | 83.3 | 16.67 | 3 |
| R\|T2 | primary | 1,108 | 9 | 36 | 9 | OK 9 | 9 | 1108.0 | 0.0 | 1108.0 | 123.11 | 5 |
| R\|T3 | primary | 4,962 | 29 | 116 | 30 | INEL-E4 1, OK 29 | 29 | 4796.6 | 164.9 | 4796.6 | 165.40 | 15 |
| R\|T4 | primary | 6,201 | 34 | 136 | 40 | INEL-E4 6, OK 34 | 34 | 5270.8 | 353.4 | 5270.9 | 155.02 | 17 |
| TA | take-all | 25 | 25 | 25 | 25 | OK 25 | 25 | 25.0 | 0.0 | 25.0 | 1.00 | 13 |

Primary population (take-all + primary strata): realised 158 units (plan 163); weights 1.00 to 165.40; Kish design effect of the weights 1.51 including take-all, 1.27 excluding take-all (plan's allocation deff 1.27, computed without take-all); sum of weights 14739.
Sensitivity (unreachable units as eligible non-respondents): Kish deff 1.50, sum of weights 14850.

Flags:

- A|T1: only 1 eligible unit(s): within-stratum variance not estimable; collapse with a neighbouring stratum for variance estimation
- A|T2: exhausted before n_h (realised 4 of 5; listed 5, walked 5)
- A|T2: 1 size-capped unit(s) (316 MB) treated as eligible non-respondents; their weight is carried by the stratum's respondents

