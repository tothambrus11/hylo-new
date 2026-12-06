# Decision log

Decisions taken by the coordinator, each with its evidence and the alternatives
rejected. Entries are appended in order; a later entry may supersede an earlier one
and says so. "Open" marks a decision that the pilot is expected to revisit.

## D-001 Reference standard for validation is labels read from source

- **Decision.** Proxies and the full analyzer are both validated against sites
  labelled from source by two independent labellers, drawn from all sampled
  repositories regardless of build status. The full analyzer is a second proxy.
- **Evidence.** The full analyzer only runs where a build succeeds; reported build
  success rates are 81% (Rust crates), 76% (Julia test suites), 57% (top Java
  projects) and very low for naive C/C++ builds (`prior-work/methods-lessons.md`
  section 0, item 2). Calibration against it cannot be carried over to repositories
  that do not build.
- **Rejected.** Calibrating proxies against the full analyzer alone (the original
  plan): no coverage of unbuildable repositories.

## D-002 Labellers in the preliminary phase are automated agents

- **Decision.** Two agents label independently from the codebook. Their agreement
  is reported as an upper bound. A sample is set aside for a later human check; the
  work does not wait for it.
- **Evidence.** No human labellers are available to this project now; the owner
  instructed the coordinator to proceed without stopping for approval.
- **Risk.** The labellers and the codebook author share one underlying model, so
  their errors are correlated and agreement overstates what humans would reach.
- **Rejected.** Waiting for human labels; treating agent labels as equivalent to
  human labels.

## D-003 Scope of "required capability" is the enclosing function

- **Decision.** Required capability is judged within the enclosing function. A
  sequence or lazy pipeline that escapes is flagged, and its requirement is a lower
  bound.
- **Evidence.** No prior operationalisation exists (`prior-work/bibliography.md`,
  headline answer); an intraprocedural rule is the only one a labeller without a
  compiler can apply mechanically. The share of escaping sites is measured in the
  pilot (`spec/open-questions.md` Q10).
- **Rejected.** Following callees: not decidable by labellers or by proxies.
- **Open.** If escaping sites are common, follow callees by hand on a subsample.

## D-004 One shared engine applies the codebook for every language and level

- **Decision.** Analyzers are split into front ends that report facts and one shared
  engine that applies the codebook (`analyzers/README.md`).
- **Evidence.** The owner requires one methodology across languages. With separate
  implementations, differences between languages or levels would be confounded with
  differences between implementations.
- **Rejected.** One independent analyzer per language and level.
- **Cost.** The front ends wait for the engine's fact format.

## D-005 Field tiers for accuracy figures

- **Decision.** Headline accuracy uses a core set of fields; the remaining fields are
  reported separately (`analyzers/README.md`).
- **Evidence.** The record has nine axes and three capability vectors per source;
  requiring all of them at every level would make low levels almost entirely
  unknown and the pilot undeliverable.
- **Open.** The pilot's agreement per field decides which extended fields the main
  study keeps (`spec/open-questions.md` Q2).

## D-006 Sort sites are reported separately

- **Decision.** Sites whose operation is a sort are reported separately in every
  cross-language comparison.
- **Evidence.** Default library sorts differ in memory use (in-place unstable in C++
  and Rust; stable with a buffer in Swift and Julia), so the same idiom has different
  required capabilities by language (`spec/open-questions.md` Q3, Q4).
- **Rejected.** Defining the requirement from the neutral operation only: it would
  misstate what the code as written needs.

## D-007 Pilot sample composition

- **Decision.** 160 units (`pilot/units.csv`): per language about 20 registry or
  catalogue units, 10 application units and 10 host-level units, with a random half
  marked in advance for the full analyzer.
- **Evidence.** `sampling/design.md` section 6.3; the registry draws alone would
  omit application and long-tail code, which is the bias the owner named.
- **Deviations recorded.** Julia has 9 application units (only one eligible unit in
  the top stratum). The full-analyzer subsample is stratified by frame domain, not
  by explicit stratum.

## D-008 Coursework exclusion rule applies to names only (main study)

