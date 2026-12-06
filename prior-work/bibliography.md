# Prior-work scan: annotated bibliography (workstream E)

Date of scan: 2026-12-06. Scope and themes as assigned in the workstream E brief; see
`PLAN.md` §D for the study these entries inform. Methodological consequences are in
`methods-lessons.md`.

## How to read this file

**Status labels** (per `CONVENTIONS.md`, refined for literature):

- **V-full**: I read the relevant sections of the full text in this session (either the PDF
  directly, with the passage located, or through a paper-reading tool that answered
  specific questions against the full PDF; the latter is marked "V-full (tool)").
- **V-abs**: I read the abstract (and metadata) in this session, not the full text.
- **S**: secondary only: a literature-search tool's summary or a web page about the work;
  I did not read the abstract myself. Treat numbers as leads.
- **U**: unverified, from memory; not confirmed in this session.

Fields per entry: citation, link, status, **what was measured**, **corpus and selection**,
**technique** (syntactic / type-resolved / dynamic), **headline numbers**, **threats**
(admitted by the authors, and "Seen:" for ones I add).

**Search log.** Academic search used a literature-search service with four deep searches
(goals reproduced in the appendix at the end of this file) plus targeted title lookups; a
fifth deep search (theme 5, design literature) could not run because the service's free
usage limit was reached during the session, so theme 5 relies on web search and direct
fetches of primary documents. Web searches and page fetches covered the gaps. PDFs fetched
for close reading are in `/home/user/research-work/prior-work/pdfs/` (not in the
repository).

---

## Headline answer: has the distribution of *required* traversal capability been measured?

**No published study found measures it, in any language.** Four deep and several
targeted searches turned up no study that classifies traversal sites by the capability
they *need* (single pass / multipass / bidirectional / random access) as opposed to the
capability the source type *provides* or the syntax used. The closest work, in decreasing
closeness:

1. **Åkerblom & Castegren 2024** (dynamic JVM array traces, [Ake24] below): the nearest
   *measurement*. It classifies observed array index sequences; increasing traversals
   (linear or repeated-step) are 53.8% of accesses, decreasing 7.6%, constant-index 7.5%,
   unidentified 15.1% after two rounds. It is dynamic, benchmark-only (Renaissance),
   arrays only, and it does not claim anything about what interface would suffice.
2. **Allamanis et al. 2018, loop idioms** ([All18]): semantic loop idioms over C#; reports
   loop-kind shares (foreach 46.6%, for 37.3%, while 14.0%, do 2.0%) and that the top 50
   idioms cover ~50% of loops, but does not classify required access.
3. **Tools that decide "this index loop only needs a forward pass"**, used as refactoring
   checks, not as studies: clang-tidy `modernize-loop-convert` (C++) and Clippy
   `needless_range_loop` (Rust). No published prevalence numbers from either were found.
   They are directly reusable as proxy detectors (theme 6).
4. **"Potential use" studies**: Dyer et al. 2014 counted places where newer Java
   features *could* have been used, but enhanced-for was **not** among the
   potential-use features analysed (checked in the full text, §5.4, Fig. 15).
   LambdaFicator ([Gyo13]) converted 1,709 collection-iterating loops in 9 projects, a
   tool evaluation rather than a prevalence estimate.
5. **Provided-capability censuses**: Java collection type frequencies ([Cos17], [Dye14])
   tell us what is *available* at declarations (e.g. ArrayList ≈47% of collection
   instantiations), not what is used.

A gap this clear is itself a finding: the study's primary quantity has no prior
estimate to calibrate sample sizes against, so the pilot's variance estimates are the
only basis for power calculations.

---

## Theme 1. Empirical studies of collection, iterator, stream and pipeline usage

### [All18] Mining Semantic Loop Idioms

- Allamanis, M., Barr, E. T., Bird, C., Devanbu, P., Marron, M., Sutton, C. *IEEE
  Transactions on Software Engineering* 44(7):651–668, 2018.
  <https://doi.org/10.1109/TSE.2018.2832048>; author version
  <https://www.cs.ucdavis.edu/~devanbu/tse-coils-paper.pdf>. Earlier technical report
  "Mining Semantic Loop Idioms from Big Code" (MSR-TR-2016-1116).
- **Status:** V-full (author PDF read; §3 corpus/statistics, §5 second corpus,
  nonidiomatic-loop analysis).
- **Measured:** loop size, nesting, cyclomatic complexity by loop kind; LINQ operator
  frequencies and bigram transitions; semantic loop idioms ("coiled" ASTs abstracting
  variable mutability/purity) and their coverage; manual mapping of top idioms to LINQ.
- **Corpus/selection:** (1) top 500 C# GitHub projects by a popularity score (sum of
  z-scores of forks and watchers) from GitHub Archive: 25.4 MLOC, 277,456 loops,
  1,109,824 LINQ operations. (2) Buildable corpus: 30 projects sampled uniformly from the
  500; only **11 of 30** survived the filters (compiles, has NUnit tests with passing
  tests, .NET 4.5 not Mono) → 577 kLOC, 34,637 tests, purity/mutability data for 5,548
  methods.
- **Technique:** syntactic statistics on corpus 1; for idioms, syntax plus *dynamic*
  analysis ("property modulo testing": run tests, snapshot heap before/after) to infer
  mutability/purity.
- **Headline numbers:** loop kinds foreach 46.6%, for 37.3%, while 14.0%, do 2.0%
  (Table 1); 90% of loops singly nested, 99% at most 2 levels; 90% under 15 LOC. Top 10
  idioms cover 30% of loops, top 50 about 50%, top 150 about 70%; 22.4% of loops
  matched no idiom. Of 100 sampled non-idiomatic loops, 41% were in test code, 8%
  generated/translated, 13% domain-specific. A LINQ suggestion engine built from the top
  25 idioms covered 45.4% of loops with 89% judged correct by annotators. Identified a
  missing LINQ `Enumerate` (index-tracking) operator.
- **Threats:** admitted: the buildability/test filter "could bias our sample, but this
  bias is unlikely to correlate with the properties of the idioms" (§5, second corpus).
  Seen: popularity-ranked frame; 63% attrition at the build stage with no comparison of
  dropped projects; C# only; dynamic purity limited to tested methods. Directly relevant
  as a design precedent for our two-phase plan *and* as a warning about build attrition.

### [Ake24] Arrays in Practice: An Empirical Study of Array Access Patterns on the JVM

- Åkerblom, B., Castegren, E. *The Art, Science, and Engineering of Programming* 8(3),
  article 14, 2024. <https://doi.org/10.22152/programming-journal.org/2024/8/14>;
  arXiv <https://arxiv.org/abs/2403.02416>.
- **Status:** V-full (tool).
- **Measured:** every array load/store (index, read/write, length, thread, source
  location); recurring index-sequence shapes per array.
- **Corpus/selection:** the 25 Renaissance benchmarks (7 Java, 18 Scala); a curated
  benchmark suite, not a sample. 3.80 billion accesses to 93.6 million arrays; 12
  benchmarks completed, 13 stopped after more than 10 GB of logs.
- **Technique:** dynamic (ASM bytecode instrumentation of the 16 array bytecodes); JDK
  library code excluded.
- **Headline numbers:** accesses: repeated-step increasing 30.8%, linear increasing 23.0%,
  linear decreasing 7.5%, constant index 7.5%; unidentified 30.8% after round one, 15.1%
  after round two (Table 5). On average 69.8% of distinct patterns fully encodable by the
  simple shapes, 81.4% after round two. Authors note the two dominant increasing shapes
  "could be controlled by a for loop" (§7).
- **Threats:** admitted (§6): benchmark representativeness; uninstrumented JDK and
  generated code; 32-bit identity-hash collisions merging arrays; aborted runs (checked:
  within 3.3 pp); execution-path dependence; manual shape catalogue. Seen: it measures
  *observed order*, not *requirement*; "unidentified" is not "random". Nearest prior
  measurement to our RQ2.

### [Kha20] An Empirical Study on the Use and Misuse of Java 8 Streams

- Khatchadourian, R., Tang, Y., Bagherzadeh, M., Ray, B. FASE 2020, LNCS 12076,
  pp. 97–118. <https://doi.org/10.1007/978-3-030-45234-6_5>
- **Status:** V-full (tool).
- **Measured:** stream attributes (parallel/sequential, ordering, side effects, stateful
  intermediate operations); stream API call frequencies; stream-related bug fixes.
