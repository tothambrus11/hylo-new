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