- **Decision.** In the main study the coursework keyword rule (E6) matches
  repository and package names, not descriptions. The pilot sample stands as drawn.
- **Evidence.** Applied to descriptions it removed a real library whose description
  contains "Learning" (`pilot/README.md`). The false-positive rate is measured in
  the pilot by reviewing a sample of excluded units.
- **Rejected.** Dropping the rule: coursework repositories are numerous in the
  host-level frame.

## D-009 Swift build platform is decided by imports

- **Decision.** A Swift unit is built on macOS whenever an Apple-only framework
  import is found in its sources, whether or not it has a package manifest.
- **Evidence.** 31 of 40 pilot Swift units need an Apple platform; the manifest-based
  rule would send 14 of them to Linux, where they cannot build (`pilot/README.md`).
- **Rejected.** Deciding by the presence of a package manifest.

## D-010 Language screen before the draw is kept

- **Decision.** Repositories positively labelled as another language are screened
  out before the draw; unknown-language repositories go to a check stratum.
- **Evidence.** In the pilot check samples, none of 10 C-labelled repositories
  contained C++ files, and 1 of 10 unknown-language repositories did. Samples are
  small; the main study repeats the check at a larger size.

## D-011 First agreement test of the codebook: usable, with a known ceiling

- **Evidence.** Two labellers independently labelled every candidate in the C++ and
  Julia conformance files from the schema and codebook alone (blind copy: descriptive
  function names and trap markers removed). `pilot/labels/conformance/agreement.md`:
  - labeller versus labeller: 116 of 116 C++ candidate lines and 104 of 105 Julia
    lines given the same number of sites; identical operation sequences on all 216
    matched sites; all nine required axes identical on 96.5% (C++) and 97.1% (Julia)
    of sites; the weakest axis is size (96.1% and 97.5%);
  - each labeller versus the spec author's expected records: all required axes
    identical on 93.0% to 96.4% of sites; the weakest fields are consumption,
    early exit, size and order.
- **Reading.** The codebook is mechanical enough that independent applications of it
  converge on clean, single-idiom code. This is an upper bound, for two reasons: the
  labellers and the author are the same underlying model, and the corpus is
  textbook code written to illustrate the rules. Agreement on real repositories is
  the test that matters and is measured in the pilot.
- **Decision.** Proceed to analyzers with this codebook. Revise it once, after the
  engine builder's issue list arrives, using the labellers' notes and the
  disagreement list (`agreement-details.json`). Known conflicts to fix: the order
  rules against worked example W14; the two derivations of the minimum vector; where
  a position requirement is recorded when one site produces a position and another
  uses it; loop-nest bounds and the decomposition of insertion sort.
- **Open.** A rater that is not the same model (a human, or the coordinator on a
  subsample) is needed before agreement figures are quoted as more than an upper
  bound.

## D-012 Pilot units are not replaced when ineligible, and builds get no manual fixes

- **Decision.** In the pilot, ineligible units are recorded and not replaced. Builds
  for the semantic levels follow a generic, rule-based procedure in an environment
  fixed in advance (`pilot/run-protocol.md`); a unit that does not build under it is
  recorded as a build failure.
- **Evidence.** The pilot must estimate the eligibility rate and the build success
  rate per stratum (`sampling/design.md` section 10). Fixing builds by hand would
  make buildability depend on effort, which cannot be reproduced at scale. In the
  first C++ trial only one of four repositories built under default options (missing
  Boost, missing SDL2, no build system).
- **Rejected.** Replacing ineligible units (hides the eligibility rate); per-unit
  build fixes (biases buildability towards whatever was fixed).
- **Consequence.** For C++ a fixed list of common system packages and recipe-driven
  builds for registry units are part of the generic procedure, declared before the
  runs.

## D-013 Spec version 1 is frozen for the pilot

- **Decision.** Schema, codebook and conformance corpus are frozen at version 1.
  Disagreements that remain are recorded, not negotiated, until after the pilot.
