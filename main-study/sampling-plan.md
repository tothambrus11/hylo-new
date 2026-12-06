# Main-study sampling plan

Status: plan for the pre-registration (`preregistration.md`), built on `sampling/design.md`
(v3) and decisions D-018 to D-024. Calculations: `main-study/scripts/sampling_plan.py`
(output `main-study/out/sampling_plan.json`), from `out/variance.json` and
`out/region_frame.json`. Estimators: `main-study/analysis/estimators.py`.

## 1. Decisions in one page

| item | decision | section |
|---|---|---|
| sizing outcome | per language, share of traversal sites whose needed class is above single, per-repository weighting; target 95% half-width 0.05 | 3 |
| labelled repositories | C++ 227, Rust 196, Swift 214, Julia 163 eligible repositories (including take-all), allocated over languages to equalise the half-width | 4 |
| repositories processed (phase 1) | expected 281 / 233 / 263 / 194 draws including ineligible and unreachable units; cap 500 not binding | 4.3 |
| strata | frame domain x popularity tier (R, D for C++, A, H; T1-T4), H split H1/H2, C++ U check stratum, plus a take-all stratum by dependents | 4.1 |
| take-all | top K by dependents D_i: C++ 33, Rust 28, Swift 31, Julia 25 (15% cap; holds 30%, 50%, 46%, 36% of D) | 4.2 |
| allocation over strata | power allocation n_h proportional to N_h^0.75, at least 5 per stratum (not the provisional 50/25/25 split) | 4.1 |
| regions per repository | 3: one each from proxy strata R, T and Q = A u N (slots of empty strata go to T, then Q) | 5 |
| larger proxy-only first phase | not adopted: the proxy explains too little between-repository variation | 6 |
| labelling | 2,400 regions, a random quarter (600) labelled twice: 3,000 tasks | 7 |
| full-level arm | random half of the labelled repositories per stratum (D-022) | 8 |
| precision bought | primary outcome, per repository: 0.073 (conservative planning) or 0.038 to 0.069 (central); 0.05 needs about 5,900 tasks, 0.03 about 15,700 tasks and 850 to 1,200 labelled repositories per language | 3 |

## 2. Planning values and why

The pilot cannot estimate several inputs (`variance.md`). Each is replaced by a stated value.

| input | value | reason |
|---|---|---|
| between-repository variance of p_i, S_b^2 | 0.10 | pilot moment estimates 0.035 to 0.116, biased upwards (they ignore clustering of sites in regions); pairwise estimates are near 0 or negative; 0.10 errs on the side of more repositories |
| within-repository variance of phat_i | 0.24 x 1.5 / E[labelled traversal sites per repository] | binomial with p = 0.4 (worst plausible share), intra-region correlation 0.5 (pilot 0.08 to 0.68) |
| labelled traversal sites per repository (3 regions) | C++ 4.2, Rust 4.4, Swift 4.0, Julia 8.0 | pilot blocks by proxy stratum, scaled to function regions (`variance.md` §3) |
| resulting unit variance S_u^2 (conservative) | C++ 0.185, Rust 0.182, Swift 0.189, Julia 0.145 | sum of the two lines above |
| central alternative S_u^2 | pilot var(phat_i): 0.141, 0.050, 0.117, 0.129 | observed with two random 50-line blocks, a design with fewer sites per repository than the planned one |
| share of labelled repositories with no traversal site | C++ 0.07, Rust 0.03, Swift 0.12, Julia 0.04 | Poisson model of the R/T/Q allocation from the same stratum means; pilot (two random blocks) 0.18 to 0.57 |
| eligibility rate | R 0.875, D 0.75, A 0.97, H 0.80, U 0.10 | pooled pilot walk, all languages (`variance.md` §5) |
| unreachable (`NR-clone`) | 0.02 | pilot 0 of 160; rule-of-three upper bound |
| between-stratum differences of S_h | none (equal S_h) | pilot cells of 2 to 14 repositories show no supported ordering |

