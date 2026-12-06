# Error analysis, Rust: why the analyzers agree with the labels less than the corpus suggests

Scope: diagnosis only. Nothing in analyzers, spec, labels or analysis code was changed. Case file:
`error-analysis/rust/cases.jsonl` (145 cases, one root cause each). Helper scripts and source dumps:
`/home/user/research-work/error-analysis/rust/` (`build_cases.py`, `compact.py`, `classify_rust.py`
with every decision, `tables.py`; `anchor_check.py` checks analyzer anchors against the checkout,
`label_anchor_check.py` checks label anchors, `rerun_file.sh` re-runs the frozen engine on the facts of
one file, `facts_at.py`, `loop_at.py`, `decl_unused.py`). The shared parts of the classification
(defect list, output format) are in `../cpp/classify_common.py`.

## Method

Only firm labels: both labellers agree.

| set | definition | population | cases |
|---|---|---|---|
| false_detection (P2) | sample-A task, both labellers "no site", P2 reports the task anchor | 33 | 33 |
| false_detection_anchor (P2) | both labellers mark a site, neither at the task anchor | 5 | 5 |
| miss (P2) | site both labellers mark at the same anchor in a sample-B region, P2 has no record there | 113 agreed sites | 15 |
| field_P2 / P3 / F | both labellers at the exact task anchor, level reports it, and on a field where L1 = L2 the level differs (kind, stages.ops, needed class, structure.class, any core required axis) | 79 / 15 / 24 matched | 58 / 10 / 15 |
| miss_P3 / miss_F (supplementary) | as miss, at P3 and F | 26 / 16 agreed sites | 4 / 5 |

No set exceeded 80 cases, so nothing was subsampled. Every case was opened in the checkout. Facts were
read where a cause depended on what the front end supplied, and engine behaviour was confirmed in the
engine source or by re-running the frozen engine on one file's stored facts. Cause and blame codes are
as in `cpp.md` (FE/ENG/TAB = analyzer, CB = codebook, LAB = labels, CMP = comparison, INFO = information
missing at the level; ANCH is charged to whoever placed the wrong anchor).

## Cause shares per case set

| case set | n | FE | ENG | TAB | CB | LAB | ANCH | CMP | INFO |
|---|---|---|---|---|---|---|---|---|---|
| false_detection | 33 | 3 | 1 | 7 | 10 | 0 | 0 | 0 | 12 |
| false_detection_anchor | 5 | 0 | 0 | 0 | 1 | 1 | 3 | 0 | 0 |
| miss | 15 | 1 | 3 | 2 | 4 | 4 | 1 | 0 | 0 |
| field_P2 | 58 | 11 | 21 | 6 | 7 | 0 | 0 | 0 | 13 |
| miss_P3 | 4 | 1 | 1 | 0 | 1 | 0 | 1 | 0 | 0 |
| field_P3 | 10 | 4 | 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| miss_F | 5 | 0 | 1 | 0 | 1 | 2 | 1 | 0 | 0 |
| field_F | 15 | 2 | 8 | 1 | 4 | 0 | 0 | 0 | 0 |

Blame with Wilson 95% intervals (case counts, unweighted):

| case set | n | analyzer | codebook | labels | comparison | information |
|---|---|---|---|---|---|---|
| false_detection | 33 | 11 (0.33 [0.20, 0.50]) | 10 (0.30 [0.17, 0.47]) | 0 | 0 | 12 (0.36 [0.22, 0.53]) |
| false_detection_anchor | 5 | 3 (0.60) | 1 (0.20) | 1 (0.20) | 0 | 0 |
| miss | 15 | 7 (0.47 [0.25, 0.70]) | 4 (0.27 [0.11, 0.52]) | 4 (0.27 [0.11, 0.52]) | 0 | 0 |
| field_P2 | 58 | 38 (0.66 [0.53, 0.76]) | 7 (0.12 [0.06, 0.23]) | 0 | 0 | 13 (0.22 [0.14, 0.35]) |
| field_P3 | 10 | 10 (1.00 [0.72, 1.00]) | 0 | 0 | 0 | 0 |
| field_F | 15 | 11 (0.73 [0.48, 0.89]) | 4 (0.27 [0.11, 0.52]) | 0 | 0 | 0 |
| **all P2 sets** | 111 | 59 (0.53 [0.44, 0.62]) | 22 (0.20 [0.13, 0.28]) | 5 (0.05 [0.02, 0.10]) | 0 | 25 (0.23 [0.16, 0.31]) |
| all P3/F sets | 34 | 26 (0.76 [0.60, 0.88]) | 6 (0.18 [0.08, 0.34]) | 2 (0.06 [0.02, 0.19]) | 0 | 0 |

