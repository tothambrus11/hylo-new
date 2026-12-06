# Error analysis, C++: why the analyzers agree with the labels less than the corpus suggests

Scope: diagnosis only. Nothing in analyzers, spec, labels or analysis code was changed. Case file:
`error-analysis/cpp/cases.jsonl` (223 cases, one root cause each). Helper scripts and source dumps:
`/home/user/research-work/error-analysis/cpp/` (`build_cases.py` builds the sets with `pilot_data.py`,
`compact.py` prints a case with its source, `classify_cpp.py` holds every decision, `tables.py` the
tables below; `facts_at.py`, `loop_at.py`, `types_at.py`, `decl_unused.py` were used to check facts).

## Method

Only firm labels: both labellers agree.

| set | definition | population | cases |
|---|---|---|---|
| false_detection (P2) | sample-A task, both labellers "no site", P2 reports the task anchor | 29 | 29 |
| false_detection_anchor (P2) | both labellers mark a site, neither at the task anchor | 1 | 1 |
| miss (P2) | site both labellers mark at the same anchor in a sample-B region, P2 has no record there | 161 agreed sites | 51 |
| field_P2 / P3 / F | both labellers at the exact task anchor, level reports it, and on a field where L1 = L2 the level differs (kind, stages.ops, needed class, structure.class, any core required axis) | 109 / 49 / 7 matched | 77 / 28 / 5 |
| miss_P3 / miss_F (supplementary) | as miss, at P3 and F | 64 / 8 agreed sites | 24 / 8 |

No set exceeded 80 cases, so nothing was subsampled (seed 20261206 was ready). Every case was opened in
the checkout; where a cause depended on what a front end supplied, the stored facts were read, and
engine rules were confirmed in the engine source (file and line cited in the defect list).

Cause codes: FE front-end fact, ENG engine rule, TAB mapping table, CB codebook (the engine applies a
rule literally, or the codebook is silent or prescribes different rules for analyzers and labellers),
LAB label error, ANCH anchor mismatch, CMP comparison artefact, INFO the level lacks the information.
Blame: FE/ENG/TAB = analyzer, CB = codebook, LAB = labels, CMP = comparison, INFO = information
(not a logic error).

## Cause shares per case set

| case set | n | FE | ENG | TAB | CB | LAB | ANCH | CMP | INFO |
|---|---|---|---|---|---|---|---|---|---|
| false_detection | 29 | 1 | 3 | 1 | 17 | 0 | 0 | 0 | 7 |
| false_detection_anchor | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| miss | 51 | 6 | 2 | 24 | 19 | 0 | 0 | 0 | 0 |
| field_P2 | 77 | 16 | 17 | 7 | 6 | 0 | 0 | 0 | 31 |
| miss_P3 | 24 | 4 | 2 | 18 | 0 | 0 | 0 | 0 | 0 |
| field_P3 | 28 | 14 | 9 | 0 | 3 | 0 | 0 | 0 | 2 |
| miss_F | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 8 | 0 |
| field_F | 5 | 1 | 3 | 0 | 1 | 0 | 0 | 0 | 0 |

Blame with Wilson 95% intervals (case counts, unweighted):

| case set | n | analyzer | codebook | labels | comparison | information |
|---|---|---|---|---|---|---|
| false_detection | 29 | 5 (0.17 [0.08, 0.35]) | 17 (0.59 [0.41, 0.74]) | 0 | 0 | 7 (0.24 [0.12, 0.42]) |
| miss | 51 | 32 (0.63 [0.49, 0.75]) | 19 (0.37 [0.25, 0.51]) | 0 | 0 | 0 |
| field_P2 | 77 | 40 (0.52 [0.41, 0.63]) | 6 (0.08 [0.04, 0.16]) | 0 | 0 | 31 (0.40 [0.30, 0.51]) |
| field_P3 | 28 | 23 (0.82 [0.64, 0.92]) | 3 (0.11 [0.04, 0.27]) | 0 | 0 | 2 (0.07 [0.02, 0.23]) |
| miss_F | 8 | 0 | 0 | 0 | 8 (1.00 [0.68, 1.00]) | 0 |
| field_F | 5 | 4 | 1 | 0 | 0 | 0 |
| **all P2 sets** | 158 | 78 (0.49 [0.42, 0.57]) | 42 (0.27 [0.20, 0.34]) | 0 | 0 | 38 (0.24 [0.18, 0.31]) |
| all P3/F sets | 65 | 51 (0.78 [0.67, 0.87]) | 4 (0.06 [0.02, 0.15]) | 0 | 8 (0.12 [0.06, 0.22]) | 2 (0.03 [0.01, 0.11]) |

