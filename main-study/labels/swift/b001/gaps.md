# Gaps, batch swift/b001 (labeller L-m-swift-b001)

1. **T95de7e8be597**, anchors 167/168/173/174/175 (`+=`). Fields: `kind_family`, `access_class`, `sources`.
   `status += "<literal or interpolated literal>"`. Readings: (a) library `append` with the right operand as an input
   source (R-CANON-20, R-OP append); (b) the right operand is a literal, so a constant operand (R-SCOPE-TEXT), leaving
   only the sink, so an access `append` (`structural`). Chose (b) because the operand is spelled as a literal; but R-ACCESS
   lists only one-element appends as access sites, and an interpolated literal is a computed string. Rules read:
   R-CANON-20, R-SCOPE-TEXT, R-ACCESS, R-EXCL-5. Confidence low.
2. **T554458e08dd1**, inner loops at 45/53 (`for`). Field: `required.direction`. Index descends from a constant
   interior column (5 - cloum, with a neighbour at -1). R-DIR-6 covers descending loops that do not start at the last
   position (it names a parameter start: jump) but not a constant start. Chose direction `forward`, no `random`
   (a constant offset is not a jump), `early_exit: count`. Rules: R-DIR-6, R-LOOP-2, R-RW-5, R-RW-7.
   Same task, field `escapes`: loop positions are passed in tuples to a repository method that indexes the same field
   through `self` (the source is not an argument). Chose `escapes: true, passed_unknown` (R-SCOPE positions passed to an
   unknown callee; W24 analogue), though R-EXCL-8 speaks of a call "that also receives the source".
3. **Tb98812ae80b0**, anchors 384/396 (`append`). Field: `retraversal_group`, `required.passes`. The two appends of
   `deflateData` are in different `#if canImport(zlib)` branches; only one is ever compiled. Grouped them by the literal
   J13 convention (sites in different branches of a conditional are grouped), with R-CTX-COND recording both branches.
   Alternative: no group (never both in one build). Rules: R-PASS-2 P2, J13, R-CTX-COND.
4. **T9a740ddf028c**, anchor 41 (`map`). Field: `rerun`, `required.passes`. `client.otherTerritories` is a computed
   property (a `filter` over `territories`), evaluated inside the per-element `filter` closure. P2 treats a field path
   as one value; P4 excludes sources "created anew in each iteration". Chose no `rerun` (the computed property creates a
   new array per evaluation, like a call). Rules: R-PASS-2 P2, P4.
5. **T6599b1bf324b** (2734, 2741) and **Tb98812ae80b0** (385, 397). Field: `sources`. Array literal operands of `+`
   (concat) and of `append(contentsOf:)`. R-CANON-10 lists "each listed sequence" as a source of concat; R-SCOPE-TEXT makes
   literal operands constant only for strings. Chose to record array literals as input sources (with `extent`). The
   validator warns RETRAV-MISSED for two distinct literals spelled alike (deliberate: two fresh values).
6. **T7353273b7984**, anchor 345 (`for`). Field: `sources`. `index` is a secondary cursor of the loop over
   `ss.inputers`, and `ss.receivers[index]` after the loop uses it. By R-UNIT-3 (accesses after the loop through its
   induction variable belong to it) and R-UNIT-3a (secondary cursors are loop variables) it is absorbed as a second source
   read once at the final cursor (Δ{}). Alternative: a separate computed-index access site. The same function's closures
   bind different `ss` locals, so their `ss.inputers`/`ss.receivers` sites are not grouped (validator RETRAV-MISSED,
   deliberate).
7. **T3eaa071639be**, anchor 134 (`while`). Field: `sources.structure.class`. Draining loop over a generic parameter
   `I: IteratorProtocol`. Recorded class `unknown` with `declared` from the IteratorProtocol row; `generator` would be
   the alternative. Rules: R-CTX-GENERIC, R-PROV-6.
8. **T380bcaebd885**, anchors 17/21 (`String`). Field: `early_exit`. `prefix(2)` after an eager `lowercased()`: by
   the v2 eager-stage rule of R-EXIT the source is exhausted, so `none`. The rule names short-circuiting terminals, not
   `take`; applied by analogy.

## Third-party libraries not in the tables (for extending them; R-STATUS-3)

- UIKit: `UIView.subviews` (Td4c133b03147), `UISearchBar.text` (Tc9eb6a6c96b6).
- Foundation: `ProcessInfo.environment`, `ProcessInfo.arguments` (T3ac3dd91cc7a).
- Alamofire: `Response<T, E>.result.value` (T5e889dcfc9d4).
- swift-nio: `ByteBuffer.writeBytes` (T6599b1bf324b; call treated as R-EXCL-11, slice argument escapes).
- Combine: `Published<T>.Publisher` (`$property`) is not matched by the `Publishers.$...` pattern (Tf2707f09e8fe;
  excluded by R-EXCL-2 v2 text).
- SpriteKit: `SKShapeNode` (subclass of `SKNode`, needed to resolve a repository `SKNode` extension; T9a740ddf028c).
- Macros/functions of test frameworks: Swift Testing `#expect`, Nimble `expect` (treated as evaluating arguments).