## 3. Precision: what the caps buy, what 0.05 and 0.03 would need

Half-width of the 95% interval of the primary outcome under the plan of §4-§5 (per-repository
weighting; `deff` = design effect of the stratum allocation for this estimand; `n_eff` = labelled
non-take-all repositories with at least one traversal site):

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| labelled repositories (non-take-all + take-all) | 194 + 33 | 168 + 28 | 183 + 31 | 138 + 25 |
| deff of the allocation (per repository) | 1.36 | 1.25 | 1.18 | 1.27 |
| half-width, conservative S_u^2 | **0.073** | **0.073** | **0.073** | **0.073** |
| half-width, central S_u^2 | 0.064 | 0.038 | 0.057 | 0.069 |
| labelled repositories for 0.05 (conservative / central) | 451 / 351 | 388 / 126 | 422 / 273 | 321 / 288 |
| regions for 0.05 (conservative / central) | 1,354 / 1,054 | 1,163 / 378 | 1,266 / 818 | 963 / 864 |
| labelled repositories for 0.03 (conservative) | 1,195 | 1,027 | 1,117 | 847 |
| regions for 0.03 (conservative / central) | 3,584 / 2,753 | 3,081 / 902 | 3,351 / 2,107 | 2,542 / 2,267 |

- **The caps buy 0.07, not 0.05,** under conservative planning (between 0.04 and 0.07 under the
  central values). The binding cap is the 3,000 labelling tasks; the 500-repository phase-1 cap
  is not reached.
- **0.05 per language** needs about 4,750 regions (5,900 tasks with the double-labelled quarter)
  under conservative planning, or about 3,100 regions (3,900 tasks) under the central values.
  Phase 1 would then process 376 to 529 units per language, at or slightly above the cap for C++.
- **0.03 per language** needs about 12,600 regions (15,700 tasks) and 850 to 1,200 labelled
  repositories per language, so 1,000 to 1,400 processed units: the phase-1 cap would have to be
  raised to about 1,400 per language.
- **Recommendation.** Run the plan as capped, and pre-register the half-width it will achieve,
  not 0.05. If the budget can grow, the next tasks go to more repositories at three regions each
  (never to more regions per repository, §5), equalising half-widths over languages. An interim
  variance check after the first 40% of regions (preregistration §9) re-estimates S_u^2 with the
  actual design; if the central values hold, the capped plan reaches 0.04 to 0.07.

Half-widths for the other primary outcomes and the rare classes (per repository, the same plan;
planning S_u^2 = largest pilot var(phat_i) over languages):

| outcome | planning S_u^2 | C++ | Rust | Swift | Julia |
|---|---|---|---|---|---|
| class above single (primary) | 0.141 | 0.064 | 0.064 | 0.063 | 0.072 |
| class multipass | 0.117 | 0.058 | 0.059 | 0.057 | 0.066 |
| class random | 0.086 | 0.050 | 0.050 | 0.049 | 0.056 |
| class bidirectional (rare) | 0.015 | 0.021 | 0.021 | 0.020 | 0.023 |
| source contiguous_growable (U1) | 0.183 | 0.073 | 0.073 | 0.072 | 0.082 |
| constant-index share of access sites (D-020) | 0.164 | 0.069 | 0.069 | 0.068 | 0.078 |
| traversal share of all sites | 0.155 | 0.067 | 0.068 | 0.066 | 0.076 |
| index loops needing only a forward pass (U6; about 35% of repositories contribute) | 0.169 | 0.119 | 0.119 | 0.117 | 0.134 |

Rare classes: a half-width of 0.02 around a share near 0.02 means the bidirectional class (and
`reverse_step` direction, `ordered` position, `stable` stability) can be bounded but not
estimated with relative precision; the R stratum oversamples their regions (`region-frame.md`
§3.4) so that their composition (which operations, which sources) can be described from 100 or
more sites per language, as counts with weights, not as precise shares.

