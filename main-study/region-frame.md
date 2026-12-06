# Region frame: the labelled unit of the main study

D-019 makes the code region the labelled unit: a function, or a fixed-length block of top-level
code, sampled inside each repository in strata defined by the syntax-level proxy, with every
site in a sampled region labelled. This file gives the operational definition, what the front
ends must emit for it, and the test on the pilot checkouts.

Code: `main-study/scripts/region_frame.py` (reference implementation used for the test),
summary `main-study/out/region_frame.json`, per-repository frames (bulk) in
`/home/user/research-work/main-design/regions/<language>/<slug>.json.gz`.
Run: `python3 -I main-study/scripts/region_frame.py --jobs 3` (C++ about 10 minutes, the other
languages seconds).

## 1. Definition

1. **In-scope code line.** A non-blank line of an in-scope file that is not only comment. In-scope
   file: the language's extensions (`validate.LANG_EXT`), outside vendored and build-output paths
   (`R-CTX-VENDOR`, `R-CTX-GEN` path rules, as `analyzers/common/sample_sites.py` applies them).
   Generated files detected by content (`R-CTX-GEN` header rule) and files above the D-023 size cap
   are excluded by the front end's file facts in the main study; the reference implementation
   applies only the path rules and turns files above 3 MB into blocks. The main study's cap is
   1 MB, applied by the front ends: such files are not analysed and hold no regions
   (`preregistration.md` 0.5).
2. **Function region.** The span of an **outermost** function-like definition, from the first
   line of its signature to its closing line. Everything nested in it (lambdas, closures, local
   functions, local types, Julia `do` blocks) belongs to it. A method is outermost when the type
   body that holds it is not inside a function. Per language:
   - C++: a brace body whose header has a parameter list and is not a control statement,
     `class`/`struct`/`union`/`enum`/`namespace`/`extern` body or initialiser (includes
     constructors with initialiser lists, operators, and macro-wrapped bodies such as
     `TEST(a, b) { ... }`);
   - Rust: a brace body whose header contains `fn` (free functions, methods in `impl`/`trait`);
   - Swift: `func`, `init`, `deinit`, `subscript`, accessor blocks (`get`, `set`, `willSet`,
     `didSet`, `_modify`, `_read`) and computed-property bodies;
   - Julia: `function ... end` and `macro ... end` blocks, and short-form definitions
     `f(x) = ...` (one statement, continued while brackets are open or the line ends in an
     operator).
3. **Block region.** The in-scope code lines of a file that lie outside every function region,
   in file order, cut into consecutive blocks of **B = 50 code lines** (the last block of a file
   may be shorter). Blocks hold top-level code, type bodies, global data and scripts.
4. **Long functions.** A function region with more than **CAP = 200 code lines** is split into
   `ceil(len/200)` consecutive parts with near-equal code-line counts. The labeller reads the
   whole function (the D-003 scope rule is unchanged) and labels the sites anchored in the part.
5. **Partition.** Every in-scope code line belongs to exactly one region. When two definitions
   share a line, the line belongs to the first.
6. **Identity.** `region_id = path:start-end` of the part's anchor lines, plus kind
   (`function`, `function-part`, `block`); a site belongs to the region that holds its anchor
   line (schema §2.1).
