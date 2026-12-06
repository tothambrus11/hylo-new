# Adjudication notes, rust (29 items)

I decided every item from codebook v1, schema v1, the labelling guide and the source at the pinned checkout. I did not look at analyzer output, did not run repository code and did not use git. Each item's decision, cause, deciding rules and a one-sentence reason are in `decisions.jsonl` (`notes`). `apply_adjudication.py rust` reports 163 agreed, 29 decided and 0 unresolved.

## Tally of causes (one primary cause per item)

| cause | items |
|---|---|
| labeller-error | 13 (L1 wrong in 8: items 1, 2, 5, 10, 17, 19, 28, 29; L2 wrong in 5: items 3, 6, 11, 15, 26) |
| codebook-gap | 9 (4, 7, 13, 14, 16, 18, 24, 25, 27) |
| codebook-contradiction | 4 (8, 12, 21, 22) |
| judgement | 3 (9, 20, 23) |
| anchor-or-format | 0 |

Secondary causes inside mixed items: in item 4, L1 also got the class wrong. In item 8, L1 got the class wrong. In item 21, L1 missed R-PASS-2 and the R-ELEM gap also arises. In item 23, L1 missed R-PASS-2 and the raw_view gap also arises.

## Who was right

| decision | items |
|---|---|
| L1's label taken | 10 (3, 6, 7, 9, 11, 12, 15, 20, 26, 27) |
| L2's label taken | 14 (1, 2, 5, 10, 13, 14, 17, 19, 21, 22, 24, 25, 28, 29) |
| neither (custom) | 5 (4, 8, 16, 18, 23) |

## Contradictions (rules involved, and the smallest change that removes each)

1. **Schema §1 and §5.2 vs R-CANON-7 with §5.1** (items 8, 12). Schema §1 lists slicing as a positional access. R-CANON-7 turns a constant subscript slice into `drop`, a shape adaptor, and §5.1 decides kind after canonicalisation, so the site becomes a library `call`. *Change:* add one sentence to §5.1: "kind_family is `access` iff the canonical op is index_read, index_write, front, back, slice, size, is_empty, raw_view, swap_elements, insert, erase or append; otherwise library." This keeps `drop` from a subscript as `call`.
2. **R-OP insert/erase row ("at the back (pop): +reverse_only") vs R-SIZE-2 and the `back` row** (item 21). R-SIZE-2 adds finite for every reverse_only, and the `back` row includes it, but the erase row does not. *Change:* write "+reverse_only, finite" in the erase row.
3. **R-UNIT-2 and the R-OP slice row vs schema §5.3 slice_view** (item 22). A Rust slice bound to a local (`let map = &a[..n]`) is a lazy view, so R-UNIT-2 merges it with every use, even a for loop and a raw cast. §5.3 also treats `&[T]` as a source class, so later sites could use it directly. *Change:* add to R-UNIT-2: "a slice or view bound to a local whose uses include a loop, or more than one kind of operation, is not merged; it is a slice_view source of the later sites."

## Gaps (the rule missing, and the smallest change that adds it)

1. **Consumption of an eager result passed directly as an argument** (item 4: `ps.join(", ")` inside `trace!`). *Change:* in schema §5.4, extend `materialize` to "a new container created by the site, whether stored or passed on".
2. **Order of an op whose output order is completion order** (item 7: `buffer_unordered`, which has no R-OP row, so the R-FALLBACK `used` value says nothing about order). *Change:* add to O6: "operations whose output order is unspecified by contract (futures `buffer_unordered`, parallel unordered collection) → none".
3. **`flat_map` with a closure returning an Option** (items 13, 14). *Change:* add `flat_map(f)` / `flatMap` with f returning an optional to the R-CANON-11 row, giving one `filter_map` stage.
4. **`nth` with a literal index** (item 16). *Change:* add `nth(0)` → `front` to R-CANON-12, or give R-OP an `nth (constant k)` row: `Δ{sequenced}`, not a traversal for R-PASS-2, early_exit count.
5. **Borrowed sub-slices and slice patterns** (item 18). R-ELEM covers only element borrows (`Vec<&T>`), not `Vec<&str>` pieces from `split`. No rule covers `match v[..] { [a, b] => .. }`. *Change:* add to R-ELEM: "sub-slices borrowed from the source (split, chunks, windows) do not make the element reference". Add to §1: "a slice pattern is one access site: size test (`exact`) plus constant-index reads".
6. **R-CANON-5 over a collected pipeline** (items 24, 25). The rule does not say whether `x.iter().map(f).collect()` followed by an in-place sort is "a collection of X", or how R-CANON-5 orders against R-CANON-4. *Change:* add to R-CANON-5: "also when the local is initialised by a lazy pipeline over X followed by collect; the pipeline stages are kept before the eager reordering op."
7. **Inner loop over a source independent of the outer loop** (item 27). R-PASS-2 covers only nested loops over the same source. *Change:* add to R-PASS-2: "a loop nested in another loop re-traverses its own source on every outer iteration and needs restartable (as the second input of `product`)."