Other weightings (primary outcome, conservative): per line of code 0.16 (Rust) to 0.41 (Swift),
because lines are extremely concentrated (pilot CV^2 of L_i up to 12.5 within a frame domain); per
dependents over the registry 0.24 to 0.42, because dependents outside the take-all stratum are
heavy-tailed; per dependents **within the take-all stratum** (the libraries holding 30 to 50% of
all dependents, a census) 0.09 to 0.14. These two weightings are reported as secondary
estimands with their (wide) intervals; their precision cannot be bought within the caps without
sacrificing the per-repository estimand, because they need size- or dependents-proportional
selection that inflates the per-repository design effect.

## 4. Repository sample

### 4.1 Frames, strata, allocation

- **Frames** as in `sampling/design.md` §3 and §12, re-snapshotted at the main freeze date:
  R (crates.io, Swift Package Index, Julia General, Conan Center + vcpkg), D (C++ catalogues:
  Spack, Arduino, ROS 2), A (application sources), H (host level: H1 = the 2022 snapshot
  star-tiered; H2 = creation-event hash sample 2022-07 to 2025-09, design R2), U (C++
  language-unknown check stratum). Priority R > D > A > H; pilot units removed by canonical URL
  before the draw (outcome `PILOT` if one recurs).
- **Strata**: frame domain x popularity tier T1 (top 1%), T2 (1 to 10%), T3 (10 to 50%), T4 (bottom
  50%), tiers within each frame domain; D by catalogue; H1 and H2 separately (H2 untiered or by
  creation year); plus the take-all stratum (§4.2). Provisional domain is an implicit stratum
  (sort order in the systematic draw of design §4); first-release year (B30) likewise for Rust.
- **Allocation**: after the take-all stratum, `n_h` proportional to `N_h^0.75` (power allocation,
  design §6.3 with q = 0.75 instead of 0.5), at least 5 per stratum, `n_h <= N_h`. Reason, with
  the frame sizes of the pilot frames (`units.csv` `N_h`):

| allocation (non-take-all part, final sample sizes) | deff per repository: C++ / Rust / Swift / Julia | deff per line of code | share of the sample in H (C++ / Swift) |
|---|---|---|---|
| proportional (q = 1) | 1.33 / 1.21 / 1.15 / 1.26 | 38 / 5.8 / 48 / 8.3 | 0.72 / 0.72 |
| **power q = 0.75 (adopted)** | 1.36 / 1.25 / 1.18 / 1.27 | 37 / 6.3 / 36 / 7.7 | 0.70 / 0.68 |
| power q = 0.5 (design.md provisional) | 1.50 / 1.39 / 1.36 / 1.38 | 37 / 7.2 / 28 / 7.1 | 0.68 / 0.60 |
| 50/25/25 over R(+D)/A/H, q = 0.5 inside | 4.27 / 1.69 / 3.21 / 1.52 | 12 / 8.8 / 15 / 9.7 | 0.25 / 0.25 |

The per-repository estimand is dominated by host-level repositories in C++ (92% of frame units)
and Swift (83%); the provisional 50/25/25 split would triple the C++ and Swift variance of the
primary estimand (deff 4.3 and 3.2). q = 0.75 keeps the per-repository design effect within 1.4,
costs 1 to 3% against proportional allocation, lowers the Swift per-line design effect by a
quarter, and puts at least 5 repositories in every stratum (so every frame domain and tier has a
within-stratum variance). All rows are computed after the take-all stratum; the per-line design
effect is large under every allocation (§3).

- **Allocation per stratum (labelled eligible repositories)**:

