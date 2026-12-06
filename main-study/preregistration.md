# Pre-registration: sequence and collection protocol usage in C++, Rust, Swift and Julia

Status: **frozen on 2026-12-06** by the commit that adds section 0. Sections 1 to 11 are the
plan; section 0 records what was fixed at the freeze and what had already happened by then.
Changes after the freeze are logged as deviations (§10) in `main-study/deviations.md`. Intended
format: registered report (methods-lessons S10).

Companion documents: `sampling-plan.md` (design and sample sizes), `region-frame.md` (labelled
unit), `variance.md` and `pilot-estimates.md` (pilot evidence, exploratory), the estimators in
`main-study/analysis/`. Field names follow `spec/schema.md` version 2: `site_status` (D-021:
`site`, `undetermined`; candidates that are not sites produce no record) and `access_class`
(D-020: the closed sub-classification of access sites, with the index kind on index reads and
writes).

## 0. Freeze record (2026-12-06)

### 0.1 What is frozen

| Item | Frozen state |
|---|---|
| Main seed | `MAIN-2026-12-06` (units, regions, double-labelled quarter, batches, full-level arm, bootstrap) |
| Schema, codebook, tables, conformance corpus | `spec/` version 2 |
| Labelling procedure | `main-study/labelling-guide.md` version 2, with the two changes of 0.4 |
| Shared engine | `2.0.0+2026-12-06.fa4ee22d8619` |
| Front ends (syntax levels) | C++ 0.3.2, Rust 0.2.0, Swift 0.2.0, Julia 0.2.0 |
| Unit sample and weights | `main-study/units-final.csv` (823 eligible units, section 0.2) |
| Region tools | `main-study/tools/` (`build_regions.py`, `sample_regions.py`, `audit_labels.py`, `double_label.py`, `apply_adjudication.py`, `accuracy.py`) |
| Estimators | `main-study/analysis/` |
| Region draw parameters | three regions per repository in the strata R, T, Q built from the P2 records; double-labelled share 0.25; batches of about 50 tasks |

Engine issues filed after the engine freeze stay open (D-023). They change the proxy records,
and so the efficiency of the region strata and the analyzer accuracy figures; they cannot bias
the label-based estimates, because region inclusion probabilities are known whatever the proxy
says.

### 0.2 Realised unit sample

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| Primary population: eligible units (plan) | 227 (227) | 194 (196) | 213 (214) | 158 (163) |
| of which take-all | 33 | 28 | 30 | 25 |
| Full-level arm inside the primary population | 120 | 101 | 112 | 84 |
| Kish design effect of the weights, without / with take-all | 1.35 / 1.57 | 1.24 / 1.45 | 1.15 / 1.34 | 1.27 / 1.51 |
| Supplementary stratum H2 (eligible of walked) | 10 of 18 | – | – | – |
| Check strata: language unknown, C-labelled (eligible of walked) | 7 of 60, 14 of 60 | – | – | – |
| Size-capped units (eligible, not analysed) | 9 (6 in primary strata) | 1 | 1 | 2 |

Strata that ran out before reaching their planned size explain the shortfalls of Rust, Swift
and Julia; no stratum was topped up from another. Section 6's planned sizes are superseded by
this table; the precision claim of section 6 (half-width 0.073 for P1 under conservative
planning values) is unchanged, because the shortfalls are at most 3% of a language's sample.

### 0.3 What had happened before the freeze, and what had not

The draft required the freeze before the main draw. The order actually followed was:

1. Spec version 2, the engine and the repaired front ends were frozen (D-023).
2. The unit sample was drawn from the frames with the main seed (D-025, D-026, D-027) and the
   strata were walked in PRN order: eligibility, checkout, the two syntax levels, region frames.
3. This document was frozen.

At the freeze **no region had been drawn, no main-study label existed and no outcome of any
kind had been computed** on main-study data. Steps 1 and 2 are mechanical functions of the
frames, the seed and the frozen tools, so they could not be steered by an outcome. The C++
engine run and region frames were still being computed at the freeze, by the same frozen
engine and tools as the other three languages. An in-sample check of the repaired front ends
against the pilot labels (`main-study/in-sample-repair-check.md`) was run at the same time; it
uses pilot data only.

### 0.4 Decisions fixed at the freeze

- **Supplementary and check strata (D-028).** The C++ strata H2, U and CHK (31 eligible units)
  are drawn and labelled in a separate draw (`main-study/labels-supplementary/`), three regions
  per repository, labelled once, with no double-labelled share. They enter no primary or
  secondary estimate. They are reported on their own and in one sensitivity analysis: the C++
  P1 estimate with each of them added to the population at its weight.
- **Labellers.** One fresh agent per batch, so the two copies of a doubled region always go to
  different labellers. Each labeller has a private working directory outside the repository.
- **Training (change to guide section 10).** Each labeller labels the ten version 2 worked
  examples (codebook section 5, W21 to W30) blind in its working directory and compares the
  result with the codebook's answers before starting its batch. Labelling the whole version 2
  idiom catalogue per labeller is dropped: it would cost more than the batch itself.
- **Session logs.** The audit reads each labeller's session transcript as its log.
- **Adjudicator.** A separate agent that labelled no batch of that language decides the items
  of the doubled quarter from the two labels and the source, without analyzer output.

### 0.5 Known departures from the design text, all before the freeze

| Departure | Effect and handling |
|---|---|
| Unreachable repositories were retried once at the end of the walk, minutes later, not after 24 hours | A briefly unavailable repository would count as ineligible. `units-final.md` gives the stratum sizes under the alternative reading; estimates are reported under both |
| Checkouts above 300 MB of source were not analysed (13 units over the four languages) | Treated as eligible non-respondents inside their stratum. Per-repository estimates assume they resemble the stratum's respondents. Per-line estimates miss their lines and are biased towards smaller repositories; stated with every per-line figure |
| Files above 1 MB and files flagged as generated are not analysed and hold no regions (the design text said 3 MB) | The in-scope population of files is defined with the 1 MB cap; `sampling/design.md` and `region-frame.md` corrected |
| 75 C++ units had no provisional pin and were pinned at the walk | Their commit is the default branch head on the walk date, not the frame snapshot date |
| 8 large C++ units hit the syntax-level time limit; part of their files have no facts and no regions | Kept. Their regions are a sample of the analysed files only; the units are listed in `units-final.csv` (`facts_partial`) and every C++ estimate is also reported without them |
| Six take-all units were also pilot units (four C++, one Swift, one Julia; `pilot_overlap`) | Kept (D-026); every estimate is also reported without them |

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
