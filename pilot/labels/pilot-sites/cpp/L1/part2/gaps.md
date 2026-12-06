# gaps.md — labeller L1-cpp-p2 (C++, part 2), codebook v1

All 109 tasks done (69 labelled, 155 labels; 40 nosite; 0 skipped).

## Independence statement
- I used the shared scratch folder at first, before the coordinator's notice. While setting up I ran `ls -la` on the shared folder. That showed me only file names: several of them look like analyzer outputs and other labellers' files (for example `cpp.F.jsonl`, `p0cmp_cpp.md`, `cmp_cpp.json`). I did not open any of them. I also ran one `grep` for definition lines over another session's `lab.py` (a helper that overwrote mine). It showed me only helper function names and signatures (`vec`, `col`, `S`, `L`, `A`, `flush`), with no labels or values for any task. I did not see labels or analyzer output for any of my tasks.
- My helper now lives in `scratchpad/L1-cpp-p2/` (I moved it from `L1cppp2_own/`). It only expands Δ notation, computes byte columns and writes JSON lines.

## Format and procedure problems
1. **Commit missing for sample-B tasks.** Sample-B tasks have `commit: null` and no `label_skeleton`. Where a sample-A task gave a commit for the same repo, I copied it (same checkout). Two repos appear only in sample B: robotis-git/turtlebot3_simulations and vooon/ntpd_driver. For them I wrote `commit: "unknown"`, which gives 12 COMMIT-FORM warnings (the turtlebot3 labels of T3e9eb0c220e4 and Tcff47085d08a).
2. **Loop sites with a position result** (T181a96a13c45, metaphone.cpp:126). R-RESULT gives `consumption: position`, but the schema and validator require `loop` for loop sites. I wrote `loop` and kept the position need in `required`. For the same reason, the do-loop in T91bc4f289ad7 (util.cpp:53) has `escapes: true` with mode `loop`, which gives the ESCAPE-MODE warning on purpose.
3. **Duplicate site across tasks.** metaphone.cpp:108 `code.size()` is the anchor of task A T38b254553224 and also lies in the range of task B T181a96a13c45. I labelled it once, under the A task, so anchors stay unique. The B task's count leaves it out (see its notes).
4. **LANGUAGE-EXTENSION warning** (Te805fdf3ec7c): `.ino` is Arduino C++, so `language: cpp` is right.

## Codebook gaps (field, readings, choice)
- **G1 receivers whose type comes from a third-party library** (R-EXCL-7, §6). Affected: Poco `Process::Args` (T3e74686e7715); ROS message fields (T56e6619d581b, T852e459cc41a, Tdb6d404f38a4, T3e9eb0c220e4 lines 122-126); Qt `QStringList`/`QString`/`QQueue` (T01ad3e501812, Tfbcb0bb2c872, T6547a6dcf53b, T06c9cfa8ae64, Taa7649f9835d, Taebd9813f71e); RmlUi `Rml::String` (Tc7ec83765873).
  - Rule as written: a receiver counts only if a declaration, constructor, iteration or indexing in the files read shows it is a sequence.
  - What I did: if the file iterates or indexes the receiver, or builds it from a sequence, I labelled it with `structure.class = unknown`. Otherwise I answered nosite. So `args.push_back` on Poco Args is nosite, while `message.data.c_str()` after `message.data = std::string...` is a site.
  - The likely result is many disagreements with a labeller who maps Qt containers to classes from general knowledge. The codebook needs a policy for well-known non-std libraries (Qt, Poco, ROS, CPython).
- **G2 raw views passed to non-std callees** (R-SCOPE, `raw_view`). Affected: T56e6619d581b, T852e459cc41a, T8d537bb5cac2 (syslog), T922100a61adc, Tcc4a57812fc8.
  - Literally, `c_str()`/`data()` passed to a logging macro, POSIX `syslog` or a project function counts as `passed_unknown`. That would need `consumption = position` or `lazy_escape`, and neither fits a pointer that the callee only reads.
  - I chose `escapes: true`, `passed_unknown`, `position`. For `std::printf` (T160785734e9c) I chose no escape and `position`.
  - Open question: which consumption mode should a raw_view have? And is the POSIX/C library "known"?