| stratum | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| R T1 / T2 / T3 / T4 | 5 / 5 / 5 / 5 | 5 / 14 / 42 / 50 | 5 / 5 / 13 / 15 | 5 / 9 / 29 / 34 |
| D arduino / ros2 / spack | 8 / 5 / 5 | – | – | – |
| A T1 / T2 / T3 / T4 | 5 / 5 / 5 / 5 | 5 / 5 / 5 / 5 | 5 / 5 / 5 / 5 | 5 / 5 / 5 / 5 (A T1 has N = 1: take-all) |
| H T1 / T2 / T3 / T4 | 5 / 17 / 56 / 58 | 5 / 5 / 15 / 12 | 5 / 16 / 52 / 52 | 5 / 5 / 17 / 14 |
| take-all by D | 33 | 28 | 31 | 25 |
| total labelled | 227 | 196 | 214 | 163 |

H's allocation is split between H1 and H2 in proportion to their estimated eligible sizes once
the H2 yield is measured at the frame build (design R2), at least 5 in H2 where H2 yields 5
eligible units; if it does not (expected for Swift and Julia), H2 is recorded as a coverage gap
(B35). The C++ U check stratum is drawn as in the pilot (20 units, kept if eligible, weighted).
Strata whose frame holds fewer units than allocated are taken whole (certainty).

### 4.2 Take-all stratum (per-dependents weighting)

Registry units ranked by owner-filtered dependents `D_i` (design §1.3); `K` = the smallest number
holding 50% of total `D`, capped at 15% of the language's labelled sample:

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| K for 50% of D | 107 (registry packages, not yet aggregated to repositories) | 28 | 38 | 51 |
| K adopted (15% cap) | 33 | 28 | 31 | 25 |
| share of D in the take-all stratum | 0.30 | 0.50 | 0.46 | 0.36 |
| largest single unit's share of D | 0.02 | 0.07 | 0.04 | 0.04 |

Take-all units get three regions like every other unit; six were tested and change the
per-dependents half-width by less than 0.001, because its variance comes from the sampled
registry tail (`dep_m3`, `dep_m6` in `out/sampling_plan.json`). C++ `K` must be recomputed on
repository units after the C++ frame aggregates packages to repositories (design R4).

### 4.3 Walking the order; inflation for ineligible and unreachable units

Within each stratum units are processed in PRN order (design §6.4): ineligible (`INEL-Ek`) and
unreachable (`NR-clone`) units are replaced by the next unit, `BUILD-FAIL` is an outcome and is
never replaced, `PILOT` is replaced. The walk stops when the stratum has `n_h` eligible,
cloned units. Expected units processed = `n_h / (e_fd (1 - 0.02))`:

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| expected units processed (including take-all) | 281 | 233 | 263 | 194 |
| of the 500 phase-1 cap | 56% | 47% | 53% | 39% |

The take-all stratum is not walked: every unit is processed and an ineligible take-all unit is
recorded and not replaced (its stratum is a census).

## 5. Regions per repository and their allocation over proxy strata

**Three regions per repository**: one simple random draw from each of the proxy strata R, T and
Q = A u N of the repository's region frame (`region-frame.md`). If R is empty its slot goes to T
(then Q); if T is empty, to Q (then R); a repository with fewer than three regions is labelled
whole. Comparison at a fixed 600 regions per language (variance of the primary estimand x 10^4,
for three values of the unknown S_b^2; P(no site) = probability that a labelled repository has
no traversal site in its regions):

| design | C++ (S_b^2 = .03 / .06 / .10; P(no site)) | Rust | Swift | Julia |
|---|---|---|---|---|
| m = 2: one region from P = R u T, one from Q; 300 repositories | 10.1 / 11.3 / 13.0; 0.21 | 9.7 / 11.0 / 12.6; 0.19 | 11.0 / 12.3 / 14.1; 0.24 | 5.5 / 6.6 / 8.1; 0.11 |
| **m = 3: R, T, Q; 200 repositories** | **6.2 / 7.8 / 10.0; 0.07** | **5.8 / 7.3 / 9.4; 0.03** | **6.8 / 8.5 / 10.8; 0.12** | **3.9 / 5.5 / 7.6; 0.04** |
| m = 4: R, T, Q + T; 150 repositories | 6.7 / 8.8 / 11.6; 0.05 | 6.3 / 8.3 / 11.0; 0.01 | 7.5 / 9.7 / 12.7; 0.10 | 4.6 / 6.6 / 9.4; 0.03 |

