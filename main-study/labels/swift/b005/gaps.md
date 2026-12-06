# Gaps, batch swift/b005 (labeller L-m-swift-b005)

Format: task, anchor (path:line:col), field, readings considered, choice and why, rules looked at.

## G1. Receivers known only through unlisted external objects, with a for-each or an integer subscript

- Tasks and anchors: Tb93da0444bae `Pod/Classes/PopUpCollectionView.swift:289` (`collectionView.visibleCells`) and `:312`
  (`parent.view.subviews`); T8d0a95cb65dd `Sources/SDEFinitely/SDEFinitely.swift:92` (`element.elements(forName:)`);
  T9fef7b0fdc8c `DiplNovak/SandboxManager.swift:141` second `[` (`...userContentController.userScripts[scriptId]`);
  T5d53782fc0f0 `ScreenRecordDemo/AppDelegate.swift:20` (`splitViewController.viewControllers[...count-1]`).
- Field: `site_status`.
- Readings: (a) `undetermined` / `external_value`, reading R-PROV-6(e) ("a receiver known only through such a type ... is
  `unknown` likewise") as also making the candidate undetermined; (b) `site` with class `unknown`, because the receiver's
  type is not known from the three sources, so R-STATUS-1.2 applies, and the same value is iterated by a for-each loop
  (1.2a) or subscripted by an integer (1.2c, J29). The "uses do not override" clause of R-STATUS-1.1 names a *known*
  external type, which these members do not have.
- Choice: (b), `confidence: medium`, `site_status` in `low_confidence_fields`. Where no such use exists the candidate is
  `undetermined/external_value` (T5d0a6df2e3f0, T6da256d797b7 lines 138 and 148, T93d1ed9ae653, T5014679872dc,
  T8c0638dd0568). Method names (`compactMap`, `first`, `count`, `split`, `map`, `sorted`) were never taken as evidence.
- Rules: R-STATUS-1.1, R-STATUS-1.2, R-STATUS-3, R-PROV-6(e), J29.

## G2. Libraries to add to the tables (not gaps: candidates answered undetermined or by G1)

- Foundation members not in `spec/tables/swift.json`: `UUID.uuidString` (T5d0a6df2e3f0), `FileManager.contentsOfDirectory(at:includingPropertiesForKeys:)`
  (T6da256d797b7), `XMLElement.elements(forName:)` (T8d0a95cb65dd), `NSMutableIndexSet.add` (Td05a0a40ae1e), `Sequence.sorted(using:)` (T6da256d797b7, labelled with the `sorted` row).
- CoreData `NSManagedObjectContext.fetch(_:)` (T5014679872dc).
- UIKit / AppKit: `UIView.subviews`, `UICollectionView.visibleCells`, `UISplitViewController.viewControllers` (Tb93da0444bae, T5d53782fc0f0).
- WebKit: `WKUserContentController.userScripts` (T9fef7b0fdc8c).
- java_swift `JavaClass.getEnumConstants()` (T93d1ed9ae653); the tutorial package SamplePackage `Array.random(_:)` (T8c0638dd0568);
  Mapbox `MGLShapeCollectionFeature(shapes:)` (T325c8d8184a1, treated as R-EXCL-11).

## G3. One-character string literal passed to `split(separator:)`

- Tasks: T5d0a6df2e3f0 `Kanbanwa/Drawing.swift:32` (`split(separator: "-")`), T61612540d186 `Sources/FractionNumber.swift:325`
  (`split(separator: "/", omittingEmptySubsequences: false)`).
- Field: `sources` (whether the literal is a pattern source), `context.text_op`.
- Readings: the Swift API's parameter is `Element` (a `Character`), so the literal is an element (no pattern source);
  R-SCOPE-TEXT says a one-character string literal is a sequence and only `Character(".")` is an element.
- Choice: the codebook's literal rule (pattern source `Δ{multi, sequenced}`, required_min `Δ{sequenced}`), confidence medium,
  `sources.count` in `low_confidence_fields`. Rules: R-SCOPE-TEXT, R-OP `split` row.

## G4. Objective-C header type bridged to a Swift Array

- Task T6da256d797b7 `Sources/mas/Models/AppStoreAction.swift:104` (`response?.downloads?.isEmpty`). `downloads` is declared in
  the repository header `SSPurchaseResponse.h` as `NSArray<SSDownload *> *`; NSArray is not in the tables. I took the
  Clang-importer bridging (`[SSDownload]?`) as a language rule and recorded `contiguous_growable`, confidence medium.
  Alternative: `undetermined/external_type`. Rules: R-STATUS-1.1, R-PROV-6.

## G5. Repeated literal pattern and the RETRAV-PASSES check

- Task Ta4c37098c886 `DoSwift/Classes/DoExtension/UIKit/UIColor+DD.swift:45` and `:47`: the literal patterns `"0x"`/`"#"`
  of `hasPrefix` also appear as patterns of `replacingOccurrences` on the next lines. The four sites are grouped on
  `hexString`; the validator also treats the equal literal spellings as grouped and rejects `passes: single` for them.
  Two literals are not "the same local, field or alias" of P2, but they denote one constant; I recorded `restartable`
  on the `hasPrefix` patterns. Rules: R-PASS-2 P2/P3, validator V-8.

## G6. One size guard protecting two accesses

- Task T9fef7b0fdc8c `DiplNovak/SandboxManager.swift:139` (`webViews.count > sandboxId && webViews[sandboxId]...`): the guard
  protects the access on line 139 and the access on line 141 by the same index. R-UNIT-5 (third v2 case) absorbs the size
  into "that access site". I absorbed it into both (`exact` on both, as the local-size case absorbs into every site);
  the line-141 record has `required.size` in `low_confidence_fields`. Rule: R-UNIT-5, R-SIZE-3.

## G7. A counting loop that builds an array from its counter

- Task Ta5d83798b4d2 `Pod/Classes/PinterestLayout.swift:68-69`: `for column in 0 ..< numberOfColumns { xOffset.append(CGFloat(column) * columnWidth) }`.
  Readings: (a) counting loop (R-EXCL-8: `column` indexes no source), the append is its own one-element `append` site;
  (b) a loop site over the range with `xOffset` as sink (R-UNIT-3a counts a loop variable in the appended value; the
  equivalent `map` over a range is a site by the R-EXCL-8 contrast). Choice (a), following the R-EXCL-8 text. The same
  reading for the loop over `item` (line 75), whose body accesses are separate sites.

## G8. Short-circuiting terminal after an eager stage, with a pattern source

- Task Ta4c37098c886 lines 45, 47 (`hexString.lowercased().hasPrefix("0x")`): R-EXIT makes a short-circuit after an eager stage
  `early_exit: none` for the sources that the eager stage exhausted; the pattern literal is not behind the eager stage
  and can be left unfinished at a mismatch. Recorded `early_exit: data` (confidence medium, `early_exit` low). Rule: R-EXIT.

## G9. Smaller conventions applied

- `precondition(suspensions.isEmpty, ..)` (T39272cf65d40:100): `context.macro: none`, since Swift's `precondition` is a function
  (the tables list it among evaluating macros, which would give `argument`). Rule: R-CTX-MACRO.
- `code_role: test` for `ScienceJournalTests/BLE/PacketAssemblerTest.swift` (Tc6bc1e4910c7): no path pattern matches
  (`*Test.swift` is not `*Tests.swift`); decided by the XCTestCase marker listed in the tables' `test_attrs`. Rule: R-CTX-ROLE.
- Static stored-property initializer (T93d1ed9ae653:13): `function: "<toplevel>"` (no enclosing function).
- `String(...)` around `uuid.uuidString.split(separator: "-").first!` (T5d0a6df2e3f0): a same-class conversion of the selected
  Substring (R-EXCL-3), not a `collect` stage of the pipeline.
- Insertion into an `NSMutableIndexSet` in a loop body (Td05a0a40ae1e): not on the closed O6 list (hash-set insertion), so
  `sequenced` (O7), confidence medium.
