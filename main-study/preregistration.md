# Pre-registration (draft): sequence and collection protocol usage in C++, Rust, Swift and Julia

Status: **draft**, written before any main-study data exist. It is frozen, with the main seed and
the recomputed allocation tables, when spec version 2, the repaired analyzers (D-023) and the
re-snapshotted frames are frozen, and before the main draw. Changes after freezing are logged as
deviations (§10). Intended format: registered report (methods-lessons S10).

Companion documents: `sampling-plan.md` (design and sample sizes), `region-frame.md` (labelled
unit), `variance.md` and `pilot-estimates.md` (pilot evidence, exploratory), the estimators in
`main-study/analysis/`. Field names follow `spec/schema.md` version 2: `site_status` (D-021:
`site`, `undetermined`; candidates that are not sites produce no record) and `access_class`
(D-020: the closed sub-classification of access sites, with the index kind on index reads and
writes).

## 1. Questions

RQ2 of `PLAN.md` is the confirmatory core: how often each capability is **needed** at traversal
sites, as opposed to provided, in real open-source code, by language. RQ1 (which structures
are traversed) is answered descriptively alongside. RQ3 and RQ4 are answered by the surveys and
are out of scope here except where §4 maps a question to data.

## 2. Populations, units and exclusions

- **Inferential population** per language: publicly readable repositories at a pinned commit on
  the freeze date, eligible under `sampling/design.md` §5 (E1 to E12, E6 on names only, D-008;
  rules frozen by D-023), reachable through the frames R, D (C++), A and H1 (D-027: the
  primary population is defined identically in the four languages; the C++ stratum H2 of
  repositories created from July 2022 to September 2025 is supplementary, and the C++ strata U
  and CHK are check strata; none of the three enters a primary estimate). Language implementations are excluded (E11) and reported as named
  reference cases. Pilot repositories are excluded.
- **Scope inside a repository**: in-scope files (language extension, not vendored, not
  generated, `R-CTX-VENDOR`, `R-CTX-GEN`; files over 1 MB and files flagged generated are not
  analysed and hold no regions); cross-sample duplicate files counted once (design
  §5.1). **Primary scope** = `context.code_role = src`; test, example and benchmark code are a
  separate scope, reported separately and combined.
- **Labelled unit**: a code region (`region-frame.md`), three per repository drawn in the proxy
  strata R, T, Q; every site anchored in a sampled region is labelled. The strata are built
  from the records of the frozen syntax level with local type inference (P2), with
  `undetermined` candidates counted as candidates: the pure syntax level reports almost every
  receiver as undetermined under version 2, so its predicted classes alone would not separate
  regions.
- **Site population** (D-020): **traversal sites** = records with `site_status = site` and
  `kind_family` in {`library`, `loop`, `recursion`} (primary population); **access sites** =
  `site_status = site` and `kind_family = access`, reported separately by
  `access_class`. Sort sites are reported separately in every cross-language comparison
  (D-006).
- **Undetermined candidates** (`site_status = undetermined`) are excluded from the primary
  estimates and enter the bound analysis (§7.4).

## 3. Primary outcome and primary estimands (confirmatory)

For a site, its non-sink sources (`sources[].role != sink`) define:

- **needed class** (schema §4.5): `random` if any non-sink source has `required.access` in
  {random, contiguous}; else `bidirectional` if `required.direction` in {reverse_only,
  double_ended, reverse_step}; else `multipass` if `required.passes` in {restartable, multi};
  else `single`; `unknown` when an unknown axis could raise the class;
- **site value of a core axis** (passes, direction, access, size, position): the strongest value
  over non-sink sources; mutation: the site field `mutation`.

