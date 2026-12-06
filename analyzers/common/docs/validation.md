# Validation tooling (analyzers/common)

Status: v1, 2026-12-06 (workstream D5), checked against spec version 1 (section 8). Files:

| File | Purpose |
|---|---|
| `validate.py` | records file against `spec/record.schema.json` and the cross-field invariants of `spec/schema.md`; also holds the shared vocabulary (axes, orders, satisfaction, needed class) |
| `compare.py` | conformance mode (schema.md §8) and pairwise mode (schema.md §2.3); `synth-expected` for smoke tests |
| `metrics.py` | agreement, misclassification correction, design-weighted shares, cluster-aware intervals, differential-error test (library and command line) |
| `sample_sites.py` | site samples A and B for double labelling (design.md §7.2) and labelling task files |
| `tests/validation/` | unit tests with hand-computed answers; `requirements.txt` |
| `../../pilot/labelling-guide.md` | labeller procedure and the compact label format |

Python 3.13, standard library only. `jsonschema` (pinned in
`tests/validation/requirements.txt`) is used by `validate.py` when installed; otherwise a
built-in validator for the schema subset that `record.schema.json` uses takes over (the
tests check that both reach the same verdict on the test inputs, and the whole suite passes
with and without `jsonschema`). All scripts are meant to be run with `python3 -I`; they add
their own directory to `sys.path`.

```
python3 -I analyzers/common/validate.py out.jsonl [--profile compact] [--report r.json] [--strict]
python3 -I analyzers/common/compare.py conformance --lang cpp --records out.jsonl --md part.md --json r.json
python3 -I analyzers/common/compare.py pairwise --ref labels.jsonl --test p1.jsonl --md r.md [--bootstrap 1000]
python3 -I analyzers/common/metrics.py {agreement|correct|shares|differential} -h
python3 -I analyzers/common/sample_sites.py --records p1/*.jsonl --sample sampling/pilot-sample/rust.csv \
        --build-status build.csv --out-dir DIR [--checkouts co.csv --sample-b]
python3 -I -m unittest discover -s analyzers/common/tests/validation -v
```

---

## 1. validate.py

Exit status 0 = no errors, 1 = errors (with `--strict` also warnings), 2 = unreadable input.
The JSON report lists findings `{line, anchor, code, severity, message, rule}`, counts by
code, and derived per-axis satisfaction counts.

