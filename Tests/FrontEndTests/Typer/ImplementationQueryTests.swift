import FrontEnd
import XCTest

/// Tests the queries of the implementations of trait requirements in conformance declarations,
/// `Program.implementations(maybeDefinedBy:)` and `WitnessTable.member(implementing:)`, on
/// well-formed conformances and on conformances that the type checker rejects.
final class ImplementationQueryTests: XCTestCase {

  func testRequirementImplementedInGiven() async throws {
    let p = await typeChecked(
      """
      trait P { fun f() }
      given Void is P { fun f() {} }
      """)
    XCTAssertEqual(p.diagnostics.map(\.message), [])
    let t = try XCTUnwrap(p.implementations(maybeDefinedBy: try conformance(in: p)))
    XCTAssertEqual(
      t.member(implementing: try requirement("f", in: p)), .direct(try function("f", in: p)))
  }

  func testRequirementImplementedInConformingStruct() async throws {
    let p = await typeChecked(
      """
      trait P { fun f() }
      struct A is P { fun f() {} }
      """)
    XCTAssertEqual(p.diagnostics.map(\.message), [])
    let t = try XCTUnwrap(p.implementations(maybeDefinedBy: try conformance(in: p)))
    XCTAssertEqual(
      t.member(implementing: try requirement("f", in: p)), .direct(try function("f", in: p)))
  }

  func testRequirementImplementedInExtension() async throws {
    let p = await typeChecked(
      """
      trait P { fun f() }
      struct A {}
      extension A { fun f() {} }
      given A is P {}
      """)
    XCTAssertEqual(p.diagnostics.map(\.message), [])
    let t = try XCTUnwrap(p.implementations(maybeDefinedBy: try conformance(in: p)))
    XCTAssertEqual(
      t.member(implementing: try requirement("f", in: p))?.target, try function("f", in: p))
  }

  /// Checks that the error-tolerant query returns the same table as the one that traps when there
  /// is none.
  func testQueriesAgreeOnWellFormedConformance() async throws {
    let p = await typeChecked(
      """
      trait P { type X; fun f(); fun g() }
      given Void is P { type X = Void; fun f() {}; fun g() {} }
      """)
    XCTAssertEqual(p.diagnostics.map(\.message), [])
    let c = try conformance(in: p)
    XCTAssertEqual(p.implementations(maybeDefinedBy: c), p.implementations(definedBy: c))
  }

  /// A conformance missing the implementation of an associated type defines no witness table.
  func testGivenMissingAssociatedType() async throws {
    let p = await typeChecked(
      """
      trait P { type X; fun f() }
      given Void is P { fun f() {} }
      """)
    XCTAssertEqual(
      p.diagnostics.map(\.message), ["no implementation of associated type requirement 'X'"])
    XCTAssertNil(p.implementations(maybeDefinedBy: try conformance(in: p)))
  }

  /// A conformance that implements some requirements but not an associated type defines no
  /// witness table, so not even the implemented requirements are known.
  func testPartiallyImplementedTraitWithAssociatedType() async throws {
    let p = await typeChecked(
      """
      trait P { type X; fun f(); fun g() }
      given Void is P { fun f() {} }
      """)
    XCTAssertEqual(
      p.diagnostics.map(\.message), ["no implementation of associated type requirement 'X'"])
    XCTAssertNil(p.implementations(maybeDefinedBy: try conformance(in: p)))
  }

  /// A conformance to an undefined trait defines no witness table.
  func testGivenOfUndefinedTrait() async throws {
    let p = await typeChecked(
      """
      given Void is P { fun f() {} }
      """)
    XCTAssertEqual(p.diagnostics.map(\.message), ["undefined symbol 'P'"])
    XCTAssertNil(p.implementations(maybeDefinedBy: try conformance(in: p)))
  }

  /// A conformance that is a requirement of a trait defines no witness table.
  func testConformanceRequirement() async throws {
    let p = await typeChecked(
      """
      trait P { fun f() }
      trait Q { given Void is P }
      """)
    XCTAssertEqual(p.diagnostics.map(\.message), [])
    XCTAssertNil(p.implementations(maybeDefinedBy: try conformance(in: p)))
  }

  /// An abstract conformance declared outside of a trait defines no witness table.
  func testAbstractGivenOutsideOfTrait() async throws {
    let p = await typeChecked(
      """
      trait P { fun f() }
      given Void is P
      """)
    XCTAssertEqual(
      p.diagnostics.map(\.message), ["abstract givens can only be declared in a trait"])
    XCTAssertNil(p.implementations(maybeDefinedBy: try conformance(in: p)))
  }

