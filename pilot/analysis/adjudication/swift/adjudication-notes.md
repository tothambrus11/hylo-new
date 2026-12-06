# Adjudication notes, Swift (28 items)

Decided from codebook v1, schema v1 and the source at the pinned commits only. No analyzer output, manifest or run table was opened. No repository code was run and git was not used. Decisions are in `decisions.jsonl`. Each line's `notes` holds `cause=...; rules=...; reason=...`. `apply_adjudication.py swift` reports 182 agreed, 28 decided, 0 unresolved and 0 invalid.

## Causes (one primary cause per item)

| Cause | Items |
|---|---|
| codebook-gap | 8 (1, 2, 3, 5, 10, 11, 19, 28) |
| judgement | 7 (9, 13, 17, 21, 22, 23, 25) |
| labeller-error (L2) | 6 (8, 12, 16, 20, 26, 27) |
| labeller-error (L1) | 0 |
| codebook-contradiction | 4 (7, 15, 18, 24) |
| anchor-or-format | 3 (4, 6, 14) |

## Who was right

| Reference | Items |
|---|---|
| L1's label | 21 |
| L2's label | 6 (4, 11, 14, 17, 18, 24) |
| neither (custom) | 1 (26: L1's labels, with L2's two `Array(x.utf8CString)` records) |

L2's errors follow a pattern:
- It omits R-PASS-2 retraversal on items 8, 12 and 20.
- It gives `raw_view` the kind `call` instead of `access` (item 26).

L1's three losses are anchors on a local variable named like the method (items 4 and 14) and the `joined()` reading in item 24. In item 24, L1 departed from its own flatten choice in items 7 and 15.

## Contradictions

| Rules in conflict | Items | Decision taken | Smallest change |
|---|---|---|---|
| schema §5.2 `fold` ("join-to-string") vs §5.2 `flatten` ("join, joined") and R-CANON-15 (`vv.join(sep)` → `flatten`) | 7, 15, 24 | `flatten` (eager), from the canonical form that is applied first | delete "join-to-string" from the `fold` row of schema §5.2 |
| R-REC ("+`finite` if the base case is emptiness") vs the size definition in schema §4.1 and R-SIZE-1 (`finite` only without early exit) | 18 | R-REC, the more specific rule (guide §7.5) | add to R-REC: "+`finite` if the base case is emptiness and no other exit depends on element values" |

## Gaps

| Gap | Rules involved | Items | Reading chosen | Smallest change |
|---|---|---|---|---|
| R-CTX-ROLE never says whether segment matching ignores case. It lists case variants for `test` and `bench` but only lowercase `example(s)` and `demo(s)` | R-CTX-ROLE | 1, 2, 3, 5 | literal, case-sensitive: `src` | "segments match case-insensitively" (this would make all four `example`) |
| Order of `back`/`last` as the final stage of a pipeline: O3 covers access sites, while O5 lists selection from an end without naming `back` | R-ORDER O3, O5, R-PROP | 10, 19, 28 (and 27) | `sequenced` (mine, from R-REQ-0, the definition behind R-ORDER) | add `back`, `front`, `nth` to O5 "when they are a stage of a pipeline, not an access site" |
| A counting loop spelled as `forEach` over a range | R-EXCL-8 | 11 | excluded by analogy (mine) | extend R-EXCL-8 to "loops and `forEach`/`for_each` calls over an integer range whose element never positions a source" |
| Implicit array-to-pointer bridging (`&array` to a C pointer parameter) | R-ACC-3, schema §2.2 | 26 | a `raw_view` site anchored on `&` (mine) | add "`&array` passed to an `Unsafe*Pointer` parameter" to the R-ACC-3 list, with the `&` as anchor |

## Judgement items

- Items 9, 22 and 23: field writes through elements of class type. I read R-MUT's field-through-reference sentence as covering inline elements only, because a class element's object is not the array's storage. Adding this to R-MUT would remove the judgement.
- Item 13: a `Dictionary.Values` view is a `lazy_adaptor` over a `hash_map`.
- Item 17: a dependency's return type is shown by a parameter type in the same file.
- Item 21: `CharacterSet.remove(charactersIn:)` is set algebra over its String argument.
- Item 25: a Substring cursor re-sliced at positions from other sites (R-PASS-3, J6).