| Code | Severity | Check | Source |
|---|---|---|---|
| `JSON`, `SCHEMA` | error | each line is a JSON object valid against `record.schema.json` (`oneOf` site / instantiation; errors reported for the branch named by `record_type`) | record.schema.json |
| `ANCHOR-DUP` | error | site anchors (`repo`, `commit`, `path`, `line`, `col`, `ordinal`) unique within the file | schema §2.3 rule 1 |
| `ANCHOR-ORDINAL` | warning | ordinals sharing a token position are 0..n-1 | schema §2.1, `R-ANCHOR-6` |
| `ANCHOR-PATH` | error | path relative, `/`-separated, no `./`, no `..`, not absolute | schema §2.1 |
| `RES-LEVEL-ABOVE-ANALYZER` | error | no resolution (site or source level) above the analyzer's level; see A2 for `L` | schema §6 |
| `RES-KNOWN-VALUE-UNKNOWN`, `RES-UNKNOWN-VALUE-KNOWN`, `RES-MISSING-FOR-UNKNOWN` | error | a field is `unknown` iff its resolution is `unknown`; per source with the source-level override taking precedence | schema §6 |
| `RES-PARTLY-UNKNOWN` | warning | a multi-valued field (a vector, the stage list) partly unknown with a determined resolution (A3) | schema §6 |
| `RES-KEY-UNRECOGNISED` | warning | resolution key that names no field | schema §6 |
| `KIND-FAMILY` | error | `kind_family` equals the §5.1 table entry for `kind` | schema §5.1 |
| `KIND-CALL-STAGES`, `KIND-PIPELINE-STAGES` | error | `call` = exactly one stage and no `uses`; `pipeline` = two or more | schema §5.1 last paragraph |
| `LOOP-FINAL-STAGE`, `LOOP-CONSUMPTION` | error | loops end with `for_each` / `terminal` / `syntax: loop`; their consumption is `loop` | schema §3.1, §5.4 |
| `STAGE-EVALUATION`, `STAGE-INPUT` | error | `evaluation` only on lazy stages; stage inputs name a source id or an earlier stage | schema §3.1 |
| `ESCAPE-KINDS`, `LAZY-ESCAPE`, `ESCAPE-MODE` | error / error / warning | `escape_kinds` present iff `escapes` is true; `lazy_escape` implies `escapes`; escaping sites use `lazy_escape` or `position` | schema §3, §5.4, `R-SCOPE` |
| `MULTI-USE` | error | `multi_use` iff `uses` present | schema §3, `R-UNIT-2` |
| `IDIOM-FAMILY`, `NEST-DEPTH` | error | `idiom` non-null only for loops and recursion; `nest_depth` > 1 only for loops | schema §3 |
| `SOURCE-ID-DUP`, `SOURCE-ID-SEQ` | error / warning | source ids unique; `s0..sn` | schema §3.2 |
| `STRING-ELEMENT-UNIT` | error (compact: warning) | string sources carry `element_unit` | schema §3.2, §5.3 |
| `TUPLE-SITE` | error | `tuple_heterogeneous` is never a site | `R-EXCL-4` |
| `PROVIDED-ONLY-VALUE` | error | `infinite`, `transient`, `proxy` never in `required`, `required_min`, `inner_required` | schema §4.1 |
| `DECLARED-PROVIDED` | error | `provided` equals `declared` where `declared` is given | schema §3.2, `R-CTX-GENERIC` 2 |
| `STABILITY-BASIS` | warning | stability basis is `doc` | schema §4.1 |
| `MUTATION-SUMMARY`, `MUTATION-UNKNOWN-MIXED` | error | site `mutation` = strongest source `required.mutation` flag (none < swap < assign < append < structural); `["unknown"]` stands alone | schema §3, §4 |
| `MACRO-NAME` | warning | macro-body sites name the macro | `R-CTX-MACRO` |
| `LANGUAGE-EXTENSION`, `COMMIT-FORM` | warning | file extension fits `language`; commit is 40 hex digits | schema §3 |
| `INSTANTIATION-*` | error / warning | instantiation source ids exist in the site record; `site_anchor` names a site; levels P0-P2 and L do not emit instantiations | schema §3, `R-CTX-GENERIC` 4 |

**Provided satisfies required** (schema §4.4) is computed per axis and source and reported
as counts `satisfied / not_satisfied / undecidable` (undecidable = an unknown on either
side). Special cases implemented: `infinite` satisfies only `none`; `transient` satisfies
`value` (`R-ELEM-2`, treated as satisfied); mutation: `assign` satisfies `swap`,
`structural` satisfies `append`, nothing else implied. A requirement above provided is a
finding, not an error (§4.4), so it is never flagged.

**Profiles.** `full` (default) is the record schema. `compact` is the labeller format of
`pilot/labelling-guide.md` §4: the same schema with fewer required properties (site: no
`resolution`; source: no `provided`); no other relaxation.

---

## 2. compare.py, conformance mode

Implements schema §8 literally where it is explicit; interpretations are marked (A-numbers,
section 7).

1. **Expected records for a language**: every line of `expected.jsonl` whose `languages`
   contains the language, with that language's `lang_overrides` applied. Overrides replace
   top-level keys wholesale, as `tools/gen_expected.py` writes them (checked: no override
   ever drops a key). The record's own `idiom` field is stored as `idiom_field` in
   `expected.jsonl` (the key `idiom` holds the idiom id).
2. **Markers** are found with the regular expressions of `spec/conformance/tools/check_markers.py`
   in the language's files (extensions as there; `check.jl` skipped). Anchor paths are
   taken relative to `spec/conformance/<lang>/`; a leading `spec/conformance/<lang>/` or
   `--strip-prefix` is removed.
3. **Records to lines**: a site record by its anchor line; an instantiation record by
   `instantiated_at` (A4). On a line with several markers (I32, I72) records are paired with
   expected records to maximise agreeing fields (A6). Records on `HELPER-SITE` lines are
   ignored; records on `NOSITE` lines fail that trap; records on unmarked lines are listed
   with the idiom whose `idiom_<ID>_` definition precedes them and fail it only with
   `--strict-unmarked` (A5).
