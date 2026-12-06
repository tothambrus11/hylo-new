# Adjudication notes, cpp (49 items)

I decided every item from codebook v1, schema v1, the labelling guide and the source at the pinned checkout. I did not look at analyzer output, did not run repository code and did not use git. Each item's decision, cause, deciding rules and a one-sentence reason are in `decisions.jsonl` (`notes`). `apply_adjudication.py cpp` reports 170 agreed, 49 decided and 0 unresolved.

## Tally of causes (one primary cause per item)

| cause | items |
|---|---|
| codebook-gap | 24 (2, 4, 5, 6, 7, 8, 10, 12, 13, 21, 22, 23, 24, 25, 28, 30, 39, 40, 41, 43, 44, 45, 46, 49) |
| labeller-error | 14 (L2 wrong in 8: items 1, 3, 11, 17, 18, 26, 27, 29; L1 wrong in 4: items 34, 37, 42, 47; both wrong in 2: items 15, 36) |
| judgement | 9 (9, 16, 19, 20, 31, 32, 33, 38, 48) |
| codebook-contradiction | 1 (14) |
| anchor-or-format | 1 (35) |

Secondary causes inside mixed items:
- Item 14 also has the raw_view gap.
- Item 16: the resize gap, and L1 put the `size` anchor at the wrong column.
- Item 23: L2 missed 12 `meta += c` append sites.
- Item 25: judgement on an offset received as a parameter.
- Item 32: L1 erred on R-LOOP-4.
- Item 33: L1 erred on the class.
- Item 35: the raw_view gap.

## Who was right

| decision | items |
|---|---|
| L1's label taken | 22 (1, 3, 4, 5, 6, 7, 9, 11, 13, 17, 18, 20, 22, 23, 26, 27, 28, 29, 41, 45, 48, 49) |
| L2's label taken | 17 (2, 10, 12, 21, 24, 30, 32, 34, 37, 38, 39, 40, 42, 43, 44, 46, 47) |
| neither (custom) | 10 (8, 14, 15, 16, 19, 25, 31, 33, 35, 36) |

L1 and L2 were each consistent across the recurring gaps. On raw_view consumption L1 always wrote `lazy_escape` and L2 always wrote `position`. On third-party and raw-pointer classes L1 always wrote `unknown` and L2 guessed a class. So the "who was right" counts for those items follow my reading of the gap, not labeller skill.

## Contradictions (rules involved, and the smallest change that removes each)

1. **R-CANON-7 vs the R-OP row `drop_last (variable k)` and R-DIR-1 ("drop_last with variable k")** (item 14: `tmp.end() - extension.length()`). R-CANON-7 maps any variable bound to `slice`, so the variable-k drop_last entries can never apply. I followed R-CANON-7, because canonical forms are applied first. *Change:* in R-CANON-7, write "variable offset from the back (`end() - k`, `v[..len-k]`) → drop_last with `k: variable`; other variable bounds → slice". Alternatively, delete the variable-k drop_last entries.

## Gaps (the rule missing, and the smallest change that adds it)

1. **What a raw view yields when it escapes** (items 10, 21, 24, 30, 39, 40, 43, 46; also part of 14, 25, 35, and rust item 23). R-SCOPE names lazy_escape or position, and R-OP raw_view does not say which. My reading is that a pointer from `c_str()`, `data()` or `&v[0]` is a position (a contiguous iterator). *Change:* add to the R-OP raw_view row: "result is a position: consumption `position` when it is passed on, stored or returned".
2. **Class of a visibly declared type that is neither in schema §7 nor defined in the repository** (Qt QStringList/QQueue/QString, Rml::String: items 4, 5, 6, 7, 28, 45, 49). Raw `T*` buffers have the same problem (item 41; also the f and g sources in item 31). I read `unknown`. *Change:* add to the §6 structure.class row: "types from third-party libraries not in the §7 tables, and raw `T*` pointers other than `char*`, are `unknown`". Alternatively, list QList/QVector/QString in §7.1.
3. **Calls of repository functions whose arguments are sequences** (items 13, 22, 23: `cli::detail::split`, a file-local `contains`). R-EXCL-7 covers only non-sequence arguments. I read these as no site, because the callee's traversal is its own site. *Change:* add to R-EXCL-7: "a call of a function defined in the repository is not a site even when its arguments are sequences (its body's traversals are sites); only operations in R-OP and the four standard libraries are."
4. **Inner loop over a source independent of the outer loop** (item 2; same as rust item 27). *Change:* add to R-PASS-2: "a nested loop re-traverses its own source on each outer iteration: restartable".
5. **A length test by stepping, and a cursor held across statements** (item 8: `next(next(begin)) == end`, `prior(end) == begin`, `itr = c.begin(); itr->x; ++itr == end`). No op fits, and there are no anchor rules for `->` and `++`. *Change:* add an R-OP row "length test by stepping (`next^k(begin) == end`): op `compare` (or a new `length_test` op), `Δ{}` forward or `Δ{reverse_only, finite}` from the back, order none". Add anchors for dereference and increment of a held iterator in §2.2.
6. **A copy into a stream sink** (item 12: `std::copy(.., ostream_iterator)`). `side_effect` is defined only for `for_each` with a closure. *Change:* add to `in_place` in schema §5.4: "including writing to an existing output stream sink".
7. **`find_first_of` / character-set search** (item 25). There is no R-OP row, and nothing says whether the set is a source. *Change:* add a row: "`find_first_of(set)`: haystack as `find`; set is a source `Δ{restartable}` (re-scanned per element)".
8. **`resize`** (item 44; also 16 and 36). It has no op id. *Change:* add `resize` to §5.2, for example as `erase` when shrinking and `append` when growing, or as its own op with `structural`.