**Split of blame (P2, all sets): analyzers 53%, codebook 20%, labels 5%, comparison 0%; the remaining
23% are missing information at P2, not errors of logic.** At P3 and F, where types are available, the
share charged to the analyzers rises to 76%: the errors that remain are engine rules and front-end
facts that do not depend on types. Of the 58 P2 field errors, 18 differ only in `structure.class`
(13 of them INFO); 40 have the needed class, a core axis, the op sequence or the kind wrong, and of
those 34 are analyzer defects and 6 codebook.

## Ten most frequent concrete defects

Distinct P2 cases (P3/F repeats in brackets). "Recovery" is unweighted against the agreed pool,
everything else unchanged: precision A 80/121 = 0.661 (L1, P2); recall over the 113 agreed sites
98/113 = 0.867; needed class right on 54/79 = 0.68 and all core axes right on 40/79 = 0.51 of the
matched sites.

| # | defect (cause) | cases | example | recovery if fixed |
|---|---|---|---|---|
| 1 | E-RUSTIDX (ENG): the engine takes a subscript's index only from an index argument that carries `value` (`core.py`, argument loop near line 625); ir.md 6.2 defines the index argument without it and the Rust front end follows the contract. Rust indices never reach R-CANON-12 or R-ACC, so `v[0]` is never `front` and every literal index counts as a jump | 9 field (+5 at P3/F) | anes-rs `parsers.rs:126` `parameters[0]` on `&[u64]`: label front/sequential, P2/P3/F index_read/random, Td78e395a82a3 | needed class, core axes and ops +8/79 each (+0.10); at scale, 0 of about 4 100 Rust P2 subscript records are `front` and 3 605 are `index_read` with random |
| 2 | T-RUSTLIB (TAB): maps outside std (serde_json::Map/Value, DashMap); library returns (`current_exe`, `as_str`, `TcpListener::incoming`); `pop` row without the back position; `copy_from_slice` with the receiver as input | 9 (4 false detections, 5 field) (+1 F) | bpm-engine `crates/mcp-server/src/tools.rs:109` `flat.properties.insert(..)` on serde_json::Map, Te2fe804b2207 | precision A +0.03 unweighted, but **site-weighted 0.20 → 0.44 at P2 and 0.13 → 0.97 at F** from the two serde_json false detections alone (0.31 and 0.24 of the P2 sample-A weight) |
| 3 | C-EXCL7 (CB): codebook §6 keeps unconfirmed name collisions for analyzers but drops them for labellers (Cell::get, PathBuf::push, user len/append, bitflags contains, winnow map) | 7 false detections | qubed `strings.rs:146` `coords_a.append(..)` user method, T2688e9272473 | precision A +0.04 (0.66 → 0.70); with #2, site-weighted 0.20 → 0.63 |
| 4 | E-SCOPETEXT (ENG): R-SCOPE-TEXT argument rule not applied to `str::contains`/`str::find` with a string-literal pattern (contains with one source instead of search_subseq; `find` left ambiguous) | 7 field (+1 F) | hemli `model.rs:119` `json.contains("ttl_seconds")`, Tfa0ccebfa57a (wrong at P2 and F) | ops +7/79 (+0.09), core axes +7/79, needed class +3/79; at scale 1 874 Rust P2 `contains` records against 14 `search_subseq` |
| 5 | L-COL (LAB): both labellers put the anchor column inside a longer identifier (`sum` in `sump`/`sumc`, `len` in `content_length`), identically | 5 cases, 4 distinct anchors (4 misses, 1 anchor case) (+2 at F) | sparrow `stratified_storage/mod.rs:288` label col 21 = `sump`, the `sum` call is at col 55 (the analyzer's anchor), T4e6d6c8e31b3 | recall +4/113 (+0.035) once labels are corrected |
| 6 | E-CANON5 (ENG): R-CANON-5 absorption checks only that a site is the local's first use, not that it is a reordering, so a `collect`/`clone`/`to_vec` whose result is first used by any site disappears | 3 misses (+2) | bpm-engine `migrations.rs:176` `applied.iter().copied().collect()` into a BTreeSet, absorbed by the later `applied_set.contains(..)`, T2a2b548b5ae9 (confirmed by re-running the engine on the file: `absorbed: {R-CANON-5: 3}`) | recall +0.03; at scale 732 sites absorbed at P2 across the Rust units, the rule applied in 9 records, so about 720 collect-type sites (2.2% of P2 records) are lost |
| 7 | F-BINDID (FE): binding ids are the name only (`fn#name`), so sibling or shadowing locals of the same name are conflated: false retraversal, broken R-UNIT-2 and R-CANON-5 links | 3 field (+2 F) | moonproxy `process.rs:144`, two `let s` in different match arms make `for line in s.lines()` restartable, T013c4a9effa2 | needed class +2/79, core axes +3/79 |
| 8 | T-ARITY (TAB): `get` with two arguments and `position()` with none match the slice/Iterator rows | 3 false detections | content-aware-resize `lib.rs:183` `table.get(0, row + 1)` on a user DPTable, T1b32de49b7d4 | precision A +0.02 |
| 9 | C-FULLSLICE (CB): `&v[..]` is covered by neither R-CANON-7 nor R-CANON-0; labellers treat it as an identity view (no site), the engine as an index_read | 3 false detections | datex-crypto-facade `crypto.rs:254` `assert_eq!(input, &decoded[..])`, Tfa2b606a139c | precision A +0.02 |
| 10 | Anchor defects F-MACROLINE (FE) and E-ANCHORTAIL (ENG): sites in multi-line macro arguments anchored one line early; anchor left on a trailing `unwrap_or`/`span`/`to_string` after those stages are dropped | 4 (2 + 2) (+2) | stylance-rs `lib.rs:235` `output.contains(..)` inside a multi-line `assert!`, anchored 234:20, T0511207788ae; bpm-engine `applied.last().unwrap_or(&0)` anchored on `unwrap_or`, T2a2b548b5ae9 | precision A +0.025, recall +0.01; at scale 156 P2 records (139 in macro arguments) have their token one line below the anchor |

Next: F-SAMEFILE (3: same-file method returns and non-self struct fields unused at P2), F-CONSTRANGE
(2, +2: `&out[MSG_RANGE]` with a const range read as a variable index), E-SETDIFF (1, +2), E-RETRAV
(1, +2), C-GENERIC (2, +1), T-3P (evmap `map_into`, futures `buffer_unordered`), E-EXCL8RANGE
(`for _ in 0..3` kept as a traversal), F-TUPLEFIELD, F-SCALAREXPR, F-TEMPTYPE (`None`, `alloc::vec!`).

As in C++, the engine never reads `stage.decl` (E-DECL), so a build cannot reject collisions: at F,
553 single-stage chain facts that rustc resolved to a dependency or repository method still produce
records (`get` 388, `insert` 82, `append` 19, ...; `decl_unused.py`). Some are real sequence operations
on library containers; the serde_json, DashMap and tauri store cases above are among them.

## Recall, and why the precision figures depend so much on the weighting

- **Recall is not the Rust problem.** Agreed-site recall at P2 is 0.87; of the 15 misses, 4 are label
  errors (L-COL), 4 codebook gaps (channel `recv` loop, eager `str::replace` twice, a sink rule), 3
  E-CANON5, 2 third-party `map_into`, 1 anchor tail, 1 unreported subscript receiver.
- **Precision A: site-weighted 0.20, repository-weighted 0.54, unweighted 0.66.** One repository
  (bpm-engine) carries 0.62 of the sample-A weight, and within it two tasks from large strata carry
  0.31 and 0.24 of the total: serde_json `Map::insert` and `Value["id"]`, both false detections caused
  by the table (T-RUSTLIB). A third, `StringCoordinates::append` in qubed (0.14, C-EXCL7), completes the
  picture. Without these three cases the site-weighted precision would be 0.63. The site-weighted
  figure describes three code sites, not the analyzer.

## Why the full level is no better than the syntax levels

1. **The dominant field errors are engine rules that run after the types are known.** E-RUSTIDX
   (literal indices) and E-SCOPETEXT (string patterns) do not depend on type information; they produce
   the same wrong record at P2, P3 and F (`parameters[0]`, `index.entries[0]`, `MYSLICE[0]`,
   `json.contains("..")`). Of the 15 F field errors, 11 are analyzer defects of this kind (E-RUSTIDX 3,
   F-BINDID 2, E-SETDIFF, E-RETRAV, E-SCOPETEXT, E-BODYSRC, E-ELEMARG, T-RUSTLIB) and 4 codebook splits
   (C-PASS2-NEST, C-RETRAV-LAZY, C-GENERIC, C-MEMBERCALL); none is an information problem.
2. **Where F does add types, it fixes the structure class but not the needed class.** The P2 INFO
   cases (class unknown) mostly become correct at F, but they rarely carried a needed-class error to
   begin with (0 of 13 INFO field cases at P2 have the needed class wrong).
3. **New type information sometimes adds an error.** At F, `env.analysis.objects` becomes a known
   `sorted_map` and is then attached to the loop as a sink (E-BODYSRC); `fields.contains(&"theme")`
   gains a typed second source (E-ELEMARG).
4. **The engine ignores resolved declarations** (E-DECL), so the false detections that a build could
   resolve (Option/Result `map`, dependency maps) are not removed.
5. **F precision is again one repository:** at F bpm-engine holds 0.98 of the sample-A weight, and its
   two serde_json false detections survive F because of the table gap and E-DECL; without them the F
   site-weighted precision would be 0.97 instead of 0.13. The F
   misses (5) are all P2 misses with unchanged causes.

## What more information (types, a build) would fix, and what it would not

- **Would fix:** the 25 INFO cases at P2: 12 false detections (Option/Result `map`, `unwrap_or` and
  keyed `get` on receivers whose type comes from inference, a pattern binding, a closure parameter or
  another crate) and 13 field cases (class unknown). The false detections are only removed if the type
  reaches the collision rule; for dependency maps the table must also know the type (T-RUSTLIB), and
  E-DECL would let a resolved declaration decide.
- **Partly:** C-EXCL7 (7), only with E-DECL and a codebook change.
- **Would not fix:** all ENG, FE, TAB, CB and LAB cases: 86 of 111 P2 cases (77%), and all 34 P3/F
  cases. The 15 F field errors show this directly.

## Prioritised fix list

**Front end (Rust)**
1. Fix the macro-argument re-parse line offset (F-MACROLINE). It moves anchors and so breaks
   detection matching, not only fields.
2. Make binding ids unique per declaration (name plus declaration position, as the C++ front end does)
   (F-BINDID).
3. Use same-file information P2 is allowed to use: tuple-struct fields (`self.0`), fields of non-self
   values of same-file structs, same-file method return types, `None`/`Some`, `alloc::vec!`
   (F-TUPLEFIELD, F-SAMEFILE, F-TEMPTYPE); report named constant ranges as ranges (F-CONSTRANGE), scalar
   arithmetic receivers (F-SCALAREXPR), subscripts that are receivers of non-table methods
   (F-SUBSCRECV), `if let Some(x) = ..` result links (F-IFLET), field writes through an element
   (F-FIELDWRITE).

**Engine**
1. Read the index normal form from the index argument as ir.md 6.2 defines it (E-RUSTIDX). One change
   fixes `front`, literal-index access and the needed class for every Rust subscript.
2. R-CANON-5: absorb only when the first use is an in-place reordering (E-CANON5).
3. Apply the R-SCOPE-TEXT argument rule to `contains`/`find`/`starts_with`-family calls on Rust strings
   and use a string-literal argument to resolve `find` (E-SCOPETEXT).
4. Use `stage.decl` at P3/F for collisions (E-DECL).
5. R-ANCHOR-1: move the anchor to the last stage that belongs to the site (E-ANCHORTAIL).
6. R-EXCL-8 on the for-each path (E-EXCL8RANGE); R-PASS-2 only over traversals (E-RETRAV); smaller:
   E-SLICE, E-SETDIFF, E-BODYSRC, E-ELEMARG, E-USERDEF.

**Tables (`spec/tables/rust.additions.json`)**
1. serde_json::Map/Value, DashMap, IndexMap (keyed collisions); library returns for
   `std::env::current_exe`, `String::as_str`, `TcpListener::incoming`; `pop` with the back position;
   `copy_from_slice` with the receiver as sink (T-RUSTLIB).
2. Arity conditions on `get` (1 argument) and `position` (1 closure argument) (T-ARITY).
3. Optionally the common third-party traversals met here (T-3P).

**Codebook**
1. Resolve the §6 analyzer/labeller split on name collisions (C-EXCL7), as for C++.
2. Decide whole-range slices `&v[..]` (C-FULLSLICE) and borrowed slices bound to a local under R-UNIT-2
   (C-UNIT2SLICE); add rows for eager `str::replace` (C-STRREPLACE) and for channel-draining loops
   (C-CHANNEL); state whether an assertion in a loop body is an early exit (C-ASSERTEXIT), whether an
   unconsumed lazy view joins a retraversal group (C-RETRAV-LAZY), and the R-PASS-2 and R-CTX-GENERIC
   cases shared with C++ (C-PASS2-NEST, C-GENERIC, C-MEMBERCALL, C-SINKDERIVED).

**Comparison and labelling tooling**
1. Validate label anchors against the checkout before analysis: 5 Rust labels per labeller (4 distinct
   anchors) put the token inside a longer identifier. The two labellers made identical errors, which
   suggests a shared column helper (the independence audit records shared helpers for the first half
   of the Rust tasks). Correlated label errors of this kind are not caught by agreement.
2. Report the site-weighted precision together with the top repository's and top task's weight shares
   (already printed as `top`), and a version without the three dominant tasks. The 0.20 headline
   should not be read as analyzer quality.
3. Treat `same line, same token` near misses separately from true misses; the F-MACROLINE cases are
   exact matches one line apart.

## Confidence in the cause shares

- **Field errors at P2 (66% analyzer, 22% information, 12% codebook): moderate to good.** 58 cases from
  29 repositories. E-RUSTIDX and E-SCOPETEXT are verified mechanisms that repeat at scale (P2 record
  counts above), so their ranking is solid even though each rests on 7 to 9 cases.
- **False detections (33% analyzer, 30% codebook, 36% information): moderate.** 33 cases from 22
  repositories. The analyzer/codebook/information split depends on one judgement: an Option/Result
  `map` whose receiver type P2 cannot see is counted as information, not codebook, because with the
  type the existing collision row excludes it.
- **Misses and anchor cases (15 + 5): low.** 7 repositories, and 5 of the misses are one region
  (sparrow). The finding that 4 of 15 misses are label errors rests on one shared-tool failure mode;
  it is certain for those cases and says little about the rate elsewhere.
- **P3/F: low for counts, good for mechanism.** 10 and 15 cases; the conclusion that F cannot beat P2
  rests on the fact that the leading defects are type-independent, verified in code.
- **Labels:** 5 label-error cases at 4 distinct anchors (all anchor columns), found by a mechanical check. Errors in
  field values shared by both labellers cannot be excluded (same model, D-002), so 5% is a lower bound.