4. **Fields** (§8 items 1-4): `record_type`; `kind_family` when not null; `kind` when present;
   `stages.ops` (op sequence); `stages.forms` (positions where either side is `terminal` or
   `in_place`, A1); `uses`; `sources` as a multiset of (`role`, `structure.class`,
   `required`, `required_min`, `inner_required`, `declared`) without ids; then, over the
   pairing of sources that maximises agreement, `sources.role`, `sources.class`,
   `sources.required` and `sources.required_min` (whole and per axis), `sources.inner_required`,
   `sources.declared`; `consumption.mode`, `consumption.into`, `early_exit`, `mutation`,
   `execution`, `escapes`, `escape_kinds`, `idiom`, `nest_depth`, `joint`, presence of
   `retraversal_group`, and each `context` flag the expected record gives
   (`generic`: `in_generic_definition`). Instantiation records: `record_type` and the
   multiset of source classes.
5. **Statuses** per field: `agree`, `disagree`, `unknown` (the test value is `unknown` and the
   expected is not; for vectors, every differing axis is unknown), `absent` (the test record
   lacks the field). Optional fields take their schema default when absent (A11), so
   `absent` arises only for fields a full record must carry, and for `required_min`.
6. **An idiom passes** when every expected record of it is found on its line, every field is
   `agree`, no extra record sits on its lines, and (traps) its `NOSITE` line has no record.
7. **Per-field table**: n, agree, disagree, unknown, absent; agreement over present fields
   (`unknown` is a category of its own and counts against), agreement over present and
   known fields, unknown share, absent share. `--md` writes a section for
   `analyzers/<language>/conformance-results.md`; `--json` the full result with every
   disagreeing field value.

**Smoke test** (`synth-expected`, then conformance; also in the unit tests):

| Language | Expected records | Idioms (incl. traps) | Passed | Records found | Validator errors on the synthesised records |
|---|---|---|---|---|---|
| cpp | 114 (113 site, 1 instantiation) | 105 | 105 | 114 | 0 |
| rust | 106 | 96 | 96 | 106 | 0 |
| swift | 92 | 85 | 85 | 92 | 0 |
| julia | 104 | 95 | 95 | 104 | 0 |

Perturbed copies (twelve field perturbations, each on a different record, in all four
languages: `kind`, `required.access`, `required.passes`, `required.order` set to unknown,
`required_min` removed, `role`, a stage `op`, `consumption.mode`, `early_exit`,
`context.vendored`, `nest_depth`, `escapes` set to unknown) are each reported in exactly
their field with the expected status (`disagree`, `unknown` or `absent`), and exactly the
perturbed idioms fail. Missing records, extra records, records on `NOSITE`, `HELPER-SITE`
and unmarked lines are each counted once in a planted test.

---

## 3. compare.py, pairwise mode

Two outputs for the same repositories and commits (any of P0-P3, F, L). Implements
schema §2.3:

1. Records are grouped by (`repo`, `commit`). Repositories on one side only are listed and,
   unless `--all-repos`, left out; a repository with two commits is reported as a conflict
   and left out.
2. **Exact match**: equal `path`, `line`, `col`, `ordinal` (missing ordinal = 0), one to one.
   Duplicate anchors (malformed output) are counted and paired first come, first served
   (A10).
3. **Near match** among unmatched records: equal `path`, `line`, `kind_family`; pairs taken
   greedily by increasing |col difference| (ties: reference column, then test column).
   Reported separately, never a hit.
4. **Detection**: precision = exact / |T|, recall = exact / |R|, pooled (sum over
   repositories), per repository, mean over repositories, per `kind_family` (precision by
   the test record's family, recall by the reference record's family, A9), for scope `all`
   and scope `primary` (each side keeps its own records with `code_role = src`, not
   vendored, not generated, A8). `--bootstrap B` adds repository-bootstrap intervals for
   pooled precision and recall.
5. **Field agreement** over exact matches (scope `all` by default, `--field-scope primary`):
   site fields (kind, family, op and form sequences, terminal op, uses, consumption, early
   exit, mutation, execution, escapes, escape kinds, idiom, nest depth, joint, retraversal
   group, context flags, generic flags, needed class, source count) and, over the optimal
   source pairing, `role`, `structure.class`, `element_unit`, `access_pattern`, every axis of
   `provided`, `required`, `used`, `required_min`, `inner_required`, `declared`, and
   per-axis satisfaction (`True`/`False`/`undecidable`). Each field gets a confusion matrix
   (rows reference, columns test) in which `unknown` is an ordinary category and `(absent)`
   / `(no source)` mark missing values; raw agreement, kappa and AC1 over pairs where both
   are present, raw agreement over pairs where both are known, and each side's unknown
   share.