- **Corpus/selection:** 34 GitHub Java projects (5.53 MLOC), chosen partly from prior
  studies and partly for diversity; subsets of 18 (attributes) and 22 (bugs).
- **Technique:** type-resolved (Eclipse JDT bindings for API calls); interprocedural
  typestate analysis with k-CFA call graph and WALA mod-ref for attributes; manual
  classification of 719 keyword-mined commits.
- **Headline numbers:** 14,536 stream-method calls; top: `toList` 3,161, `collect` 2,885,
  `map` 2,516, `filter` 1,292. Of 1,038 analysed streams, 13 parallel (1.25%), 86.42%
  ordered, 9.3% with side effects, 2.31% with stateful intermediate operations. 61 stream
  bug fixes among 719 examined commits.
- **Threats:** admitted: representativeness; entry-point choice affects analysis;
  custom streams not modelled; manual classification bias. Seen: purposive sample.

### [Ros22], [Ros23] Characterizing Java Streams in the Wild; Large-scale characterization of Java streams

- Rosales, E., Rosà, A., Basso, M., Villazón, A., Orellana, A., Zenteno, Á., Rada, J.,
  Binder, W. ICECCS 2022, pp. 143–152. <https://doi.org/10.1109/ICECCS54210.2022.00025>.
  Rosales, E., Basso, M., Rosà, A., Binder, W. *Software: Practice and Experience*
  53:1763–1792, 2023. <https://doi.org/10.1002/spe.3213>
- **Status:** V-abs (both).
- **Measured:** runtime characteristics of stream pipelines (sequential vs parallel,
  feature popularity, inefficiencies/misuse) as exercised by unit tests.
- **Corpus/selection:** public GitHub projects processed by an automated pipeline;
  exact selection not in the abstract.
