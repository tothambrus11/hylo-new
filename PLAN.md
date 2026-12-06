# Preliminary research plan: sequence and collection protocols in practice

This is the plan for the **preliminary** phase. Its job is to make the later large
study plannable: fix a vocabulary, build and test the measurement method, and find
out which questions are answerable with data.

## Research questions (for the eventual large study)

1. Which data structures and use cases appear at traversal sites in real code?
2. How are usages distributed across protocol capability levels (single pass,
   multipass, bidirectional, random access, and whatever other axes turn out to
   matter)? How often is each capability *needed*, as opposed to merely *available*?
3. Which terminologies and protocol families exist across languages, and where do
   the same words mean different things?
4. How do the protocols differ in requirements: comparability of positions,
   complexity requirements, caches needed to uphold them, and the questions raised
   by the Flux 1.0 post (see `survey/` once written)?

Seed sources: the Flux discussion <https://github.com/tcbrindle/flux/discussions/242>,
the C++ STL and ranges, *Elements of Programming*, rs-stl
<https://github.com/RishabhRD/rs-stl>.

## Workstreams

| # | Workstream | Output | Directory |
|---|---|---|---|
| A | Protocol survey | Per-language reports, then one comparison matrix | `survey/` |
| B | Terminology map | Glossary with synonyms and false friends | `survey/glossary.md` |
| C | Stress-case casebook | 10–15 adaptors or structures that strain the protocols | `casebook/` |
| D | Measurement pilot | Spec, sampling design, analyzers, pilot data, validation | `spec/`, `sampling/`, `analyzers/`, `pilot/` |
| E | Prior-work scan | Annotated bibliography | `prior-work/` |

### A. Protocol survey

Deep tier: C++ (STL iterators, C++20 ranges, range-v3, Flux old and new models),
Rust (std `Iterator` family, slices, rayon, itertools, rs-stl), Swift
(`Sequence`/`Collection` hierarchy, lazy and async variants, swift-algorithms,
swift-collections), Julia (`iterate`, size/eltype traits, `AbstractArray` indexing,
broadcasting, Transducers.jl), *Elements of Programming*, Hylo.

Shallow tier: D ranges, Java `Spliterator`/Streams, C# LINQ, Kotlin, Scala, Haskell
(`Foldable`/`Traversable`, stream fusion), Clojure transducers, Elixir `Enumerable`,
Go range-over-func, Python, JavaScript iterator helpers.

Every survey report uses the fixed template in `CONVENTIONS.md` so that rows are
comparable.

### C. Casebook candidates

`filter` (caching, const iteration, mutation through it), reverse of `filter`,
`take`/`drop` on single-pass sources, `zip` with proxy references, `flatten`/`join`,
`concat`, `chunk`/`slide`/`group_by`, Unicode strings, hash tables, segmented deques,
tree maps, generators and infinite sequences.

### D. Measurement pilot

**D1. What we estimate.**
- Unit: a *traversal site*: library calls and pipelines, and also hand-written
  loops, comprehensions and Julia broadcasts. Without loops, conservative code that
  writes index loops would vanish from the data.
- Per site: the operation, the source structure, the capabilities the source
  *provides*, and the capabilities the site actually *needs*. An index loop that only
  reads `a[i]` with increasing `i` is expressed as random access but needs single
  pass.
- Three weightings, reported side by side: per repository, per line of code, per
  dependents or downloads.
- Static sites are not execution frequency; no claims about runtime importance.

**D2. One measurement spec for all languages.**
- Neutral schema: capability axes come from the taxonomy, not from any language's
  protocol names. Each language has a mapping table from native protocols to the axes.
- Codebook: written rules for edge cases (generic definitions versus concrete call
  sites, tests versus source, vendored or generated code).
- Conformance corpus: the same idioms written in every language. Every analyzer must
  emit identical neutral records for them.

**D3. Sampling design.**
- Frames: a union per language (package registries, a host-level listing, and
  application sources that never reach a registry), so stars are not the only way in.
  C++ has no central registry, so its frame needs the most care.
- Strata: domain; library versus application; size; age or language-standard era;
  organisation type; popularity tier with an explicit long-tail stratum.
- Random selection within strata with a recorded seed and retained sampling weights.
  Inclusion and exclusion rules fixed in advance; forks and duplicates removed.