6. **Instantiation records** are matched on (`site_anchor`, `type_args`) and compared on the
   multiset of source classes (schema §2.3 rule 5).

Input may be full records, compact labels, or the legacy label format of
`pilot/labels/conformance/` (converted on load by `from_legacy_label`). Cross-check: on the
C++ L1 and L2 labels the comparator reproduces the coordinator's independent
`pilot/labels/conformance/agreement.py` figures exactly (for example early_exit 111/113 =
0.982, kappa 0.94; required.size 124/129 = 0.961, kappa 0.92; consumption 0.991; this is a
unit test).

---

## 4. sample_sites.py

Sample A follows design.md §7.2: population = P1 site records in primary scope (vendored
and generated records excluded by their context flags, test code kept); strata =
repository x needed class (`validate.needed_class`, A7); `k = 10` per repository, equal
over classes present, capped at class size with the surplus re-spread equally, remainder to
the classes with most sites (A13); selection by smallest
`sha256("{seed}|siteA|{language}|{url}|{site_id}")/2^256`; `pi_{j|i} = k_ic / M_ic`,
`pi_j = pi_i pi_{j|i}`, weight `1/pi_j`, with `pi_i` read from
`sampling/pilot-sample/*.csv` or `pilot/units.csv`. `site_id` = `path:byte_offset:proxy@version`
when a checkout is given, else `path:line:col:ordinal:proxy@version` (A12). Build status
comes from a `repo,build_status` file and is recorded per site.

Sample B (with `--checkouts`): three in-scope non-blank lines per repository by smallest
`sha256("{seed}|siteB|{language}|{url}|{path}:{line}")`; unit = enclosing function from
`--function-spans`, else the aligned 50-line block (A15); inclusion probability
`1 - C(L_i - len_f, 3)/C(L_i, 3)`, duplicate draws of a unit merged.

Outputs: `manifest_A.csv`, `manifest_B.csv` (strata, PRNs, probabilities; for the analyst),
`tasks.jsonl` (file, line, anchor or line range, label skeleton; no analyzer field values,
no predicted class, no build status, no proxy name; task ids are opaque hashes and the
order is a seeded shuffle, so strata cannot be read from the order), `draw.json`.

---

## 5. metrics.py: formulas, sources and scope

Citations: `M-L` = item of `prior-work/methods-lessons.md`; bracketed keys as in
`prior-work/bibliography.md`. Formula sources I give from memory are marked **U**
(unverified) per `CONVENTIONS.md`; every formula is also pinned down by a hand-computed
test.

### 5.1 Agreement (M-L S9, S5; design.md §7.2 "Labelling protocol")

For two raters with weighted confusion table `n_jk` over categories `1..q` (unknown is a
category), `n = sum n_jk`, `p_j. ` and `p_.k` the margins:

- raw agreement `p_a = sum_k n_kk / n`;
- Cohen's kappa `(p_a - p_e)/(1 - p_e)`, `p_e = sum_k p_k. p_.k` (Cohen 1960, **U**);
- Gwet's AC1 `(p_a - p_e)/(1 - p_e)`, `p_e = sum_k pi_k (1 - pi_k)/(q - 1)`,
  `pi_k = (p_k. + p_.k)/2` (Gwet 2008, *Br. J. Math. Stat. Psychol.* 61:29-48, **U**). AC1
  depends on `q`: pass the full scale with `--categories`, otherwise the observed union is
  used. AC1 stays high under a dominant class where kappa collapses (test
  `test_imbalanced_2x2`: p_a 0.90, kappa -0.053, AC1 0.890), which is the Feinstein-Cicchetti
  paradox M-L S9 warns about;
- Krippendorff's alpha, nominal, any number of coders, missing values allowed:
  `alpha = 1 - (n - 1) sum_{c != k} o_ck / sum_{c != k} n_c n_k` from the coincidence matrix
  (Krippendorff 2011, **U**), required by design.md §7.2;
- per class `c`: positive specific agreement `2 n_cc / (n_c. + n_.c)` (Fleiss 1975 /
  Cicchetti-Feinstein 1990, **U**), and kappa and AC1 of the one-versus-rest 2x2 table.

Optional design weights enter every statistic as weighted counts (alpha: the small-sample
factor uses the weighted `n`, an approximation). Intervals: percentile bootstrap,
**resampling repositories** (clusters) with replacement, optionally within strata (M-L S5;
[Bro26b] reports coverage below 60% when clustering is ignored); without clusters, sites
are resampled.