**Split of blame (P2, all sets): analyzers 49%, codebook 27%, labels 0%, comparison 0%; the remaining
24% are not errors of logic but missing information at P2.** At F the only recall "errors" are a
comparison artefact (below). Of the 77 P2 field errors, 35 differ only in `structure.class`
(26 of them INFO: a member or typedef declared in another file); 42 have the needed class, a core axis,
the op sequence or the kind wrong, and of those 31 are analyzer defects, 6 codebook, 5 information.

## Ten most frequent concrete defects

Counts are distinct P2 cases (P3/F repeats in brackets). "Recovery" is unweighted against the agreed
pool, assuming everything else stays as it is: precision A 111/144 = 0.771 (L1, P2), recall over
the 161 agreed sites 110/161 = 0.683, needed class right on 82/109 = 0.75, all core axes right on
70/109 = 0.64 of the matched sites.

| # | defect (cause) | cases | example | recovery if fixed |
|---|---|---|---|---|
| 1 | T-OPS-CPP (TAB): no rows for `std::next/prev`, `boost::prior`, `*c.begin()`, `std::string::compare`, `find_first_of`, `operator+=` / `operator+` on strings | 23 misses (+18 at P3) | boostorg/filesystem `test/path_test.cpp:703` `*prior(itr_ck.end())` (back), T3521ae248f8d | recall +0.14 (0.68 → 0.83); 17 of the 23 are one region, so +0.04 if that region is set aside |
| 2 | C-PYAPI (CB): labellers extended R-OP to `PyList_SET_ITEM` in a Cython-generated file | 17 misses | pacificbiosciences/angel `src/c_ORFscores.cpp:9052`, T63f160bb18a8 | either way +0.11 recall (or the 17 leave the denominator: 110/144 = 0.76); one region |
| 3 | C-EXCL7 (CB): codebook §6 tells analyzers to keep a name collision unless it is confirmed, labellers to drop it unless the receiver is shown to be a sequence; non-sequence library types are not in the table | 16 false detections | boostorg/function `test/contains3_test.cpp:22` `fn.contains(f)` on `boost::function<int()>` (type visible at P2), T3692d27dc18a | precision A +0.10 (0.77 → 0.87) |
| 4 | T-QT (TAB): Qt containers and strings absent (QString, QStringList, QList, QMap, QByteArrayView, isEmpty, indexOf) | 7 (1 miss, 5 field, 1 false detection) | alex1701c/timerrunnner `src/core/timer.cpp:19` `name.isEmpty()`, T8b55f18fc8bd | recall +0.006 unweighted but **+0.29 repository-weighted** (this one site is the whole sample of a host-level repository with weight share 0.29); class right +5/109 |
| 5 | X-FCOVER (CMP): F analyses only files reached by the compile database; the regions' files have no F records | 8 of 8 F misses | daniele77/cli `examples/complete.cpp:151` (examples not built; cli 20 of 75 files unreached, eigen 1601 of 1869) | F recall would be measured on reached files only; on these units it is undefined, not 0 |
| 6 | F-ALIAS (FE): cursor through a cast or an alias of the induction variable (`it = (T*)p; *++it`, Cython `d = t13`) not linked, loop dropped by R-EXCL-8 or wrong source | 5 (3 misses, 2 field) (+3) | solvespace `src/util.cpp:53` do-loop over `*++it`, T91bc4f289ad7 | recall +0.02; needed class +2/109 |
| 7 | E-RETRAV (ENG): R-PASS-2 groups include keyed lookups, appends into the source, constant-index accesses | 4 field (+2) | solvespace `src/export.cpp:918` loop over `colors` restartable because of the keyed `colors.find`/`emplace`/`[]`, T5b00dcffa1ce | needed class and core axes +4/109 (+0.04) |
| 8 | F-P3MEMBER (FE): P3/F compiler types are not attached to member expressions (`a.b`, `p->b`) | 4 field at P3, and the reason the 20 I-HEADER field cases do not recover at P3 | endless-sky `source/test/Test.cpp:435` `context.callstack.pop_back()` still class unknown at P3, Te32a5741f5ff | at P3, class right on up to 20 more of 49 matched sites |
| 9 | E-CANON12W + E-ATLIT (ENG): R-CANON-12 only for index_read (written `v[0] = x` stays index_write); `at(0)`/`at(3)` not constant (random) | 5 field (+2) | turtlebot3 `turtlebot3_fake_node.cpp:219` `odom_pose_[0] += ...` (label front), Tcffc30178b00; timerrunnner `args.at(3)` random, T6547a6dcf53b | ops +3/109, needed class +2/109; at scale none of the 30 474 P2 `index_write` subscript records is ever canonicalised (18 636 have a constant index) |
| 10 | E-SLICE (ENG): `substr(1)` not `drop`; slice with constant start and variable end treated as a jump | 2 field (+2) | daniele77/cli `fromstring.h:132` `s = s.substr(1)`, T423bf66f2a4a (wrong at P2, P3 and F) | needed class +2/109 |