- **G3 bounds on raw C arrays** (R-LOOP-4 vs R-EXIT). Affected: T3bdd0042888c (VLA), T9828d57c4069 (malloc n*nrhs), Td037a2729063 (ADIOS doc), T44124a6c839b (NUMTESTS), Tc2a76b2136f0, T91bc4f289ad7 (MultMatrix).
  - Pointers and VLAs have no size query, so R-LOOP-4 read literally makes every loop over them a prefix (`early_exit: count`). R-EXIT, in contrast, defines `count` as "not equal to the source's length".
  - What I did: where the allocation or declaration visibly uses the same bound, or a documented length does, I treated the bound as the size (`none`, `finite`). Where nothing shows the length (MultMatrix, double* parameters), I used `count`.
- **G4 resize** (T03d1c7d96679 ×2, T67e9bbb59f05). There is no op id for it. I recorded `erase` with `structural` (R-MUT lists resize as structural). An alternative is `op: unknown` plus R-FALLBACK.
- **G5 copy into an `ostream_iterator`** (T7bebf0fa4844:175). The `copy` row assumes a sink with existing storage. I recorded the stream sink as class `io` with `append`, by analogy with `back_inserter`.
- **G6 erase-remove split across two statements** (Ta88cccc1aefb). R-CANON-2 covers only the one-expression form. I labelled the erase as a separate site at a held position (R-UNIT-6), giving `multi, equality, structural`.
- **G7 escaping lazy reverse** (T22dd3d9d5ca2). R-SCOPE says `size: none`; R-SIZE-2 says `finite` for `reverse_only`. I followed R-SCOPE.
- **G8 whether a subscript belongs to a loop** (R-UNIT-3). Affected: T30 Tc551afc782bf, T44124a6c839b, Tc2a76b2136f0, T67e9bbb59f05.
  - It is unclear whether a subscript through a local derived from the induction variable (`pf = pixelFormats[pfi]`, `xx = f(i, x)`, `gy = y & MASK`) belongs to the loop site.
  - I applied it syntactically: the subscript must spell the induction variable. So `tjPixelSize[tests[ti].pf]` belongs to its loop, while `tjPixelSize[pf]` and `f[xx + m*yy]` are separate sites. As a result the x/y loops in CollisionSet::Add count as counting loops.
- **G9 loop over a helper accessor** (T181a96a13c45:126, J17). The loop index reaches `word` only through the file-local `char_at(word, position)`. I treated it as indexing, so the loop is a site. Calls to `char_at` outside loops are calls to a project function and so not sites.
- **G10 held cursor continued by a second loop** (T89646a234b99, Te9d623ee0e89). The second loop starts from the iterator left by the previous loop. Read mechanically, R-PASS-3 and R-POS-1 give `multi, equality`, although a single pass over both loops would do. I applied the rule as written.
- **G11 cartesian inner loop over a different source** (T8f814e37ed17). This is not covered by R-PASS-2, which is about the same source. By analogy with `product` I recorded `restartable`.
- **G12 R-CTX-GEN misses Cython output** (T63f160bb18a8, Td037a2729063, T080f7df6e150, T32cec989650d, Taefb41123059, Tcc4a57812fc8). The header reads "Generated by Cython" but lacks the words "do not edit" or "automatically", so `generated` is false by the rule. In addition, CPython C-API macros like `PyList_SET_ITEM` gave 17 constant-index write sites in one task.
- **G13 R-CTX-VENDOR misses bundled libraries.** Bundled copies sit under `engine/lib/assimp/contrib/...` (Tbbe80d8f6a95) and `src/zfp/zfp-0.5.5/...` (Tc2a76b2136f0, Tdf1f066c4cf9), and neither path has a listed vendor segment. I set `vendored: false`.
- **G14 first or last element through a named constant** (R-CANON-12). Affected: `name[sizeof(name)-1]` (Td1bb32263d9a) was rewritten to `back`; enum or macro index 0 (`[UP_KEY]`, `[LEFT]`; T832b669cbb3a, T3e9eb0c220e4) was left as `index_read`/`index_write`. Only literal `[0]` was rewritten to `front`.
- **G15 `std::string::compare(pos, len, str)`** (T181a96a13c45:101). I modelled it as `slice` + `compare` with the absorbed `expected.size()`, at low confidence.
- **G16 member of a class template whose type ignores the template parameter** (Tdf1f066c4cf9). `Cache<Line>::Tag*` is formally dependent. I recorded it as not generic.
