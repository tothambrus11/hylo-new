@testable import BackEnd
import BigInt
import Driver
import FrontEnd
import SwiftyLLVM
import XCTest

final class ModuleGenerationContextTests: XCTestCase {

  func testIntegerTypeToRepresent() throws {
    let m = try makeContext()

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

  // The two tests below use values that don't fit in a 64-bit `Int`, so that computing them with
  // the host's `Int` fails on every host and not only on those where it has 32 bits.

  func testIntegerConstant() throws {
    var m = try makeContext()

    func check(_ n: BigInt, bitWidth: Int, is expected: String, line: UInt = #line) {
      let c = m.constant(n, m.llvm.integerType(bitWidth))
      XCTAssertEqual(c.unsafe[].description, "i\(bitWidth) \(expected)", line: line)
    }

    for w in [8, 16, 32, 64, 128] {
      let min = -(BigInt(1) << (w - 1))
      for n in [min, -(BigInt(1) << (w / 2)) - 1, -2, -1, 0, 1, -(min + 1)] {
        check(n, bitWidth: w, is: n.description)
      }

      // The largest unsigned value has the same representation as -1.
      check((BigInt(1) << w) - 1, bitWidth: w, is: "-1")

      // Values that are not representable are truncated.
      check((BigInt(1) << w) + 42, bitWidth: w, is: "42")
      check(-(BigInt(1) << w) - 42, bitWidth: w, is: "-42")
    }
  }

  func testSizeAndAlignment() throws {
    let m = try makeContext()

    func check(_ size: Int, _ alignment: Int, is expected: UInt64, line: UInt = #line) {
      let l = ConcreteLayout(
        fields: [], propertyToField: [], size: .fixed(size), alignment: .init(bytes: alignment))
      XCTAssertEqual(m.sizeAndAlignment(l).unsafe[].zext, expected, line: line)
    }

    check(0, 1, is: 0x1)
    check(24, 8, is: 0x18_0008)
    check(1 << 16, 8, is: 0x1_0000_0008)
    check((1 << 48) - 1, 16, is: 0xffff_ffff_ffff_0010)
  }

  /// Returns a context to generate code for the host.
  private func makeContext() throws -> ModuleGenerationContext {
    var driver = try Driver(targetSpecification: .native())
    let module = driver.program.demandModule("test")
    return ModuleGenerationContext(
      compiling: module, into: .init("test", targetMachine: .init(target: driver.target)))
  }

}