7. **Proxy strata** (syntax-level records, primary scope, anchored in the region; class by schema
   §4.5):
   - **R**: at least one predicted traversal site with class multipass or bidirectional
     (the rare classes);
   - **T**: otherwise at least one predicted traversal site;
   - **A**: otherwise at least one predicted access site;
   - **N**: no predicted site.
   The sampling plan merges A and N into **Q** for allocation (`sampling-plan.md` §5). Random
   class is not a stratum criterion: the syntax levels predict it for about a quarter (Swift) to a
   third (Julia) of all sites, far more than the labels (traversal sites in sample B: 0 to 23%),
   mostly through defects that the repair round targets
   (`pilot/analysis/error-analysis/swift.md` #1, `rust.md` #1).
8. **Inclusion probability.** Inside repository `i`, `m_g` regions are drawn by simple random
   sampling without replacement from the `M_g` regions of stratum `g`:
   `pi_r|i = m_g / M_g`. Strata are defined on the frozen proxy version; if the proxy changes
   after the draw, the recorded stratum of the draw stays.

## 2. What the front ends must add

The facts do **not** carry function spans today. A site fact carries
`function = {id: "path:name@start_line", name, kind}` (C++, Julia) or `id: "path:Type.name#line"`
(Swift), so only the start line of functions **that contain a candidate site** can be read, and
no end line at all; file facts carry no line counts. For the region frame each front end must emit,
at P1 and above:

1. a **`function` fact for every function-like definition**, whether or not it contains a
   candidate: `id`, `kind` (`function`, `method`, `closure`, `accessor`, `macro`, `short_form`),
   `name`, `start` (line, column of the signature's first token), `end` (line, column of the
   closing token), `parent` (the enclosing function or type id, null at top level), and
   `outermost` (bool);
2. per **file**: the list (or run-length encoding) of in-scope code lines (non-blank,
   non-comment), the `code_role`, and the vendored and generated flags as decided by the
   codebook, so that the frame and the analyzers agree on scope;
3. site facts keep their `function.id`, now resolvable to a `function` fact.

The engine (or a small shared tool) then builds the partition of §1 from these facts alone; no
language-specific parsing is left in the frame builder. Until the front ends emit this, the
reference implementation of `region_frame.py` (a token scanner with brace or keyword matching)
can stand in; its error rate is in §3.3.

## 3. Test on the pilot checkouts (eligible units)

### 3.1 Size and composition

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| repositories | 37 | 32 | 37 | 34 |
| in-scope code lines | 2,421,188 | 594,885 | 520,853 | 271,442 |
| regions | 154,321 | 30,699 | 41,626 | 20,406 |
| function / function-part / block regions | 127,217 / 871 / 26,233 | 26,169 / 186 / 4,344 | 38,032 / 74 / 3,520 | 16,831 / 35 / 3,540 |
| share of code lines in functions / parts / blocks | 0.56 / 0.05 / 0.39 | 0.73 / 0.05 / 0.23 | 0.87 / 0.02 / 0.11 | 0.47 / 0.02 / 0.52 |
| region size in code lines: median (10th, 90th, 99th percentile) | 6 (1, 50, 113) | 11 (3, 50, 117) | 8 (3, 26, 70) | 5 (1, 50, 64) |
| mean region size | 15.7 | 19.4 | 12.5 | 13.3 |
| regions per repository: median (min, max) | 364 (10, 65,276) | 239 (18, 7,582) | 205 (19, 18,127) | 151 (18, 6,773) |

Regions are small and numerous; most are a few lines (accessors, one-line Julia methods,
trivial C++ members), and the distribution has a long tail that the 200-line cap bounds. C++ and
Julia put 39% and 52% of code lines in blocks: C++ headers with declarations and data tables,
Julia scripts, tests (`@testset` at top level) and module-level code. Blocks are where the
`<toplevel>` records sit (§3.3).

### 3.2 Coverage

- Every in-scope code line is in exactly one region by construction; the summed region sizes
  exceed the code lines by 233 lines in C++ and 137 in Julia (0.01% and 0.05%: definitions sharing
  a line counted twice by the reference implementation; the rule of §1.5 removes this).
- P1 records in primary scope that fall in no region: 26 of 130,433 in C++ (anchors on lines the
  scanner treats as comment or blank, e.g. inside a raw string), 0 elsewhere.
- Every pilot label anchor of sample B lies in an in-scope file (the B blocks were drawn from
  the same in-scope rule).

### 3.3 Accuracy of the reference span finder

Check: a P1 record attributed by the front end to a named function should fall in a function
region, and a record attributed to `<toplevel>` in a block.

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| named-function records in a block region | 2,619 of 130,407 (2.0%) | 172 of 33,769 (0.5%) | 679 of 41,485 (1.6%) | 122 of 28,340 (0.4%) |
| top-level records in a function region | 0 | 0 of 4 | 9 of 289 (3.1%) | 247 of 24,698 (1.0%) |
| lambda / anonymous-function records in a block (allowed: top-level closures) | – | 0 of 2 | – | 2,180 of 6,781 |

The remaining misses are definitions the scanner does not parse (C++ K&R or macro-generated
signatures, Swift result builders), which a front end with a real parser will not miss. An
error of 0.4 to 2% moves sites between function and block regions; it does not lose any line.

### 3.4 Proxy strata

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| regions R / T / A / N (share) | .014 / .083 / .089 / .813 | .044 / .201 / .111 / .643 | .032 / .191 / .090 / .687 | .070 / .256 / .127 / .548 |
| code lines R / T / A / N (share) | .05 / .16 / .10 / .69 | .10 / .27 / .12 / .51 | .08 / .27 / .11 / .54 | .18 / .37 / .12 / .32 |
| mean code lines of an R / T region | 55 / 30 | 43 / 26 | 30 / 18 | 35 / 19 |
| mean P1 traversal records in an R / T region | 4.7 / 1.9 | 4.1 / 1.6 | 4.6 / 1.6 | 7.0 / 2.3 |
| P1 traversal records in R / T regions | 10,141 / 24,767 | 5,599 / 9,595 | 6,171 / 13,007 | 9,933 / 11,837 |

R regions are 1.4 to 7% of regions but hold 29 to 46% of the proxy's traversal predictions and
nearly all of its rare-class predictions; drawing one of three regions from R oversamples R
regions by a factor of 5 (Julia) to 24 (C++) against proportional allocation, while keeping a
known inclusion probability. The value of the strata for the variance is in `variance.md` §4.1 (40 to 80%
reduction of the within-repository variance under optimal allocation); 15% (Julia) to 39% (C++)
of the labelled traversal sites lie in A and N regions, which must therefore also be sampled.

## 4. Known limits

- The span finder is a token scanner, not a parser; it is a test of the definition and a
  stand-in, not the instrument. The main study builds frames from front-end facts (§2).
- Julia short-form definitions spanning several statements through `begin ... end` on the next
  line are cut at the first statement; such code then falls into blocks.
- C++ preprocessor branches: both branches of `#if/#else` are scanned, so a function whose
  header differs between branches can be mis-delimited (the front ends have the same issue,
  `pilot/analysis/error-analysis/cpp.md`, F-PREPROC).
- Function regions in generated or vendored files are out of scope like every other line there.
