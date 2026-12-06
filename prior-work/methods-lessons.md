# What the prior work implies for our study (workstream E)

Companion to `bibliography.md`; cite keys refer to entries there. Section references
point to `PLAN.md` §D. Status labels as in the bibliography; a decision resting on an
**S** or **U** source is marked so it can be re-checked.

## 0. Three findings that change the plan's framing

1. **Our primary estimand has no precedent.** Nobody has measured how often traversal
   sites *need* single pass, multipass, bidirectional or random access (bibliography,
   headline answer). Consequences: (a) the pilot must deliver the variance estimates for
   sample-size planning (there is nothing to borrow); (b) the codebook for "needed" has no
   validated prior operationalisation, so labeller agreement (exit criterion 3) is a
   genuine open question, not a formality; (c) a pilot result is publishable on its own.
2. **The two-phase design in D5 has a positivity problem.** The full analyzer can only
   run on repositories that build, so the "random subsample" for calibration is random
   only among buildable repositories. Calibration cannot be transported to unbuildable
   ones by statistics alone ([Klu25], [Car25]: validation needs positive selection
   probability everywhere in the target). Build success is 57% (top Java, [Has17]),
   30–43% (Java across JDKs, [Sul26]), 37% (C# with tests, [All18]), 81% (Rust crates,
   [Eva20]), 76% (Julia test suites, [Pel21]) and very low for naive C/C++ builds
   ([Fon22], weak design). **Fix: make human labels the gold standard**, drawn from all
   sampled repositories including unbuildable ones (labellers read source, no build
   needed), and treat the full analyzer as a second, better proxy. Then the full
   analyzer's value is measured, not assumed.
3. **Usable "needs only a pass" detectors already exist as lints**: clang-tidy
   `modernize-loop-convert` and Clippy `needless_range_loop`. They encode, with
   type information, the conditions under which an index loop is replaceable by a
   forward traversal. They give a ready baseline rung on the D4 proxy ladder for C++ and
   Rust index loops, and their documented failure modes (aliasing, container mutation in
   the body, index used for more than element access) are a starter list for the
   codebook's edge cases.

## 1. Checklist of design decisions

Each item: decision, then supporting evidence. "Adopt" means the literature supports
the current `PLAN.md` choice; "Change" or "Add" means it argues for a modification.

### Population, frame and sampling (D3)

| # | Decision | Support |
|---|---|---|
| F1 | **Adopt**: write down the target population per language (all public projects? engineered projects? registry packages?) and the frame *before* sampling; claims stop at the frame. | [Bal22] (S), [Maj24] (V-abs), [Nag13] (V-abs) |
| F2 | **Adopt**: no stars-only entry. Stars as a stratification variable at most, never a gate. A ≥10-star gate keeps only 32% of engineered projects. | [Mun17] (V-abs), [Ber19] §5.3 (V-full), [Kau26] (V-abs), [Bor18] (S), [He24] (S) |
| F3 | **Change**: do not use GHS or SEART as frames; both have a hard ≥10-star floor, and GHS lacked Rust and Julia. | [Dab21], [Dab24] (S) |
| F4 | **Add**: treat Swift Package Index as a *buildable-only* frame (inclusion requires that packages compile) and pair it with a non-registry Swift source (Software Heritage or a forge listing) so the build filter can be measured, not inherited. | SPI PackageList README (V) |
| F5 | **Adopt**: union frames with a dated snapshot; prefer Software Heritage (reachable) for the host-level listing and record the query date, because selection date alone changes sample size substantially and "multi-forge" samples can be >99% GitHub. | [Lef23] (S), [Pie20] (S) |
| F6 | **Add for C++**: include frames where builds are already solved (vcpkg ports, Conan Center, Debian source packages via Debian Code Search) as strata, *and* a raw-forge stratum. Report results per stratum; the solved-build strata will be biased toward libraries and portable code. | inferred from the C++ build-rate evidence ([Fon22], CXXCrafter) |
| F7 | **Add**: an "is this software?" screen, but validated per language and reported with a confusion estimate; 16.6% non-software survive the usual metadata filters; reaper's classifier is ~82% precision / 86% recall overall. | [Dey24] (S), [Mun17] (V-abs), [Pic19] (S) |
| F8 | **Adopt with caution**: domain as a stratum, but README-based domain classifiers lose accuracy on less popular projects (0.58), exactly the long-tail stratum. Hand-label domain in the pilot; measure classifier accuracy per popularity tier before using it in the main study. | [Zan22] (S) |
| F9 | **Adopt and strengthen**: deduplicate at three levels: forks/project families (history), whole-repository copies, and file-level duplicates including **vendored third-party code**. Report weights both with and without duplicates. 70% of GitHub files are clones; 26% of C++ files duplicated in a lambda study; one OS repository's lambdas all came from vendored LLVM; 18 bitcoin clones distorted a well-known study. | [Lop17] (V-abs), [Rio26] (V-full), [Ber19] (V-full), [Spi20], [Moc26] (S) |
| F10 | **Adopt**: stratified random sampling with recorded seeds and design weights; oversample rare strata deliberately and weight back. | [Gor24] (S), [Mal24] (S), [Kau26] (V-abs) |
| F11 | **Add**: attribute language per file, not per repository label; a published study silently lost C++ `.h` files and some extensions. Decide up front how `.h` files are assigned (C vs C++) and test the rule. | [Ber19] (V-full), [Rio26] (V-full) |
| F12 | **Adopt**: keep the "open source is not industry" limit explicit and describe the developer population. | [Ber19] §5.4 (V-full), [Dye14] §5.6 (V-full) |

