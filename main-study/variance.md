# Quantities that size the main study

Code: `main-study/scripts/variance.py` (run after `region_frame.py`); output
`main-study/out/variance.json`. All figures are from the pilot against the adjudicated
reference; sample B (two random 50-line regions per eligible repository) is the only sample used
for variances of population quantities. Every estimate below rests on 16 to 28 repositories with
a traversal site; where a quantity cannot be estimated this file says so and names the planning
value used in `sampling-plan.md`.

Primary outcome throughout: share of traversal sites whose needed class is above single
(`pilot-estimates.md` §1).

## 1. Between- and within-repository variance

`var(phat_i)` = variance across repositories of the repository share estimated from the pilot's
two random regions (repositories with at least one traversal site in them); this is the unit
variance of the per-repository estimator for the pilot's region design and is the most
direct quantity the pilot gives. `S_b^2 (moments)` subtracts the mean binomial within-repository
variance `phat(1-phat)/n_i`; `S_b^2 (pairs)` = covariance of two sites in the same repository
but different regions (pairwise estimator, each repository weighted equally); `V_w (pooled)` =
mean of `pbar(1-pbar)/n_i` times the region clustering factor `1 + (t-1) rho_region`.

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| repositories with a traversal site / eligible | 16 / 37 | 20 / 32 | 17 / 37 | 28 / 34 |
| share above single (unweighted, sites) | 0.49 | 0.24 | 0.37 | 0.38 |
| var(phat_i), two random 50-line regions | **0.141** | **0.050** | **0.117** | **0.129** |
| S_b^2, moments | 0.114 | 0.035 | 0.111 | 0.116 |
| S_b^2, pairs (repositories with two regions holding sites) | -0.11 (3 repos) | -0.005 (4) | 0.019 (4) | 0.042 (11) |
| V_w, pooled model | 0.173 | 0.107 | 0.270 | 0.206 |
| intra-region correlation rho_region (pairs of regions) | 0.11 (11) | 0.08 (14) | 0.68 (8) | 0.50 (33) |
| intra-repository correlation, ANOVA over sites | -0.12 | 0.08 | 0.55 | 0.37 |

**The split between and within repositories cannot be estimated from the pilot.** Two regions per
repository, of which both hold a traversal site in only 3 to 11 repositories, cannot separate
the two components: the moment estimator ignores the clustering of sites in regions (biased
upwards), the pairwise estimator is negative in two languages, and the pooled within-variance
model exceeds the total. What the pilot does give is the total, `var(phat_i)` = 0.05 to 0.14.
**Planning values** (`sampling-plan.md` §2): `S_b^2 = 0.10` (close to the largest moment
estimate, which is biased upwards: conservative), plus a within-repository term computed from
the expected number of labelled sites under the main design; and, as a central alternative, the
observed `var(phat_i)` per language.

By frame domain and popularity tier (`out/variance.json`, `outcomes.above_single.by`), cells hold
2 to 14 repositories; `var(phat_i)` ranges from 0.001 (Rust A, 8 repositories) to 0.22 (C++ T1,
3 repositories). No ordering of domains or tiers is supported; the plan therefore uses one
`S_h` for all strata of a language (equal-`S` power allocation), and **does not use
outcome-based Neyman allocation over tiers**.

Secondary outcomes (`var(phat_i)`, largest of the four languages, used as their planning
values): multipass 0.077, random 0.086, bidirectional 0.015, index loop needing only a forward
pass 0.169 (9 or fewer repositories), contiguous source 0.183, constant-index share of access
sites 0.164, traversal share of all sites 0.155.

## 2. Intra-repository correlation and design effects

Design effect of the pilot estimate of the primary outcome, against two references: a simple
random sample of the same number of sites, and of the same number of repositories (unit
variance `var(phat_i)`); and Kish's weighting effect `n sum w^2 / (sum w)^2` over the
repositories used.

| weighting | | C++ | Rust | Swift | Julia |
|---|---|---|---|---|---|
| per repository | deff vs sites | 10.1 | 4.2 | 11.8 | 13.9 |
| | deff vs repositories | 6.6 | 4.7 | 9.7 | 3.6 |
| | Kish (weights) | 6.8 | 3.2 | 4.4 | 2.4 |
| per line of code | deff vs sites | 8.2 | 6.8 | 2.9 | 26.4 |
| | Kish (weights x L) | 4.8 | 12.6 | 4.0 | 3.7 |
| pooled per site | deff vs sites | 4.8 | 8.8 | 3.4 | 28.2 |