- **Technique:** dynamic (custom profiler run under each project's tests).
- **Headline numbers:** not in abstracts (confirm prior static findings at larger scale).
- **Threats:** Seen: only test-exercised code is observed; projects whose tests do not
  run drop out (same selection mechanism as our Julia tracing plan).

### [Maz17] Understanding the use of lambda expressions in Java

- Mazinanian, D., Ketkar, A., Tsantalis, N., Dig, D. *PACMPL* 1 (OOPSLA), 85, 2017.
  <https://doi.org/10.1145/3133909>
- **Status:** V-abs.
- **Measured:** characteristics and adoption trends of lambdas; developer motivations.
- **Corpus/selection:** 241 open-source projects, 19,770 contributors, 100,540 lambdas;
  survey of 97 developers (firehouse interviews).
- **Technique:** static (abstract says "statically scrutinize"; resolution level not
  stated in the abstract).
- **Headline numbers:** lambda introduction per added line up 54% in 2016 over 2015;
  general functional interfaces preferred over specialised ones; currying not adopted.
- **Threats:** not in abstract.

### [Tan19] A Study on the Current Status of Functional Idioms in Java

- Tanaka, H., Matsumoto, S., Kusumoto, S. *IEICE Trans. Inf. & Syst.* E102.D(12):2414–2422,
  2019. <https://doi.org/10.1587/transinf.2019mpp0002>
- **Status:** S. 100 projects, ~130,000 revisions; lambdas in 16% of projects, streams and
  `Optional` in 2–3% (search-tool summary).

### [Nos21] How Do Developers Use the Java Stream API?

- Nostas, J., Sandoval Alcocer, J. P., Costa, D. E., Bergel, A. ICCSA 2021, LNCS,
  pp. 323–335. <https://doi.org/10.1007/978-3-030-87007-2_23>
- **Status:** U (abstract unavailable to me; title and venue only).

### [Gyo13] Crossing the gap from imperative to functional programming through refactoring

- Gyori, A., Franklin, L., Dig, D., Lahoda, J. ESEC/FSE 2013, pp. 543–553.
  <https://doi.org/10.1145/2491411.2491461>
- **Status:** V-abs.
- **Measured:** applicability and accuracy of automated refactorings, including
  collection-iterating `for` loops → functional operations.
- **Corpus:** 9 open-source Java projects. **Technique:** type-resolved (NetBeans
  refactoring infrastructure; U for the exact infrastructure).
- **Headline numbers:** 1,263 anonymous-class → lambda and 1,709 loop → functional
  refactorings applied.
- **Threats:** Seen: tool evaluation, not a prevalence estimate; no denominator of all
  loops. Relevant because a loop that is convertible to `forEach`/`map` needs only a
  single forward pass, so the tool's preconditions are a candidate operationalisation.

### [Dye14] Mining billions of AST nodes to study actual and potential usage of Java language features

- Dyer, R., Rajan, H., Nguyen, H. A., Nguyen, T. N. ICSE 2014, pp. 779–790.
  <https://doi.org/10.1145/2568225.2568295>; PDF
  <https://lab-design.github.io/papers/ICSE-14/icse14.pdf>; supplementary
  <https://boa.cs.iastate.edu/java-features/>
- **Status:** V-full (PDF; §5.1, Fig. 8, §5.4–5.6).
- **Measured:** adoption over time of 18 Java language features; "potential uses" where a
  feature could have been used; conversions of old code.
- **Corpus/selection:** all Java projects in Boa's SourceForge dataset: over 31k projects,
  9 million files, 18 billion AST nodes; some RQs filter out projects with few developers.
- **Technique:** syntactic (Boa AST; no type resolution).
- **Headline numbers:** enhanced-for among the most used features (about 3 uses per file
  that uses it). Generic-typed variable declarations by raw type (Fig. 8): `List` 32.3%,
  `ArrayList` 19.1%, `Map` 10.3%, `HashMap` 7.5%, `Set` 7.2%, `Collection` 5.7%,
  `Vector` 5.1%, `Iterator` 4.5%. Potential-use analysis covers assert, varargs, binary
  literals, underscores in literals, diamond, multi-catch, try-with-resources;
  **enhanced-for potential use was not measured.**
- **Threats:** admitted (§5.6): committer is not author; commit timestamps; open source ≠
  industry. Seen: name-based typing (a `List` from a non-JDK package counts the same);
  SourceForge-era corpus.

### [Cos17] Empirical Study of Usage and Performance of Java Collections

- Costa, D., Andrzejak, A., Seboek, J., Lo, D. ICPE 2017, pp. 389–400.
  <https://doi.org/10.1145/3030207.3030221>; PDF
  <https://research.spec.org/icpe_proceedings/2017/proceedings/p389.pdf>
- **Status:** V-full (PDF §3).
- **Measured:** collection implementations at declarations and instantiation sites;
  element types; initial-capacity specification; then benchmarks of alternative
  libraries.
- **Corpus/selection:** GitHub Java Corpus (Allamanis & Sutton 2013): 10,986 projects,
  268 MLOC, plus a "Top50" subset by popularity.
- **Technique:** syntactic: JavaParser declarations/instantiations filtered by the regex
  `.*List|.*Map|.*Set|.*Queue|.*Vector`, manual false-positive removal for the top 99%
  of types by frequency.
- **Headline numbers:** lists ≈56%, maps ≈28%, sets ≈15%, queues 1.23% of usages;
  `ArrayList` 47%, `HashMap` ≈23%, `HashSet` ≈10%, `LinkedList` ≈5%; the four together
  ≈83% of declared collections; similar in Top50. Initial capacity given for ≈19% of
  `ArrayList` instantiations (400-site manual sample).
- **Threats:** Seen: regex+name typing; measures *provided* type at declaration, not the
  operations applied. Useful as a provided-capability baseline for Java.

### [Gil05] Micro patterns in Java code

- Gil, J., Maman, I. OOPSLA 2005, pp. 97–116. <https://doi.org/10.1145/1094811.1094819>
- **Status:** V-abs. 27 mechanically recognisable class-level patterns; ~75% of classes
  match one; 70,000 classes. Relevant as an early example of a codebook of mechanically
  checkable patterns with corpus statistics.

### [Zha22] Making Python code idiomatic by automatic refactoring non-idiomatic Python code with Pythonic idioms

- Zhang, Z., Xing, Z., Xia, X., Xu, X., Zhu, L. ESEC/FSE 2022.
  <https://doi.org/10.1145/3540250.3549143>
- **Status:** V-full (tool).
- **Measured:** prevalence of nine idioms (list/set/dict comprehension, chained
  comparison, truth-value test, loop-else, multiple assignment targets, starred call
  arguments, multiple `for` targets) and their non-idiomatic counterparts; refactoring
  accuracy.
- **Corpus/selection:** top 10,000 Python repositories by stars; 7,638 parseable with
  Python 3; 506,765 files.
- **Technique:** syntactic (AST patterns with some inter-statement constraints).
- **Headline numbers:** list comprehension 349,912 idiomatic vs 26,510 non-idiomatic
  (7.0%); set comprehension 14.6%, dict comprehension 20.2%, multiple `for` targets 6.3%
  non-idiomatic. Detection accuracy 0.995 (tests) / 0.998 (900-case review); no
  precision/recall or recall estimate. `for i in range(len(x))` and `enumerate` are
  **not** measured.
- **Threats:** admitted: implementation errors, reviewer bias, external validity. Seen:
  star-ranked, parse-filtered frame; accuracy ≠ recall.

### [Zha24], [Zha24b] Follow-ups on Pythonic idioms

- Zhang et al., *IEEE TSE* 2024 (12 idioms, 7,577 repositories) and ICSE 2024 (DeIdiom).
  **Status:** S.

### [Rio26] A Large-Scale Analysis of C++ Lambdas and Their Capture Lists in Opensource Repositories

- Rios, L. R. S., Gualandi, H. M. SBLP 2026. <https://doi.org/10.5753/sblp.2026.27674>
- **Status:** V-full (tool).
- **Measured:** lambda density (per 10 kLOC) and capture-list style, latest revision and
  monthly history.
- **Corpus/selection:** 1,665 repositories: 1,000 from GitHub search for C++ sorted
  descending (API stopped at 1,000) and 690 GitLab C++ projects with >10 stars.
- **Technique:** syntactic (tree-sitter query + regexes); tokei for LOC.
- **Headline numbers:** 24.2% of repositories have no lambdas; ~70% adopted by mid-2024;
  most-used capture per repository `[]` 38.3%, `[&]` 26.1%, explicit 23.5%. STL algorithm
  usage **not** measured.
- **Threats:** admitted (§4.1): near-duplicate repositories retained; **vendored code
  dominates some counts (FreeBSD's lambdas came from vendored LLVM)**; duplicate files
  not removed (hash estimate: 26% of C++ files, 12% of lambda-containing files are
  duplicates); `.h` C-vs-C++ ambiguity shifts the denominator. Concrete warnings for our
  C++ frame.

### [Ues16], [Luc23], [Wu15b], [Kim20] C++ feature-usage studies

- Uesbeck, P. M., Stefik, A., et al. "An empirical study on the impact of C++ lambdas and
  programmer experience", ICSE 2016. <https://doi.org/10.1145/2884781.2884849>.
  **Status:** U for content (a controlled experiment on comprehension, not a corpus
  study, from memory).
- Lucas, W., et al. "Embracing modern C++ features: An empirical assessment on the KDE
  community", *J. Softw. Evol. Process* 2023. <https://doi.org/10.1002/smr.2605>.
  **Status:** V-abs: widespread adoption of lambdas, `auto` and **range-based for** in
  KDE; modernisation largely via automated tools. Seen: single community.
- Wu, D., Chen, L., Zhou, Y., Xu, B. "How do developers use C++ libraries? An empirical
  study", SEKE 2015. <https://doi.org/10.18293/SEKE2015-9>. **Status:** V-abs: 30
  applications, 379 revisions, 149 MLOC; Containers, Utilities and Strings libraries
  used most.
- Kim, D., Ho, L. "The Reaction of Open Source Projects to C++ Templates and Lambdas: An
  Empirical Replication Study", SEKE 2020. <https://doi.org/10.18293/SEKE2020-121>.
  **Status:** S.
- No published mining study of C++20 ranges/`std::views` adoption was found (web search;
  JetBrains developer-ecosystem surveys report self-reported C++20 use only).

### [Pan15] Loop Patterns in C Programs

- Pani, T., Veith, H., Zuleger, F. *ECEASST* 72, 2015.
  <https://doi.org/10.14279/tuj.eceasst.72.1014>
- **Status:** V-full (tool).
- **Measured:** syntactic termination classes ("FOR loops", syntactically bounded loops)
  of C loops. **Corpus:** cBench, GNU coreutils, SPEC CPU2006 C, Mälardalen WCET (benchmark
  suites, not sampled). **Technique:** Clang-based static analysis (Sloopy).
- **Headline numbers:** strict FOR class 33.7–39.2% of loops (54.6% WCET); weakest
  generalised class 48.5–81.7%.
- **Threats:** no section; assumptions on aliasing/purity; benchmark suites. Does **not**
  say whether loops index arrays sequentially.

### [Fra15] CLAPP: characterizing loops in Android applications

- Fratantonio, Y., et al. ESEC/FSE 2015. <https://doi.org/10.1145/2786805.2786873>
- **Status:** S. 4.1 million loops in 11,823 apps; 63.28% bounded. Loop bounds only.

### [Wan15] Developing a model of loop actions by mining loop characteristics from a large code corpus

- Wang, X., Pollock, L. L., Vijay-Shanker, K. ICSME 2015.
  <https://doi.org/10.1109/ICSM.2015.7332451>
- **Status:** V-abs. Identifies high-level actions of loops (count, find max, compare
  pairs) in Java; 14,317 projects for documentation rate (<20% of loops commented);
  evaluated over 7,159 programs. Seen: the action taxonomy overlaps our "operation" field.

### Other leads, not verified

- Knuth, D. E. "An empirical study of FORTRAN programs", *Software: Practice and
  Experience* 1(2), 1971. **Status:** S via [All18]: 7,933 programs; 95% of loops
  increment the index by one; 87% have ≤5 statements. (The earliest loop census.)
- Peng et al. SANER 2021 (Python features, 35 projects, `for` loops among top five
  features; V-abs); Yang, Milanova, Hirzel MSR 2022 (complex Python features; S);
  Sangle & Muvva FSE 2019 and Rao & Chimalakonda EASE 2020 (Python lambdas; S);
  Zampetti et al. ICSME 2022 (fault-inducing functional constructs in Python; S);
  Midolo & Tramontana 2021/2025 (Java loop-to-stream refactoring; S); Albiz & Lam 2009
  (data-structure implementation and use in Java; S); de Oliveira et al. MSR 2019
  (energy-efficient collection recommendation; S); Shacham, Vechev, Yahav, "Chameleon:
  adaptive selection of collections", PLDI 2009 (V-abs; dynamic, IBM J9, small benchmark
  set); Basios et al., "Darwinian data structure selection", ESEC/FSE 2018 (V-abs; 5
  DaCapo + 8 popular + **30 uniformly sampled GitHub projects**).
- API usage frequency distributions in general: Allamanis & Sutton, "Mining source code
  repositories at massive scale using language modeling", MSR 2013
  (<https://doi.org/10.1109/MSR.2013.6624029>; created the GitHub Java Corpus used by
  [Cos17]; S); Sawant & Bacchelli fine-GRAPE (theme 3). Zipf-like API frequency is widely
  asserted; I did not verify a specific source in this session.
- **Rust and Swift:** no peer-reviewed study of iterator-vs-loop or `Sequence`/
  `Collection` usage was found. Rust corpus studies exist for `unsafe` (theme 3/6), and
  their pipelines are reusable.

---

## Theme 2. Mining-software-repositories methodology: sampling and bias

### [Kal14] The promises and perils of mining GitHub; [Kal15b] An in-depth study of the promises and perils of mining GitHub

- Kalliamvakou, E., Gousios, G., Blincoe, K., Singer, L., German, D. M., Damian, D. MSR
  2014, pp. 92–101. <https://doi.org/10.1145/2597073.2597074>. Extended: *Empirical
  Software Engineering* 21:2035–2071, 2016. <https://doi.org/10.1007/s10664-015-9393-5>
  (the search tool's metadata lists the MSR paper as "2009"; the DOI is MSR 2014).
- **Status:** S (abstract summary via search tool), U for exact numbers.
- **Measured/headline:** most repositories are personal and inactive; many are not
  software (storage, web hosting); nearly 40% of pull requests that look unmerged were in
  fact merged. Recommendations for researchers.
- **Lesson:** a random repository is usually not a software project; activity metadata
  can mislead.

### [Mun17] Curating GitHub for engineered software projects (reaper)

- Munaiah, N., Kroh, S., Cabrey, C., Nagappan, M. *Empirical Software Engineering*
  22:3219–3253, 2017. <https://doi.org/10.1007/s10664-017-9512-6>
- **Status:** V-abs.
- **Measured:** "dimensions" of engineering practice (architecture, CI, documentation,
  history, issues, licence, unit tests, …) for 1,857,423 repositories; classifiers for
  "engineered project".
- **Headline numbers:** on 200 ground-truth repositories, best classifier precision 82%,
  recall 86%; the ≥10-stars rule precision 97% but **recall 32%**.
- **Threats:** Seen: "engineered" is an operational definition; ground truth small.

### [Pic19] PHANTOM: Curating GitHub for engineered software projects using time-series clustering

- Pickerill, P., Jungen, H. J., Ochodek, M., Maćkowiak, M., Staron, M. *Empirical Software
  Engineering* 25:2897–2929, 2020. <https://doi.org/10.1007/s10664-020-09825-8>
- **Status:** S. Git-log time series only; 1.78 M repositories on a desktop; up to 0.87
  precision / 0.94 recall against reaper labels. Language-agnostic by design but not
  validated per language.

### [Lop17] DéjàVu: a map of code duplicates on GitHub

- Lopes, C. V., Maj, P., Martins, P., Saini, V., Yang, D., Zitny, J., Sajnani, H., Vitek, J.
  *PACMPL* 1 (OOPSLA), 84, 2017. <https://doi.org/10.1145/3133908>
- **Status:** V-abs.
- **Corpus:** 4.5 M non-fork GitHub projects, 428 M files (Java, C++, Python, JavaScript).
- **Headline numbers:** only 85 M unique files: 70% of files are clones of earlier files;
  JavaScript 6% distinct, Java 60% distinct; 9–31% of projects have ≥80% of files found
  elsewhere. C++ figure not in the abstract.
- **Lesson:** deduplicate files and project families *before* computing per-LOC or
  per-site weights; vendored copies of popular libraries can dominate.

### [Spi20], [Moc20], [Pie20b], [Moc26] Repository deduplication and fork families

- Spinellis, D., Kotti, Z., Mockus, A. "A Dataset for GitHub Repository Deduplication",
  MSR 2020. <https://doi.org/10.1145/3379597.3387496>. **S**: 10.6 M repositories judged
  copies; 30,095 duplicates in the reaper dataset.
- Mockus, A., et al. "A Complete Set of Related Git Repositories Identified via Community
  Detection Approaches Based on Shared Commits", MSR 2020.
  <https://doi.org/10.1145/3379597.3387499>. **S**.
- Pietri, A., Rousseau, G., Zacchiroli, S. "Forking Without Clicking: on How to Identify
  Software Repository Forks", MSR 2020. <https://doi.org/10.1145/3379597.3387450>. **S**:
  platform fork flags miss millions of history-related repositories.
- Mockus, A. "Deforking the World of Code", arXiv 2026.
  <https://doi.org/10.48550/arXiv.2606.29550>. **S**: shared-commit project-family map;
  boilerplate commits create spurious giant components, hence a capped variant.

### [Nag13] Diversity in software engineering research

- Nagappan, M., Zimmermann, T., Bird, C. ESEC/FSE 2013 (page numbers not confirmed).
  <https://doi.org/10.1145/2491411.2491415>
- **Status:** V-abs.
- **Measured:** "sample coverage": share of a population similar to a sample along chosen
  dimensions; algorithm to pick projects that increase coverage. Demonstrated on ICSE/FSE
  samples against 20,000 active Ohloh projects.
- **Lesson:** report the universe (target population) and the space (dimensions that may
  influence results) alongside coverage.

### [Bal22] Sampling in software engineering research: a critical review and guidelines

- Baltes, S., Ralph, P. *Empirical Software Engineering*, 2022 (preprint 2020; volume/article number U).
  <https://doi.org/10.1007/s10664-021-10072-8>
- **Status:** S (full-text summary via search tool).
- **Measured:** sampling practice in 120 papers from four top venues (2014–2019).
- **Headline:** purposive and convenience sampling dominate; representativeness often
  claimed without a defined population; GitHub's size or random selection within it does
  not make a sample representative.
- **Lesson:** state population, frame, sampling procedure, and limit claims to the frame.

### [Dab21] Sampling Projects in GitHub for MSR Studies (GHS)

- Dabić, O., Aghajani, E., Bavota, G. MSR 2021, pp. 560–564.
  <https://doi.org/10.1109/MSR52588.2021.00074> (U for DOI suffix; arXiv
  <https://arxiv.org/abs/2103.04682>).
- **Status:** S. 735,669 repositories, 25 metadata fields, **only repositories with ≥10
  stars**; 2021 snapshot included C++ and Swift but not Rust or Julia.
- **Lesson:** convenient but star-floored; not a frame for long-tail claims.

### [Dab24] SEART Data Hub

- Dabić, O., Tufano, R., Bavota, G. ICSME 2024. <https://doi.org/10.1109/ICSME58944.2024.00097>.
  **S**: same ≥10-star floor; Java and Python only at publication.

### [Ray14] and [Ber19]: the "programming languages and code quality" controversy

- Ray, B., Posnett, D., Filkov, V., Devanbu, P. "A large scale study of programming
  languages and code quality in GitHub", FSE 2014. <https://doi.org/10.1145/2635868.2635922>
  (CACM 2017 version). **Status:** V-abs via [Ber19] description: 729 projects, 17
  languages, top projects by stars.
- Berger, E. D., Hollenbeck, C., Maj, P., Vitek, O., Vitek, J. "On the Impact of
  Programming Languages on Code Quality: A Reproduction Study", *ACM TOPLAS* 41(4):21,
  2019. <https://doi.org/10.1145/3340571>; arXiv <https://arxiv.org/abs/1901.10220>.
  **Status:** V-full (arXiv PDF: abstract, §4.2–4.3, §5.3–5.4).
- **Findings of the reproduction:** of 11 claimed language–defect associations, only 4
  remain significant after cleaning and correction, with very small effects. Specific
  problems: 27,450 duplicated commits (1.86%) mostly from 18 bitcoin variants selected by
  stars; C++ commits to `.h` headers and some C++ extensions missing (language-attribution
  error); bug-commit classifier false-positive rate 36% (FN 11%) from manual labelling;
  multiple-comparison handling.
- **Reusable technique:** they propagate classifier error with a bootstrap that resamples
  projects and redraws labels from `Binom(bcommits, 1−FP) + Binom(commits−bcommits, FN)`,
  then apply Bonferroni over 16 tests (§4.2). A template for our proxy-error propagation.
- **Recommendations (§5.3):** "Using GitHub stars to select projects is fraught with
  perils"; random GitHub sampling is not appropriate either (duplicates, throwaway
  projects); curate manually below ~1,000 projects, automate above; describe the
  developer population (open source ≠ industry, §5.4).
- **Disagreement on record:** the original authors dispute parts of the reproduction
  (Devanbu & Filkov rebuttal, arXiv <https://arxiv.org/abs/1911.07393>; a response
  "Rebuttal²", arXiv <https://arxiv.org/abs/1911.11894>), including FDR vs Bonferroni.
  **Status:** S (titles/snippets only). Furia, Torkar, Feldt, "Applying Bayesian Analysis
  Guidelines to Empirical Software Engineering Data", *ACM TOSEM* 2022
  (<https://doi.org/10.1145/3490953>; S) reanalyse the same data with multilevel Bayesian
  models.

### [Maj24] The Fault in Our Stars: Designing Reproducible Large-scale Code Analysis Experiments

- Maj, P., Muroya, S., Siek, K., Di Grazia, L., Vitek, J. ECOOP 2024, LIPIcs 313, 27.
  <https://doi.org/10.4230/LIPIcs.ECOOP.2024.27>
- **Status:** V-abs (abstract read from the LIPIcs PDF; the download held only 6 pages, so
  body claims are S).
- **Contribution:** a standard design: state the population of interest, how it is
  sampled, and how reproducibility is ensured; discourages extrinsic attributes such as
  stars. S: star-selected samples skew larger, older and toward experienced developers;
  reproductions with different samples changed published conclusions; CodeDJ tooling.

### [Kau26] Removing Noise or Introducing Bias? The Hidden Cost of MSR Filtering

- Kaushik, M., Bawa, J. arXiv:2609.18953, 2026. <https://doi.org/10.48550/arXiv.2609.18953>
- **Status:** V-abs (from PDF).
- **Measured:** demographics and inter-variable correlations of 1.57 M SEART repositories
  under common star/commit thresholds versus a language-stratified random sample.
- **Headline:** filters hide abandonment (73.42% abandoned), favour ecosystems and
  governance styles, and distort relationships between variables. S: C++ drops out of
  the top five languages at ≥500 stars.
- **Threats:** Seen: SEART's ≥10-star floor; preprint.

### [Mal24] The Role of Data Filtering in Open Source Software Ranking and Selection

- Malviya-Thakur, A., Mockus, A. WSESE 2024. <https://doi.org/10.1145/3643664.3648210>.
  **S**: filtering by author count reverses the sign of the commits–stars relationship in a
  100k-repository World of Code sample; recommends broad frames with strata and weights.

### [Bor18] What's in a GitHub Star?

- Borges, H., Valente, M. T. *Journal of Systems and Software* 146:112–129, 2018.
  <https://doi.org/10.1016/j.jss.2018.09.016>
- **Status:** S. Stars signal appreciation, bookmarking or use; promotion drives growth;
  top-5,000 repositories only.

### [He24] Six Million (Suspected) Fake Stars on GitHub

- He, H., et al. ICSE 2026 (arXiv 2024). <https://doi.org/10.1145/3744916.3764531>.
  **S**. Star counts are manipulated at scale.

### [Gor24] On the Creation of Representative Samples of Software Repositories

- Gorostidi, J., et al. ESEM 2024. <https://doi.org/10.1145/3674805.3690747>.
  **S**: four-phase variable-aligned stratified random sampling with a Python
  implementation; representativeness only for the stratification variables.

### [Lef23], [Lef26], [Maj21] Reproducible selection from archives

- Lefeuvre, R., et al. "Fingerprinting and Building Large Reproducible Datasets", ACM REP
  2023. <https://doi.org/10.1145/3589806.3600043>. **S**: time-stamped queries over
  Software Heritage; selection date changes sample size dramatically; a nominally
  multi-forge sample was >99% GitHub.
- Lefeuvre, R., et al. "Modeling Sampling Workflows for Code Repositories", MSR 2026.
  <https://doi.org/10.1145/3793302.3793369>. **S**.
- Maj, P., et al. "CodeDJ: Reproducible Queries over Large-Scale Software Repositories",
  DARTS 2021. <https://doi.org/10.4230/DARTS.7.2.13>. **S**.

### [Ma20], [Ma19] World of Code; [Pie20], [DiC17] Software Heritage

- Ma, Y., et al. "World of Code: An Infrastructure for Mining the Universe of Open Source
  VCS Data", MSR 2019 <https://doi.org/10.1109/MSR.2019.00031>; *Empirical Software
  Engineering* 2021 <https://doi.org/10.1007/s10664-020-09905-9>. **S**: cross-forge Git
  object store with author/project/blob maps; opportunistic discovery, Git only.
- Pietri, A., Spinellis, D., Zacchiroli, S. "The Software Heritage Graph Dataset", MSR 2019
  <https://doi.org/10.1109/MSR.2019.00030> and MSR 2020
  <https://doi.org/10.1145/3379597.3387510>. **S**. Di Cosmo, R., Zacchiroli, S.
  "Software Heritage: Why and How to Preserve Software Source Code", iPRES 2017 (S).
- **Lesson:** both are the closest things to a census frame and support dated,
  reproducible selection; neither is complete. `archive.softwareheritage.org` is
  reachable from our environment (CONVENTIONS).

### [Dey24], [Zan22], [Bal25] Classifying repositories by type and domain

- Dey, T., Loungani, J., Ivers, J. "Smarter Project Selection for Software Engineering
  Research", PROMISE 2024. <https://doi.org/10.1145/3663533.3664037>. **V-abs (via
  summary) / S**: after common star/commit/contributor filters, 16.6% of projects are still
  non-software; application/library/plug-in classifier.
- Zanartu, F., Treude, C., Cartaxo, B., Borges, H. S., Moura, P., Wagner, M., Pinto, G.
  "Automatically Categorising GitHub Repositories by Application Domain", arXiv 2022.
  <https://doi.org/10.48550/arXiv.2208.00269>. **S**: README-based; ≥70% precision on
  popular repositories, **0.58 accuracy on less-popular ones**.
- Balla, Š., et al. "Automatic Classification of Software Repositories: a Systematic
  Mapping Study", EASE 2025. <https://doi.org/10.1145/3756681.3756958>. **S**.

### Other items in this theme

- Cosentino, V., Luis, J., Cabot, J. "Findings from GitHub: Methods, Datasets and
  Limitations", MSR 2016. <https://doi.org/10.1145/2901739.2901776>. **S**: 93 GitHub
  studies; sampling and replicability are recurrent weaknesses.
- Falessi, D., Smith, W., Serebrenik, A. "STRESS: A Semi-Automated, Fully Replicable
  Approach for Project Selection", ESEM 2017. <https://doi.org/10.1109/ESEM.2017.22>. **S**.

---

## Theme 3. Measurement validity for static analysis at scale

### Buildability studies

| Study | Language | Frame | Build success | Status |
|---|---|---|---|---|
| Hassan et al. ESEM 2017 <https://doi.org/10.1109/ESEM.2017.11> | Java | top 200 GitHub Java projects | 114/200 (57%) with default commands; ≥57% of the 86 failures auto-resolvable | V-abs |
| Sulír & Porubän PLATEAU 2016 <https://doi.org/10.1145/3001878.3001882> | Java | GitHub sample, root build file required | 38% of 7,264 builds failed; dependencies top cause; success correlates with age/size/recency | S |
| Tufano et al. JSEP 2017 <https://doi.org/10.1002/smr.1838> | Java/Maven | 100 Apache projects, 219,395 snapshots | 38% of history compilable on average; broken snapshots in 96% of projects | V-abs |
| Maes-Bermejo et al. EMSE 2022 <https://doi.org/10.1007/s10664-022-10117-6> | Java | replication + popular GitHub sample | missing external dependencies dominate | S |
| Sulír, Porubän, Chodarev EMSE 2026 <https://doi.org/10.1007/s10664-026-10806-6> | Java | 2,500 projects ≥10 stars | 30–43% build under each of JDK 8–23; 32.6% fail on all; 66.1% build on some JDKs only | S |
| [All18] (above) | C# | 30 random of top-500 | 11/30 compiled with runnable tests | V-full |
| Evans et al. ICSE 2020 (below) | Rust | all 18,478 crates.io crates (Sept 2018) | **15,097 (81%) compiled**; 97% of syntactically valid crates with Rust code; 473 of ~500 most downloaded | V-full |
| Pelenitsyn et al. OOPSLA 2021 (below) | Julia | 1,000 most-starred registry packages | **test suites passed for 760 (76%)** on Julia 1.5.4 | V-full |
| [Fon22] Fonović & Galinac Grbac SQAMIA 2022 <https://ceur-ws.org/Vol-3237/paper-fon.pdf> | C/C++ | GitHub repos tagged c/cpp (990 listed, 562 cloned) | CMake 26/562 (<5%), Make 39/562 (<7%) | V-full; weak design (denominator includes repos without CMake/Make files: 69% had no CMake file) |
| Yu et al. "CXXCrafter", arXiv 2505.21069 (2025) | C/C++ | 752 projects incl. a "Top100" set | agent-based 78%; abstract says popular projects hit on average five errors with default build systems | V-abs; S: a 39% default-command baseline reported in a search snippet |
| Swift Package Index | Swift | registry | **inclusion requires that packages compile** (PackageList README) | V-full (README) |

Lessons: build success is a strong, environment-specific selection filter (between <10%
and ~80% depending on language and effort), correlated with project characteristics, and
some registries (Swift Package Index) are already conditioned on it.

### [Eva20] Is Rust Used Safely by Software Developers?

- Evans, A. N., Campbell, B., Soffa, M. L. ICSE 2020, pp. 246–257.
  <https://doi.org/10.1145/3377811.3380413>; arXiv <https://arxiv.org/abs/2007.00752>
- **Status:** V-full (arXiv PDF §3.2, §5.2, §7).
- **Measured:** `unsafe` use and its propagation through call graphs.
- **Corpus/selection:** all crates.io crates at Sept 2018 (18,478); "most downloaded"
  subset covering 90% of downloads (~500); Servo and dependencies.
- **Technique:** type-resolved (rustc MIR, context-sensitive call graph with generic
  substitutions; conservative and optimistic variants for dynamic dispatch).
- **Headline numbers:** 15,097 crates (81%) analysable after dropping crates that did not
  compile or were unavailable; 473 of the most downloaded compiled; 29% of crates contain
  `unsafe` directly, ~50% when propagated through calls (abstract/intro).
- **Threats:** admitted (§7): dead code; sampling bias. Seen: compile filter tied to one
  compiler version; whole-registry frame is a good precedent.

### [Ast20] How do programmers use unsafe Rust?

- Astrauskas, V., Matheja, C., Poli, F., Müller, P., Summers, A. J. *PACMPL* 4 (OOPSLA),
  136, 2020. <https://doi.org/10.1145/3428204>
- **Status:** S (31,000+ crates; extraction via the Qrates framework). Did not obtain the
  PDF (non-PDF response).

### [Pel21] Type Stability in Julia: Avoiding Performance Pathologies in JIT Compilation

- Pelenitsyn, A., Belyakova, J., Chung, B., Tate, R., Vitek, J. *PACMPL* 5 (OOPSLA), 150,
  2021. <https://doi.org/10.1145/3485527>; arXiv <https://arxiv.org/abs/2109.01950>
- **Status:** V-full (arXiv §5 corpus description).
- **Measured:** type stability and groundedness of compiled method instances.
- **Corpus/selection:** 1,000 most-starred packages of ~5.5k in the General registry
  (early 2021); 10 most starred for manual study.
- **Technique:** dynamic (run package test suites, then query the VM for compiled method
  instances and their inferred types).
- **Headline numbers:** test suites succeeded for 760/1,000; 74% of methods stable
  (Table 1; S for exact definition).
- **Threats:** Seen: star-ranked; test-suite failures (24%) drop out; only exercised
  instantiations observed. This is the closest methodological precedent for our Julia
  analyzer plan (`PLAN.md` §D4), including its attrition rate.

### Partial-program and build-free analysis

- **[Dag08]** Dagenais, B., Hendren, L. "Enabling static analysis for partial Java
  programs", OOPSLA 2008. <https://doi.org/10.1145/1449764.1449790>. **S**: PPA infers
  missing declarations to type-resolve incomplete Java.
- **[Saw16]** Sawant, A. A., Bacchelli, A. "fine-GRAPE: fine-grained APi usage
  extractor", *EMSE* 22:1348–1371, 2017. <https://doi.org/10.1007/s10664-016-9444-6>.
  **S**: per-file JDT binding resolution with API jars chosen from Maven metadata, no
  whole-project build; 1.48 M invocations across five APIs; **no precision/recall
  reported**.
- **[Man16]** Mani, S., Padhye, R., Sinha, V. ISEC 2016.
  <https://doi.org/10.1145/2856636.2856646>. **S**: partial program analysis identifies API
  references with >80% precision in four projects.
- **[Zho17b]** Zhong, H., Wang, X. "Boosting complete-code tool for partial program", ASE
  2017. <https://doi.org/10.1109/ASE.2017.8115677>. **S**: GRAPA resolves unknown names in
  98.5% of 8,198 partial-code commits; 96.1% accuracy.
- **[Kna99]** Knapen, G., et al. "Parsing C++ despite missing declarations", IWPC 1999.
  <https://doi.org/10.1109/WPC.1999.777750>. **S**.
- **[Mel17], [Mel20]** Melo, L. T. C., et al. "Inference of static semantics for incomplete
  C programs", POPL 2018 (*PACMPL* 2) <https://doi.org/10.1145/3158117>; "Type Inference for
  C", TOPLAS 2020. **S**.
- **[Gaz12]** Gazzillo, P., Grimm, R. "SuperC: parsing all of C by taming the
  preprocessor", PLDI 2012. <https://doi.org/10.1145/2254064.2254103>. **S**: parses all
  configurations at once; relevant to C++ files whose meaning depends on macros/flags.
- **[Mur96]** Murphy, G. C., Notkin, D., Griswold, W. G., Lan, E. S. "An empirical study of
  static call graph extractors", ICSE 1996 (TOSEM 1998
  <https://doi.org/10.1145/279310.279314>). **S**: nine C extractors disagreed
  substantially (macros, function pointers). The classic warning that "a parser" is not
  one instrument.
- **[Sch14]** Schaub, S., Malloy, B. "Comprehensive Analysis of C++ Applications using the
  libClang API" (2014). **S**: full Clang parse vs two partial-parser tools on one
  application; differences found.
- **[Mec22]** Mecenero, L., et al. ARES 2022. <https://doi.org/10.1145/3538969.3543828>.
  **S**: Joern's island grammar accepts non-standard C/C++ but yields semantically wrong
  structure; ANTLR4 more accurate after manual clean-up.
- **[Cho25]** Chowdhury, J. M., et al. "ATLAS", ICSME 2026 tool track.
  <https://doi.org/10.1109/ICSME67971.2026.00127>. **S**: build-free tree-sitter C/C++
  CFGs correct for 96.8% (C) / 91.7% (C++) of small files by manual checklist.
- **[Che23]** Chen, A., Yan, Y., Poshyvanyk, D. "ACER: An AST-based Call Graph Generator
  Framework", SCAM 2023. <https://doi.org/10.1109/SCAM59687.2023.00035>. **S**: tree-sitter
  Java call graphs; edge overlap only, no ground truth.
- **[Zha23c]** Zhang, X., Zhou, Y., Tan, S. H. "Codegex", SANER 2023.
  <https://doi.org/10.1109/SANER56733.2023.00022>. **S**: regex bug patterns comparable to
  SpotBugs on 52 projects, up to 590× faster.
- **[Mon24]** Monce, G., et al. "Lightweight Syntactic API Usage Analysis with UCov", ICPC
  2024. <https://doi.org/10.1145/3643916.3644415>. **V-abs**.
- **Semantic indexes:** Creager, D. A., van Antwerpen, H. "Stack graphs: Name resolution
  at scale", EVCS 2023 <https://doi.org/10.4230/OASIcs.EVCS.2023.8> (**S**: tree-sitter plus
  per-language binding rules, powers GitHub code navigation without builds; **no
  precision/recall reported**). Galperin, F., Krause, M., Koschke, R. "Evaluation of the
  Language Server Protocol for Static Dependency Analysis", ICSME 2025
  <https://doi.org/10.1109/ICSME64153.2025.00021> (**S**: seven languages; integration and
  scalability, hours on large projects; no accuracy vs compiler).