### Measurement (D1, D2, D4)

| # | Decision | Support |
|---|---|---|
| M1 | **Adopt**: include hand-written loops as sites. In C#, plain `for` loops are 37% of loops and `while` 14%; Knuth found 95% of FORTRAN loops step by one. Loops dominate the population a pipeline-only count would miss. | [All18] Table 1 (V-full), Knuth 1971 via [All18] (S) |
| M2 | **Add**: separate *observed access order* from *required capability* in the schema. The only prior measurement of access shape ([Ake24]) records order and explicitly does not infer requirements; our "needed" field must be defined by what would break under a weaker protocol, not by what order was observed. | [Ake24] (V-full) |
| M3 | **Add**: borrow operational criteria for "needs only a forward pass" from the preconditions of loop-to-range/loop-to-stream refactorings (clang-tidy loop-convert confidence rules; Clippy needless_range_loop; LambdaFicator's loop → functional conditions). Codify their known blind spots (aliasing, mutation of the container, index used arithmetically) as codebook edge cases. | clang-tidy docs (V), Clippy source (V), [Gyo13] (V-abs) |
| M4 | **Add**: a code-region field (test / generated / translated / main source). In the loop-idiom study, 41% of loops that matched no idiom were in tests and 8% were generated or translated; region shifts the distribution. | [All18] (V-full) |
| M5 | **Adopt**: record provided capability from types at the site, not from names. Name/regex typing (as in [Cos17], [Dye14]) cannot distinguish a user `List` from the standard one. Name-based results are acceptable only as the bottom proxy rung, with measured error. | [Cos17], [Dye14] (V-full) |
| M6 | **Adopt**: the proxy ladder in D4, but expect to supply the first published accuracy numbers: no study found reports precision/recall of a syntax-only detector against a type-resolved analysis of the same code for usage mining. Partial-program results that exist (Java: >80% precision; GRAPA 96.1% accuracy) are on different tasks and units. | theme 3 gap; [Man16], [Zho17b], [Saw16], [Cre22] (S) |
| M7 | **Add**: report coverage (share of sites the analyzer could analyse) separately from correctness, per repository. High parse coverage is not evidence of correct semantics; island parsers accept broken code and produce wrong structure. | [Mec22], [Cho25], [Mur96] (S) |
| M8 | **Adopt for Julia**: test-suite-driven inference as in [Pel21], with the expected attrition (24% of top packages' test suites failed) recorded as an outcome and only exercised method instances observed. Static JET-style analysis as the comparison rung. | [Pel21] (V-full) |
| M9 | **Adopt for Rust**: reuse rustc-level extraction (Qrates or a MIR pass as in [Eva20]) rather than writing a new frontend; note Qrates needs ≥150 GB RAM for all of crates.io, so run it only on the sample. | [Eva20] (V-full), Qrates README (V) |
| M10 | **Add for C++**: scip-clang or Clang LibTooling needs a compilation database; record how it was obtained (CMake export, build interception, guessed flags) per repository, because the method of obtaining flags is itself a covariate of analyzer error. | scip-clang README (V); reasoning |
| M11 | **Add**: generic definitions vs instantiations (templates, Rust generics, Swift generics, Julia methods) must be counted separately; type-resolved analyses see instantiations ([Eva20] builds generic-substituted call graphs), syntactic ones see definitions. This is a unit-of-analysis decision, not just a precision issue. | [Eva20] §4 (V-full) |

### Validation and statistics (D5, D7)

| # | Decision | Support |
|---|---|---|
| S1 | **Change**: human double labels are the gold standard; full analyzer is an intermediate proxy (see §0.2). The validation sample must include unbuildable repositories. | [Klu25], [Car25], [Edw22] (S); build-rate table in bibliography |
| S2 | **Adopt**: two-phase (double) sampling, sized by cost: Tenenbein gives the ML estimator and cost-optimal allocation for a binary fallible classifier with an accurate subsample; use a preliminary paired sample (the pilot) to set the main allocation. | [Ten70], [Ten71] (S) |
| S3 | **Adopt**: correct prevalence with confusion-matrix (Rogan–Gladen generalised) estimates *stratified by the covariates that drive proxy error* (language, build status, macro/template density), because pooled correction is unbiased only when the validation covariate mix matches the target. Watch conditioning: the multi-class inverse is unstable for rare classes (bidirectional-needed sites may be rare). | [Edw26], [Edw22], [Mor99] (S) |
| S4 | **Adopt**: for regressions on covariates (D6), use PPI-style or design-based supervised learning estimators that stay valid under arbitrary proxy bias, with known validation inclusion probabilities. Treating 80–90%-accurate labels as truth biases regressions. | [Ang23] (V-abs), [Ego23] (V-abs), [Ang23b], [Klu25] (S) |
| S5 | **Adopt**: cluster-aware inference at repository level for every estimate; naive PPI intervals with clustering ignored covered below 60% in one application. Spread validation labels across many repositories rather than many sites in few. | [Bro26b] (V-abs), [Riv19] (S) |
| S6 | **Adopt**: propagate classifier error into final intervals by resampling repositories and redrawing labels from estimated error rates, as the language-quality reproduction did (FP 36%, FN 11%). Simple, transparent, and directly applicable to our proxies. | [Ber19] §4.2 (V-full) |
| S7 | **Add**: allocate validation by stratified, unequal-probability sampling over proxy output × repository strata (oversample proxy-rare classes), then weight; [Blu26] is a worked SE example (420 commits, 6 projects, error varied by project). | [Blu26] (V-abs), [Klu25] (S) |
| S8 | **Adopt**: hierarchical models for sites within repositories; for exploratory slicing, report either BH-FDR-adjusted results or partially pooled multilevel estimates, and say which in the pre-registration. The FDR-vs-Bonferroni choice was itself a point of dispute in the language-quality debate. | [Ber19] §4.3 (V-full), rebuttals (S), Gelman et al. 2012 (U), [Fur21] (S) |
| S9 | **Add**: report Krippendorff's α *and* raw agreement and per-class agreement; with an expected dominant class ("single pass suffices"), kappa-family statistics can be low despite high agreement. Pre-specify the statistic. | Feinstein & Cicchetti 1990 (U content), Zec et al. 2017 (S) |
| S10 | **Adopt**: pre-register; MSR, ICSME and EMSE accept registered reports, so the draft pre-registration (deliverable 6) can target that format and get design review before the main data collection. | Ernst & Baldassarre 2023 (S) |
| S11 | **Adopt**: buildability recorded as an outcome with failure category, toolchain and logs; compare proxy metrics between buildable and unbuildable repositories (already in D5). Literature shows build success correlates with age, size and recency, and is toolchain-version dependent. | [Sul16], [Sul26], [Tuf17], [Mae22] (S/V-abs) |
| S12 | **Adopt**: pin commits, toolchain versions and container images; dated frame snapshots. | [Maj24] (V-abs), [Lef23] (S) |

## 2. Specific mistakes to avoid (from failures in the literature)

- Selecting by stars and then generalising to "code in language X" ([Ber19], [Kau26]).
- Counting forks, mirrors and vendored copies as independent evidence ([Ber19]: 27,450
  duplicate commits; [Rio26]: vendored LLVM).
- Trusting repository language labels or file extensions without a check ([Ber19]: missing
  `.h`; [Rio26]: `.h` ambiguity changed a project's LOC denominator).
- Dropping unbuildable projects silently and asserting the bias is unlikely to matter
  ([All18] did exactly this, 11 of 30 kept).
- Reporting classifier "accuracy" from reviewing detected cases only, which says nothing
  about recall ([Zha22] reports detection accuracy, no recall).
- Treating proxy labels as ground truth in downstream regressions ([Ego23], [Blu26]).
- Treating sites as independent observations ([Bro26b]).
- Inferring requirements from observed order ([Ake24] is careful not to).

## 3. Open methodological risks, ranked by how badly they could bias the result

Ranking considers how large the bias could be on the headline distribution (RQ2) and how
hard it is to detect.

1. **Construct validity of "needed capability".** If two labellers cannot agree on
   whether a site needs multipass (e.g. a loop that reads `a[i]` and `a[i-1]`, or a
   `filter` whose result is iterated twice by a later caller), every downstream number
   inherits the ambiguity, and no proxy can be more valid than the label. No prior
   operationalisation exists to borrow. *Mitigation:* codebook seeded from refactoring
   preconditions (M3), interprocedural scope rule fixed in advance (does the site's need
   include what callees do with the sequence?), agreement measured per class (S9) in the
   pilot before anything else.
2. **Buildability-conditioned validation.** If proxy error differs between buildable and
   unbuildable repositories, and only buildable ones are calibrated against the full
   analyzer, corrected estimates for unbuildable repositories are extrapolations. With C++
   build rates potentially far below 50%, this could affect most of the C++ sample.
   *Mitigation:* S1 (human gold standard across build status) and report estimates by
   build status.
3. **Frame and selection bias, especially for C++.** No central registry; solved-build
   frames (vcpkg, Conan, Debian) over-represent portable libraries; forge listings are
   noisy and star-skewed; Swift's main registry is build-filtered. Library-heavy samples
   could inflate "generic algorithm" sites relative to application loops. *Mitigation:*
   F4–F6, per-stratum reporting, and a library-vs-application stratum.
4. **Duplication and vendored code.** A handful of vendored copies (LLVM, Boost, stb,
   Eigen, ranges libraries) can dominate per-LOC weights and push the distribution toward
   whatever those libraries do. *Mitigation:* F9, report with and without.
5. **Differential proxy error across languages and code styles.** Macro- and
   template-heavy C++, macro-generated Rust, and Julia's dynamic dispatch plausibly change
   proxy error; cross-language comparisons then compare instruments rather than code.
   *Mitigation:* S3 stratified correction, conformance corpus (D2), per-language error
   tables.
6. **Unit of analysis for generic code.** Counting a generic algorithm once (definition)
   versus once per instantiation can change the distribution by orders of magnitude for
   library code. *Mitigation:* M11; report both.
7. **Clustering and weighting.** A few very large repositories can carry most sites;
   site-weighted and repository-weighted answers may differ in sign as well as size.
   *Mitigation:* the three weightings in D1 plus cluster-robust intervals (S5).
8. **Region mixing (tests, generated, examples).** Shifts loop-form distributions
   (41% of non-idiomatic loops were in tests in [All18]). *Mitigation:* M4, report per
   region.
9. **Julia dynamic coverage.** Only test-exercised instances are observed; a quarter of
   popular packages' tests may not run ([Pel21]). Bias direction unknown. *Mitigation:*
   record unresolved-site share (already a metric in D4) and compare with static rung.
10. **Forking paths in exploratory slicing.** Many covariates (D6) × capability classes
    invite false discoveries. Lower rank because D7 already pre-registers primaries.
    *Mitigation:* S8, S10.
11. **Open source ≠ industry.** Known, acknowledged, not fixable within this design
    ([Ber19] §5.4); state it.

## 4. Things the literature does not settle (questions for the coordinator)

- Whether "needed capability" should be judged intraprocedurally (the site alone) or
  including callers/callees. No precedent; affects risk 1 and analyzer design.
- Which per-dependents weighting is available outside Rust: crates.io has downloads;
  `packages.ecosyste.ms` has dependents for some registries; C++ has no comparable
  measure (coverage of ecosyste.ms for Conan/vcpkg not verified).
- Whether the theme-5 comparative literature hides an academic cross-language comparison
  of iteration protocols; the deep search for it could not be run in this session.