m = 3 has the lowest variance in every language for every plausible S_b^2. It also keeps the
share of repositories that drop out of the per-repository estimate (no traversal site sampled,
a non-ignorable exclusion of site-sparse repositories) at 3 to 12%, against 11 to 24% for m = 2
and 18 to 57% in the pilot; and it guarantees a region from each stratum, so proxy misses (Q) are
covered in every repository and the rare classes (R) are oversampled.

Inclusion probabilities: `pi_r|i = m_g / M_g`, `M_g` = regions of stratum g in repository i,
`m_g` = 1 normally (2 where a slot moved). The region frame and its strata are built from the
frozen syntax-level proxy (P1 after the D-023 repair) before any region is drawn.

The within-repository variance is not needed for the estimator's variance outside the take-all
stratum (ultimate-cluster linearisation, `estimators.py`); in the take-all stratum the three
regions (one per stratum, so the region-stratum variance cannot be computed per stratum) are
pooled into one with-replacement variance per repository, which is conservative.

## 6. Is a larger proxy-only first phase worth it?

A two-phase design would run the proxies on up to 500 repositories per language and label a
subsample, using the repository-level proxy share as an auxiliary in a regression estimator.
The proxy can only explain between-repository variation; the observed correlation between the
proxy share and the label share is 0.42 (C++), 0.13 (Rust), 0.24 (Swift, 0.28 corrected for the
unreliability of the label share) and 0.42 (Julia, 0.48 corrected), `variance.md` §4.2.
With n2 = 163 to 227 labelled and n1 = 500 proxy-only repositories:

| assumed correlation | half-width ratio (two-phase / labels only), C++ / Rust / Swift / Julia |
|---|---|
| pilot value | 0.97 / 1.00 / 0.99 / 0.94 |
| 0.5 | 0.96 / 0.95 / 0.96 / 0.94 |
| 0.7 | 0.92 / 0.91 / 0.91 / 0.87 |

At the pilot's correlations the gain is 0 to 6% of the half-width; even at r = 0.7, which the
pilot does not support, it is 9 to 13%. The extra repositories cost clones, eligibility checks
and proxy runs (cheap, `variance.md` §6) but add a phase to every inclusion probability and a
second variance component. **Not adopted.** The proxy is used where it is informative: inside
repositories, for the region strata (§5) and as the auxiliary of the model-assisted estimator
(region-level correlations 0.39 to 0.87, `variance.md` §4.1).

## 7. Labelling

- **Regions**: C++ 681, Rust 588, Swift 642, Julia 489; total 2,400.
- **Double-labelled quarter (D-024)**: in each language, the 25% of regions (rounded) with the
  smallest PRN `sha256(f"{seed}|double|{language}|{repo}|{region_id}")`; total 600. Their
  adjudicated labels replace the single label in the estimates; the pairs (first labeller versus
  adjudicated) feed the label-error sensitivity analysis (`estimators.label_error_sensitivity`).
  About 120 to 170 double-labelled regions per language hold about 200 (C++, Rust, Swift) to 400
  (Julia) traversal sites, of which 70 to 150 are above single; a single-labeller sensitivity
  near 0.9 is then estimated to about ±0.07 after a cluster design effect of 2, pooled over
  languages to about ±0.04.
- **Total tasks** 3,000 (cap). Expected effort about 300 labeller-hours (`variance.md` §6).
- **Order and isolation**: labelling batches are formed by a seeded shuffle of all regions of a
  language (no strata or proxy information visible in a task, as in the pilot), isolated
  directories and the D-016 audit per batch.