- **Gap:** no study found that reports precision/recall of a syntax-only or
  build-free detector *against a type-resolved analysis of the same code* for usage
  mining in C++, Rust, Swift or Julia. Our D5 validation would be new evidence.

---

## Theme 4. Statistics for the design

### Two-phase sampling and misclassification correction

- **[Ney38]** Neyman, J. "Contribution to the Theory of Sampling Human Populations",
  *JASA* 33:101–116, 1938. <https://doi.org/10.1080/01621459.1938.10503378>. **U**
  (double sampling originates here).
- **[Ten70], [Ten71]** Tenenbein, A. "A Double Sampling Scheme for Estimating from
  Binomial Data with Misclassifications", *JASA* 65:1350–1361, 1970
  <https://doi.org/10.1080/01621459.1970.10481170>; sample-size determination,
  *Biometrics* 27:935, 1971. **S**: fallible classifier on all units, true classifier on a
  subsample; ML estimator, variance, and cost-optimal allocation. *Exactly our D5 design
  for one binary capability.*
- **Rogan–Gladen estimator.** Rogan, W. J., Gladen, B. "Estimating prevalence from the
  results of a screening test", *Am. J. Epidemiol.* 107:71–76, 1978 (**U**). Recent
  explainer: Edwards, J. K., et al. *Am. J. Epidemiol.* 2026
  <https://doi.org/10.1093/aje/kwag057> (**S**): corrected prevalence = (p̂ + Sp − 1)/(Se + Sp
  − 1); unstable as Youden's index → 0; propagate validation uncertainty.