Where a gap left the answer open, I chose the reading closest to R-REQ-0 and said so in the item's note (items 7, 18, 24, 25, 27).

## Per-item summary

| # | item | choose | cause | deciding rules |
|---|---|---|---|---|
| 1 | `rust-Tf2071d50536d` | L2 | labeller-error (L1) | §6 structure.class row; schema §6 P2 table |
| 2 | `rust-T7b48ee1135a2` | L2 | labeller-error (L1) | R-UNIT-6; R-PASS-3; R-POS-1; R-ACC-1; schema §7.2 str/String row |
| 3 | `rust-Tff7345ac5757` | L1 | labeller-error (L2) | R-EXCL-7; §6 stages[].op |
| 4 | `rust-T4e6d6c8e31b3` | custom | codebook-gap | schema §5.4 consumption modes; R-CANON-15; §6 structure.class row |
| 5 | `rust-Tb0f42eabb029` | L2 | labeller-error (L1) | R-UNIT-3; R-ACC-1; R-OP index_write |
| 6 | `rust-T9be34736e7e5` | L1 | labeller-error (L2) | R-PASS-2 |
| 7 | `rust-Tce57e3d47afc` | L1 | codebook-gap | R-FALLBACK; R-ORDER O4, O6; R-REQ-0 |
| 8 | `rust-Tb465164f9084` | custom | codebook-contradiction | schema §1 and §5.2 (slice is a positional access) vs R-CANON-7 with §5.1 (kind after canonicalisation); §6 structure.class row |
| 9 | `rust-T4e68c6c9baa2` | L1 | judgement | §6 stages[].op; R-EXCL-7 |
| 10 | `rust-Tc7ffc33cb6f7` | L2 | labeller-error (L1) | §6 structure.class row |
| 11 | `rust-Taeefc90d60ec` | L1 | labeller-error (L2) | schema §1 and §5.2 positional access; R-CANON-12; R-ORDER O3 |
| 12 | `rust-T63447b394c80` | L1 | codebook-contradiction | schema §1 vs R-CANON-7 with §5.1 |
| 13 | `rust-T75522bc73a45` | L2 | codebook-gap | R-CANON-11; R-EXCL-2; schema §5.2 filter_map |
| 14 | `rust-T6d2b7444a9e4` | L2 | codebook-gap | R-CANON-11; R-EXCL-2; schema §5.2 filter_map |
| 15 | `rust-Tc388b84175b6` | L1 | labeller-error (L2) | R-ELEM |
| 16 | `rust-T06862bacbba9` | custom | codebook-gap | R-OP nth/index_read rows; R-CANON-12; R-ORDER O5; R-PASS-2; R-EXIT |
| 17 | `rust-Tacdb86a67b8a` | L2 | labeller-error (L1) | §6 structure.class row; R-ACC-CONV |
| 18 | `rust-Tc7f85b2645df` | custom | codebook-gap | R-ELEM; R-REQ-0; R-FALLBACK; schema §1 |
| 19 | `rust-T7513f36f137d` | L2 | labeller-error (L1) | R-EXCL-2; labelling-guide §3 step 2; R-OP index_read (constant k) |
| 20 | `rust-Tbdf18cd49100` | L1 | judgement | §6 stages[].op; R-EXCL-7; R-SCOPE; schema §5.3 io |
| 21 | `rust-Td43da570c53f` | L2 | codebook-contradiction | R-OP insert/erase row vs R-SIZE-2; R-PASS-2; R-ELEM; R-REQ-0 |
| 22 | `rust-Tb1c2b587f839` | L2 | codebook-contradiction | R-UNIT-2 and R-OP slice row vs schema §5.3 slice_view; R-UNIT-3 |
| 23 | `rust-T9959d4910ff7` | custom | judgement | R-UNIT-3; R-PASS-4/W6; R-PASS-2; R-SCOPE; schema §5.4 |
| 24 | `rust-T00bdbcda5b57` | L2 | codebook-gap | R-CANON-5; R-CANON-4; R-PASS-2; R-REQ-0 |
| 25 | `rust-T2323df1b3376` | L2 | codebook-gap | R-CANON-5; R-CANON-4; R-RW-10; R-ELEM; R-CTX-GENERIC |
| 26 | `rust-T931207fdf027` | L1 | labeller-error (L2) | R-CANON-7; R-UNIT-1; schema §5.1 |
| 27 | `rust-T69b146b1b046` | L1 | codebook-gap | R-REQ-0; R-PASS-2; R-OP product row |
| 28 | `rust-Td7ea6150c2e3` | L2 | labeller-error (L1) | R-EXCL-7; R-SCOPE; labelling-guide §3 step 2 |
| 29 | `rust-T07fcfd25ccf7` | L2 | labeller-error (L1) | R-EXCL-7; §6 stages[].op |