| id | estimand (per language, traversal sites, primary scope, undetermined excluded) | weighting |
|---|---|---|
| **P1 (sizing outcome)** | share of sites with needed class above `single` | per repository |
| P2 | distribution of needed class over {single, multipass, bidirectional, random}; `unknown` reported as its own share | per repository |
| P3 | for each core axis, the distribution of its site value (`required.passes`, `.direction`, `.access`, `.size`, `.position`, `mutation`) | per repository |
| P4 (U6) | among `kind = index_loop` sites whose first non-sink source has a random-access `structure.class` (table-provided `access` random or contiguous), the share with needed class `single` | per repository |
| P5 (U1) | distribution of `sources[0 non-sink].structure.class` | per repository |
| P6 (U2, gap) | among sites whose source class has a table-provided vector, the share whose provided class is above the needed class; and, among sites on node-based or hash classes (`linked_list`, `hash_map`, `hash_set`, `sorted_map`, `sorted_set`, `insertion_ordered_*`), the share with `required.position` >= equality, `required.passes` >= restartable or `required.direction = reverse_step` | per repository |

Each primary estimand is a **pre-specified estimate with a 95% interval**; no hypothesis is
tested. P1 is the outcome the sample is sized for. The secondary weightings (§7.3) of every
primary estimand are reported beside it.

## 4. The starred usage questions and the data-answerable Flux questions

`survey/usage-questions.md` ★ items and `survey/flux-questions.md` items marked as usage data.
"Labels" = answerable from the labelled records alone; "partial" = a bound or a proxy quantity
from labels; "no" = needs information labels do not carry.

| question | estimand on record fields | from labels | status |
|---|---|---|---|
| U1 ★ source distribution (Flux Q9) | P5 | yes | confirmatory |
| U2 ★ needed capability on non-random-access sources (Flux Q9) | P6, second part | yes (classes from `structure.class`, provided from the tables) | confirmatory; node-based sources are expected to be rare (pilot: 2 sites per language at most), so reported as counts with weights |
| U3 ★ multipass need, by how obtained | share with site `required.passes` in {restartable, multi}; split restartable (re-traversal, `retraversal_group` non-null or `consumption.mode = multi_use`) versus multi | yes for the share; the "how obtained" split is partial (`retraversal_group` is an extended field; v2 must make it a labelled field, else from `consumption.mode` and `uses` only) | secondary (P3 covers passes) |
| U6 ★ index loops needing only a forward pass | P4 | yes | confirmatory (half-width about 0.12, `sampling-plan.md` §3) |
| U7 ★ use of position order | share with site `required.position = ordered`; split by `context.generic.in_generic_definition` | partial: the record does not say whether the comparison is a loop bound or a storage key; labels give the requirement only | secondary |
| U9 ★ reverse traversals by kind (Flux Q1, Q7) | among sites with `required.direction` above forward, the distribution over reverse_only / double_ended / reverse_step, by `structure.class` | yes | secondary; rare (pilot 0 to 5 sites per language in sample B), descriptive |
| U10 ★ backward stepping on non-random-access sources (Flux Q1) | sites with `required.direction = reverse_step` and a source class without table-provided random access; plus whether random access was provided but unused (`required.access = sequential`, provided random) | yes | secondary, counts with weights |
| U13 ★ re-traversal of filters and lazy pipelines (Flux Q4, Q11) | among sites with a `filter` stage or a `lazy_adaptor` source, share with `required.passes = restartable` or `consumption.mode = multi_use`; share with `escapes = true` (`escape_kinds`) | yes for these shares; "stored in a named variable versus inline" only through `consumption.mode = multi_use` and `uses` | secondary |
| U14 ★ repeated `begin`/`startIndex` evaluation | number of evaluations of the first position of the same view object | **no**: not a record field; labels do not count indirect `begin` calls | not answered; noted as a limit |
| U28 ★ over-constrained generic code | among sites with `context.generic.in_generic_definition = true`, share whose `declared` vector is above `required` on some axis | partial: `declared` is an extended field; v2 must require labellers to fill it from the spelled constraint (`declared_native`), otherwise not answerable | secondary if v2 adds it, else not answered |
| Flux Q2, Q13 (U22) infinite sources with positions or multipass | sites whose source class is `generator` or an unbounded `integer_range` with `required.position` >= equality or `required.passes` >= restartable | partial: infinite size is a provided property, recorded by labellers only through the class and expression | secondary, counts |
| Flux Q3 (U12) out-of-range offsets | – | **no**: clamping and optional-result control flow are not record fields | not answered |
| Flux Q6, Q16 (U17) mutation through filter | sites with a `filter` stage and `mutation` in {assign, swap} | partial: whether the mutated member is in the predicate is not recorded (upper bound only) | exploratory |
| Flux Q8 (U7, U8) ordered positions, slices | as U7; slices of slices: `access_class = slice` on a `slice_view` source | partial | exploratory |
| Flux Q10 (U18, U19) `transform | filter`, `take(n)` on input sources | sites whose `stages[].op` contains `map` followed by `filter`; sites with a `take` stage on an `io` or `generator` source | yes for the counts; non-triviality of the transform is not recorded | exploratory |
| Flux Q12 (U20, U21) permutable / proxy elements | rearrangement sites (`sort`, `partition`, `rotate`, `reverse`, `shuffle`) whose source class is `bit_array` or a `zip` stage feeds them; `swap_elements` sites | partial (proxy element is a provided property) | exploratory |
| Flux Q15 (U23) moved or stored iterators | sites with `escapes = true` and `escape_kinds` containing returned or stored, `consumption.mode` in {lazy_escape, position} | partial (an escaping lazy pipeline is not always an iterator object) | exploratory |
| Flux Q17 (U24) mixing library models | – | **no** reliable field (`stages[].native` is free text) | not answered |
| Flux Q5 (U16) caches shared across threads | – | **no** | not answered |