  /// The witness table of a conformance missing some member implementations holds the others.
  ///
  /// Guards against regressions only: the type checker stores a witness table in this case.
  func testGivenMissingMember() async throws {
    let p = await typeChecked(
      """
      trait P { fun f(); fun g() }
      given Void is P { fun f() {} }
      """)
    XCTAssertEqual(p.diagnostics.map(\.message), ["no implementation of 'g'"])
    let t = try XCTUnwrap(p.implementations(maybeDefinedBy: try conformance(in: p)))
    XCTAssertEqual(
      t.member(implementing: try requirement("f", in: p)), .direct(try function("f", in: p)))
    XCTAssertNil(t.member(implementing: try requirement("g", in: p)))
  }

  /// A member whose signature does not match that of a requirement does not implement it.
  ///
  /// Guards against regressions only: the type checker stores a witness table in this case.
  func testGivenWithMismatchedSignature() async throws {
    let p = await typeChecked(
      """
      trait P { fun f() }
      given Void is P { fun f(x: Void) {} }
      """)
    XCTAssertEqual(p.diagnostics.map(\.message), ["no implementation of 'f'"])
    let t = try XCTUnwrap(p.implementations(maybeDefinedBy: try conformance(in: p)))
    XCTAssertNil(t.member(implementing: try requirement("f", in: p)))
  }

  /// A requirement with ambiguous implementations has no implementation in the witness table.
  ///
  /// Guards against regressions only: the type checker stores a witness table in this case.
  func testGivenWithAmbiguousImplementations() async throws {
    let p = await typeChecked(
      """
      trait P { fun f() }
      given Void is P { fun f() {}; fun f() {} }
      """)
    XCTAssertEqual(p.diagnostics.map(\.message), ["ambiguous implementation of 'f'"])
    let t = try XCTUnwrap(p.implementations(maybeDefinedBy: try conformance(in: p)))
    XCTAssertNil(t.member(implementing: try requirement("f", in: p)))
  }

  /// Queries the implementation of a requirement referred to in an expression, as a tool like a
  /// language server does, when the conformance through which it is referred to is well-formed.
  func testRequirementReferredToThroughWellFormedConformance() async throws {
    let p = await typeChecked(
      """
      trait P { fun f() }
      struct A {}
      given A is P { fun f() {} }
      fun use(_ a: A) { a.f() }
      """)
    XCTAssertEqual(p.diagnostics.map(\.message), [])
    let (r, c) = try inheritedReference(in: p)
    XCTAssertEqual(r, try requirement("f", in: p))
    let t = try XCTUnwrap(p.implementations(maybeDefinedBy: c))
    XCTAssertEqual(t.member(implementing: r), .direct(try function("f", in: p)))
  }

  /// Queries the implementation of a requirement referred to in an expression, as a tool like a
  /// language server does, when the conformance through which it is referred to is ill-formed.
  func testRequirementReferredToThroughIllFormedConformance() async throws {
    let p = await typeChecked(
      """
      trait P { type X; fun f() }
      struct A {}
      given A is P { fun f() {} }
      fun use(_ a: A) { a.f() }
      """)
    XCTAssertEqual(
      p.diagnostics.map(\.message), ["no implementation of associated type requirement 'X'"])
    let (r, c) = try inheritedReference(in: p)
    XCTAssertEqual(r, try requirement("f", in: p))
    XCTAssertNil(p.implementations(maybeDefinedBy: c))
  }

  /// Same as `testRequirementReferredToThroughWellFormedConformance`, with a generic given, whose
  /// witness is an application of the conformance declaration.
  func testRequirementReferredToThroughWellFormedGenericConformance() async throws {
    let p = await typeChecked(
      """
      trait P { fun f() }
      struct A<T> {}
      given <T> => A<T> is P { fun f() {} }
      fun use(_ a: A<Void>) { a.f() }
      """)
    XCTAssertEqual(p.diagnostics.map(\.message), [])
    let (r, c) = try inheritedReference(in: p)
    XCTAssertEqual(r, try requirement("f", in: p))
    let t = try XCTUnwrap(p.implementations(maybeDefinedBy: c))
    XCTAssertEqual(t.member(implementing: r), .direct(try function("f", in: p)))
  }

