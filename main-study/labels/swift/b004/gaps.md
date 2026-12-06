# Gaps, batch swift/b004 (labeller L-m-swift-b004)

1. **Tc4dbaed1653e**, `Kanbanwa/Drawing.swift:32` (`first`), field `sources` (separator) and
   `sources.required` of the haystack. `uuid.uuidString.split(separator: "-")`: R-SCOPE-TEXT says
   a one-character string literal is a sequence, so `"-"` is a pattern source; Swift probably
   types it as a `Character` (`Collection.split(separator: Element)`), which would make it an
   element. I followed the codebook text (pattern source, `Δ{multi, sequenced}`). The R-OP `split`
   row gives the substring separator `Δ{multi, sequenced}` but says nothing about the haystack;
   I kept the haystack at `Δ{finite, sequenced}` (no `multi`, unlike `search_subseq`/`replace`).
   Also: `String(...)` wrapped around the selected `Substring` element was read as an element
   conversion (R-EXCL-3, as in conformance I123/I126), not a `collect` stage, so the anchor is
   `first`. Rules looked at: R-SCOPE-TEXT, R-OP split/search_subseq/replace, R-EXCL-3, R-UNIT-1.

2. **Td92fd3d6e31e**, `KMReceiverCell/ReceiverCell.swift:345` (`for`) vs `:255` and `:285`,
   field `retraversal_with`. Sites in different escaping closures of one function
   (`endEditingHandler`, `shouldBeginEditing`), each binding its own `ss` with
   `guard let ss = self`, traverse `ss.inputers` / `ss.receivers`. P2 speaks of the same local or
   the same field path of the same object; the closures run at different times with fresh
   bindings. I did not group them (two RETRAV-MISSED warnings, checked). The alternative is one
   group per field. Rules: R-PASS-2 P2/P3, J13.

3. **Td92fd3d6e31e**, `ReceiverCell.swift:345`, field `sources`. `ss.receivers[index]` after the
   loop uses `index`, a secondary cursor of the loop (R-UNIT-3a), so I absorbed it into the loop
   site by the "also when it is written after that loop has ended" clause of R-UNIT-3 (source
   `ss.receivers`, `Δ{}`, order `none` as a positional read). Alternative: a separate
   `computed_index` access site with `random`. Rules: R-UNIT-3, R-UNIT-3a, R-RW-1, O3.

4. **T683e0cf1b313**, playground `String.xcplaygroundpage/Contents.swift:12` (`prefix`) and `:22`
   (`[`), fields `stages.op`, `kind_family`, `sources.required`. (a) `newString.prefix(5)` with
   a discarded result: the tables map `prefix` to `take`; R-UNIT-2 v2 names `dropFirst(k)` on a
   collection as a slice, so I recorded a standalone slice (R-UNIT-9). (b) `newString[start..<end]`
   with `start = index(startIndex, offsetBy: 7)` and `end = index(endIndex, offsetBy: -6)` bound
   to locals: no rule covers positions computed by `index(_:offsetBy:)` through locals outside
   loops (R-UNIT-8 needs the same expression, R-UNIT-10 covers iterators). I read them as
   literal offsets (not held positions, no `multi, equality`), and the constant end offset as
   `Δ{}` by R-UNIT-9 although the code steps back from `endIndex`. The `index` calls got no
   record.

5. **Te4e4bb8616e9**, `ContentView.swift:42` (`lastIndex`), field `early_exit`.
   `lastIndex(where:)` scans from the back and stops at the first match; the R-OP `find_last` row
   gives `finite` (R-RW-13 forward scan), and R-EXIT does not list `find_last` among the
   short-circuiting ops. I wrote `early_exit: none`, consistent with the row. Alternative: `data`.

6. **T04f61f151aab**, `JsonPointer.swift:40` (`first`), field `kind`. `parent.values.first` on a
   dictionary: recorded as a pipeline (`map` projection, `front`; source the dictionary, order
   `sequenced` by O5). Alternative from R-PROV-7: source `parent.values` of class `lazy_adaptor`
   with one `front` stage (an access site, order `none`).

7. **T8171553795ed**, `ContainElementSatisfying.swift:36` (`for`), field `required.order`. A
   for-each with `where matcher(object)` returning a constant on the first match (idiom
   `any_all`): the library `any_all` row is order-free (O6), but the predicate is a user closure,
   and O6's closed list for loops names "a flag set to a constant followed by break". I chose
   `none`.

8. **T193a61b4a7ab**, `LibFido2Swift.swift:154` (`Data`) and `:157` (`withUnsafeBytes`).
   `Data(base64Encoded:)` read as a decoding `collect` (R-EXCL-3 contrast), not as parsing
   (R-EXCL-5). `credD.count` passed with the pointer obtained from `withUnsafeBytes` (through the
   local `ptr`) was absorbed into the raw-view site (R-UNIT-5 "same argument list"), although
   the pointer reaches the argument list through a local.

9. **Type knowledge (several tasks)**, field `site_status`. Foundation types (`UUID.uuidString`,
   `Bundle.allBundles`, `XMLElement.elements(forName:)`, `Data`) were treated as known because
   the Swift table lists Foundation among `known_library_origins`. The codebook names only "the
   standard libraries of the four languages". Apple UI frameworks are not listed, so
   `UIView.subviews` (Td478262de83d) is `undetermined` (`external_value`). Libraries to add to
   the tables: **UIKit** (`UIView.subviews: [UIView]`), **java_swift** (`JavaClass.getEnumConstants()`,
   T592deeb71a24), **NIOHTTP1** (`HTTPHeaders.add(contentsOf:)`, recorded as R-EXCL-11,
   Tb0dda8afbb81), **RxSwift** (`Observable.map`, treated as a reactive publisher under R-EXCL-2,
   T94bdf0be0294).

10. **Tfc8307d6a47e**, `Bot.swift:41` (`map`), field `rerun`. `client.otherTerritories` is a
    computed property (it builds a new array on every read), but it is spelled as a field path,
    which P2 treats as the same value. I followed P2 (`rerun: true`, `restartable`). Alternative:
    a fresh value per evaluation, as for a call.