## 5. Outcome definitions and data

- Labels are produced from source by agents working from the frozen codebook version 2, in
  isolated directories (D-016, D-024); a region is labelled once, a random quarter twice and
  adjudicated (`sampling-plan.md` §7). Adjudicated labels replace single labels where they exist.
- Analyzer output (the frozen syntax-level proxy) is used only for the region strata and as the
  auxiliary of the model-assisted estimator (D-018); the full level is a comparison arm on a
  random half of the labelled repositories (D-022).
- Repository data: stratum, `pi_i`, `L_i` (deduplicated primary-scope lines), `D_i`
  (owner-filtered dependents), build status, frame domain, tier, and the covariates of design §9.

## 6. Sample sizes and justification

Per language: C++ 227, Rust 194, Swift 214, Julia 159 labelled eligible repositories planned
(including take-all strata of 33, 28, 31, 25 repositories; Rust and Julia are 2 and 4 below the
plan's 196 and 163 because their top application strata hold only 3 and 1 units and are taken
whole), three regions each: about 2,380 regions, about 2,980 labelling tasks with the
double-labelled quarter. The realised numbers after the walk are in section 0.
Justification (`sampling-plan.md` §2-§3): with conservative planning values (between-repository
variance 0.10, within-repository variance from the expected 4 to 8 labelled traversal sites per
repository, allocation design effect 1.18 to 1.36), the 95% half-width of P1 is **0.073** in
every language; with the pilot's observed unit variances it is 0.038 to 0.069. The target of 0.05
is not reachable within the 3,000-task cap under conservative planning (about 5,900 tasks would
be needed; 0.03 would need about 15,700 tasks and 850 to 1,200 labelled repositories per
language). The pre-registered precision claim is the capped plan's.

## 7. Analysis plan

### 7.1 Estimators (`main-study/analysis/estimators.py`)

- Repository totals by Horvitz-Thompson over regions; shares in the Hajek / ratio forms of
  design §1.2 (`estimators.share`). **Primary estimator: this design-based estimator.**
- Variance: linearisation at repository level, stratified, with the finite population
  correction and the second-stage term where `f_h > 0.05` (take-all strata: second-stage term
  only); 95% Wald intervals clipped to [0, 1]. Check: Rao-Wu bootstrap over repositories
  (B = 2,000, seed from the main seed); if the bootstrap standard error differs from the
  linearised one by more than 25%, the bootstrap percentile interval is reported as primary for
  that estimate and the difference noted.