- **Evidence.** `spec/CHANGELOG.md` resolves the 33 issues found by mechanising the
  codebook, the conflicts both labellers reported and the comparator's ambiguities;
  25 of 119 expected records changed. Against version 1 the labellers match the
  expected records on all nine required axes for 93.2% to 96.5% of sites
  (`pilot/labels/conformance/agreement-v1.md`).
- **Kept against both labellers.** Five records follow the literal order rule
  (dropping elements before an order-free fold). The rule follows from the definition
  of required capability; labeller agreement measures clarity, not correctness. It
  is a judgement item for the pilot.

## D-014 The engine is run centrally over stored facts

- **Decision.** Front ends store facts for every pilot unit and level; the
  coordinator runs one engine version over all of them.
- **Evidence.** The engine changed while front ends were being built (the C++
  conformance figures were taken while it was being edited). Running it once over
  stored facts guarantees one engine version for every language and level.

## D-015 Pilot labelling budget: 4 proxy-detected sites and 2 code regions per repository

- **Decision.** The pilot labels 4 proxy-detected sites (sample A) and 2 random code
  regions (sample B) per eligible repository: 814 tasks over the four languages,
  each labelled by two independent labellers. The design's figures were 10 and 3.
- **Evidence.** The pilot needs labeller agreement on real code, a first estimate of
  each level's error against labels, and variance estimates; it does not need final
  shares. Every eligible repository is still covered, so between-repository variance
  is estimated from the same number of clusters. With about 130 to 150 sample-A
  sites per language, an accuracy near 0.8 is estimated to within about 7 points
  before the design effect.
- **Rejected.** The full budget (about 2,100 tasks per labeller): roughly forty
  labelling runs for a pilot whose estimates are exploratory.
- **Draw.** `pilot/draw_label_sample.py`, seed `D5-pilot-labels-2026-12-06`; manifests
  and task files in `pilot/labels/pilot-sites/<language>/`. Sample A is drawn from
  the syntax-level (P1) records, stratified by repository and predicted class.
  Build status is `BUILD-OK`, `BUILD-FAIL`, or `BUILD-NA` where the full level was
  not attempted.

## D-016 Independence audit of the pilot labellers; isolation required in the main study

- **Finding.** The sixteen labelling runs shared one scratch folder for helper
  scripts and drafts. Several wrote helpers under the same file names and overwrote
  each other's; draft label batches of one labeller were readable by the labeller
  of the same tasks; old analyzer outputs from earlier work were in the same folder.
- **Audit** (run while eleven labellers were still working; to be repeated when all
  finish). (a) Every labels file contains only records carrying its own labeller id,
  no duplicate anchors and no record outside its own task set, so no helper wrote
  into another labeller's output. (b) Each labeller's session log was searched for
  references to scratch files it did not create, to the other labeller's output
  directory, and to the forbidden inputs (manifests, analyzer records and runs,
  build status). No labeller referenced a draft or output of the labeller working
  on the same tasks. The forbidden inputs are named only in the instructions.
  (c) Two labellers reported incidental exposure themselves: one saw the first
  record of a leftover analyzer test file, and one renamed and restored another
  labeller's helper script.
- **Decision.** Pilot labels are kept. The audit result is reported with the
  agreement figures, and the affected task ids are flagged. The labellers still
  running were told to keep helpers in a private sub-folder and not to open files
  they did not create.
- **For the main study.** Each labeller gets an isolated working directory, the
  shared folder is emptied first, and the audit in (a) and (b) is run on every
  labelling batch as a standing check.
- **Limit.** A search of session logs finds files opened by name. It would not
  show a file read through a wildcard, so this is evidence against copying, not
  proof.

## D-017 Pilot verdict on the instruments

- **Codebook.** Usable. On real code two independent labellers agree on site versus
  no site for 0.976 of 543 tasks and on all nine required axes for 0.889 of 396
  jointly labelled sites (`pilot/analysis/README.md`, pooled). Of 167 disagreements,
  58 are codebook gaps, 66 labeller errors, 28 judgement, 9 contradictions and 6
  format (`pilot/analysis/adjudication/*/adjudication-notes.md`).