- **[Edw22]** Edwards, J. K., et al. "When does differential outcome misclassification
  matter for estimating prevalence?", *Epidemiology* 33:192–200, 2022.
  <https://doi.org/10.1097/EDE.0000000000001572>. **S**: a pooled correction is nearly
  unbiased under covariate-differential error *only* if the validation sample's covariate
  mix matches the target; stratified correction is robust but noisier.
- **[Mor99]** Morrissey, M. J., Spiegelman, D. "Matrix methods for estimating odds ratios
  with misclassified exposure data", *Biometrics* 55:338–344, 1999 (U for pages). **S**.
- **[Lyl11]** Lyles, R. H., et al. "Validation data-based adjustments for outcome
  misclassification in logistic regression", *Epidemiology* 22:589–597, 2011. **S**.
- **[Edw13]** Edwards, J. K., et al. "Accounting for misclassified outcomes in binary
  regression models using multiple imputation with internal validation data", *Am. J.
  Epidemiol.* 177:904–912, 2013. <https://doi.org/10.1093/aje/kws340>. **S**.
- **[Car06]** Carroll, R. J., Ruppert, D., Stefanski, L. A., Crainiceanu, C. M.
  *Measurement Error in Nonlinear Models*, 2nd ed., Chapman & Hall/CRC, 2006; **[Buo10]**
  Buonaccorsi, J. P. *Measurement Error: Models, Methods, and Applications*, CRC, 2010.
  Standard references (**U** for chapter detail).