- **Model-assisted variant** (`estimators.share_greg`): region-level regression of labelled
  counts on the proxy counts of the region (P2 traversal records, P2 records above single,
  undetermined candidates counted), with
  the proxy totals of every region of the repository from the region frame. Reported beside the
  primary estimate for P1 to P3; it is design-consistent whatever the proxy's error. If the two
  differ by more than twice the standard error of their difference (repository bootstrap),
  both are reported and the difference is discussed; the primary estimate stays primary.
- Repositories in the sample whose regions hold no traversal site do not enter per-repository
  estimates (Hajek); their number is reported per stratum, and a sensitivity estimate imputes the
  stratum mean for them.

### 7.2 Reporting

Per language, never pooled across languages (the four populations differ; a pooled figure has no
target). Every estimate with its interval, the number of repositories and sites behind it, and the
largest repository's weight share. Cells with fewer than 10 contributing repositories or fewer
than 30 sites are shown but flagged as not readable. Every estimate also by build status (labels
reach all repositories; D-001), and for primary and test scope separately, and with and without
cross-sample duplicates (design §5.1).

### 7.3 The three weightings

Per repository (primary), per line of code and per dependents (secondary), plus the pooled
per-site share (secondary), always side by side with their own intervals. Per dependents is
reported for the whole registry population (`D_i = 0` elsewhere, stated) and for the take-all
stratum alone (a census of the libraries that hold 30 to 50% of all dependents), whose interval
reflects only within-repository sampling and label error. The secondary weightings have planned
half-widths of 0.16 to 0.42 (`sampling-plan.md` §3) and are interpreted accordingly.

### 7.4 Undetermined sites (D-021)

Primary estimates exclude undetermined candidates. Bounds: (a) included with their labelled
class (labellers label an undetermined candidate's other fields as if it were a site); (b)
worst-case, all undetermined candidates counted as sites with / without the property
(`estimators.undetermined_bounds`). The share of undetermined candidates among all candidates is
reported per language. If bound (b) is wider than 0.10 on P1 for a language, P1 for that language
is reported as the interval of the bounds, not as a point.

### 7.5 Label error

From the double-labelled quarter: agreement (raw, kappa, AC1, Krippendorff's alpha, per class;
`analyzers/common/metrics.py` through `estimators.double_label_agreement`) and the single-labeller
sensitivity, specificity and site-existence factor against the adjudicated label. Sensitivity
analysis (`estimators.label_error_sensitivity`): matrix correction of every single-labelled
region, with a repository bootstrap of the error model and Rubin's rules; reported beside the
primary estimate for P1 to P3. The primary estimate is not replaced by the corrected one. A
human check of a stratified sample of regions remains owed (D-002) and, if done before the
report, is reported as a further agreement figure.

### 7.6 Domain estimates by covariate (exploratory)

Covariates (design §9): frame domain, popularity tier, final domain label, library versus
application, organisation type, age and language-version era, size class, build status,
expert-involvement flag. For each covariate level: the domain estimate of P1 to P3 and its
contrast with the rest of the population, jointly linearised (`estimators.domain_contrasts`);
Benjamini-Hochberg false-discovery control at q = 0.05 over **all** contrasts reported for a
language. Only levels with at least 10 contributing repositories are tested. Results are
labelled exploratory; no causal reading.

### 7.7 Confirmatory and exploratory

- **Confirmatory**: P1 to P6 per language under per-repository weighting, with the estimators and
  intervals above.
- **Secondary (pre-specified, descriptive)**: the other weightings of P1 to P6; access sites by
  `access_class`; the ★ items marked secondary in §4; estimates by build status and
  scope; the model-assisted variant; label-error and undetermined sensitivity.
- **Exploratory**: covariate domains (§7.6); everything marked exploratory in §4; the full-level
  arm's reach and accuracy against labels; proxy accuracy against fresh labels (out-of-sample
  figure for D-023); cross-language contrasts of P1 (reported with intervals for the difference,
  no test).