Where a gap left the answer open, I chose the reading closest to R-REQ-0 and said so in the item's note.

## Judgement cases met

These are cases where careful readers can differ:
- **Indices derived from induction variables through locals.** In items 16 and 31 I read these as using the induction variables. An index derived from the element (item 16's `sorted[counts[index]++]`, rust item 5) is not.
- **A cursor advanced in the body** (items 32 and 19; rust item 23). I put it in the loop site, following W6.
- **Bound equal to a declared array length** (item 20). I read it as the size (finite). Bounds that are not size queries of raw pointers (items 15, 32, 42) are a prefix by R-LOOP-4.
- **J1** in item 33.
- **R-POS-3's parenthetical** in item 38.
- **J9** in items 9 and 48.

## Per-item summary

| # | item | choose | cause | deciding rules |
|---|---|---|---|---|
| 1 | `cpp-T57fcf112b767` | L1 | labeller-error (L2) | R-EXIT; R-LOOP-4; R-SIZE-1 |
| 2 | `cpp-T16782b4a9bae` | L2 | codebook-gap | R-REQ-0; R-PASS-2; R-OP product row |
| 3 | `cpp-Td1bb32263d9a` | L1 | labeller-error (L2) | §6 structure.class row |
| 4 | `cpp-T06c9cfa8ae64` | L1 | codebook-gap | §6 structure.class row; schema §5.3; schema §7.1 |
| 5 | `cpp-Tfbcb0bb2c872` | L1 | codebook-gap | §6 structure.class row; schema §5.3; schema §7.1 |
| 6 | `cpp-T6547a6dcf53b` | L1 | codebook-gap | §6 structure.class row; schema §5.3; schema §7.1 |
| 7 | `cpp-Taa7649f9835d` | L1 | codebook-gap | §6 structure.class row; schema §5.3; schema §7.1 |
| 8 | `cpp-T3521ae248f8d` | custom | codebook-gap | R-UNIT-8; R-RESULT; R-POS-1; R-POS-3; R-PASS-2; R-UNIT-6; R-DIR-1; R-SIZE-2; schema §5.1-§5.2 |
| 9 | `cpp-T98338bdab2ab` | L1 | judgement | R-SCOPE; §6 stages[].op; schema §7.6 |
| 10 | `cpp-T4dd1860a98aa` | L2 | codebook-gap | R-SCOPE; schema §4.1 position axis; schema §5.4 consumption |
| 11 | `cpp-Tdb6d404f38a4` | L1 | labeller-error (L2) | §6 stages[].op; R-EXCL-7 |
| 12 | `cpp-T7bebf0fa4844` | L2 | codebook-gap | schema §5.4 consumption; schema §3.1 form |
| 13 | `cpp-T24516721196b` | L1 | codebook-gap | schema §1 and §5.1 (library or library-like); R-SCOPE; R-EXCL-7; R-EXCL-6 |
| 14 | `cpp-T55c6849c2fdc` | custom | codebook-contradiction | R-CANON-7 vs R-OP drop_last (variable k) row and R-DIR-1; R-OP slice row; R-SCOPE; schema §4.1 position axis; schema §5.4 consumption |
| 15 | `cpp-T9828d57c4069` | custom | labeller-error (both) | R-LOOP-4; R-EXIT; R-SIZE-1; R-CTX-ROLE |
| 16 | `cpp-T67e9bbb59f05` | custom | judgement | R-UNIT-3; R-EXCL-8; R-ACC-1; schema §2.2; schema §5.2 (no resize op); R-FALLBACK |
| 17 | `cpp-T2375206cef77` | L1 | labeller-error (L2) | schema §5.3 user_defined |
| 18 | `cpp-T5ee7c0e27366` | L1 | labeller-error (L2) | schema §3.2 role; R-MUT |
| 19 | `cpp-Tc70e39c5d46e` | custom | judgement | R-UNIT-3; R-ACC-3; R-RW-12; R-LOOP-4; R-DIR-3 |
| 20 | `cpp-T31f2ca6dfd74` | L1 | judgement | R-LOOP-4; R-RW-3; J27 |
| 21 | `cpp-T71a7f4978c1d` | L2 | codebook-gap | R-SCOPE; schema §4.1 position axis; schema §5.4 consumption |
| 22 | `cpp-Tf679f9b75660` | L1 | codebook-gap | R-EXCL-7; R-SCOPE; schema §1 and §5.1 |
| 23 | `cpp-T8a180d640031` | L1 | codebook-gap | R-EXCL-7; R-SCOPE; R-OP append; schema §1 |
| 24 | `cpp-T0992ec2e4b18` | L2 | codebook-gap | R-SCOPE; schema §4.1 position axis; schema §5.4 consumption |
| 25 | `cpp-T606c69901a23` | custom | codebook-gap | R-OP (no find_first_of row); R-REQ-0; R-OP product; R-UNIT-6; R-POS-1; R-SCOPE; schema §4.1 position axis; schema §5.4 consumption |
| 26 | `cpp-Ta88cccc1aefb` | L1 | labeller-error (L2) | R-CANON-2; R-UNIT-6; R-POS-1; R-PASS-3 |
| 27 | `cpp-T44124a6c839b` | L1 | labeller-error (L2) | R-UNIT-3; R-ACC-1 |
| 28 | `cpp-Taebd9813f71e` | L1 | codebook-gap | §6 structure.class row; schema §5.3; schema §7.1 |
| 29 | `cpp-Td84cbd999d3c` | L1 | labeller-error (L2) | schema §5.3 user_defined |
| 30 | `cpp-T4998000bbe3c` | L2 | codebook-gap | R-SCOPE; schema §4.1 position axis; schema §5.4 consumption |
| 31 | `cpp-Tc2a76b2136f0` | custom | judgement | R-UNIT-3; R-LOOP-2; R-PASS-2; R-LOOP-4; §6 structure.class row |
| 32 | `cpp-Td037a2729063` | L2 | judgement | R-UNIT-3; R-PASS-4/W6; R-LOOP-2; R-LOOP-4; R-EXIT |
| 33 | `cpp-T84b135d4e656` | custom | judgement | R-ORDER O6, O7; J1; §6 structure.class row; schema §7.1 ($T[]) |
| 34 | `cpp-Tad72dbd528f5` | L2 | labeller-error (L1) | schema §5.4 in_place; R-MUT |
| 35 | `cpp-T9d5fbb901533` | custom | anchor-or-format | schema §2.2 R-ANCHOR-1..5; R-SCOPE; schema §4.1 position axis; schema §5.4 consumption |
| 36 | `cpp-T3e9eb0c220e4` | custom | labeller-error (both) | §6 stages[].op; R-EXCL-7; §6 structure.class row; schema §5.2 (no resize op) |
| 37 | `cpp-Tdae6fbdfb5f0` | L2 | labeller-error (L1) | R-CTX-ROLE |
| 38 | `cpp-Tcb925acf4162` | L2 | judgement | R-POS-3; R-POS-1; R-PASS-3; R-UNIT-6 |
| 39 | `cpp-Ted5b622ef1cc` | L2 | codebook-gap | R-SCOPE; schema §4.1 position axis; schema §5.4 consumption |
| 40 | `cpp-T4b9678e606de` | L2 | codebook-gap | R-RESULT; R-SCOPE; schema §4.1 position axis; schema §5.4 consumption |
| 41 | `cpp-T91bc4f289ad7` | L1 | codebook-gap | §6 structure.class row; schema §5.3; schema §7.1 |
| 42 | `cpp-Te9d623ee0e89` | L2 | labeller-error (L1) | R-LOOP-4; R-EXIT; R-SIZE-1 |
| 43 | `cpp-T535496de61c9` | L2 | codebook-gap | R-SCOPE; schema §4.1 position axis; schema §5.4 consumption |
| 44 | `cpp-T03d1c7d96679` | L2 | codebook-gap | schema §5.2 (no resize op); R-MUT; R-FALLBACK |
| 45 | `cpp-Tc7ec83765873` | L1 | codebook-gap | §6 structure.class row; schema §5.3; schema §7.1 |
| 46 | `cpp-Tb7c3e409a6c7` | L2 | codebook-gap | R-SCOPE; schema §4.1 position axis; schema §5.4 consumption |
| 47 | `cpp-T3e74686e7715` | L2 | labeller-error (L1) | R-OP append; schema §1 |
| 48 | `cpp-T22dd3d9d5ca2` | L1 | judgement | R-SCOPE; R-CANON-4; R-EXCL-3; R-SIZE-2 vs R-SCOPE (size none for escaping lazy sites) |
| 49 | `cpp-T01ad3e501812` | L1 | codebook-gap | §6 structure.class row; schema §5.3; schema §7.1 |