## 8. Full-level comparison arm (D-022)

In each stratum, the labelled repositories with the smallest
`sha256(f"{seed}|full|{language}|{canonical_url}")`, `ceil(n_h / 2)` of them (all take-all units
whose PRN falls in the lower half of the take-all stratum). Builds follow the frozen generic
procedure; failures are outcomes. Inclusion probability `pi_i x ceil(n_h/2) / n_h`. The arm's
accuracy is measured against the labels of its repositories' regions; no headline estimate
uses it.

## 9. Seeds, inclusion probabilities and weights

**Seed.** One main seed `S = "D3-main-<freeze date>"`, written into the pre-registration before
the frame snapshot is taken. PRNs (`sampling/scripts/common.py:prn`, design R4):

| stage | PRN | selection |
|---|---|---|
| repository | `sha256(f"{S}|{language}|{canonical_url}")` | first `n_h` eligible in PRN order within stratum (systematic draw over the implicit sort where design §4 applies) |
| take-all | none | top K by D_i (ties by PRN) |
| region | `sha256(f"{S}|region|{language}|{canonical_url}|{region_id}")` | smallest m_g within (repository, proxy stratum) |
| double labelling | `sha256(f"{S}|double|{language}|{canonical_url}|{region_id}")` | smallest 25% of the language's regions |
| full-level arm | `sha256(f"{S}|full|{language}|{canonical_url}")` | smallest ceil(n_h/2) of the labelled units within stratum |
| bootstrap | seed string `f"{S}|bootstrap"` | analysis only |

**Inclusion probabilities.**
- Repository in stratum h: `pi_i = n_h / Nhat_h^elig`, `Nhat_h^elig = N_h x (eligible processed /
  processed)` from the walk (design §6.4; non-response adjustment within stratum); take-all
  `pi_i = 1`.
- Region: `pi_r|i = m_g / M_g`.
- Site: inherits its region's, `pi_j = pi_i pi_r|i` (every site in the region is labelled).
- Full arm: `pi_i x ceil(n_h/2)/n_h`.

**Weights.** `w_i = 1/pi_i`; region expansion `1/pi_r|i`; site weight `w_i / pi_r|i`.
For a share with property y among sites of type n (e.g. traversal), repository totals
`Yhat_i = sum_r y_r / pi_r|i`, `Nhat_i = sum_r n_r / pi_r|i`, `phat_i = Yhat_i / Nhat_i`, and

| weighting | estimator | a_i |
|---|---|---|
| per repository | `sum w_i a_i phat_i / sum w_i a_i` over repositories with `Nhat_i > 0` | 1 |
| per line of code | same | `L_i` (deduplicated primary scope, design §5.1) |
| per dependents | same | `D_i` (owner-filtered; 0 outside registries) |
| pooled per site (secondary) | `sum w_i Yhat_i / sum w_i Nhat_i` | – |

Variances: `estimators.share` (repository-level linearisation, strata, fpc and second-stage
term where `f_h > 0.05`), with `estimators.bootstrap` (Rao-Wu over repositories, regions inside
take-all units) as the check; model-assisted variant `estimators.share_greg` with the region
proxy counts (traversal records, records above single) as auxiliaries and the region frame's
totals per repository.

## 10. Risks to the plan

- If S_u^2 is near the conservative value and the double-labelled quarter shows more label error
  than the pilot, the achieved half-width will be about 0.075 to 0.08; the plan has no reserve.
- If the repair round (D-023) changes the proxy's predictions a lot, the R and T strata change;
  the plan is unaffected in validity (strata only change efficiency) but the expected sites per
  region (§2) must be recomputed from the repaired proxy before the draw.
- C++ frame aggregation to repositories (R4) can change K and N_h; the allocation is recomputed
  by the same script before the draw and the recomputed numbers are frozen with the
  pre-registration.
