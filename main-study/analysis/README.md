# main-study/analysis: estimators and the pre-registered analysis driver

| file | role |
|---|---|
| `estimators.py` | design-based estimators (shares, variances, bootstrap, model-assisted variant, domains, label error, undetermined bounds); frozen at the pre-registration, three defects fixed on 2026-12-06 (below) |
| `design.py` | sample-size and allocation calculations of `sampling-plan.md` |
| `run_main.py` | the pre-registered analysis of one language: labels to estimates (`results.json`, `results.md`) |
| `interim_check.py` | the interim design check of preregistration section 9 (site yield only, no outcome) |
| `tests/` | `test_estimators.py` (estimators on planted data), `test_run_main.py` (driver and interim check on synthetic labels), `synthetic.py` (generator of synthetic populations, manifests and label directories with known parameters) |

Everything is standard-library Python. Run every script with `python3 -I`.

## How to run

```
# tests (about 25 s; no real label is read)
python3 -I -m unittest discover -s main-study/analysis/tests -p 'test*.py'

# interim design check (section 9), after 40% of a language's regions are labelled
python3 -I main-study/analysis/interim_check.py --lang rust --batches b001 b002 b003 b004 b005 b006 \
        [--out main-study/results/rust/interim.json]

# the analysis, once labelling and adjudication are finished
python3 -I main-study/tools/double_label.py --lang rust                    # items for adjudication
python3 -I main-study/tools/apply_adjudication.py --lang rust              # reference/
python3 -I main-study/tools/double_label.py --lang rust \
        --reference main-study/labels/_adjudication/rust/reference         # label_error.json
python3 -I main-study/analysis/run_main.py --lang rust [--covariates covariates.csv] \
        [--out-dir main-study/results/rust]
```

`run_main.py` options: `--labels-root` (default `main-study/labels`), `--reference` (default
`<labels-root>/_adjudication/<lang>/reference` when it exists), `--label-error` (default
`label_error.json` beside it), `--covariates` (CSV keyed by `unit_key`; every other column is a
categorical covariate), `--units`, `--units-md`, `--supplementary-root` (default
`main-study/labels-supplementary`, same layout, C++ only), `--B` (bootstrap replicates, 2,000 as
registered), `--K` (error-model replicates of the label-error analysis, 200),
`--allow-incomplete-for-testing`. A full run with B = 2,000 takes several minutes per language.

**Stopping rule.** `run_main.py` exits with code 3 and writes nothing while any drawn region of
the language lacks an answer of its copy-1 labeller, any doubled region lacks copy 2, or any
doubled region lacks an adjudicated reference (section 9: no estimate before all regions are
labelled and the quarter adjudicated). `--allow-incomplete-for-testing` overrides this; the
outputs are then marked incomplete in both files.

**Interim check.** `interim_check.py` reads only the finished batches given, and of each label
only `site_status`, `kind` / `kind_family` and `context.code_role`. It reports labelled
traversal sites per region (primary scope and all scopes, with their distribution), per
repository of three regions against the planning value (C++ 4.2, Rust 4.4, Swift 4.0, Julia
8.0), the share of complete repositories without a traversal site against the planning share
(0.07, 0.03, 0.12, 0.04), and the rule (reallocation considered below 60% of the planning
value). It computes no needed class and no axis value; a test checks that it never calls the
needed-class function and that its output holds no outcome vocabulary.

## Inputs and loading

- Regions: `_manifests/<lang>/regions.csv` and `tasks.csv` (`toolkit.load_manifest`); labels of
  each task's region by `toolkit.labels_by_task` (labels anchored on a line of the region's
  `ranges`, so a label on a line skipped by a `line_ranges` block belongs to another region and
  is not counted). Copy 1 of every region; for a doubled region the adjudicated reference
  (`reference/labels.jsonl`, `answers.jsonl` of `apply_adjudication.py`) replaces it.
- Region probability `pi_r|i` = `pi_r_given_i` of the manifest; draw strata `R`, `T`, `Q` are
  the region strata of the second-stage variance.
- Units: `units-final.csv` rows of the language. Primary population = units with
  `supplementary = 0` and `check_stratum = 0`; `w_i`; `N_h` for the finite population correction
  = `Nhat_h_elig`; `L_i`, `D_i`; covariates `frame_domain`, `tier`, `takeall`; flags
  `facts_partial`, `pilot_overlap`.