### Prediction-powered inference (PPI) and relatives

- **[Ang23]** Angelopoulos, A. N., Bates, S., Fannjiang, C., Jordan, M. I., Zrnic, T.
  "Prediction-powered inference", *Science* 382:669–674, 2023.
  <https://doi.org/10.1126/science.adi6000>; arXiv <https://arxiv.org/abs/2301.09633>.
  **V-abs**: valid confidence intervals for means, quantiles, GLM coefficients from a small
  labelled set plus predictions on a large set, with no assumption on the predictor; more
  accurate predictions give narrower intervals. S: assumes labelled and unlabelled data
  are i.i.d. from the same distribution and the predictor is fixed independently.
- **[Ang23b]** Angelopoulos, Duchi, Zrnic. "PPI++: Efficient Prediction-Powered
  Inference", arXiv 2311.01453. **S**: power-tuning; falls back to labelled-only.
- **[Zrn23]** Zrnic, T., Candès, E. "Cross-prediction-powered inference", *PNAS* 2024.
  <https://doi.org/10.1073/pnas.2322083121>. **S**.
- **[Klu25]** Kluger, D., et al. "Prediction-Powered Inference with Imputed Covariates and
  Nonuniform Sampling", arXiv 2501.18577. **S**: inverse-probability weighting for
  non-uniform validation sampling; cluster bootstrap.
