@testable import BackEnd
import Driver
import FrontEnd
import SwiftyLLVM
import XCTest

final class ModuleGenerationContextTests: XCTestCase {

  func testIntegerTypeToRepresent() throws {
    var driver = try Driver(targetSpecification: .native())
    let module = driver.program.demandModule("test")
    let m = ModuleGenerationContext(
      compiling: module, into: .init("test", targetMachine: .init(target: driver.target)))

    // A type representing `n` values must accommodate `0` through `n - 1`.
    XCTAssertEqual(m.integerTypeToRepresent(count: 0).unsafe[].bitWidth, 8)
    XCTAssertEqual(m.integerTypeToRepresent(count: 2).unsafe[].bitWidth, 8)
    XCTAssertEqual(m.integerTypeToRepresent(count: 0x100).unsafe[].bitWidth, 8)
    XCTAssertEqual(m.integerTypeToRepresent(count: 0x101).unsafe[].bitWidth, 16)
    XCTAssertEqual(m.integerTypeToRepresent(count: 0x10000).unsafe[].bitWidth, 16)
    XCTAssertEqual(m.integerTypeToRepresent(count: 0x10001).unsafe[].bitWidth, 32)
    XCTAssertEqual(m.integerTypeToRepresent(count: 0x1_0000_0000).unsafe[].bitWidth, 32)
    XCTAssertEqual(m.integerTypeToRepresent(count: 0x1_0000_0001).unsafe[].bitWidth, 64)
  }

  func testSetMergeable() throws {
    var targets = [try TargetSpecification.host()]
    #if SWIFTY_LLVM_CROSS_COMPILATION_ENABLED
      for t in ["x86_64-unknown-linux-gnu", "x86_64-pc-windows-msvc", "arm64-apple-macosx"] {
        targets.append(try TargetSpecification(target: .init(t)))
      }
    #endif

    for t in targets {
      var driver = Driver(targetSpecification: t)
      let module = driver.program.demandModule("test")
      var m = ModuleGenerationContext(
        compiling: module, into: .init("test", targetMachine: .init(target: t)))

      let discardable = m.llvm.addGlobalVariable("a", m.llvm.i32)
      m.llvm.setInitializer(m.llvm.i32.unsafe[].zero, for: discardable)
      m.setMergeable(discardable, discardableIfUnused: true)
      XCTAssertEqual(discardable.unsafe[].linkage, .linkOnceODR)

      let retained = m.llvm.addGlobalVariable("b", m.llvm.i32)
      m.llvm.setInitializer(m.llvm.i32.unsafe[].zero, for: retained)
      m.setMergeable(retained, discardableIfUnused: false)
      XCTAssertEqual(retained.unsafe[].linkage, .weakODR)

      // Symbols must have their own comdat, unless the target doesn't support them.
      let c = discardable.unsafe[].comdat
      let d = retained.unsafe[].comdat
      XCTAssertEqual(c != nil, t.target.supportsComdats, t.target.triple)
      XCTAssertEqual(d != nil, t.target.supportsComdats, t.target.triple)
      if t.target.supportsComdats { XCTAssertNotEqual(c, d) }

      // Code generation crashes if the target doesn't support the symbols' configuration.
      let o = m.release()
      XCTAssertNoThrow(try o.verify(), t.target.triple)
      XCTAssertGreaterThan(try o.compile(.objectFile).count, 0, t.target.triple)
    }
  }

}