- Alternative weights for the unreachable-as-eligible reading: parsed by the loader
  (`parse_units_md`) from the column "Nhat if unreachable were eligible" of the stratum tables of
  `units-final.md`; `w_alt = Nhat_alt / r_h` (take-all unchanged). `units-final.csv` is not
  edited.
- Model-assisted auxiliaries: region `x = (1, p_trav, p_above)` from `regions.csv`, repository
  totals `X_i = (regions, p_trav_total, p_above_total)` from `frame_totals.csv`.
- Table-provided vectors: `spec/tables/<lang>.json` and `<lang>.additions.json` (`class_vectors`).

## Pre-registered quantity -> function -> output

All per language; `results.json` key paths under `results`, `results.md` section in brackets.

| pre-registered quantity | run_main.py function | estimators.py | output |
|---|---|---|---|
| P1 to P6 (section 3), per repository, linearised 95% interval | `confirmatory_specs`, `Analysis.confirmatory`, `estimate` | `share`, `ci` | `confirmatory[*].categories[*].repo` [1] |
| Rao-Wu bootstrap check and switching rule (7.1) | `boot_check`, `primary_interval` | `bootstrap` | `.bootstrap`, `.primary` [1] |
| repositories, sites, largest repository weight share (7.2) | `estimate` | | `.repo.n_repos`, `.n_sites`, `.max_weight_share` [1] |
| not-readable flag, fewer than 10 repositories or 30 sites (7.2) | `estimate` | | `.readable` everywhere |
| per line, per dependents, per dependents take-all only, pooled per site (7.3) | `Analysis.run_spec(secondary=True)` | `share` (`loc`, `dep`, `dep` with domain, `site`) | `.loc`, `.dep`, `.dep_takeall`, `.site` [2] |
| model-assisted variant P1 to P3 and comparison rule (7.1) | `greg_compare` | `share_greg`, `bootstrap` | `.greg` [3] |
| undetermined bounds, share of undetermined, reporting rule (7.4) | `run_spec(bounds=True)`, `Analysis.undetermined_report` | `undetermined_bounds` | `.undetermined`, `undetermined` [1] |
| label-error sensitivity P1 to P3 (7.5) | `Analysis.label_error_for`, `pairs_for` | `label_error_sensitivity` | `.label_error` [4] |
| repositories without a traversal site, by stratum, and stratum-mean imputation (7.1) | `empty_and_imputed` | `repo_totals`, `share` | `.empty` (P1, P4) [5] |
| test scope and combined scope (2, 7.2) | `Analysis.scopes_block` | `share` | `scopes` [6] |
| access sites by `access_class`, index kind (2, D-020) | `access_specs` | `share` | `access` [7] |
| sort sites separately (D-006) | `sort_specs` | `share` | `sort`, `sort_share` [7] |
| section 4 table, rows "yes" / "partial", with status; rows "no" listed | `section4_specs`, `Analysis.section4`, `weighted_total` | `share`, `_strata_var` | `section4` [8] |
| without `facts_partial`, without `pilot_overlap`, unreachable as eligible (0.5) | `Analysis.sensitivity` | `share` | `sensitivity` [9] |
| C++ P1 with each supplementary or check stratum added at its weight (0.4) | `Analysis.supplementary`, `load_supplementary` | `share` | `supplementary` [9] |
| domain estimates and contrasts, BH over all contrasts of a language (7.6) | `Analysis.domains` | `domain_contrasts`, `bh` | `domains` [10] |
| estimates by build status (7.2) | `Analysis.build_status` | `share` (domain) | `build_status` [11] |
| provenance: seed, input hashes, code hash | `code_hash`, `input_files` | | `provenance` |

## Assumptions made where the pre-registration is not explicit

These are reported with the results.

1. **Needed class and site axis values.** The needed class is `validate.needed_class` (schema
   4.5), which falls back to all sources when a site has only sink sources; the site value of a
   core axis is the strongest value over the same sources and is `unknown` when an unknown value
   could raise it (the 4.5 convention); a value outside the axis vocabulary counts as unknown.
   `mutation` values outside the summary vocabulary count as unknown.