Two causes dominate, and the main design addresses both: (a) the pilot's equal allocation over
frame domains and tiers gives weights that differ by a factor of up to 10,000 between strata
(Kish 2.4 to 6.8 for the per-repository estimand; with the power allocation of the plan the
corresponding factor is 1.18 to 1.36, `sampling-plan.md` §4), and (b) sites cluster strongly in
regions (rho_region up to 0.68) and repositories (ANOVA ICC up to 0.55), so the per-site and
per-line estimands gain little from more sites per repository. The site-level design effect of
10 to 28 means a pilot of 39 to 189 sites carries the information of 4 to 13 independent sites.

## 3. Sites per region and regions per repository

Pilot regions (aligned 50-line blocks, about 40 non-blank lines):

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| reference sites per region | 2.48 | 1.83 | 1.15 | 5.52 |
| traversal sites per region | 0.55 | 1.05 | 0.57 | 2.95 |
| access sites per region | 1.93 | 0.78 | 0.58 | 2.56 |
| regions with no traversal site | 0.73 | 0.63 | 0.71 | 0.39 |
| traversal sites per region, given one | 2.05 | 2.79 | 1.95 | 4.85 |
| eligible repositories with no traversal site in their two regions | 0.57 | 0.38 | 0.54 | 0.18 |
| traversal sites per 1,000 lines (repository mean, weighted) | 17 | 22 | 22 | 70 |

The last-but-one row is the main inefficiency of the pilot's region design: up to 57% of
repositories contribute nothing to the per-repository estimate. Main-study regions (function
regions, `region-frame.md`) number a median of 151 (Julia) to 364 (C++) per pilot repository,
interquartile range 45 to 2,000, mean size 12.5 to 19.4 code lines.

Expected labelled traversal sites per main-study region, by proxy stratum (pilot blocks
calibrated to function regions, `sampling_plan.py:stratum_means`):

| stratum | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| R (proxy predicts a multipass or bidirectional traversal) | 3.4 | 3.5 | 4.2 | 6.4 |
| T (proxy predicts another traversal) | 1.4 | 1.3 | 1.5 | 2.1 |
| A (proxy predicts access sites only) | 0.15 | 0.86 | 0.13 | 0.80 |
| N (proxy predicts nothing) | 0.07 | 0.00 | 0.03 | 0.03 |

## 4. How informative the proxy is

### 4.1 Region level (stratifying regions inside a repository)

Correlation between P1 counts and reference counts over the 64 to 72 pilot regions:

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| traversal sites, Pearson / Spearman | 0.39 / 0.65 | 0.77 / 0.80 | 0.82 / 0.69 | 0.87 / 0.82 |
| traversal sites above single, Pearson / Spearman | 0.17 / 0.33 | 0.69 / 0.65 | 0.91 / 0.46 | 0.63 / 0.71 |
| multipass or bidirectional, Pearson | 0.08 | 0.61 | 0.91 | 0.61 |
| all sites, Pearson | 0.65 | 0.81 | 0.89 | 0.82 |

Variance reduction from the proxy strata R, T, A, N, for the linearised region value
`d = y - pbar n` that drives the variance of a repository's share (stratum shares `W_g` from the
pilot block frame; stratum variances from the sampled blocks):

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| W (R / T / A / N) | .06/.16/.16/.63 | .08/.31/.11/.50 | .03/.19/.14/.63 | .16/.40/.14/.30 |
| relative variance, proportional allocation | 0.94 | 0.66 | 0.22 | 0.84 |
| relative variance, Neyman allocation | 0.59 | 0.30 | 0.18 | 0.54 |
| relative variance of the traversal count, proportional | 0.75 | 0.68 | 0.33 | 0.77 |
| blocks with a labelled traversal site, R+T / A / N | 0.77 / 0.25 / 0.07 | 0.81 / 0.40 / 0.00 | 0.83 / 0.27 / 0.07 | 0.92 / 0.25 / 0.11 |

The proxy is informative for stratifying regions: optimal allocation over its strata cuts the
within-repository variance by 40 to 80%. It is not exhaustive: in C++ about 40% of the
traversal sites of a repository lie in regions where P1 predicts none (strata A and N), which
is why every repository must also have regions sampled outside R and T (D-019).
Sampled R blocks are 1 to 10 per language, so the stratum variances are rough.

### 4.2 Repository level (the two-phase question)

