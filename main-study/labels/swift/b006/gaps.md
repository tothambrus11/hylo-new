# Gaps, batch swift/b006 (labeller L-m-swift-b006)

## A. Third-party libraries and SDK types not in the tables (guide 7.3; candidates recorded `undetermined`)

| Task | Anchor | Library / type | Status given |
|---|---|---|---|
| T2ec17520043c | Sources/MarathonCore/PackageManager.swift:432 `trimmingCharacters` | Releases (`Version.string`) | undetermined, external_type |
| T465242f4bae6 | AD_Demo/AD_DemoUITests/SnapshotHelper.swift:61 `trimmingCharacters` | Foundation `NSString` | undetermined, external_type |
| T465242f4bae6 | same file :68 `+=` | XCTest `XCUIApplication.launchArguments` | undetermined, external_type |
| T0bd209af3790 | same file :102 `count` | XCTest `XCUIElementQuery` (`childrenMatchingType`) | undetermined, external_value |
| T8dbff51453bd | Mineswifter/MineswifterScene.swift:229 `count` | Foundation `NSSet` | undetermined, external_type |
| Tf1147ce46527 | AnalytiCeM/Controller/Sessions/DetailViewController.swift:99 `joined`, :133 `map` | RealmSwift `List` | undetermined, external_type |
| Tbb2e0d30f40f | Package.swift:64 `append` | PackageDescription (`Target.swiftSettings`) | undetermined, external_value |
| Tfa56b4e787d1 | Pika Park/MapScreen.swift:468 `String` | Foundation `URLSession.dataTask` completion parameter (`Data`) | undetermined, external_value |
| T414d2bef12a7 | Sources/ResponderChain/ResponderChain.swift:223 `firstIndex`, :240 `for` | SwiftUI-Introspect / UIKit `subviews` | undetermined, external_value |

Apple SDK frameworks (Foundation reference types, UIKit, XCTest, CoreData, MapKit, PackageDescription)
are not in `spec/tables/swift*.json`; rows for `NSString`, `NSSet`, `UIView.subviews`,
`XCUIApplication.launchArguments` and `URLSession` completion `Data` would decide these.

## B. Cases the codebook does not settle

1. **T1678378d1007, :99 / T1cb4fc3a4cc5, :49 — `contains` on a `Range`/`ClosedRange<Int>`.** Read as
   the generic `contains` (J36), source class `integer_range`, `Δ{}`; the alternative is a
   bounds check that is not a site. Rules: J36, R-OP. Chose J36 (the closest rule).
2. **Tc7ec02f99884, :175 — `found.keys.contains(p)`.** Keys projection of a Dictionary (R-PROV-7)
   with `contains`: read as a keyed membership test (R-EXCL-1, as `k in d`), not as a traversal of
   a `lazy_adaptor`. Alternatives: R-EXCL-1, or `contains` site under J36.
3. **T27071c52a981, :82 — `content.count` (String) inside the offset of `content.index(_:offsetBy:)`.**
   R-CANON-14 makes it a `count` traversal (provided size `finite`); R-UNIT-5 absorbs "size
   queries" inside a site's index expression. Recorded as its own `count` site; the alternative
   is absorbing it into the slice (adding `exact`). Also: `endIndex = content.index(startIndex,
   offsetBy:)` held in a local used only as the slice bound was treated as part of the slice
   (R-UNIT-8 read through the R-UNIT-3b substitution). confidence medium.
4. **T800ec066f002, :678 — draining `while let result = try await group.next()` inside an outer
   `for` loop.** P4 would give `restartable` and `rerun: true`, but each outer iteration resumes
   draining the same task group (a continuation, R-PASS-3a, not a restart). Recorded `passes:
   single`, no `rerun`. Also: `ThrowingTaskGroup` is a standard-library `AsyncSequence` with no
   class row (class `unknown`). `services[index] = nil` with `index` bound by a `case let`
   pattern on the loop element was absorbed as a sink of that loop (R-UNIT-3a "names bound by
   destructuring"). confidence low.
5. **T800ec066f002, :660 — `services[gracefulShutdownIndex]`** where the index runs downward over
   `gracefulShutdownManagers.lazy.enumerated().reversed()`: read by R-DIR-6 (descending from a
   start not tied to `services`' size: jump, `random`, `early_exit: count`). The site-level
   `early_exit` mixes an exhausted source (eager reverse) with a prefix of another; chose
   `count` (low_confidence_fields early_exit).
6. **T1cb4fc3a4cc5, :49 — `for … in … where cond`.** No rule says whether a `where` clause is a
   `filter` stage of the loop header or the body condition; recorded as the body condition
   (stages `[for_each]`).
7. **T028279dad624, :43 — `self.append(...)` inside `array.forEach { }`.** R-UNIT-3's sink rule is
   for loop statements; recorded the append as its own access site (R-UNIT-4 closure body). The
   alternative is a `sink` source of the `forEach` call.
8. **T414d2bef12a7 :230, Tdd69b4a1d722 :76, Tbb2e0d30f40f :62 — `for x in v` with `v` a property of
   an external type.** R-STATUS-1.1 says "uses do not override a known external type", but the
   value's own type is not known (only the owner's), so R-STATUS-1.2(a) (a for-each iteration
   shows a sequence) was applied: `site`, class `unknown`, confidence medium.
9. **T414d2bef12a7, :240 — `superview.subviews[0..<entryIndex].reversed()` with unknown provided
   direction.** The tables choose lazy/eager `reversed()` by the receiver's direction; with it
   unknown I used the lazy reading (R-DIR-CONV analogue) and `reverse_step` from the held position
   `entryIndex`. confidence low.
10. **T288f2c47cd7b, :2734 — `simpleHeadersEncoded[0..<10]` feeding `+`.** R-CANON-7 v2 gives `drop`
    (k = 0) then `take` (k = 10) for two constant bounds; followed literally, although a `drop` of
    0 is the identity.
11. **external_type vs external_value for a field of a declared external type** (T2ec17520043c
    `toolsVersion.string`, T465242f4bae6 `app.launchArguments`): R-STATUS-3 defines
    external_value only for values returned by external functions; chose external_type.
12. **Swift method names `clear()` (NIO `ByteBuffer`, T4af9d452eeeb) and `next()` (event-loop groups,
    Tbf4be9aa0edf).** Not standard-library sequence operations in Swift (absent from the table's
    operation list), so not treated as candidates; no `undetermined` record.