2. **Unknown values in denominators.** Sites whose needed class (or axis value) is unknown stay in
   the denominators of P1, P2, P3, P4 and P6b and count as not having the property (as
   `double_label.category` does); P2 and P3 report `unknown` as its own share; P1 among sites with
   a known class is reported as a secondary row (`p1_known_class`).
3. **"The source" of P4, P5, P6.** The first non-sink source (`sources` order).
4. **Table-provided vector of a class.** The axis-wise minimum over the rows of
   `spec/tables/<lang>.json` and `<lang>.additions.json` with that class (what every tabled type of
   the class guarantees; an axis left unknown by any row is unknown). Classes without a row
   (`user_defined`, `unknown`, `tuple_heterogeneous`, and per language e.g. `generator` in C++,
   `lazy_adaptor` outside Julia) have no table vector. The labellers' optional `provided` is not
   used. "Random-access class" (P4, U10) = table `access` random or contiguous.
5. **P6a.** Provided class = the schema 4.5 mapping applied to the table vector; "above" = higher
   in random > bidirectional > multipass > single; sites with an unknown needed or provided class
   are left out of the denominator (the comparison is undefined).
6. **P6b.** The three conditions are read on the first non-sink source's `required` (the source of
   node-based or hash class); unknown values count as not met.
7. **Scopes.** Primary = `code_role = src`; test scope = `test`, `bench`, `example`; combined =
   both. `build`, `doc` and `unknown` roles enter no scope (only the undetermined share over all
   candidates).
8. **Sort sites (D-006).** A traversal site with a stage `op = sort`. Reported: the share of sort
   sites, and P1 to P3 for sort sites only and with sort sites excluded.
9. **Census strata.** Take-all strata and strata whose realised size equals `Nhat_h_elig` (e.g.
   Rust and Julia `A|T1`) are certainty strata: no first-stage variance, the bootstrap resamples
   regions within their repositories. The fpc uses `Nhat_h_elig`.
10. **Stopping rule.** Besides an answer for every drawn region, copy 2 of every doubled region and
    an adjudicated reference for every doubled region are required (section 9). Doubled regions
    whose adjudication item is unresolved therefore block the run.
11. **Skipped regions** (answer status `skipped`, or regions without an answer under
    `--allow-incomplete-for-testing`) are region nonrespondents: in their (repository, draw
    stratum) cell the answered regions carry `pi_r|i x answered/drawn`; a cell left empty is lost
    and listed (`region_nonresponse`).
12. **Duplicate labels** with the same anchor in one region: the first is kept, the count reported.
13. **Sensitivity variants (0.5)** are computed for every P1 to P6 category, per repository,
    linearised (no bootstrap, no secondary weightings). Dropped units are removed without
    re-weighting (the Hajek share re-normalises). The unreachable variant changes weights and fpc
    sizes only.
14. **Supplementary and check strata (0.4, C++).** P1 per repository, each stratum on its own and
    added separately to the primary population at its `units-final.csv` weight; their regions are
    labelled once (copy 1). If their labelling is incomplete the block is skipped with a note (it
    enters no primary estimate, so it does not block the run).
15. **Undetermined (7.4).** Bounds are computed for every confirmatory category; the interval
    reporting rule is applied to P1 per repository. The share of undetermined candidates is given
    over all candidates (any family, any role) and over primary-scope traversal candidates, raw and
    pooled per site.
16. **Label error (7.5).** For P1, the pairs of `label_error.json` are used when present (they
    cover all code roles, as `double_label.py` builds them); otherwise, and for every P2 and P3
    category, pairs are formed here from copy 1 against the reference over the union of anchors of
    each adjudicated region, restricted to the estimand's population (primary scope).
17. **Model-assisted variant.** The region regression has an intercept (known total = the number of
    frame regions) besides the two proxy counts. Its difference from the primary estimate is
    bootstrapped with the same seed (so the same replicate designs) as the primary bootstrap.
    Categories with no site are not bootstrapped. Model-assisted repository totals are clipped to
    `0 <= Yhat_i <= Nhat_i` (defect 3 below).
