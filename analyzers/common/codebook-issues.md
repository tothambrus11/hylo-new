# Codebook issues found while mechanising the codebook (shared engine)

Writing `engine/` was the first attempt to apply `spec/codebook.md` v0 and `spec/schema.md` §7 mechanically. Every place
where the codebook was ambiguous, contradicted itself or the expected records, or could not be applied by a program is
listed here with the rule id, the problem, and what the engine implements. The oracle test (`tests/run_oracle.py`, ideal
level-F facts for C++ and Rust) is the evidence base: every failing idiom is classified in section B.

Status of the evidence: the judgements in section B were checked against the two independent labellers'
notes (`pilot/labels/conformance/L1/notes.md`, `L2/notes.md`, and `agreement-details.json`), cited where they agree or
disagree. No source outside the repository was used.

Counts: 33 issues (section A: 26 codebook or schema ambiguities and gaps; section B: 7 groups of suspected errors in
`spec/conformance/expected.jsonl`), plus 4 table issues (section D).

---

## A. Ambiguities, contradictions and rules that are not mechanical

| # | Rule | Problem | What the engine implements |
|---|---|---|---|
| A1 | R-OP rows `sort (in_place)` (introsort), `shuffle`/`heap`; R-ZIP-REV; R-PAR; W15 | The Δ notation writes two values on one axis: `Δ{…, exact, finite, …}`. The notation section says value names are unique per axis, so a set with `exact` and `finite` is ill-formed. `tools/gen_expected.py` keeps the **last** token, so the expected records say `finite` where the codebook means `exact` (see B1). Both labellers recorded `exact` (L2 notes item 25). | `exact` (the stronger value; `exact` implies the source is finite). |
| A2 | R-REQ-MIN vs the `required_min` column of R-OP | The derivation and the table disagree for buffered sort (table `Δ{multi, finite, swap}` vs derivation `Δ{finite, assign(, sequenced)}`), in-place reverse (table adds `multi`), binary search (table `Δ{sorted}` vs `Δ{finite, sorted}`), raw view (table keeps `exact`). Both labellers report it (L1 item 2, L2 item 1). | **The table wins** (coordinator decision b, 2026-12-06). Two engine additions on top of the table value, recorded with rule tag `ENGINE-REQMIN-TABLE`: an axis that `required` leaves `unknown` stays `unknown`; a position result (R-RESULT) keeps `position` and `multi` (R-REQ-MIN (c)). The table's binary-search value is literal, so `size` is `none`. |
| A3 | R-LOOP-2 vs R-LOOP-4, R-RW-3 | A loop nest bounded by a quotient of the size (`rows = a.size() / cols`, I57/I58) is neither "a bound equal to the source's size" (R-LOOP-4) nor obviously a prefix. Labellers chose `finite`, `early_exit: none` (L1 item 11, L2 item 3, low confidence). | The most literal reading (coordinator decision d): a bound that is a different expression makes the traversal a prefix: `early_exit: count`, no `finite` (rule tag `R-LOOP-4`). The IR has the optional fact `bound.from_size_of` so that the other reading can be switched on without front-end changes. |
| A4 | R-UNIT-3 (insertion sort) | In I68 the write `a[j] = key` lies in the outer loop's body after the inner loop but uses the inner loop's induction variable `j`. R-UNIT-3 attributes accesses "through the loop's induction variable(s)", so it belongs to the inner loop, which makes the outer loop read-only although it is lexically the one that writes. | Literal (coordinator decision d): an access belongs to the loop that declares the induction variables in its index; the outer loop's source is `input`. This agrees with the expected records. |
| A5 | R-UNIT-6 vs R-OP `insert`/`erase` ("at a held position: +multi, equality"), R-PASS-3, R-POS-1 | R-UNIT-6 puts the requirement that a position stays meaningful on the producing site; the operation row and R-PASS-3/R-POS-1 ("receives one") put it on the consuming site too. The requirement is counted twice (I06, I15). | Both sites (coordinator decision c: what the expected records do), rule tags `R-UNIT-6` on the consumer and `R-PASS-3` on the producer. |
| A6 | W14 vs R-ORDER-1/R-ORDER-3 | W14 gives `sequenced` for `out[i] = f(a[i])`; the rules give `none` (positional write). | The rules (coordinator decision a). Extension: when a for-each loop over a `zip` writes through the element (Rust I79 `for (yi, &xi) in y.iter_mut().zip(x) { *yi += a*xi }`), R-ORDER-1 says "zip … each input sequenced" while the positional-write sentence says the opposite. The engine lets the positional write win (matches the expected records). It then disagrees in spirit with I26 (`zip`, `map`, integer `+` fold), where `zip` still forces `sequenced` although the result does not depend on order; that is what R-ORDER-1 says, so it is kept. |
| A7 | R-IDIOM `count` | "a counter incremented under a condition": I65 (`while (*p) { ++n; ++p; }`, unconditional) is expected `count`; I91 C++ (`if (line != "") ++n;`, conditional) is expected `null`. The two expected records contradict each other under either reading. | Literal: conditional counter → `count`; unconditional → `null`. Fails I65 and I91 (B4). |
| A8 | R-ORDER-1 (`take`/`drop`) | `drop` is in the list of order-sensitive stages, so `drop(1), drop_last(1), fold(+ on int)` (I66) is `sequenced`. The expected record says `none`, presumably because the fold is order-free; the codebook gives no exemption for constant drops in front of an order-free terminal (and the same argument would apply to `take`). | Literal (`sequenced`). B5. |
| A9 | R-PASS-2 | Two searches of the same string in one expression (I72, `s.find("ab") < s.find("cd")`) are two traversal sites of the same value, so they share a retraversal group. The expected records give no group. J13 notes branch-level doubts but this case has no branch. | Literal: one group, `restartable` (already below `multi`). B6. |
| A10 | R-CTX-GENERIC 1 | "`declared` = its mapping … untyped → every axis unknown": for an unconstrained C++ template parameter (I95, I96) the rule gives a `declared` vector (all axes unknown) and `declared_native: unconstrained`; the expected records omit `declared`, and compare.py (docs A11) reads an absent `declared` as "not applicable". | Emit `declared` (all unknown) and `declared_native`. B7. |
| A11 | R-CANON-13 | Rust I91 `lines().filter(p).count()` keeps `filter, count` in the expected override, while I03 `iter().filter(p).count()` is canonicalised to `count`. | R-CANON-13 everywhere (`count`). B3. |
| A12 | R-ORDER-2 with an unknown element type | The library rows say "+`sequenced` unless R-ORDER-2", the loop rule R-ORDER-3 says "sequenced unless the body consists only of order-insensitive updates". With the element type unknown (macro bodies I93, untyped generics, P0/P1) the loop rule defaults to `sequenced` but the library row cannot be decided. L1 item 8 reports the same asymmetry. | Library folds/min_max with unknown element type: `order: unknown`, unless another stage of the same path already forces `sequenced` (R-ORDER-2 can only yield `none` or `sequenced`, so `sequenced` is then certain). Loops: the codebook default `sequenced` when the body was observed (`effects` present) and the accumulator type is not shown to be integer/boolean; `unknown` when the body was not analysed. |
| A13 | Codebook §6 (labelling) vs proxies | "if the receiver is not shown to be a sequence …, the candidate is not a site (R-EXCL-7)". Applied to P0/P1, which never see types, this rule removes every library site. | The engine excludes a candidate only when a collision of the table is **confirmed** by the facts (a known non-sequence receiver, a known associative receiver for keyed operations, scalar arguments for `min`/`max`). Unverified names are kept; the cost is P0/P1 precision (`tests/results/p0-summary.md`). |
| A14 | R-PAR | "Inputs of a parallel site get Δ{multi, random, exact}". The expected record (I75) and `gen_expected.py`'s check also give it to the sink. | All sources, sinks included (as the expected records). |
| A15 | R-SIZE-1 for lazy pipelines that escape or are consumed elsewhere | A lazy pipeline returned or passed on (I43, I44) does not run to exhaustion inside the site, but the codebook only says the requirement is a lower bound. | `size: none` (nothing in the site exhausts the source), consistent with the expected `Δ{}`. |
| A16 | R-PROP vs R-UNIT-1 | R-PROP: "what the downstream does with the materialised container is a separate site"; R-UNIT-1: a maximal expression is one site. | One record per expression; a source's requirement is computed from the stages up to and including the first eager, terminal or in-place stage of its path. |
| A17 | R-EXIT and slices | `early_exit: count` is defined for `take(k)`, prefix loop bounds and zip partners; a slice with a variable end (I103) is not listed, but the expected record says `count`. | `count` for a slice whose upper bound is variable (as expected); a constant `drop_last` keeps `none` (R-RW-12). |
| A18 | R-OP `binary_search` with unknown provided access | The row distinguishes "provided random" from "else"; R-ACC-CONV is written for jumps in general. | Binary-search midpoints are jumps, so R-ACC-CONV applies: `Δ{multi, random, exact, sorted}` with rule `R-ACC-CONV`. |
| A19 | R-IDIOM for recursion | The `idiom` field is "for loops and recursion" but every signature is loop-shaped (L1 item 13, L2: null). The expected records give `fold` for I77 (`head + rec(tail)`) and `null` for I78 (`max(rec(l), rec(r))`). | `fold` for recursion that drops from one end and combines the head with a binary operation; `null` for split recursion. |
| A20 | R-CANON-14 and Julia `count(itr)` | `count` without a predicate becomes `size` if the source is `exact`; Julia `count(v::BitVector)` counts `true` values (L1 item 9). | The Julia table treats one-argument `count` as counting with an implicit predicate (not `canon14`). The rule should say so. |
| A21 | Anchor of constructor stages | §2.2 names no token for `std::vector<T>(b, e)` (L1 item 10). | The type-name token (`vector`), in the oracle facts and the P0 front end. |
| A22 | R-SCOPE-TEXT | `std::string::find(c)` is `find`, `s.find("ab")` is `search_subseq`: the decision needs the argument's spelling, which the rule does not say a front end must report. | Decided from the argument kind (`literal` beginning with `"`), table flag `subseq_if_literal_string`; Rust `str::find` with a `char`/closure argument stays `find`. |
| A23 | R-ELEM / R-SCOPE for collected references | C++ I70 returns a vector of element pointers; R-SCOPE speaks of the sequence or a pipeline over it (L1 item 3). | `escapes: false`, `element: reference` (as expected). |
| A24 | R-UNIT-3 "all other accesses in the body are separate sites" | Accesses inside a loop body that involve no induction variable become separate `access` sites; the codebook does not say what their anchor is when the access is a method (`v.size()` in a body). | The front end supplies the access's anchor; without one, no record (the engine never invents an anchor). |
| A25 | §5.1 kinds after canonicalisation | "call when exactly one stage remains" — applied after R-UNIT-2 merges and R-CANON-4, so `auto r = v \| transform(f); vector(r.begin(), r.end())` is a `call` (`map, eager`) although it is spelled as two statements (I80, as expected). | As stated. |
| A26 | R-ORDER-3 and nested loops | A loop whose body contains another loop is never order-insensitive (nested loops are not on the closed list), so outer loops of I56/I68/I109 are `sequenced` and their idiom `null` (as expected). Whether this is intended (an outer loop that only drives a counting inner loop) is not said. | As stated. |

