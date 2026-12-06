# Pilot estimates (exploratory)

**Status: exploratory.** These are the first estimates of what the study is about, computed
from the pilot against the adjudicated reference
(`pilot/analysis/adjudication/<language>/reference/`, every adjudication item decided, none
unresolved). They are not confirmatory and are not to be quoted as findings: the pilot has
32 to 37 eligible repositories per language, two random 50-line regions per repository
(D-015), 39 to 189 labelled traversal sites per language, and its repositories are excluded
from the main study (`sampling/design.md` §10). Labels follow spec version 1, which has no
site-status field (D-021) and no access sub-kind field (D-020).

Code: `main-study/scripts/pilot_estimates.py` (uses `main-study/analysis/estimators.py`).
Full tables, every cell with its counts: `main-study/out/pilot_estimates_tables.md`;
machine-readable: `main-study/out/pilot_estimates.json`.
Run: `python3 -I main-study/scripts/pilot_estimates.py` (about 2 s).

## 1. What is estimated and how

- **Population.** Primary-scope code of the eligible pilot repositories, under the pilot
  weights (`pilot/units.csv`, `pi_i` per stratum; ineligible units not replaced, D-012, so the
  realised eligible units of a stratum represent its eligible part).
- **Sample used for population estimates: sample B** (random regions). In each eligible
  repository two in-scope lines were drawn and the aligned 50-line block around each was
  labelled in full (`pilot/labels/pilot-sites/<language>/manifest_B.csv`). A region's
  conditional inclusion probability `pi_r|i` is in the manifest, so every site of a region has
  weight `w_i / pi_r|i` whatever the proxy detects. This is the only pilot sample that
  covers sites the proxy misses (D-019).
- **Sample A** (four proxy-detected P1 sites per repository, stratified by predicted class)
  estimates the same shares for a different population: true sites among the P1 detections.
  It is shown in its own rows (prefix `A:`) and never combined with B.