18. **Bootstrap.** Seed `MAIN-2026-12-06|bootstrap` (sampling-plan 9) for every estimate; the
    switch is `|se_boot / se_lin - 1| > 0.25`; a share that is 0 or 1 in every repository is not
    bootstrapped.
19. **Imputation of repositories without a site (7.1).** For P1 and P4: the weighted stratum mean
    of `phat_i` (overall mean if the stratum has none), treated as observed in the linearised
    variance (which understates it).
20. **Domains (7.6).** Covariates: `frame_domain`, `tier`, `takeall`, and every column of
    `--covariates` (for example organisation type, age, size class, build status). Contrasts of
    every P1 to P3 category; a level is tested when it and the rest each have at least 10
    contributing repositories; for a two-level covariate only one of the two mirror contrasts is
    tested; Benjamini-Hochberg at q = 0.05 over all tested contrasts of the language.
21. **Counts with weights** (U2, U9, U10, Q2, Q6, Q8, Q10, Q12, Q15): unweighted counts of sites
    and repositories, the Horvitz-Thompson population count `sum_i w_i Yhat_i` with its linearised
    standard error, the per-repository share and the pooled per-site share.
22. **Section 4 operationalisations.** U3 "how obtained": among sites needing `restartable`,
    re-traversal evidence = `retraversal_group` non-null, `retraversal_with` non-empty or
    `consumption.mode = multi_use`. U7: split by `context.generic.in_generic_definition`. U9: by
    first-source class. U10 second part: among `reverse_step` sites, `required.access =
    sequential` on a random-access class. U28: reported for sites whose labels carry `declared`,
    with the share of generic sites that do; "above" = strictly stronger on at least one of the
    nine axes. Q2/Q13: `generator` source, `provided.size = infinite` if a labeller wrote it, or an
    `integer_range` whose expression has no upper bound (`a..`, `iota(a)`, `countfrom`, ...).
    Q6/Q16: among sites with a `filter` stage. Q10: `map` immediately followed by `filter`; `take`
    with an `io` or `generator` non-sink source. Q12: denominator traversal and access sites.
23. **Build status and duplicates (7.2).** No build status is recorded in `units-final.csv` or the
    manifests; estimates by build status are produced when `--covariates` has a `build_status`
    column. Cross-sample duplicate files are not flagged anywhere in the labels or manifests, so
    the with/without-duplicates comparison is not computed (stated in the output).

## Known property of the per-repository estimator (simulation)

On synthetic populations where the R region stratum (drawn on the proxy's rare classes) is
enriched for the property, the per-repository estimate of P1 carries an upward ratio bias of
about +0.04 (0.65 standard errors) from `phat_i = Yhat_i / Nhat_i` with three regions of very
unequal probability; coverage of the linearised interval stays at 0.92. With every region
labelled the bias vanishes (0.3596 against 0.3581), and the pooled per-site estimate is unbiased
in both designs, so this is the design's ratio bias, not an error of the code. Its size on real
data is unknown; the pooled per-site estimate beside the primary one is the check.

## Defects found and fixed in estimators.py (2026-12-06)

1. `domain_contrasts` omitted the second-stage variance term where `f_h > 0.05`, so a contrast
   inside take-all or census strata had no variance (p-values too small or undefined). Fixed with
   `_domain_v2`; test `test_domain_contrast_variance_in_take_all_stratum`.
2. `greg_totals` left floating-point residue (about 1e-15) as a positive total for a repository
   labelled whole without any site; it then counted as used with `Nhat_i ~ 0` and the second-stage
   term exploded (standard error 1e13 or more). Totals at or below `GREG_TOL = 1e-9` are now zero;
   test `test_greg_repository_labelled_whole_without_site`.
3. `greg_totals` regresses `Yhat_i` and `Nhat_i` separately and clipped only at 0, so a repository
   share `Yhat_i / Nhat_i` above 1 was possible (up to 2.9 on a full-size synthetic data set, with
   bootstrap replicates of the per-repository share up to 1.5 and a standard error of the
   difference to the primary estimate of 0.43). `Yhat_i` is now clipped to `Nhat_i`, as the
   label-error correction already does; test `test_greg_repository_share_bounded`. This changes the
   model-assisted variant only (a secondary estimate), and is logged here as a change to a frozen
   estimator.