### 5.2 Misclassification correction of class shares (M-L S2, S3, S6)

Inputs: every proxy-detected site with its proxy class `j`, stratum `h` (a covariate that
drives error, e.g. build status) and population weight; the labelled calibration sites with
proxy class, true class and weight `1/pi_j` from `sample_sites.py`.

- **Calibration (inverse, predictive-value) estimator**, the default:
  `pi_c = sum_h N_h / N * sum_j p_hj * P_h(c | j)`, with `P_h(c | j) = sum w[proxy = j,
  truth = c] / sum w[proxy = j]` estimated within stratum `h` and `p_hj` the proxy share in
  `h`. This is the natural estimator for sample A, which is stratified on the proxy class,
  so `P(c | j)` is estimated directly in every cell. Empty cells fall back to the pooled
  `P(c | j)` with a warning. It accepts proxy classes that are not true classes (`unknown`).
- **Matrix estimator** (Rogan-Gladen generalised to `q` classes; [Mor99] **S**):
  `M_h[c][j] = P_h(proxy = j | truth = c)` from the weighted calibration sample; solve
  `sum_c M_h[c][j] pi_hc = p_hj` (exactly when square, by least squares when the proxy has
  extra classes); the raw solution is reported with its 1-norm condition number, and a
  version clipped at zero and renormalised. M-L S3 warns that the inverse is unstable for
  rare classes; the condition number makes that visible.
- **Stratified** by default ([Edw22] **S**: a pooled correction is unbiased only if the
  validation covariate mix matches the target). Test `test_pooled_correction_biased_for_one_stratum`
  shows a 0.040 bias of the pooled correction on the build-failure stratum that the
  stratified correction removes.
- **Intervals**: stratified cluster bootstrap that resamples repositories together with
  their proxy and calibration sites (M-L S5, and the resampling half of S6).
- `correct_repo_counts` turns corrected `P_h(c | j)` into corrected per-repository counts, so
  the correction composes with every weighting of 5.3.
- The planted test (`planted_population`): two strata, known true counts (600/300/100 and
  200/200/100), known 3x3 misclassification matrices, a 1-in-10 calibration sample in exact
  proportions; both estimators recover the true shares to 1e-10 overall and per stratum,
  and the least-squares variant recovers a planted 2-class truth from a 3-column proxy with
  an `unknown` column.

### 5.3 Design-weighted class shares (design.md §1.2)

Per repository `i` in the sample: weight `w_i = 1/pi_i` (from the sample files; with
`--pi-column phase2_pi` and `pilot/units.csv` the phase-2 probability), stratum, `L_i`, `D_i`,
class counts `y_ic`, `n_i = sum_c y_ic`, `p_ic = y_ic / n_i`. Hajek / ratio estimators:
per repository `sum w p / sum w` (repositories with `n_i > 0`), per line of code
`sum w L p / sum w L`, per dependents `sum w D p / sum w D`, pooled per site
`sum w y / sum w n`. Variance by Taylor linearisation of the ratio,
`z_i = w_i (y_i - R x_i)/sum w x`, stratified with-replacement approximation
`var = sum_h (1 - f_h) n_h/(n_h - 1) sum_i (z_i - zbar_h)^2` with the finite population
correction only where `f_h = n_h/N_h > 0.05` (design.md §1.2), plus a stratified cluster
(repository) bootstrap as the check design.md asks for. Strata with one sampled repository
contribute no variance and are listed in the warnings (A17).

### 5.4 Differential proxy error (PLAN.md D5 last bullet; M-L risk 5)

H0: `P(proxy = j | truth = c, group g)` is the same in every group. Statistic: the sum over
true classes of the chi-square homogeneity statistic of the weighted (group x proxy class)
table. p-value: permutation of the covariate over **repositories** (valid under clustering
for a repository-level covariate such as build status; site-level covariates need
`--site-level`, which assumes independent sites). Also reported: weighted error rate
`P(proxy != truth)` and per-class sensitivity per group, and a cluster-bootstrap interval for
the difference of error rates. Planted test: error rates 0.18 vs 0.40 detected (p < 0.05);
identical matrices give statistic 0 and p = 1.

### 5.5 Recommended in the prior work but not implemented