## 8. Data collection order

1. Freeze spec v2, codebook, analyzers, tables, comparison and build procedures (D-023); publish
   the main seed and this document.
2. Snapshot frames; remove pilot units; build strata; compute `K` and `n_h` with
   `sampling_plan.py`; freeze the allocation tables.
3. Walk each stratum in PRN order (eligibility, clone, proxy records, region frame); stop at
   `n_h` eligible units.
4. Draw regions; draw the double-labelled quarter and the full-level arm.
5. Label in seeded-shuffle batches with the independence audit per batch; adjudicate the quarter.
6. Run the full level on its arm.
7. Analyse as above.

## 9. Stopping rules

- Data collection ends when all drawn regions are labelled and the quarter adjudicated. No
  estimate of any primary outcome is computed before that.
- **Interim design check** after 40% of the regions of a language are labelled (in batch order,
  which is a random order): only the number of traversal sites per region and the share of
  repositories without a traversal site are computed, not any outcome share. If traversal sites
  per region are below 60% of the planning value, the remaining budget is reallocated across
  languages by the same minimax rule (`sampling_plan.py`), recorded as a planned adaptation.
- If the labelling budget ends early, labelling stops at the end of a batch; because batches
  are a seeded random order of regions, the labelled regions are a random subsample of the drawn
  ones, and inclusion probabilities are multiplied by the realised fraction within each
  (language, region-stratum) cell. This is reported as a deviation.
- A labelling batch that fails the independence audit (D-016) is discarded and relabelled by a
  fresh labeller; discarded batches are reported.

## 10. Deviation rules

Every change after freezing (frames, rules, allocation, codebook, analyzers, estimators) is logged
with date, reason and expected effect in a deviation log beside this document, and the affected
estimates are reported both ways where both can be computed. Errors found in the frozen
codebook during labelling are recorded and **not** fixed mid-study; affected sites are flagged.
Units found to violate eligibility after labelling are dropped and replaced only if the walk
can continue in PRN order within the stratum; otherwise the drop is reported.

## 11. Limits

- **Open source is not industry.** The inferential population is public repositories reachable
  through the frames; closed-source code is out of reach (B1). Company-owned public repositories
  are a weak proxy, reported as a covariate slice.
- **Labellers are automated** agents of one model family, the same as the codebook's author
  (D-002, D-011). Agreement and label-error figures are upper bounds for what human labellers
  would reach; correlated errors are not detected by agreement. A human check of a sample is owed.
- **The host-level frame H1 is a 2022 snapshot** (B33) and appears to require at least one star
  (B34). Repositories created after mid-2022 outside registries are outside the primary
  population (D-027): sampling them proved infeasible for Rust, Swift and Julia (2, 3 and 0
  eligible units per 1,000 creation events). In C++ that long tail is most repositories by
  count, so "per repository" here does not mean "per repository on the host". Per-repository estimates for C++ and Swift are dominated by host-level
  repositories (70% of their samples).
- **Static sites are not execution frequency**; no claim about runtime importance.
- **Required capability is judged within the enclosing function** (D-003); escaping sites carry
  lower bounds (pilot: under 3% of traversal sites escape).
- **Precision**: the capped plan gives half-widths of about 0.07 for P1 and about 0.12 for P4;
  rare classes (bidirectional, `reverse_step`, ordered positions, node-based sources) are
  described, not estimated with relative precision; per-line and per-dependents estimates are
  imprecise.
- **Questions not answerable from labels**: U14, U12, U16, U24. U28 and the "how obtained"
  split of U3 depend on the labelled fields `declared` and `retraversal`; they are reported only
  for labels that carry them, with the share that does.
- **Analyzer limits known at the freeze**: engine issues filed after the engine was frozen stay
  open (`analyzers/*/engine-issues.md`); they affect analyzer accuracy figures and the efficiency
  of the region strata, not the label-based estimates.