- **Unit and outcome definitions.** Traversal site = `kind_family` in {library, loop,
  recursion}; access site = `kind_family = access` (D-020). Needed class = schema §4.5
  (`analyzers/common/validate.needed_class`). Core required axes = passes, direction, access,
  size, position, mutation; the site value of an axis is the strongest value over the site's
  non-sink sources (mutation: the site's `mutation` field). Structure class = class of the
  first non-sink source. Access sub-kinds (D-020) are derived from version-1 fields:
  structural = an `append`/`insert`/`erase`/`retain` stage; size query = `size`/`is_empty`;
  slice = `slice`; constant index = `front`/`back`, or `index_read`/`index_write` with
  `access_pattern = constant`; computed index = other `index_read`/`index_write`; other =
  `raw_view` and the rest.
- **Primary outcome** (the sizing outcome of `sampling-plan.md`): share of traversal sites whose
  needed class is above single (multipass, bidirectional or random), i.e. whose required
  vector exceeds a single forward sequential pass on passes, direction or access.
- **Gap where the class is known.** Labels carry `structure.class` but no `provided` vector
  (compact profile). Provided is taken from the language's mapping table
  (`spec/tables/<language>.json`, first standard-library type row of the class); classes
  `unknown`, `user_defined` and `lazy_adaptor` have no provided vector, so those sites are out
  of the gap rows (the share of traversal sites with a known class is stated per language).
- **Weightings.** Per repository, per line of code (`L_i` from `units-status.csv`), per
  dependents (`D_i`: owner-filtered dependents from the registry frames, C++ registry
  dependents from `units.csv`; zero outside the registries, `sampling/design.md` §1.3), and the
  pooled per-site share as the secondary fourth.
- **Intervals.** 95%, Taylor linearisation at repository level, stratified (pilot strata),
  with-replacement approximation and the finite population correction where `f_h > 0.05`
  (C++ registry strata), plus the second-stage term there; a Rao-Wu bootstrap over
  repositories (B = 500) as a check for the primary outcome. Clustered by repository
  throughout.
- **Thin cells.** A cell is marked thin (†, italics in the full table) when fewer than 10
  repositories contribute to its denominator or the denominator holds fewer than 30 sites.
  A point estimate of 0.00 with a zero-width interval and non-zero counts means the sites
  sit in repositories with negligible weight; the linearised interval is then meaningless,
  not precise.

## 2. Headline: primary outcome by language

Share of traversal sites needing more than a single forward pass (sample B).

| language | traversal sites (repos with one) | per repository | per line of code | per dependents | pooled per site | bootstrap se (repo) |
|---|---|---|---|---|---|---|
| C++ | 39 (16 of 37) | 0.66 [0.18, 1.00] | 0.33 [0.00, 0.75] | 0.58† (3 repos) | 0.42 [0.08, 0.76] | 0.27 |
| Rust | 67 (20 of 32) | 0.24 [0.03, 0.46] | 0.10 [0.00, 0.29] | 0.01† (4 repos) | 0.17 [0.00, 0.44] | 0.12 |
| Swift | 41 (17 of 37) | 0.36 [0.00, 0.87] | 0.19 [0.00, 0.39] | 0.00† (1 repo) | 0.16 [0.00, 0.37] | 0.29 |
| Julia | 189 (28 of 34) | 0.35 [0.10, 0.61] | 0.40 [0.04, 0.76] | 0.24† (8 repos) | 0.32 [0.00, 0.67] | 0.14 |

Reading: in every language a majority of traversal sites need only a single forward pass under
the pooled per-site and per-line weightings; the per-repository figures are higher in C++ and
Swift because a few small, heavily weighted repositories (host-level stratum, weights up to
48,000) contribute two or three sites each. The intervals span 0.4 to 0.9; no language
difference is supported by the pilot. Per-dependents cells rest on 1 to 8 repositories and are
not readable.

Model-assisted variant (`estimators.share_greg`; auxiliaries per 50-line block: intercept, P1
traversal records, P1 records above single; block totals from the region frame), per repository /
pooled per site: C++ 0.60 (se 0.17) / 0.43 (0.18); Rust 0.28 (0.08) / 0.25 (0.02); Swift 0.74
(0.36) / 0.41 (0.08); Julia 0.49 (0.09) / 0.60 (0.13). It lets repositories whose two blocks hold
no traversal site contribute through their proxy totals (29 to 34 repositories instead of 16 to
28), and it moves the per-site estimates up by up to 0.28. With two blocks per repository the
residual correction is noisy and the pooled regression extrapolates the proxy's over-prediction
of the random class into unsampled blocks; the differences are within about two standard errors
of either estimate, but systematic in direction (the model-assisted figure is higher in seven of
the eight cells). This is why the pre-registration keeps the design-based
estimator primary and reports the model-assisted one beside it with a discrepancy rule
(`preregistration.md` §7.1).

## 3. Needed class and core axes among traversal sites

Per repository / pooled per site, [95% interval]; full table with counts and the per-line and
per-dependents columns in `out/pilot_estimates_tables.md`.

| quantity | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| class single | 0.34 [0.00, 0.82] / 0.58 [0.24, 0.92] | 0.76 [0.54, 0.97] / 0.83 [0.56, 1.00] | 0.64 [0.13, 1.00] / 0.84 [0.63, 1.00] | 0.65 [0.39, 0.90] / 0.68 [0.33, 1.00] |
| class multipass | 0.33 [0.09, 0.56] / 0.19 [0.03, 0.35] | 0.24 [0.03, 0.46] / 0.17 [0.00, 0.44] | 0.36 [0.00, 0.87] / 0.16 [0.00, 0.37] | 0.17 [0.04, 0.30] / 0.17 [0.00, 0.38] |
| class bidirectional | 3 sites, weight ~0 | none in B | none in B | 0.00 / 0.02 [0.00, 0.07] (4 sites) |
| class random | 0.33 [0.09, 0.57] / 0.23 [0.05, 0.41] | none in B | none in B | 0.18 [0.00, 0.40] / 0.12 [0.00, 0.33] |
| passes restartable or multi | 9 + 6 of 39 sites | 11 + 5 of 67 | 13 + 2 of 41 | 52 + 12 of 189 |
| direction above forward | 4 of 39 | 0 | 0 | 5 of 189 |
| access random/contiguous | 9 of 39 | 0 | 0 | 16 of 189 |
| size finite (no early exit) | 16 of 39 | 42 of 67 | 31 of 41 | 150 of 189 |
| size exact | 3 of 39 | 0 | 0 | 2 of 189 |
| position equality | 7 of 39 | 0 | 0 | 2 of 189 |
| mutation assign / append / structural | 8 / 7 / 0 | 5 / 12 / 0 | 0 / 2 / 0 | 14 / 3 / 3 |

The multipass class is almost entirely `restartable` (re-traversal of the same value in the
function, `R-PASS-2`), not `multi`; in Rust and Swift it is the only class above single seen in
sample B. Weighted shares of the axes are in the full table; counts are given here because every
axis cell except `size = finite` is thin.

## 4. Access sites by sub-kind (D-020, from version-1 fields)

Per repository / pooled per site.

| sub-kind | C++ (137 sites, 18 repos) | Rust (50, 16) | Swift (42, 15) | Julia (164, 28) |
|---|---|---|---|---|
| constant index | 0.11 / 0.28 | 0.28 / 0.38 | 0.26 / 0.03 | 0.22 / 0.44 |
| computed index | 0.00 / 0.02 | 0.02 / 0.00 | – | 0.24 / 0.17 |
| slice | – | – | – | 0.01 / 0.01 |
| size query | 0.67 / 0.30 | 0.70 / 0.61 | 0.62 / 0.23 | 0.30 / 0.29 |
| structural modification | 0.05 / 0.17 | 0.00 / 0.00 | 0.11 / 0.70 | 0.18 / 0.07 |
| other (raw view etc.) | 0.17 / 0.23 | 0.00 / 0.01 | 0.01 / 0.03 | 0.06 / 0.02 |

Access sites are 43 to 78% of all labelled sites in sample B (C++ 137 of 176, Rust 50 of 117,
Swift 42 of 83, Julia 164 of 353). Size queries and
constant-index accesses dominate them. Undetermined candidates (D-021) cannot be separated in
version-1 labels; the bound "undetermined included" is therefore not computable from the pilot
(see §8).

## 5. Index loops that need only a forward pass

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| index loops in sample B (repos) | 15 (9) | 1 (1) | 0 | 15 (9) |
| share needing only single pass, per repository / per site | 0.54† / 0.73† | 1 site, needs multipass | – | 0.63† / 0.68† |
| for-each loops needing only single pass, per site | 0.90† (5 sites) | 0.24† (21 sites) | 1.00† (3) | 0.94† (19) |

Every cell is thin. The direction is the one PLAN D1 anticipated (most index loops over
random-access sources need only a forward pass), but the pilot cannot size it.

## 6. Source structure classes (traversal sites)

Pooled per site (per repository in brackets), classes with at least one site:

| class | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| contiguous_growable | 0.25 (0.30) | 0.72 (0.56) | 0.80 (0.51) | 0.09 (0.19) |
| fixed_array | 0.37 (0.04) | 0.01 (0.20) | – | 0.02 (0.23) |
| string | 0.30 (0.57) | 0.00 (0.00) | 0.11 (0.47) | 0.12 (0.01) |
| slice_view | – | 0.22 (0.11) | – | 0.01 (0.03) |
| integer_range | – | – | 0.01 (0.01) | 0.15 (0.06) |
| multidim_array | 0.00 | – | – | 0.09 (0.14) |
| hash_map / sorted_map | 0.06 / 0.00 | 0.04 / – | – | 0.02 / – |
| generator / io | – | 0.00 / 0.00 | 0.07 / – | – / 0.00 |
| user_defined | 0.01 (0.00) | – | – | 0.01 (0.02) |
| unknown | 0.02 (0.00) | 0.01 (0.04) | – | 0.47 (0.27) |

Julia's large `unknown` share is labellers declining to type untyped receivers, as the codebook
asks. Node-based and hash sources (U2) are too rare in the pilot for any estimate.

## 7. Provided versus required where the class is known

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| traversal sites with a known provided vector | 29 of 39 | 61 of 67 | 41 of 41 | 125 of 189 |
| provided class above needed class, per repository / per site | 0.67† / 0.77† | 0.94 / 1.00 | 0.98 / 0.93 | 0.83 / 0.83 |
| random access provided, sequential needed | 0.58† / 0.71† | 0.91 / 0.96 | 0.52 / 0.81 | 0.78 / 0.60 |
| a core requirement above provided | 0 | 0 | 0 | 1 site |

Unweighted provided-class to needed-class counts (C++ / Rust / Swift / Julia): random to single
13 / 38 / 20 / 64; random to multipass 6 / 12 / 12 / 24; random to random 8 / 0 / 0 / 5;
bidirectional to single or multipass 1 / 8 / 7 / 21 (strings). Most traversal sites run on
random-access sources and need much less; the gap is the norm, which is what U6 and U28 are
about. This uses table-provided capabilities, not the labellers' own provided vectors.

## 8. What sample A adds, and what cannot be read

- **Sample A** has more sites in the rare classes than sample B: bidirectional 4 / 1 / 4 / 5
  (C++ / Rust / Swift / Julia) against 3 / 0 / 0 / 4 in B, random 7 / 3 / 0 / 9 against
  9 / 0 / 0 / 16. Its estimates describe P1-detected sites only: the share above single there is
  0.33 to 0.56 per repository, near the B values but not comparable, because P1 misses 20 to
  40% of sites and its misses are not a random subset (`pilot/analysis/error-analysis/`). This
  is the efficiency the proxy-stratified region design of D-019 keeps (`region-frame.md`,
  strata R and T) without the coverage loss.
- **Not readable from the pilot:** every per-dependents cell (1 to 8 repositories); the
  bidirectional and random classes in Rust and Swift (no sites in B); index-loop shares (9 or
  fewer repositories); node-based and hash sources; every covariate slice; every access
  sub-kind cell per weighting beyond the rough ordering above.
- **Undetermined sites (D-021).** Version-1 labels drop unconfirmed receivers. In sample A, no
  reference "no site" answer cites receiver grounds after adjudication
  (`out/variance.json`, `undetermined_proxy_A`), so the pilot gives no usable estimate of the
  undetermined share. Planning value: up to 10% of candidates (the share of C++ false
  detections traced to the receiver rule, 17 of 148 sample-A tasks, is 11%), reported as a
  bound in the main study.
- **Label error.** Against the adjudicated reference a single pilot labeller classifies the
  primary outcome with sensitivity 0.78 to 1.00 and specificity 0.80 to 1.00 (sample B,
  `out/variance.json`, `label_error`). The reference is built from the same two labels, so these
  figures are optimistic.
- **Escapes.** 0 to 2.6% of traversal sites escape (requirements are lower bounds there).
- **Test code** holds 12 to 33% of traversal sites (C++ 8 of 39, Rust 22 of 67, Julia 54 of 189);
  the main study reports source and test scopes separately (bias B13).