## B. Oracle failures and suspected errors in `spec/conformance/expected.jsonl`

Oracle result: **C++ 88/105 idioms, Rust 83/96 idioms; 171/201 = 85.1 %** (`tests/results/*.oracle.compare.md`). Every
failure was traced to its cause. None is an engine error after the fixes made during this work (they are listed in
section C). The expected records were not edited.

| # | Idioms (languages) | Failing field | Cause | Judgement |
|---|---|---|---|---|
| B1 | I11 (C++, Rust), I28 (C++, Rust), I75 (C++), I78 (C++, Rust), I96 (C++) | `required.size` (`finite` expected, `exact` produced) | A1: `gen_expected.py` `delta()` keeps the last of two size values in `"… exact finite …"`. | **Expected records wrong** (generator bug in the Δ parser); the codebook notation should also be fixed. |
| B2 | I12, I14, I15, I54, I69 (C++, Rust) | `required_min` | A2: expected records use the R-REQ-MIN derivation; the engine follows the R-OP column as instructed. | **Codebook** (two rules disagree); the expected records follow the other reading. |
| B3 | I91 (Rust) | `stages.ops` | A11: override keeps `filter, count`. | **Expected record wrong** under R-CANON-13 (I03 is canonicalised). |
| B4 | I65, I91 (C++) | `idiom` | A7. | **Expected records inconsistent**; the signature wording decides which one is wrong. L1 also matched I65 as `count` against the wording. |
| B5 | I66 (C++, Rust) | `required.order` | A8. | **Expected record or codebook**: literal R-ORDER-1 says `sequenced`. |
| B6 | I72 (C++, Rust) | `retraversal_group` | A9. | **Expected record wrong** under literal R-PASS-2 (L2 lists `retraversal_group` for I72 among its disagreements). |
| B7 | I95, I96 (C++), I57/I58 (C++, Rust) | `declared`; `early_exit`, `required.size` | A10 (expected omits `declared`); A3 (literal R-LOOP-4 per decision d). | I95/I96: **expected incomplete**. I57/I58: **codebook** (labellers and expected chose the non-literal reading). |

