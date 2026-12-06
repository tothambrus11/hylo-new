# gaps.md — L2-swift-p1, Swift pilot part 1

All 105 tasks done (67 labelled, 38 nosite, 0 skipped). 95 site labels.

## Independence note
I wrote one byte-column helper, `col.py`, directly in the shared scratch folder
(`/tmp/claude-0/s/971215527884/scratchpad/col.py`) before the coordinator's notice. I created it
with `cat >`, which would have overwritten any file there with the same name. When I tried to
move it into `scratchpad/L2-swift-p1/` after the notice, it was no longer there. I never listed,
opened or ran any file in that folder except the one I wrote and its output. I have not seen any
other labeller's draft or any analyzer output for any task.

## Procedure issues
- **A sample-B range holds a sample-A site** (T250bdb48fdfa / T1e4da382a531 at 47:97;
  T7332b6fa63af / T2c1fdd86cbdf at 66:21; T768d15256e83 / T5ea111253e9f at 138:20). Writing the
  label twice would give duplicate anchors (schema 2.3 item 7), so each site is written once,
  under the A task. The B answer gives the count of new labels and names the shared site.
- **No commit for two repos.** Sample-B tasks have `commit: null`. I took the commit from a
  sample-A task of the same repo. istimeline (Tf016a9f01f58) has no A task, so its labels say
  `"commit": "unknown"` (validator warning COMMIT-FORM). hush (Td4ae1b93b16b) has no sites.

## Codebook gaps and conflicts (task, anchor, field, readings, choice)
1. **R-CTX-ROLE capitalised `Example/`** (T1e4da382a531, T250bdb48fdfa, T7332b6fa63af,
   T2c1fdd86cbdf, T1b11b4a8621a, T844e651b2628). `context.code_role`: the list writes
   `Tests`/`Benchmarks` with capitals but `example(s)` only in lower case. Read literally,
   `Example/` is `src`. I chose `example`.
2. **Eager split followed by back** (CursorModel.swift 13:64, Log.swift 230:58, Utilities.swift
   29:39, ReusableCells.swift 27:69). `required.order`: R-PROP drops the back's needs, O3 gives
   back `none`, and `split` is not in O5. So the rule chain gives `none`, although R-REQ-0 gives
   `sequenced` (the last piece depends on order). I followed the rules (`none`), conf=low.
   Suggest adding `split` to O5.
3. **R-REC vs R-SIZE-1** (T2fb05528b98a, walk 55:29). R-REC: `+finite` when the base case is
   emptiness. But the recursion also stops on a mismatch (early_exit data), so R-SIZE-1 gives
   `none`. I followed the more specific rule (R-REC, finite).
4. **O3 vs R-OP append row** (AppDelegate.swift 259:19, SwifterTestsWebSocketSession.swift 19:26).
   O3 lists `append` as order-none, while the R-OP row and O4 make the appended input
   `sequenced`. Chose sink none, input sequenced. Also unclear whether `append(contentsOf:)` is
   `access` or `call`. Chose `call`.
5. **Generic definition when only the element type is generic** (Tokens.swift 55, Model.swift
   25/40, PinLayout 289, Stack.swift 36, Expression.swift 168, CustomAssserts 151, LBFGS 366-372).
   The literal R-CTX-GENERIC test (the source type depends on a type parameter) makes `[T]`
   generic. Chose in_generic_definition true, with `declared` = Array row. The alternative is
   false, because the container is concrete.
6. **Combine publishers** (Td051f806e15a, compactMap 14:40). A Publisher is not a Swift
   Sequence and has no row, but it resembles AsyncSequence. Chose nosite (R-EXCL-7).
7. **Counting `forEach` over a range** (T1dd75ffe70d2, `(1...3).forEach`). R-EXCL-8 is worded
   for loops. Applied it by analogy (nosite). The alternative is a for_each site over an
   integer_range.
8. **Swift one-character string literal** (CursorModel.swift 12:27 `contains(".")`). It resolves
   to Character (element) but is spelled as a string literal (R-SCOPE-TEXT). Chose
   `contains` (element).
9. **`try` inside eager closures** (IDQueryPlan.swift 1091, 1094; ExtendedJSONDecoder 155 loop).
   R-EXIT names `?` in a loop and `try_fold`. Applied it to a throwing call: early_exit data,
   so no finite.
10. **`String(x)` on a string or substring** (T6a4f77ca862a, T890d946fc7f5). R-EXCL-3 conversion
    or `collect`? Chose R-EXCL-3 (nosite). But `String(host.dropLast())` (RAYN 38) was counted
    as a traversal of the slice, which gives its retraversal group. This is borderline.
11. **SwiftUI `ForEach`/`Chart(data)`** (DisplayControl.swift 589:21). No row. Not recorded as
    a stage; the site ends at `Array(...)`.
12. **Implicit inout-to-pointer `&array`** (SystemVolume.swift 39:97). This is a raw view with
    no named token. Anchored on `&`.
13. **Single iterator steps outside loops** (kineo main.swift 236-237, `args.peek()`/`next()` on
    a project iterator). No access op for these. Not recorded.
14. **Dictionary.Values as a source** (CodeMeasureKit.swift 146:29). Class `hash_map` vs
    `lazy_adaptor` over hash_map. Chose hash_map.

No R-FALLBACK was used.