- **Analyzers.** Not usable as measuring instruments as they stand. Against the
  labels the syntax levels have detection precision about 0.62 to 0.75 and recall
  about 0.75 to 0.80, the needed class right on about 0.64 to 0.75 of matched sites
  and all six core axes right on about 0.55. Root causes over 610 cases where both
  labellers agree (`pilot/analysis/error-analysis/`): analyzer defects 49% to 71%
  by language, codebook 10% to 27%, information the level lacks 15% to 27%, label
  errors 0% to 5% (Rust only, all anchor columns), comparison artefacts 0% at P2.
- **Full level.** Not a reference and, as implemented, not better than syntax plus
  local types. Reach under a generic build: C++ 3 of 19, Rust 9 of 16, Swift 11 of
  18, Julia 11 of 18. Its field errors come mostly from engine rules that run after
  types are known and from front ends that type only part of the code; the
  comparison also ignores instantiation records and counts files the build never
  compiles as misses.
- **Labels.** No label error was found among cases where both labellers agree,
  apart from four shared anchor columns in Rust traced to a shared helper (D-016).

## D-018 The main study's estimates come from labels; analyzers are auxiliary

- **Decision.** Headline estimates are design-based estimates from labelled sites.
  Analyzer output is used only (a) to stratify what is labelled and (b) as
  auxiliary information in a model-assisted estimator. Both uses leave the estimates
  unbiased whatever the analyzers' error.
- **Evidence.** D-017: analyzer error is large and differs by language and weighting
  (in Rust one repository carries 62% of site weight; three false detections carry
  69% of the precision weight). Labels are the only instrument that reaches every
  repository and whose error was measured as small.
- **Rejected.** Correcting analyzer counts with a misclassification matrix as the
  primary estimator: with accuracies near 0.6 the correction is unstable, and
  detection misses of 20% to 40% are outside what a confusion matrix corrects.

## D-019 Labelled units are code regions sampled with strata defined by the proxy

- **Decision.** Within each sampled repository, the labelling units are code regions
  (functions, or fixed-length blocks of top-level code). Regions are sampled in
  strata defined by the proxy's output (regions with a predicted rare class, regions
  with other predicted sites, regions with none), and every site in a sampled region
  is labelled. The pilot's sample of proxy-detected sites is dropped as a primary
  design.
- **Evidence.** The proxies miss 20% to 40% of the sites labellers mark, so a sample
  drawn from proxy detections does not cover the population. A region has a known
  inclusion probability whatever the proxy detects. Stratifying by proxy output
  keeps the efficiency gain for rare classes without the coverage loss.
- **Rejected.** Sampling proxy-detected sites plus a small recall sample (the pilot
  design): the two parts estimate different populations and cannot be combined
  without assuming the proxy's miss rate.

## D-020 Unit rule: traversal sites are the primary population

- **Decision.** The primary population is traversal sites: library operations and
  pipelines, loops, comprehensions and broadcasts, and recursion. Single positional
  accesses, size queries and single structural operations (the access family) are
  recorded and reported separately, split into constant-index, computed-index,
  slice, size query and structural modification.
- **Evidence.** Constant-index accesses are 10% to 39% of syntax-level access sites
  by language; in Swift they make up 39% to 46% of the random-access class, and in
  Julia about 90% of the weighted bidirectional class is `x[end]`
  (`pilot/analysis/error-analysis/swift.md`, `julia.md`). Counting them with
  traversals would let record-style indexing decide the headline distribution.
- **Rejected.** Dropping access sites altogether: they carry the evidence on
  structural mutation and on position use.

## D-021 Site status has three values

- **Decision.** A candidate is a site, not a site, or undetermined. Undetermined
  means that the receiver cannot be shown to be a sequence from the repository's
  source. The same rule applies to labellers and analyzers.
- **Evidence.** Under version 1 labellers drop candidates whose receiver they cannot
  confirm while analyzers must keep them; this asymmetry is the largest codebook
  cause of false detections (17 of 29 in C++).