- **[Bro26b]** Broska, D., Howes, M. "Cluster-Robust Prediction-Powered Inference", arXiv
  2610.09601, 2026. **V-abs**: closed-form cluster-robust intervals with partially labelled
  clusters; standard PPI++ coverage below 60% in their application with clustering
  ignored.
- **[Ego23]** Egami, N., Hinck, M., Stewart, B. M., Wei, H. "Using Imperfect Surrogates for
  Downstream Inference: Design-based Supervised Learning", NeurIPS 2023; arXiv
  <https://arxiv.org/abs/2306.04746>. **V-abs**: treating 80–90%-accurate surrogate labels
  as truth biases regressions; doubly robust estimator needing known gold-sampling
  probabilities.
- **[Car25]** Carlson, J., Dell, M. arXiv 2505.00282. **S**.

### Clustering and hierarchical models

- **[Riv19]** Rivera-Rodriguez, C., Spiegelman, D., Haneuse, S. "On the analysis of
  two-phase designs in cluster-correlated data settings", *Stat. Med.* 38:4611–4624, 2019.
  <https://doi.org/10.1002/sim.8321>. **S**: IPW with calibrated weights and sandwich
  variance for two-phase designs with clusters.
- Kish, L. *Survey Sampling*, Wiley, 1965 (design effect); Gelman, A., Hill, J. *Data
  Analysis Using Regression and Multilevel/Hierarchical Models*, CUP, 2007. **U**
  (standard references).
- Chen, Yi & Wu, *Biometrika* 2011; Tang et al. *JRSS C* 2014; Neuhaus, *Biometrics* 2002:
  misclassified correlated binary outcomes. **S**.

### False-discovery control for exploratory slicing

- Benjamini, Y., Hochberg, Y. "Controlling the False Discovery Rate", *JRSS B* 57:289–300,
  1995. **U** (cited in [Ber19] reference list, V-full for the citation only).
- Gelman, A., Hill, J., Yajima, M. "Why we (usually) don't have to worry about multiple
  comparisons", *J. Res. Educ. Effectiveness* 5:189–211, 2012. **U**. Partial pooling as an
  alternative to p-value correction.
- [Ber19] §4.3 shows FDR vs Bonferroni making little difference in that case; the
  rebuttals dispute the choice (S).

### Inter-rater reliability and its pitfalls

- Feinstein, A. R., Cicchetti, D. V. "High agreement but low kappa: I. The problems of two
  paradoxes", *J. Clin. Epidemiol.* 43:543–549, 1990.
  <https://doi.org/10.1016/0895-4356(90)90158-L>. **V-abs (metadata) / U for content**:
  kappa is low despite high agreement when prevalence is extreme; relevant because "single
  pass suffices" may dominate.
- Krippendorff, K. "Computing Krippendorff's Alpha-Reliability", 2011
  (<https://repository.upenn.edu/asc_papers/43/>, U for URL). **U**.
- Gwet, K. L. AC1 (2008, *Br. J. Math. Stat. Psychol.* 61:29–48). **U**. Zec et al. 2017
  "High agreement and high prevalence: the paradox of Cohen's kappa"
  (<https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5712640/>, **S**) and Wongpakaran et al.
  2013 (<https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3643869/>, **S**) compare kappa and
  AC1; Vach 2005 argues prevalence dependence is not a flaw (S via Xie 2013 FCSM paper).

### Pre-registration in empirical software engineering

- Ernst, N. A., Baldassarre, M. T. "Registered reports in software engineering",
  *Empirical Software Engineering* 28(2):55, 2023.
  <https://doi.org/10.1007/s10664-022-10277-5>. **S** (editorial abstract via search):
  registered reports introduced at MSR in 2020, now at three conferences and two journals
  including EMSE.

### SE application closest to our design

- **[Blu26]** Bludau, P., Pretschner, A. "Quantifying SZZ-induced evaluation bias in
  just-in-time defect prediction", *Software Quality Journal* 2026.
  <https://doi.org/10.1007/s11219-026-09796-x>. **V-abs**: 420 manually validated commits
  across 6 projects, stratified and weighted to estimate population performance; PR-SZZ
  mislabels ~12.4% of commits; recall drops 0.72→0.64 and precision 0.27→0.19 when
  evaluated against manual labels. S: oversampled project × proxy-label strata; error
  differed by project. A worked example of the stratified validation audit we plan.

---

## Theme 5. Design literature on iteration protocols (pointers)

The per-language surveys (workstream A) own the detail; these are entry points.

- Stepanov, A., McJones, P. *Elements of Programming*. Addison-Wesley, 2009; free PDF at
  <http://elementsofprogramming.com/> (site reachable, V). Iterator concepts (Iterator,
  ForwardIterator, BidirectionalIterator, IndexedIterator, RandomAccessIterator),
  coordinate structures. Musser, D. R., Stepanov, A. A. "Generic Programming", ISSAC 1988
  (U).
- Austern, M. H. "Segmented Iterators and Hierarchical Algorithms", in *Generic
  Programming* (Dagstuhl seminar 1998, Springer LNCS, 2000).
  <https://doi.org/10.1007/3-540-39953-4_7>. **S** (abstract via academia.edu/RPI page):
  explicit segmentation enables hierarchical algorithms; Boost never adopted a general
  library (Boost list, S).
- Coutts, D., Leshchinskiy, R., Stewart, D. "Stream Fusion: From Lists to Streams to
  Nothing at All", ICFP 2007 (U; described as pull-based in Kiselyov's slides, S).
- Kiselyov, O., Biboudis, A., Palladinos, N., Smaragdakis, Y. "Stream Fusion, to
  Completeness", POPL 2017. arXiv <https://arxiv.org/abs/1612.06668>. **S**: staged
  strymonas library guaranteeing fusion including `zip` and nested streams; successor
  Kiselyov, Kobayashi, Palladinos (arXiv 2211.13461, S) notes complicated zip pipelines
  did not fully fuse in the 2017 version; "Complete Fusion for Stateful Streams", arXiv
  2412.15768 (S).