| Method | Where recommended | Status |
|---|---|---|
| Tenenbein's ML estimator, its variance and the cost-optimal allocation between phases | M-L S2, [Ten70]/[Ten71] | not implemented. The calibration estimator is the moment estimator of the same double-sampling design; I have not checked whether it coincides with Tenenbein's ML estimator (**unverified**). Allocation of the main study needs pilot costs first |
| Prediction-powered inference / design-based supervised learning for regressions on covariates | M-L S4, [Ang23], [Ego23], [Klu25] | not implemented (no regression code at all) |
| Cluster-robust closed-form PPI intervals | M-L S5, [Bro26b] | not implemented; cluster bootstrap instead |
| Redrawing labels from estimated error rates inside the bootstrap (full error propagation) | M-L S6, [Ber19] §4.2 | partly: the bootstrap resamples repositories and recomputes the error matrix; it does not redraw individual labels |
| Hierarchical (multilevel) models of sites within repositories; partial pooling | M-L S8, PLAN D7 | not implemented |
| Benjamini-Hochberg FDR for exploratory slicing | M-L S8 | not implemented (no slicing code) |
| Sandwich variance for two-phase designs with clusters, calibrated weights | [Riv19] | not implemented; linearisation covers one phase only |
| Ordinal or interval Krippendorff's alpha; analytic (Gwet) variances for kappa/AC1; BCa intervals | S9 literature | not implemented (nominal alpha, percentile bootstrap only) |
| Constrained ML for the matrix estimator | [Mor99] | not implemented; clipping and renormalising instead |
| Rao-Scott corrected chi-square for weighted tables | general survey practice | not implemented; the permutation test replaces it |
| Propagating the variance of `N_h^elig` (design.md §6.4), non-response weighting classes, second-stage weights (design.md §2.5) | design.md | not implemented; weights are taken as given in the sample files |

---

## 6. Test results

`python3 -I -m unittest discover -s analyzers/common/tests/validation -v`: **42 tests, all
pass** (2026-12-06, Python 3.13.18, jsonschema 4.26.0; also with `-S`, i.e. without
`jsonschema`, where the validator-agreement test is skipped). Every expected number is
derived by hand in a comment beside the assertion, except the legacy-label test, which
checks agreement with an independent script. Groups: validate (13, including the example label of the labelling guide and the v1 `confidence` field), conformance
(4, all four languages for the round trip and the perturbations), pairwise (5, including
the planted anchor disagreement reported as a near match at |dcol| = 2), agreement (4),
correction (5, including the planted misclassification matrices), differential error (3),
weighted shares (3), sampling (4), legacy-label cross-check (1).

---

## 7. Ambiguities in schema.md and design.md (and how the tools resolve them)