- Known limit: open source is not industry.

**D4. Analyzers.** For each language, a full type-resolved analyzer and a ladder of
proxies: token-level, syntax-tree, syntax plus local inference, partial semantic
without a real build.

| Language | Full analyzer basis | Main difficulty |
|---|---|---|
| C++ | Clang AST per translation unit | Compile commands; templates resolve only at instantiation; header-only libraries |
| Rust | Compiler or rust-analyzer semantic index | Macros and generics |
| Swift | Compiler index plus syntax tree | Apple-only projects need macOS (CI runners on this repository) |
| Julia | Type inference plus tracing under test suites | No static type check; share of unresolved sites is itself a metric |

**D5. Validating the proxies.** (Revised after the prior-work scan; see
`prior-work/methods-lessons.md`, section 0.)
- The reference standard is a set of sites labelled from source by two independent
  labellers, drawn from **all** sampled repositories, including those that do not
  build. Labelling needs no build, so it is the only instrument that reaches every
  repository. Agreement is reported per class.
- The full analyzer is treated as a second, better proxy, not as ground truth. It can
  only run where the build succeeds, so calibrating cheap proxies against it alone
  would say nothing about unbuildable repositories. Its accuracy against the labels
  is measured, not assumed.
- Two-phase design: proxies on every sampled repository; the full analyzer on a
  random subsample (recording every build failure as an outcome); labels on a random
  sample of sites stratified by build status and by proxy-predicted class.
- Buildability is a selection effect: compare proxy metrics and label distributions
  between buildable and unbuildable repositories, and report estimates by build status.
- In this preliminary phase the labellers are automated agents working independently
  from the codebook. That is weaker evidence than human agreement; a human
  spot-check of a subsample is needed before the main study relies on the codebook.
- Scope rule for "required capability": it is judged within the enclosing function.
  When the sequence or a lazy pipeline over it escapes (is returned, stored, or passed
  to a callee that is not a known library operation), the site is flagged as escaping
  and its requirement is recorded as a lower bound.
- Error measures: site detection precision and recall, a confusion matrix per
  capability class, aggregate error per repository.
- Differential error: test whether proxy error varies with the covariates.

**D6. Covariates.** Domain, organisation type, size, age, contributor count, language
version, build system, key dependencies; whether main contributors are conference
speakers, committee members or proposal authors (stored as a repository-level flag
only).

**D7. Analysis discipline.** Pre-registered primary questions; pilot repositories kept
out of the confirmatory sample; covariate slicing is exploratory with
false-discovery control; hierarchical models (sites within repositories); no causal
claims; sensitivity analyses; pinned commits and containerised analyzers.

## Deliverables of the preliminary phase

1. Measurement spec, codebook and conformance corpus.
2. Sampling frames built, with stratum sizes and metadata availability checked.
3. Prototype full analyzer and proxy ladder for C++, Rust, Swift and Julia, passing
   the conformance corpus.
4. A stratified pilot: about 30–40 repositories per language through the proxies and
   at least 10 per language through the full analyzer (placeholders until the frames
   exist).
5. A validation report: proxy accuracy, differential error, the buildability effect,
   and variance estimates that set the main study's sample size.
6. A draft pre-registration for the main study.
7. Survey matrix, glossary, casebook and annotated bibliography.

## After the preliminary phase (owner's standing instruction, 2026-12-06)

Once the pilot is done, the coordinator does not stop for approval. In order:

1. **Review** all preliminary work critically: surveys, verification results, the
   sampling design and frames, the spec, the analyzers, pilot data and validation.
2. **Decide** every open question on scientific grounds and record each decision
   with its evidence and the alternatives rejected, in `reports/decisions.md`.
3. **Design** the main study: a frozen pre-registration (primary questions,
   estimands, sample sizes from the pilot's variance estimates, analysis plan,
   stopping rules) committed before any confirmatory data is examined.
4. **Execute** the main study and report it, with the same evidence standard.

All delegated work uses the same model family as the preliminary phase. Pilot
repositories stay out of the confirmatory sample.

## Exit criteria

1. Which languages and protocol families get full treatment?
2. Does a proxy suffice, or is type resolution required, and at what cost per
   repository?
3. Is the provided/required/gap classification stable between two labellers?
4. Which casebook items and Flux questions are answerable with data, and which only
   by argument?
