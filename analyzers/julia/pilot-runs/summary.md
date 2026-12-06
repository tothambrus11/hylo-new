# Pilot runs, Julia analyzer, all levels

One row per repository and level, from the `run.json` files beside this summary (written by `tools/run_pilot.sh`; regenerate with `tools/pilot_summary.py`). Times are wall-clock seconds of the whole `analyze` run on a 4-core machine shared with other teams; F times are with a warm package depot unless stated (first runs: `F.first-run.json`).

| Repository | Level | wall s | CPU s | peak MB | files seen/analysed/failed | records | build outcome | env / load / tests ran / passed | resolved / abstract / unreached | executed by tests |
|---|---|---|---|---|---|---|---|---|---|---|
| https://github.com/gregdmeyer/iqpwn | P0 | 0.19 | 0.18 | 29.5 | 9/9/0 | 192 |  |  |  |  |
| https://github.com/gregdmeyer/iqpwn | P1 | 0.28 | 0.24 | 29.8 | 9/9/0 | 180 |  |  |  |  |
| https://github.com/gregdmeyer/iqpwn | P2 | 0.21 | 0.26 | 29.8 | 9/9/0 | 180 |  |  |  |  |
| https://github.com/gregdmeyer/iqpwn | P3 | 5.08 | 4.8 | 365.1 | 9/9/0 | 180 | ok | False/stdlib-only/False/None | 0 / 86 / 90 of 176 (0 / 49 / 51 %) |  |
| https://github.com/gregdmeyer/iqpwn | F | 9.92 | 9.76 | 429.5 | 9/9/0 | 216 | ok | False/None/True/True | 49 / 20 / 107 of 176 (28 / 11 / 61 %) | 104 of 121 |
| https://github.com/benlauwens/resumablefunctions.jl | P0 | 0.19 | 0.25 | 29.4 | 24/24/0 | 528 |  |  |  |  |
| https://github.com/benlauwens/resumablefunctions.jl | P1 | 0.4 | 0.46 | 33.9 | 24/24/0 | 493 |  |  |  |  |
| https://github.com/benlauwens/resumablefunctions.jl | P2 | 0.46 | 0.52 | 33.9 | 24/24/0 | 488 |  |  |  |  |
| https://github.com/benlauwens/resumablefunctions.jl | P3 | 7.74 | 8.62 | 476.4 | 24/24/0 | 488 | ok | False/stdlib-only/False/None | 0 / 203 / 330 of 533 (0 / 38 / 62 %) |  |
| https://github.com/benlauwens/resumablefunctions.jl | F | 224.87 | 244.64 | 1693.0 | 24/24/0 | 511 | ok | True/True/True/True | 152 / 170 / 211 of 533 (29 / 32 / 40 %) | 196 of 343 |
| https://github.com/juliaservices/structutils.jl | P0 | 0.28 | 0.34 | 29.5 | 26/26/0 | 459 |  |  |  |  |
| https://github.com/juliaservices/structutils.jl | P1 | 0.58 | 0.64 | 42.5 | 26/26/0 | 383 |  |  |  |  |
| https://github.com/juliaservices/structutils.jl | P2 | 0.67 | 0.73 | 42.6 | 26/26/0 | 381 |  |  |  |  |
| https://github.com/juliaservices/structutils.jl | P3 | 6.01 | 6.02 | 399.9 | 26/26/0 | 381 | ok | False/stdlib-only/False/None | 4 / 134 / 285 of 423 (1 / 32 / 67 %) |  |
| https://github.com/juliaservices/structutils.jl | F | 222.2 | 241.53 | 2342.0 | 26/26/0 | 627 | ok | True/True/True/True | 123 / 119 / 181 of 423 (29 / 28 / 43 %) | 304 of 396 |
| https://github.com/kabume/topo_1d_phc | P0 | 0.32 | 0.38 | 29.4 | 11/11/0 | 1042 |  |  |  |  |
| https://github.com/kabume/topo_1d_phc | P1 | 3.37 | 3.42 | 54.0 | 11/11/0 | 1884 |  |  |  |  |
| https://github.com/kabume/topo_1d_phc | P2 | 3.39 | 3.4 | 54.0 | 11/11/0 | 1884 |  |  |  |  |
| https://github.com/kabume/topo_1d_phc | P3 | 7.68 | 7.49 | 352.6 | 11/11/0 | 1884 | ok | False/stdlib-only/False/None | 0 / 903 / 981 of 1884 (0 / 48 / 52 %) |  |
| https://github.com/kabume/topo_1d_phc | F | 3.52 | 3.41 | 54.0 | 11/11/0 | 1884 | other | False/False/False/None | 0 / 0 / 1884 of 1884 (0 / 0 / 100 %) |  |

## First F runs (cold package depot)

- https://github.com/benlauwens/resumablefunctions.jl: 228.39 s wall, instantiate 212.0 s, load+tests 15.5 s, outcome `ok`.
- https://github.com/juliaservices/structutils.jl: 223.91 s wall, instantiate 6.1 s, load+tests 216.5 s, outcome `partial` (LoadError: Test.TestSetException(1, 1, 0, 0, Union{Test.Error, Test.Fail}[Test.Fail(:test, "false", nothing, "false", nothing, :(#= /home/user/research-work/ana).