Also noted: I35's catalogue entry says it covers `inner_required`, but its expected record has none (the engine emits
`inner_required: Δ{finite}` for the inner sequences per R-OP `flatten`; compare.py does not compare an absent field).

## C. Engine errors found by the oracle and fixed

Recorded so that the front-end teams know which behaviours were exercised: iterator pairs with constant and variable
offsets (implicit `drop`/`drop_last`/`slice`, C++ I66/I103); subscript ranges (`v[1..len-1]`, Rust I66/I103: the
subscript itself is not an `index_read`); R-CANON-13 followed by R-CANON-14 (a counted filter is not a size query);
pass-through stages that are not operations (`as_ref()`, `reader.lines()`: their result becomes the source when its type
is a sequence type); element writes in a for-each over `zip` (only the written source is `inout`); `map in_place` with a
separate output (`std::transform(par, …, out.begin())`: the input stays `input`); element type for R-ORDER-2 after
element-wise stages (taken from the stage's `result_type`); protocol parsing of `std::ranges::random_access_range R`;
joint loop nests (the inner bodies' effects belong to the nest).

## D. Mapping-table issues (spec/tables)

| # | Entry | Issue | Table value |
|---|---|---|---|
| D1 | C++ `const char*` (schema §7.1) | The row gives mutation `swap, assign` for a pointer to `const char`. | Copied as written, with a note. |
| D2 | Rust `String`/`&str` without `chars()`/`bytes()` | §7.2 has rows only "via chars()" and "via bytes()"; operations on the string itself (`s.find`, `s.contains`) select neither. | The `chars()` row (element unit `scalar`) as default; `bytes()`/`as_bytes()` select the byte row. |
| D3 | C++ `std::ranges::subrange` (element of `chunk`/`slide` over a vector) | Not in §7.1; the expected class for I32.b/I34.b is `slice_view`. | Added, status U, values of the const `std::span` row. |
| D4 | Adaptor rows | §7.2 says Rust adaptor rows come from "the probe table", which the schema does not transcribe; C++ `chunk_by_view` sizing is not in §7.1. | Added with status U where the schema is silent (needed by R-CANON-14 and Swift `reversed()`). |

## E. Consistency with `analyzers/common/docs/validation.md` §7 (the comparator's resolutions)

The engine was checked against the 22 resolutions; the relevant ones and the engine's behaviour:

- A1 (forms of terminal/in-place stages compared position-wise), A6 (several markers on one line), A4 (instantiation records
  placed by `instantiated_at`): the engine writes `instantiated_at` for every instantiation record. Consistent.
- A3 (resolution keys): the engine writes `kind`, `op`, `structure`, `provided`, `required`, `consumption`, `early_exit`,
  `mutation`, `execution`, `escapes`, `context` and, for loops and recursion, `idiom`. A vector field gets `unknown` only
  when every axis is unknown; a partly unknown vector keeps the level of the facts used (the validator's warning
  `RES-PARTLY-UNKNOWN`, accepted by A3). A `retraversal_group` key was dropped after the validator flagged it.
- A11 (absent optional fields take defaults): the engine always writes `retraversal_group` (null when none) and writes
  `idiom` only for loops and recursion; `inner_required` and `declared` only where the codebook defines them. Consistent.
- A19 (site `mutation` summary with an unknown flag): the engine writes `unknown` as soon as one source's mutation is
  unknown. Consistent ("unknown or any value at least the strongest known flag").
- A20 (`idiom_field`): nothing to do in the engine.
- No disagreement with the other resolutions (they concern sampling, metrics and labeller formats).

## F. Requests from the front-end teams

Checked at the end of this work (2026-12-06): no `analyzers/{cpp,rust,swift,julia}/ir-requests.md` or `engine-issues.md`
exists yet. Two table additions exist and are handled:

- `spec/tables/swift.additions.json` (a pseudo type `$StandardInputLines` of class `io` for `readLine()` loops, and the
  matching library return). Its pattern exposed an ambiguity in the table pattern syntax: `$Name` was a variable that
  matched every type, so the addition would have turned every unmatched Swift type into `io`. Resolved in the engine and
  the table header: a variable is `$...` or `$` + one capital letter and at most one more character (`$T`, `$K`, `$A1`);
  any longer `$Name` is a literal pseudo type. All base-table variables already had this form.
- `spec/tables/julia.additions.json` (7 types, 6 operations, including a `comprehension_clause` stage for `for` in a
  generator passed to a call). Loaded before the base table; `check_tables.py` validates both files (0 errors).

The engine loads `<lang>.additions.json` when present (entries placed before the base entries, so they win; conflicts are
logged on stderr and kept in `Table.additions_log`). Requests that arrive after this date need a new pass.