- **Consequence.** Estimates are reported with undetermined candidates excluded and,
  as a bound, included.

## D-022 The full level is a comparison arm, not a measurement level

- **Decision.** The main study runs the full level on a random half of the labelled
  repositories to measure its reach and its accuracy against labels at a useful
  sample size. No headline estimate depends on it. Builds follow the frozen generic
  procedure.
- **Evidence.** D-017. The owner asked for the full analyzers and for a measurement
  of how good the proxies are; the pilot's full-level cells hold 5 to 30 sites.
- **Rejected.** Investing in per-ecosystem build environments to raise C++ reach:
  the labels answer the research questions without it.

## D-023 One repair round before the main study, validated on fresh labels only

- **Decision.** Before the main draw: revise the codebook to version 2 (gaps and
  contradictions from the adjudication notes, the labellers' notes and the error
  analyses; D-020 and D-021); fix the engine, tables and front ends from the error
  analyses; fix the comparison (instantiation records, files outside the build).
  Then freeze. Accuracy on the pilot labels after the repair is reported as
  in-sample; the main study's fresh labels give the out-of-sample figure.
- **Rules frozen at the same time.** Coursework exclusion on names only (D-008),
  Swift platform by imports honouring conditional compilation (D-009), per-file
  language attribution with an extension table, a file-size cap, per-unit time
  limits, search for manifests below the repository root, and the build procedures
  as documented in each `build-env.md`.

## D-024 Labelling in the main study

- **Decision.** Every sampled region is labelled once; a random quarter is labelled
  by a second, independent labeller, and disagreements in that quarter are
  adjudicated. Labellers work in isolated directories and every batch passes the
  independence audit (D-016).
- **Evidence.** Agreement on real code is high (D-017), so full double labelling
  buys little precision per unit of cost; the double-labelled quarter estimates the
  label error rate, which enters the reported uncertainty.
- **Limit.** Labellers remain automated and of one model family; a human check of a
  sample is still owed (D-002).

## D-025 Main-study sample size and allocation

- **Decision.** Labelled eligible repositories: C++ 227, Rust 196, Swift 214, Julia
  163, including take-all strata of 25 to 33 units ranked by dependents. Allocation
  over strata proportional to the stratum size to the power 0.75, at least 5 per
  stratum. Three regions per repository, one from each proxy-defined region stratum:
  2,400 regions, a random quarter labelled twice, 3,000 labelling tasks. The full
  level runs on a random half of each stratum (`main-study/sampling-plan.md`).
- **Precision this buys.** For the sizing outcome (per language, the share of
  traversal sites needing more than a single forward pass, per-repository
  weighting) a 95% half-width of 0.073 under the conservative planning variance and
  0.04 to 0.07 under the pilot's observed variances. The target of 0.05 would need
  about 5,900 tasks; 0.03 about 15,700 tasks and 850 to 1,200 labelled repositories
  per language. Per-line and per-dependents estimates will be wide (half-widths 0.16
  to 0.42) and are reported as such.
- **Evidence.** `main-study/variance.md`: the pilot's design effects were 4 to 28,
  with unequal weights alone contributing 2.4 to 6.8; the adopted allocation brings
  the weighting effect to 1.18 to 1.36. Three regions per repository beat two and
  four in every language. The provisional 50/25/25 split over frame domains would
  have tripled the variance of the primary estimand in C++ and Swift, where
  host-level repositories are 92% and 83% of the frame.
- **Rejected.** A larger proxy-only first phase: across repositories the proxy's
  share correlates only 0.13 to 0.48 with the labelled share, so it would narrow the
  interval by at most 6%. The proxy is used inside repositories instead, where its
  strata cut within-repository variance by 40% to 80%.
- **Accepted limit.** The 0.05 target is not met under the conservative planning
  value. Doubling the labelling to reach it was judged not worth it before the
  first main-study estimates show which planning value is right; the pre-registered
  stopping rule allows one extension of the labelled sample if the realised
  half-width exceeds 0.07.

## D-026 Which pilot units are excluded from the main draw