- Biboudis, A., Palladinos, N., Fourtounis, G., Smaragdakis, Y. "Streams à la carte:
  Extensible Pipelines with Object Algebras", ECOOP 2015 (U). Shaikhha, A., Dashti, M.,
  Koch, C. "Push versus pull-based loop fusion in query engines", *JFP* 28, 2018 (U).
- Hickey, R. Clojure transducers reference <https://clojure.org/reference/transducers>
  (reachable, V for existence; content S).
- Alexandrescu, A. "Iterators Must Go", BoostCon 2009 keynote (U; slides widely mirrored).
- Niebler, E., Parent, S., Sutton, A. "Ranges for the Standard Library, Revision 1", WG21
  N4128, 2014. <https://www.open-std.org/jtc1/sc22/wg21/docs/papers/2014/n4128.html> (V,
  reachable). Niebler, E., Carter, C., Di Bella, C. "The One Ranges Proposal", P0896R4,
  2018. <https://www.open-std.org/jtc1/sc22/wg21/docs/papers/2018/p0896r4.pdf> (V,
  reachable). Authors from memory (U).
- Gribenko, D., Abrahams, D., Moiseev, M. "A New Model for Collections and Indices",
  Swift Evolution SE-0065 (implemented in Swift 3.0).
  <https://github.com/swiftlang/swift-evolution/blob/main/proposals/0065-collections-move-indices.md>.
  **V-full** (summary/motivation read): index traversal moves from the index to the
  collection (`c.index(after: i)`); any `Comparable` type can be an index; motivated by
  non-random-access collections (strings, sets, dictionaries, trees).
- Revzin, B. "Iterators and Ranges: Comparing C++ to D to Rust", C++Now 2021 talk (video
  <https://www.youtube.com/watch?v=d3qY4dZ2r4w>; **S**: D-forum discussion disputes some
  claims about D's `popFront`).
- Brindle, T. Flux library and its 1.0 discussion: <https://github.com/tcbrindle/flux/discussions/242>
  (seed source; see `survey/seed-flux-242.md`).
- Gibbons, J., Oliveira, B. C. d. S. "The Essence of the Iterator Pattern", *JFP* 19,
  2009 (U). Garcia, R., Järvi, J., Lumsdaine, A., Siek, J., Willcock, J. "A Comparative
  Study of Language Support for Generic Programming", OOPSLA 2003 (U): the nearest
  *comparative academic* study across languages, though about generics (graph library),
  not iteration protocols specifically. No comparative academic paper on iteration
  protocols across C++/Rust/Swift/D was found; the theme-5 deep search could not run (see
  search log), so this negative is weaker than theme 1's.

---

## Theme 6. Reusable datasets and tools

### Corpora and frames

| Resource | What it offers | Fit for us | Status |
|---|---|---|---|
| Software Heritage archive + graph dataset ([Pie20]); fingerprinted selection ([Lef23]) | cross-forge archive, dated snapshots, deduplicated blobs | best census-like frame; reachable from our environment | S / reachable (V) |
| World of Code ([Ma20]) + fork-family maps ([Moc20], [Moc26]) | Git objects across forges; project families | dedup and frame; access by request (U) | S |
| crates.io database dump `static.crates.io/db-dump.tar.gz` | all crates, versions, downloads, dependencies | Rust frame with download weights | reachable (V) |
| `packages.ecosyste.ms` | cross-registry package metadata incl. dependents | Swift/Julia/C++ (Conan, vcpkg) frames, dependents weights | reachable (V); coverage per registry U |
| Julia General registry; Swift Package Index PackageList | registry lists | SPI is **conditioned on compiling** (README) | V (README) |
| vcpkg ports, Conan Center | curated C++ package recipes with build scripts | C++ library frame where builds are already solved | reachable per CONVENTIONS; U for coverage |
| Debian Code Search <https://codesearch.debian.net/> | regex search over Debian sources, packaged and buildable | C/C++ applications outside registries; already builds | reachable (V) |
| The Stack v2 (BigCode, from Software Heritage) <https://huggingface.co/datasets/bigcode/the-stack-v2> | 600+ languages, file-level, deduplicated version | file-level text; no build info; licence-filtered | S |
| Boa (Java/Python AST infrastructure) [Dye13b] <https://doi.org/10.1109/ICSE.2013.6606588> | queryable ASTs at scale | not our languages | V-abs (paper); site timed out |
| GHS / SEART ([Dab21], [Dab24]) | GitHub metadata search | ≥10-star floor; not Rust/Julia (2021) | S |
| DéjàVu clone map ([Lop17]) | file-level duplicates | C++ only of our languages | V-abs |
| CodeSearchNet (Husain et al. 2019, arXiv 1909.09436) | function/docstring pairs, 6 languages | none of our languages | U |

### Type-resolved extraction tools

| Language | Tool | Notes | Status |
|---|---|---|---|
| C++ | Clang LibTooling / clangd index | needs `compile_commands.json` | U |
| C++ | scip-clang (Sourcegraph) | "precise code indexer based on Clang 21", beta, emits SCIP | V (README) |
| C++ | clang-tidy `modernize-loop-convert` | decides when index/iterator loops can become range-`for`; confidence levels safe/reasonable/risky; lowers confidence if the index is used other than for element access, container member functions are called, or the container is modified; aliasing not detected | V (docs page) |
| any | SCIP protocol and CLI | language-agnostic index schema with Rust/Go bindings | V (README) |
| any | Kythe <https://kythe.io/> | cross-language semantic index | reachable; U for C++/Rust indexer status |
| Rust | rustc MIR (as in [Eva20]); Qrates <https://github.com/rust-corpus/qrates> | modified rustc extracts facts into a queryable database; whole crates.io run needs ≥150 GB RAM (README) | V (README) |
| Rust | rust-analyzer (SCIP export) <https://rust-analyzer.github.io/book/> | semantic index without full codegen | U for SCIP flag |
| Rust | Clippy `needless_range_loop` | "Checks for looping over a range and then indexing a sequence with it" (source comment); a ready "index loop that only needs a pass" detector | V (source) |
| Rust | Crater | builds and tests large parts of crates.io/GitHub for compiler regressions; Docker; Linux only | V (README) |
| Swift | IndexStoreDB / libIndexStore; SwiftSyntax | compiler index-while-building; syntax tree library | V (README) for IndexStoreDB |
| Julia | JET.jl; method-instance query after tests as in [Pel21] | static abstract interpretation; dynamic test-driven inference | U for JET; V for [Pel21] approach |
| any | tree-sitter; stack graphs ([Cre22]) | syntax-only; name resolution without builds; accuracy unmeasured | S |

---

## Appendix: deep-search goals (for reproducibility)

The four deep searches that ran used these goals, verbatim in substance:

1. Empirical studies measuring how real code uses collections, iterators, loops, streams
   and pipelines (Java streams/lambdas, LINQ, C++ lambdas/STL algorithms, Rust iterators
   vs loops, Python comprehensions, loop idiom mining, collection selection, API usage
   frequency); above all whether anyone measured the traversal capability needed at
   iteration sites or how often index loops could become iterator loops.
2. Methodology for sampling repositories and avoiding bias in a four-language
   (C++, Rust, Swift, Julia) code study: perils of GitHub, engineered-project curation,
   duplication, diversity/representativeness, sampling tools, the language–quality
   reproduction, Software Heritage / World of Code, stars, domain classification,
   buildability and the bias of dropping unbuildable projects.
3. Accuracy of lightweight or partial-program static analysis versus fully type-resolved
   analysis: partial program analysis, type inference for incomplete code, fuzzy/island
   parsing of C/C++, syntactic vs type-resolved API detection, compile-failure rates,
   semantic indexes (LSP, LSIF, SCIP, Kythe), precision/recall of proxies.
4. Statistics for a cheap proxy on all sites plus an accurate classifier on a random
   subsample: two-phase sampling, misclassification correction (matrix methods, regression
   calibration, multiple imputation), PPI, differential misclassification, cluster
   sampling and multilevel models, SE applications.

A fifth goal (iteration-abstraction design literature across languages) was refused by
the service's usage limit.
