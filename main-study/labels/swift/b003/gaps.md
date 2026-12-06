# Gaps, batch swift/b003 (labeller L-m-swift-b003)

1. **T5d5306b3f493**, `CryptoLoadExternalCertificate/CryptoExportImportManager.swift:276`, token
   `base64EncodedString`. Fields: `stages.op`, `sources.required`. Foundation `Data.base64EncodedString(options:)`
   traverses the whole `Data` (a table type) and builds a new `String`, but no op names it. R-CANON-21's
   list (percent-encoding, escaping, case mapping, normalisation) does not include base64, and the tables
   do not list it. Readings considered: (a) not a site (R-EXCL-7, as an unlisted callee); (b) a site with
   `op: unknown`. I chose (b) with `R-FALLBACK` (required = used: `Δ{finite, sequenced}`), confidence low,
   because the receiver is a listed sequence and the call clearly traverses it. Rules looked at:
   R-CANON-21, R-EXCL-7, R-EXCL-11, R-FALLBACK.

2. **T6e42393e32ea**, `Sources/IssueReporting/IsTesting.swift:30-34`, `environment.keys.contains("...")`
   (five candidates). Field: `site_status`. `contains(_:)` on `Dictionary.Keys` tests key membership.
   R-PROV-7 makes `keys` a `lazy_adaptor` over the map, and the R-OP `contains` row is linear. Readings:
   (a) a `contains` site over a `keys` projection (`Δ{}`, early exit data); (b) keyed membership,
   R-EXCL-1 (like `m.contains(k)` or `x in s::Set`). I chose (b) and wrote no records. The codebook does
   not say whether membership tests on a keys projection are keyed. Rules looked at: R-EXCL-1, R-PROV-7,
   R-OP contains.

3. **T6e8f531eadbd**, `Sources/SwiftUICharts/Utils/Color+Hex.swift:13`, `hexOnly += "ff"`. Field:
   `kind_family`. Appending a string literal of more than one character: the literal is a constant
   operand (R-CANON-20, R-SCOPE-TEXT), so the site has no input source besides the container. The R-ACCESS
   table lists only "`append` (one element)" as `structural`. I chose access/`structural` (no other input
   source) with confidence medium.

4. **Re-run of a body site over a local the body reassigns** (T9239cb153260 line 771 `currentLines.joined`,
   T5d5306b3f493 line 286 `currentLine + "\n"`). Field: `rerun`. The local is declared outside the loop,
   but the body reassigns it right after the site uses it, so each value is traversed only once. R-PASS-2
   P4 asks whether the source "is not created anew in each iteration". I read the reassignment as a new
   creation and recorded `rerun: false`, confidence medium.

5. **External libraries the tables do not list** (receivers recorded `undetermined`, extend the tables):
   CoreBluetooth (`CBPeripheral.services`, T8580ff55b446); MetalKit (`MTKMesh.vertexBuffers`,
   `MTKMesh.submeshes`, T542ce6282c8e); SpeziAccount (`ExternalAccountStorage.updatedDetails`, an async
   sequence, T72589b37bbe3); Files by John Sundell (`FileSystemSequence`, Tb4c1a259eacb); UIKit
   (`UIView.subviews`, Tbf91c37952b7, T1c5e7a2f2675). Also unlisted, and judged not sites: Foundation
   `NSPredicate.evaluate(with:)` used as a regex match on a string (Td4a15b8f7846), Foundation
   `Range(_:in:)` NSRange conversion (T76409a075c54), NaturalLanguage `NLModel.predictedLabel(for:)`
   (Tfe3617176bc5).

6. **Foundation return types used as type knowledge.** `ProcessInfo.environment` (`[String: String]`),
   `ProcessInfo.arguments` (`[String]`) and the `String` result of `Data.base64EncodedString` were taken
   from Foundation's documented types. The tables list Foundation as a known library origin but give no
   rows for these members. These records have confidence medium.