- **Decision.** Only units the pilot processed (the rows of `pilot/units.csv`) are
  excluded. Units that appear only in the provisional registry draws and were never
  cloned are re-admitted. A processed pilot unit that belongs to a take-all stratum
  stays in as a certainty unit, flagged, and a sensitivity analysis drops the
  flagged units.
- **Evidence.** The first exclusion list (244 keys) removed `serde`, which the pilot
  never cloned or labelled; it is the largest Rust unit by dependents (6.9%), and
  without it the Rust take-all stratum would hold 0.467 of dependents instead of
  0.50. Units that were never processed cannot have influenced the codebook or the
  analyzers.
- **Also accepted.** Units are ordered by permanent random number instead of a
  systematic draw, so that an ineligible unit can be replaced by the next one;
  domain balance is checked after the draw. Swift dependents are not filtered by
  owner (recorded in the bias register). The main seed is `MAIN-2026-12-06`.

## D-027 The primary population excludes repositories created after mid-2022 outside registries

- **Decision.** In every language the primary frame is the general registries, the
  domain catalogues, the application sources and the 2022 host-level snapshot. The
  sample of repositories created from July 2022 to September 2025 (H2) is a
  supplementary stratum for C++ only; it is labelled, reported on its own and used
  in a sensitivity analysis.
- **Evidence.** Resolving 1,000 creation events took about an hour and yielded 18
  eligible C++ units, 2 Rust, 3 Swift and 0 Julia. A primary population has to be
  defined the same way in all four languages. In C++ the estimated eligible size of
  H2 is about 3.1 million repositories, roughly nine times the star-gated snapshot,
  so 18 units would carry most of the per-repository weight and decide the C++
  estimate with an interval too wide to read.
- **Rejected.** Extending H2 until it supports its own estimate (about 55 lookups
  per eligible unit, and still infeasible for Julia); including it for C++ only in
  the primary estimate (breaks comparability).
- **Stated limit.** The per-repository estimates describe registries, catalogues,
  application lists and host repositories that existed by mid-2022 with at least
  one star. The unstarred and recent long tail, which in C++ is most repositories
  by count, is outside the primary population.
- **Also accepted.** When registries disagree on whether a unit is C or C++, the
  host's language label decides (72 units; otherwise C libraries such as zlib top
  the C++ take-all stratum); a C-labelled check sample estimates the loss.

## D-028 The C++ supplementary and check strata are labelled in a separate draw

- **Decision.** The 31 eligible units of the C++ strata H2 (recent repositories), U
  (language unknown) and CHK (C-labelled) get three regions each, labelled once, in
  a draw of their own. They enter no primary or secondary estimate. They are
  reported on their own, and one sensitivity analysis adds each stratum to the C++
  population at its weight.
- **Evidence.** 7 of 60 language-unknown and 14 of 60 C-labelled repositories hold
  eligible C++, so the screens lose real C++ code; whether that code is used
  differently can only be seen from labels. The cost is 93 regions, 3% of the
  labelling budget.
- **Rejected.** Folding them into the primary draw (changes the doubled quarter and
  the batches of the primary sample, and D-027 keeps them out of the primary
  population); not labelling them (leaves the exclusions untested).
- **Stated limit.** With 7, 10 and 14 units the intervals are wide; the result can
  show a large difference, not rule out a moderate one.

## D-029 The pre-registration is frozen after the walks and before any region is drawn

- **Decision.** `main-study/preregistration.md` is frozen with its section 0 on
  2026-12-06. Regions are drawn, and labelling starts, only from the commit after.
- **Evidence.** The unit draw and the walks are mechanical functions of the frames,
  the seed and the frozen tools. At the freeze no region was drawn, no label existed
  and no outcome was computed.
- **Stated limit.** The draft promised the freeze before the unit draw. The order
  was different, and section 0.3 says so.
- **Also fixed.** Labeller training is the ten version 2 worked examples, not the
  whole idiom catalogue; one fresh labeller per batch; the adjudicator labelled no
  batch of the language it adjudicates.