| Id | Where | Ambiguity | Resolution in the tools |
|---|---|---|---|
| A1 | schema §8 item 2 | "the form of terminal and in-place stages": the expected record's stages only, or either side's? What if op sequences differ in length? | compare positions where either side is `terminal` or `in_place`; different lengths = disagreement |
| A2 | schema §6 | "never reports a resolution higher than X" does not place `L` (labeller) in the order P0 < P1 < P2 < P3 < F | `L` analyzers may report only `L` or `unknown`; ladder analyzers never `L` |
| A3 | schema §6 | "a field whose value is unknown must have resolution unknown, and vice versa": which keys exist (only an example is given), and what counts as unknown for vectors, stage lists and `context` | keys: the example keys, the record's enumerated field names, and dotted forms such as `required.access`; a multi-valued field is unknown when all its values are; partly unknown with a determined resolution is a warning; an unknown value with no entry is an error; a missing entry for a known value is not flagged |
| A4 | schema §8, catalogue | instantiation records carry `site_anchor` and `instantiated_at`, but the `SITE I94.i` marker sits on the instantiating call | instantiation records are placed by `instantiated_at` (fallback `site_anchor`) |
| A5 | schema §8 | records on lines with no marker at all are not mentioned | listed and attributed to the enclosing idiom; they fail it only with `--strict-unmarked` |
| A6 | schema §8 | several markers on one line (I32.a/b, I72.a/b): which record is which | pairing that maximises agreeing fields |
| A7 | design §7.2 | the five needed-capability classes (single, multipass, bidirectional, random, unknown) are not defined in terms of the nine axes; multi-source sites | random if access is random or contiguous; else bidirectional if direction is reverse_only, double_ended or reverse_step; else multipass if passes is restartable or multi; else single; the site's class is the maximum over non-sink sources; unknown when an unknown axis could raise the class |
| A8 | schema §2.3 rule 3 | "with and without records whose context..." does not say whose context decides | each side filters its own records, so a context disagreement shows up as a detection miss in scope `primary` |
| A9 | schema §2.3 rule 3 | per-`kind_family` precision and recall when the two sides disagree on the family | precision by the test record's family, recall by the reference record's |
| A10 | schema §2.3 rule 1 | duplicate anchors in a malformed output | counted; paired first come, first served |
| A11 | schema §3, §8 | absent optional fields: "not applicable" or "not given"? (matters for partial records) | optional fields take their default when absent (`idiom` null, `nest_depth` 1, `escape_kinds` [], `uses` [], `joint` none, `retraversal_group` null, `inner_required`/`declared` not applicable); `required_min` and required fields are `absent` |
| A12 | design §7.2 | `site_id` uses a byte offset; records carry line and byte column only | byte offset computed when a checkout is given; otherwise `path:line:col:ordinal:proxy@version` (different PRNs; recorded in the manifest) |
| A13 | design §7.2 | equal allocation when a class has fewer sites than its share | cap at class size and re-spread the surplus equally; remainder to the classes with most sites |
| A14 | design §7.2, §5.1 | "in-scope sites (primary scope of 5.1)" includes deduplication of cross-sample duplicate files, which records cannot show | vendored and generated records excluded by their context flags; cross-sample duplicates not handled |
| A15 | design §7.2 | sample B's "enclosing function" needs function spans that records do not carry; the 50-line window is defined only for top-level code and its alignment is not given | function spans from an optional analyzer file; otherwise aligned 50-line blocks for every line, so that the inclusion probability is well defined; in-scope lines use the path rules of `R-CTX-VENDOR`/`R-CTX-GEN` only |
| A16 | design §7.2 vs brief | design names Krippendorff's alpha, raw and per-class agreement; the validation brief asks for kappa and AC1 | all four are reported |
| A17 | design §1.2 | `n_h` in the variance formula (realised or planned) and strata with one sampled unit | realised number of repositories in the data; single-unit strata contribute nothing and are reported (no collapsing) |
| A18 | schema §3 (`repo`), design §6.5 | `repo` is "URL or frame id"; sample files key by `unit_key` / `repository_url` | light URL canonicalisation; registry-tarball units must use their `unit_key` (`crate:<name>`) as `repo` |
| A19 | schema §3 (`mutation`) | the site summary when some source's mutation is `unknown` | `unknown` or any value at least the strongest known flag |
| A20 | expected.jsonl | I79 sets `kind: broadcast` for Julia while `kind_family` is null; `idiom_field` and `note` keys are not described in §8 | `kind` compared, `kind_family` not; `idiom_field` read as the record's `idiom` |
| A21 | schema §3 / labelling | confidence has no slot in the record schema (`additionalProperties: false`) | a fixed `conf=...` header at the start of `notes` (labelling guide §6) |
| A22 | design §7.2 vs PLAN D5 | build status is "implied" by repository strata in sample A, yet PLAN D5 says "stratified by build status" | implemented as design §7.2 says (repository x class), build status recorded per site so that estimates can be split; the third-phase repository oversampling (if a build group is below 25%) is not implemented |

---

## 8. Spec version 1 (2026-12-06)

Checked against `spec/CHANGELOG.md` and `spec/record.schema.json` v1:

- Record format changes are additive (`schema_version` "1" or "0"; optional `confidence`).
  `validate.py` takes both from the schema itself; no code change was needed. `synth-expected`
  now writes `"1"`; the legacy-label converter fills `confidence`; the labelling guide asks for
  the `confidence` field (with the `conf=` header kept in `notes` as a fallback that
  `pilot/analysis` also reads).
- Schema §2.3 items 5-8, §4.5, §6 (keys, `L`, unknown for multi-valued fields, mutation summary)
  and §8 (forms, defaults, file conventions) adopt the resolutions of A1-A11 and A19-A21 above
  unchanged, so the tools already implement v1. A12-A18 and A22 were declared sampling or
  statistics matters and stay as documented here.
- Expected records changed for 78 (record, language) pairs; the smoke test still gives 100% in
  all four languages and the perturbation test still catches every planted change.
- `metrics.load_sample_weights` reads `pilot/units.csv` (`pi_column="phase2_pi"` for the full
  analyzer's phase); the pilot analysis built on these tools is in `pilot/analysis/`.