Correlation across repositories between the P1 share above single among P1 traversal records
(whole repository) and the label share from the two regions:

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| repositories | 16 | 20 | 16 | 28 |
| Pearson / Spearman | 0.42 / 0.39 | 0.13 / 0.16 | 0.24 / 0.30 | 0.42 / 0.42 |
| reliability of phat_i (S_b^2 / (S_b^2 + V_w)) | n/a | n/a | 0.77 | 0.77 |
| corrected for the unreliability of phat_i | n/a | n/a | 0.28 | 0.48 |
| traversal density, proxy vs labels, Pearson / Spearman | 0.20 / 0.30 | 0.43 / 0.55 | 0.32 / 0.05 | 0.68 / 0.53 |

The proxy explains at most about a quarter of the between-repository variance of the primary
outcome (r up to 0.48 after correction; 95% intervals for r with 16 to 28 repositories span
roughly ±0.4). It explains more of the variation in site density, which is not a primary
outcome. Consequence in `sampling-plan.md` §6: a larger proxy-only first phase is not worth it.

## 5. Eligibility and checkout

Pilot walk (D-012, no replacement), all 160 units:

| frame domain | C++ | Rust | Swift | Julia | pooled rate (planning) |
|---|---|---|---|---|---|
| R registry | 12/12 | 14/20 | 19/20 | 18/20 | 0.875 |
| D catalogue (C++) | 6/8 | – | – | – | 0.75 |
| A applications | 10/10 | 10/10 | 10/10 | 8/9 | 0.97 |
| H host level | 8/10 | 8/10 | 8/10 | 8/10 | 0.80 |
| U unknown language (C++, check stratum) | 1/10 | – | – | – | 0.10 |

Ineligibility reasons: E4 (below 300 lines) for all but one (Julia A, E12). Checkout failures:
0 of 160 (`NR-clone`); 95% upper bound 0.019 (rule of three), used as the planning
non-response rate 0.02. E1 (forks) was not tested in the pilot; E3 found no duplicates.

## 6. Cost per repository

Proxy levels, per eligible repository (`units-status.csv`; seconds, median / mean):

| level | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| P0 CPU | 0.2 / 10 | 0.3 / 0.8 | 0.1 / 0.5 | 0.2 / 51 |
| P1 CPU | 0.5 / 21 | 0.3 / 1.4 | 0.2 / 0.8 | 0.3 / 2.6 |
| P2 CPU | 0.5 / 21 | 0.4 / 1.4 | 0.1 / 0.8 | 0.3 / 2.6 |
| P1 CPU per 1,000 lines | 0.11 | 0.16 | 0.11 | 0.22 |
| P3 wall | 46 / 211 | 2.5 / 12 | 2.1 / 121 | 6 / 11 |
| F wall (attempted units) | 0.6 / 68 | 41 / 60 | 118 / 121 + 2.4 min macOS CI | 40 / 148 |

The syntax-level proxy costs well under a minute of CPU per repository even for the largest
pilot units; cloning and disk (6.8 GB for 160 pilot checkouts, about 43 MB per unit) cost more
than analysis. At main-study scale (about 1,000 units processed) checkouts must be deleted after
the region frame and proxy records are stored, or the 60 GB disk fills.

Labelling (answers files, minutes as reported by the labelling agents; not measured wall-clock):

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| sample-B region (50-line block), mean / median / 90th percentile | 5.4 / 2 / 14 | 5.9 / 3 / 14 | 3.6 / 2 / 8 | 11.9 / 10 / 25 |
| fit: minutes = a + b x reference sites in the region | 2.9 + 1.03 s | 2.7 + 1.72 s | 1.9 + 1.46 s | 7.1 + 0.86 s |
| sample-A task (one site) | 4.0 | 4.2 | 3.4 | 4.8 |

Expected labelling effort of a main-study region (fit applied to the expected sites of §3, one
region each from R, T and Q): about 4.5 (C++), 5.8 (Rust), 4.7 (Swift) and 9.6 (Julia) minutes,
so about 3,000 tasks are roughly 18,000 labeller-minutes (300 labeller-hours) including the
double-labelled quarter. Function regions longer than the pilot's blocks (parts of long
functions) need the whole function read; the fit does not cover that, so treat these figures
as lower bounds.

## 7. Label error (planning input for the double-labelled quarter)

Each pilot labeller against the adjudicated reference, sample-B regions, primary outcome
(`label_error` in `out/variance.json`): sensitivity 0.84 / 0.84 (C++ L1 / L2), 0.88 / 0.94
(Rust), 1.00 / 1.00 (Swift), 0.94 / 0.78 (Julia); specificity 0.85 / 0.80, 1.00 / 0.98,
1.00 / 0.96, 0.98 / 0.97; sites missed or added by one labeller change the site count by at most
5%. Optimistic, because the reference was adjudicated from these two labels.
