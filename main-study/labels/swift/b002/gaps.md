# Gaps, swift b002 (labeller L-m-swift-b002)

## Codebook gaps and judgement readings

1. **Td87f10836475**, anchor `LibFido2Swift/Sources/LibFido2Swift/LibFido2Swift.swift:193` (`devicePin`), fields `kind`/`stages.op`.
   A `String?` passed to a `const char *` parameter of a C function (declared in the bundled `fido.h`). R-ACC-3 / R-ANCHOR-8 name
   only arrays (`&array`) converted to pointers. Readings: (a) raw_view site on the converted argument, as for arrays;
   (b) no site (argument passing). Chose (a): the nearest rule; libfido2 is not ISO C, so `passed_unknown`. Confidence medium.
   Rules looked at: R-ACC-3, R-ANCHOR-8, R-OP raw_view, R-SCOPE.
2. **T15ee2e89f4bb**, anchor `Bible Reading/BibleRef.swift:195` (`count`), field `kind` (absorbed or own size site).
   `components.count < 2 ? "" : components[0] + " " + components[1]`: the size test guards accesses at indices 0 and 1, but
   R-UNIT-5's third v2 case speaks of "the same index". Readings: (a) own `size` site; (b) absorbed into the `components[1]`
   access (which would then carry `exact`). Chose (a), the literal reading. Rules: R-UNIT-5, R-SIZE-3.
3. **T15ee2e89f4bb**, anchor `Bible Reading/BibleRef.swift:194` (`filter`), field `sources.required.passes` of the haystack.
   `components(separatedBy: " ")`: the R-OP `split` row gives the substring pattern `Delta{multi, sequenced}` but says nothing
   about the haystack, while the eager `replace` row gives the haystack `multi` with a sequence pattern. Chose the split row as
   written (haystack `Delta{finite, sequenced}`). Rules: R-OP split / replace, R-SCOPE-TEXT, J8.
4. **Tdaf2bfa4d0c8**, anchor `.../CurrencyConversionViewController.swift:92` (`replacingOccurrences`), field `stages.op`.
   `NSString.replacingCharacters(in:with:)` (range replacement into a new string) has no op id; R-CANON-23 covers in-place
   `replaceSubrange` (erase + insert). Recorded `op: unknown` (eager) and R-FALLBACK; the record is `undetermined` anyway
   (NSString not in the tables).
5. **R-STATUS-1.2(a) applied to the candidate's own for-in** (Tf62cd0aca9ef lines 361 and 366, T7070c29e17b7 line 219).
   The receivers (`mtkMesh.vertexBuffers`, `mtkMesh.submeshes`, `self.subviews`) get their types only by inference from
   unlisted frameworks (MetalKit, UIKit). I read "the same value is iterated by a for-each loop" as satisfied by the loop
   candidate itself (as for untyped Julia arguments iterated by `for`), so these are `site` with class `unknown`. Where the
   value has no such use (`view.subviews.flatMap` in T705c7e365ace, `bounds`, `NSEvent.modifierFlags`) the candidate is
   `undetermined` (`external_value`); where the external type is declared or constructed (`NSViewController.TransitionOptions`,
   `SCNetworkReachabilityFlags()`, `NSMutableArray`, `EmbeddedChannel()`) it is `undetermined` (`external_type`, R-STATUS-1.1:
   uses do not override). The integer subscript `a[1]` on an Rx closure parameter (Tafa639f15eba) is a site by R-STATUS-1.2(c) (J29).
6. **Foundation.** The tables list Foundation as a known library origin but have type rows only for `Data`. I used
   Foundation's documented return types (`String` from `replacingOccurrences`, `[String: String]` for
   `ProcessInfo.environment`) and treated Foundation classes without rows (`NSMutableArray`, `NSString`) as unknown types
   (T541b7f87174f, Tdaf2bfa4d0c8, Taba370fee14c).
7. **Tbfb816f7e253**, `PasscodeControllerImpl.swift:42`, field `context.macro`. `precondition` is a Swift standard-library
   function, but `spec/tables/swift.json` lists it under `evaluating_macros`. Recorded `macro: none` (it is not a macro);
   `#expect` (a real macro) is recorded as `argument` (T888ad8aff94d).
8. **T00664d897285**, `ConfettiVC.swift:126`, field `kind_family`. An `append` of the element inside a `forEach` closure: the
   R-UNIT-3 sink rule is stated for loop statements, R-UNIT-4 makes closure contents separate sites. Recorded a separate
   one-element `append` access site; the alternative is a sink source of the `forEach` site.

## Libraries not in the tables (candidates recorded `undetermined` or with class `unknown`)

- UIKit: `UIView.subviews`, `UIView.bounds`, `UITextField.text` (T705c7e365ace, T7070c29e17b7, T3ec8f177173d, Tdaf2bfa4d0c8)
- CoreGraphics: `CGRect.contains` (T3ec8f177173d) - a non-sequence row would settle it
- AppKit: `NSViewController.TransitionOptions`, `NSEvent.ModifierFlags`, `NSEvent.charactersIgnoringModifiers` (T5b761ae4a492, Tff222162f63b, Tbda3da21d2dd)
- MetalKit: `MTKMesh.vertexBuffers`, `MTKMesh.submeshes` (Tf62cd0aca9ef)
- Foundation classes: `NSMutableArray`, `NSString` (T541b7f87174f, Tdaf2bfa4d0c8)
- RxSwift / RxCocoa: `Observable.map`, `methodInvoked` (Tafa639f15eba)
- SwiftNIO: `EmbeddedChannel.readOutbound` draining loop (T772371f29af7)
- SystemConfiguration: `SCNetworkReachabilityFlags.contains` (Tfd9f62174070)