Next in line, two cases each: F-FIELDWRITE (field write through `v[0].x =`/`back().x =` not reported as
write), E-UNIT5 (size of a non-source absorbed; `all.size()` chained as a stage), F-PTRCHASE
(`p = p->next` reported as a data jump), E-UNQUAL (unqualified `move(x)`, `rotate(x, 17)` matched to
std algorithm rows), C-LOOP4 (R-LOOP-4 bound that is a VLA/allocation length, known split J27),
C-MEMBERCALL (labellers count `v.back().addData()` as assign).

One engine defect does not show in the P2 sets but matters at P3/F: **E-DECL, the engine never reads
`stage.decl`** (no use in `engine/*.py`), so a compiler-resolved user or dependency method named like a
sequence operation is never rejected. At P3, 1 457 single-stage chain facts resolved to a repository or
dependency declaration still produce records (`rotate` 135, `clear` 127, `empty` 119, `push` 82, ...;
`decl_unused.py`); not all are collisions, but these are the cases R-EXCL-7 exists for.

## Why the syntax level finds only 0.58 to 0.64 of the labelled sites

The misses are not spread over the code; they sit in two regions and a few heavily weighted host-level
repositories.

- **Unweighted (0.635 to 0.674 per labeller; 110/161 = 0.683 on agreed sites).** The 51 agreed misses
  fall in 13 regions, and two regions hold 34 of them: boost filesystem `path_test.cpp` (17
  `next`/`prior`/`*begin()` positional accesses inside `BOOST_TEST`, T-OPS-CPP) and a Cython-generated
  `c_ORFscores.cpp` (17 `PyList_SET_ITEM` calls, C-PYAPI). Without these two regions P2 recall on agreed
  sites is 110/127 = 0.87. The rest: `+=`/`+`/`compare`/`find_first_of` on strings (5, TAB), cursor
  aliases and casts (3, FE), a statement split over `#if/#else` (1, FE), `T(i, j)` call-syntax indexing
  (1, FE), a constant outer subscript `dp[0]` absorbed (1, FE), size queries absorbed or chained (2, ENG),
  a helper-mediated index loop and a `(pointer, length)` string constructor (2, CB), `QString::isEmpty`
  (1, TAB).
- **Repository-weighted (0.53 to 0.58).** Three host-level repositories each carry 0.29 of the
  repository weight. timerrunnner has one agreed site, the missed `QString::isEmpty`, which alone
  removes 0.29; defer.io misses 2 of 6 (`find_first_of`, string constructor: 0.10); reverse-coding
  misses 1 of 9 (`dp[0]`: 0.03). Fixing these four sites would bring the repository-weighted recall to
  about 0.99. The estimate rests on three repositories with 1, 6 and 9 sites.
- **Site-weighted (0.73 to 0.83)** is higher because the two clustered regions have low site weights
  (2.5e4 and 5.5e4 against 1e5 to 2e6 for the others).

**Precision differs by weighting** for the same reason. The site-weighted precision A (0.91) is high
because the 29 agreed false detections fall mostly in low-weight strata; the four largest repositories
hold 0.81 of the sample-A weight and 14 of their 16 tasks are hits. Unweighted it is 0.77. 17 of the 29
false detections are the codebook's analyzer/labeller split on unconfirmed name collisions (C-EXCL7),
7 are keyed operations on std maps whose type is declared in another file or a dependency (INFO), 3 engine defects
(E-UNQUAL twice, E-LOOPKEYED), 1 front-end induction-variable error, 1 Qt table gap.