  /// Same as `testRequirementReferredToThroughIllFormedConformance`, with a generic given.
  func testRequirementReferredToThroughIllFormedGenericConformance() async throws {
    let p = await typeChecked(
      """
      trait P { type X; fun f() }
      struct A<T> {}
      given <T> => A<T> is P { fun f() {} }
      fun use(_ a: A<Void>) { a.f() }
      """)
    XCTAssertEqual(
      p.diagnostics.map(\.message), ["no implementation of associated type requirement 'X'"])
    let (r, c) = try inheritedReference(in: p)
    XCTAssertEqual(r, try requirement("f", in: p))
    XCTAssertNil(p.implementations(maybeDefinedBy: c))
  }

  /// Same as `testRequirementReferredToThroughIllFormedConformance`, with a conditional given,
  /// whose witness applies the conformance declaration to a witness of its condition.
  func testRequirementReferredToThroughIllFormedConditionalConformance() async throws {
    let p = await typeChecked(
      """
      trait P {}
      trait Q { type X; fun g() }
      struct A<T> {}
      given Void is P {}
      given <T where T is P> => A<T> is Q { fun g() {} }
      fun use(_ a: A<Void>) { a.g() }
      """)
    XCTAssertEqual(
      p.diagnostics.map(\.message), ["no implementation of associated type requirement 'X'"])
    let (r, c) = try inheritedReference(in: p)
    XCTAssertEqual(r, try requirement("g", in: p))
    XCTAssertNil(p.implementations(maybeDefinedBy: c))
  }

  /// A conformance in a module that is not typed has no witness table yet.
  func testConformanceInUntypedModule() throws {
    var p = Program(forTesting: true)
    let m = p.demandModule("Main")
    _ = p[m].addSource(
      SourceFile(
        contents: """
          trait P { fun f() }
          given Void is P { fun f() {} }
          """))
    XCTAssertNil(p.implementations(maybeDefinedBy: try conformance(in: p)))
  }

  /// Returns `source` type checked as the only source file of a program without the standard
  /// library.
  private func typeChecked(_ source: String) async -> Program {
    var p = Program(forTesting: true)
    let m = p.demandModule("Main")
    _ = p[m].addSource(SourceFile(contents: source))
    return await p.typeChecked()
  }

  /// Returns the only conformance declaration in `p`.
  private func conformance(in p: Program) throws -> ConformanceDeclaration.ID {
    let ds = p.select(.tag(ConformanceDeclaration.self))
    XCTAssertEqual(ds.count, 1)
    return try XCTUnwrap(ds.first.flatMap({ (d) in p.cast(d, to: ConformanceDeclaration.self) }))
  }

  /// Returns the declaration of the function named `n` that is a trait requirement in `p`.
  private func requirement(_ n: String, in p: Program) throws -> DeclarationIdentity {
    try XCTUnwrap(functions(named: n, in: p).first(where: { (d) in p.traitRequiring(d) != nil }))
  }

  /// Returns the declaration of the only function named `n` that is not a trait requirement in
  /// `p`.
  private func function(_ n: String, in p: Program) throws -> DeclarationIdentity {
    let ds = functions(named: n, in: p).filter({ (d) in p.traitRequiring(d) == nil })
    XCTAssertEqual(ds.count, 1)
    return try XCTUnwrap(ds.first)
  }

  /// Returns the declarations of the functions named `n` in `p`.
  private func functions(named n: String, in p: Program) -> [DeclarationIdentity] {
    p.select(.tag(FunctionDeclaration.self))
      .map({ (d) in DeclarationIdentity(p.cast(d, to: FunctionDeclaration.self)!) })
      .filter({ (d) in p.name(of: d)?.identifier == n })
  }

  /// Returns the requirement referred to by the only name expression in `p` that refers to a
  /// member inherited by conformance, along with the conformance declaration to which the witness
  /// of that member refers.
  private func inheritedReference(
    in p: Program
  ) throws -> (DeclarationIdentity, ConformanceDeclaration.ID) {
    var rs: [(DeclarationIdentity, ConformanceDeclaration.ID?)] = []
    for n in p.select(.tag(NameExpression.self)) {
      let e = p.cast(n, to: NameExpression.self)!
      if case .inherited(let w, let r, _) = p.declaration(referredToBy: e) {
        let d = p.declaration(maybeReferredToBy: w.value)
        rs.append((r, p.flatCast(d?.target, to: ConformanceDeclaration.self)))
      }
    }
    XCTAssertEqual(rs.count, 1)
    let (r, c) = try XCTUnwrap(rs.first)
    return (r, try XCTUnwrap(c, "witness does not refer to a conformance declaration"))
  }

}