## Why the full level is no better than the syntax levels

1. **F recall of 0 (n = 8, 2 repositories) is a coverage figure.** All 8 agreed sites lie in files that
   no translation unit of the compile database reaches (examples not built, a header no built unit
   includes, an eigen test outside the build); F writes no records there by design (README §1.2). Six of
   them P2 finds.
2. **P3/F compiler types do not reach the engine where P2 lacked them.** The largest group of P2 field
   errors is members declared in headers (20 field cases, I-HEADER). At P3 the member-access expressions
   still carry no compiler type (F-P3MEMBER: `context.callstack`, `asset.meshes`, `path.waypoints`,
   `vertexData.pointers` have no `via: compiler` type in the P3 facts), pointers to containers are not
   seen through (E-PTR: `std::basic_string<char>*` at P3 and F), arrays are reported decayed (`int*`),
   failed lookups come back as `int` (Rml::String at P3), and resolved repository types are never classed
   `user_defined` (E-USERDEF).
3. **The errors that remain at P3 and F are rules applied after the types are known.** Of 28 P3 field
   errors 23 are analyzer defects that types cannot fix (index normalisation, field writes, literal-index
   canonicalisation, retraversal, R-RW-13, received positions) and 3 are codebook splits; all 5 F field
   errors (E-RETRAV, E-SLICE, F-PTRCHASE, E-PTR, C-SCOPETEXT-CANON1) recur unchanged from P2. The 24 P3
   misses are all P2 misses with the same causes (18 table rows missing).
4. **The engine ignores resolved declarations** (E-DECL above), so a build cannot remove the
   name-collision false detections either.
5. **F rests on 3 built units, 2 with labelled sites (7 matched sites, 8 regional sites).** Its
   figures cannot be told apart from P2 statistically.

## What more information (types, a build) would fix, and what it would not

- **Would fix (if the front end attached the types):** the 38 INFO cases at P2: 31 field cases
  (class unknown for members, typedefs and returns declared elsewhere or in dependencies; constant
  indices spelled with a macro or enumerator from a header) and 7 false detections (keyed operations
  on std maps declared in headers or dependencies). Two conditions apply: F-P3MEMBER must be fixed first, otherwise P3/F recover
  none of the member cases, and the macro-parameter case (I-MACROPARAM) cannot be fixed at any level.
- **Partly:** the 16 C-EXCL7 false detections, only if the engine uses `stage.decl` (E-DECL) and the
  codebook lets a resolved non-std, non-sequence declaration confirm a collision.
- **Would not fix:** every TAB, ENG, FE, CB and CMP case: 120 of 158 P2 cases (76%), including all 51
  misses and all 8 F misses. Table rows, engine rules, front-end loop facts and codebook decisions are
  the binding constraint, not type information.

## Prioritised fix list

**Front end (C++)**
1. Attach compiler types to member-access expressions at P3/F (F-P3MEMBER); report array types
   undecayed and drop error-recovery `int` types (F-P3DECAY).
2. Loop facts: follow cursors through casts and aliases of the induction variable (F-ALIAS); do not
   report non-cursor variables as induction variables and attribute exits correctly (F-INDVAR); report
   `T(i, j)` call-syntax access (F-CALLIDX); normalise modulo, cast and stride indices and
   `erase(begin()+a)` (F-INDEXNORM); `p = p->next` is a step, not a jump (F-PTRCHASE).
3. Report write mode for field writes through an element (F-FIELDWRITE), `&v[0]` as a raw view
   (F-ADDROF), sinks fed from elements (F-SINK), `sizeof(a)` as a size query (F-SIZEOF), the constant
   outer subscript of `a[0][i]` (F-DPROW), same-file parameter types of out-of-class template members
   and member chains (F-SAMEFILE), temporaries and braced lists (F-TEMPTYPE), `new T[n][m]` (F-NEWARR).
4. Recover statements split across `#if/#else` (F-PREPROC).

**Engine**
1. Use `stage.decl` at P3/F: a declaration from the repository or a dependency that is not a sequence
   operation is a confirmed collision (E-DECL).
2. Unqualified calls must not match `std::`-qualified rows without `using`/ADL evidence; check arity and
   argument kinds (E-UNQUAL); apply R-EXCL-1 to subscripts inside loops (E-LOOPKEYED).
3. R-PASS-2: only traversal sites join a retraversal group (E-RETRAV).
4. R-CANON-12 for written subscripts and `at(k)`; literal `at(k)` is not a jump (E-CANON12W, E-ATLIT);
   `substr(1)` is drop, a slice with constant start is no jump (E-SLICE).
5. Smaller: E-NESTROW, E-UNIT5, E-NEST, E-RWREV, E-CANON-MISC, E-RECEIVEDPOS, E-PTR, E-USERDEF.

**Tables (`spec/tables/cpp.additions.json`)**
1. Operations: `next`, `prev`, `advance`, `boost::prior`/`next` with constant counts, dereference of
   `begin()`/`prior(end())`, `string::compare`, `find_first_of`/`find_last_of`/`find_first_not_of`,
   string `operator+=` (append) and `operator+` (concat) (T-OPS-CPP).
2. Qt types and methods (QString, QStringList, QList, QVector, QMap, QHash, QByteArrayView; isEmpty,
   indexOf, eager split) (T-QT); Eigen fixed-size types (T-EIGEN); a non-sequence list for common
   library types (boost::function, smart pointers, error_code, Qt models) if the codebook keeps the
   current analyzer rule.
3. Reconsider `char*` → `string` for buffers allocated with `new char[]`/`malloc` (T-CHARPTR).

**Codebook**
1. Resolve the §6 split on name collisions (C-EXCL7): either analyzers at P2 and above treat a declared
   type that is neither in the table nor a sequence as a confirmed collision, or labellers keep
   candidates on unconfirmed receivers. As written, it builds a precision gap into the design.
2. Say whether foreign-runtime C APIs (CPython `PyList_SET_ITEM`) are sites, and extend R-CTX-GEN to
   "Generated by Cython" (C-PYAPI). One region, so this matters for this sample only.
3. Settle R-LOOP-4 for bounds that equal the length without being a size query (J27, C-LOOP4), the
   R-CANON-1 / R-SCOPE-TEXT conflict (C-SCOPETEXT-CANON1), mutation by member call (C-MEMBERCALL),
   restart of an inner loop by an outer loop over another source (C-PASS2-NEST), R-CTX-GENERIC when
   only the element type is generic (C-GENERIC), helper-mediated indexing (C-HELPER), string
   construction from (pointer, length) (C-CTORSLICE), secondary counters in non-traversing loops
   (C-EXCL8CURSOR).

**Comparison (`pilot/analysis`)**
1. Compute F recall and precision only over files F analysed (reached by the compile database) and
   report F coverage separately (X-FCOVER).
2. Report structure-class accuracy with and without the `unknown`-for-want-of-information cases. As
   now computed, 26 of 77 P2 field errors are class unknown and nothing else.
3. Report misses by region as well as by site: two regions hold two thirds of the C++ misses.

## Confidence in the cause shares

- **Analyzer versus codebook in the misses (32 vs 19): low.** 34 of the 51 misses are two regions, one
  CB (C-PYAPI) and one TAB (T-OPS-CPP); the misses come from 13 regions in 13 repositories; the interval [0.49, 0.75] for the analyzer share understates the uncertainty.
- **False detections (17 CB of 29): moderate.** The cases come from 17 repositories. That the cause is
  the codebook's analyzer/labeller split is clear from the text of §6. Whether to call it a codebook
  problem or an accepted design cost is a judgement.
- **Field errors at P2 (52% analyzer, 40% information): moderate to good.** 77 cases from 34
  repositories. Each information case was checked against the P2 facts (no type fact for the source).
  The individual defects behind the analyzer share are small (2 to 5 cases each), so their ranking is
  unstable.
- **P3/F: low.** 28 and 5 field cases from 13 and 2 repositories; the F conclusions rest on the
  mechanism (verified in facts and code), not on the counts.
- **Labels: no C++ label error found among firm cases.** One L1-only anchor-column slip exists outside
  the firm set. Firm labels can still share an error (both labellers are the same model, D-002); the
  label-error share is a lower bound.
