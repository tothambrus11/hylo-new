import Algorithms
import BackEnd
import Driver
import FrontEnd
import HostUtilities
import SwiftyLLVM
import Utilities
import XCTest

final class SimpleFunctionEmitterTest: XCTestCase {

  func testTrivial() async throws {
    var driver = try Driver(targetSpecification: .native())

    let m = driver.program.demandModule("test")
    let s: SourceFile = "public fun main() {}"
    driver.program[m].addSource(s)

    if await driver.assignScopes(of: m).containsError { return XCTFail("Failed to assign scopes") }
    if await driver.assignTypes(of: m).containsError { return XCTFail("Failed to assign types") }

    // IR Lowering.
    let l = await driver.lower(m)
    if l.containsError { return XCTFail("Failed to lower IR") }

    // IR Transformation passes.
    let t = await driver.applyTransformationPasses(m)
    if t.containsError { return XCTFail("Failed to apply transformation passes") }

    // LLVM Lowering.
    if (try driver.compileToLLVM(m)).containsError { return XCTFail("Failed to lower to LLVM") }
    let llvmIR = driver.llvmIR(of: m)

    // Did de lower the main function?
    XCTAssert(
      llvmIR.containsOnce(
        """
        define private void @"$hM6testvUpvirtualu6rky9fkv9x3F06mainlT01tR50tR5$gP71L1L1L"() {
          %1 = alloca {}, align 8
          ret void
        }
        """))

    // Did de lower the entry point?
    XCTAssert(
      llvmIR.containsOnce(
        """
        define i32 @main() {
          call void @"$hM6testvUpvirtualu6rky9fkv9x3F06mainlT01tR50tR5$gP71L1L1L"()
          ret i32 0
        }
        """))

    let output = try await FileManager.default.withUniqueTemporaryDirectory { (d) in
      let executable = d.appendingPathComponent(driver.program[m].name)
      _ = try await driver.generateExecutable(from: m, writingTo: executable)
      return try await subprocessOutput(of: .path(executable))
    }

    XCTAssertEqual(output.trimming(while: \.isWhitespace), "")
  }

  #if SWIFTY_LLVM_CROSS_COMPILATION_ENABLED
    func testEntryPointOnWASI() async throws {
      let t = try TargetSpecification(target: .init("wasm32-unknown-wasip1"))
      var driver = Driver(targetSpecification: t)

      let m = driver.program.demandModule("test")
      driver.program[m].addSource("public fun main() {}")
      await driver.assignScopes(of: m)
      await driver.assignTypes(of: m)
      await driver.lower(m)
      await driver.applyTransformationPasses(m)
      try driver.compileToLLVM(m)

      XCTAssertFalse(driver.program.containsError)
      XCTAssert(driver.llvmIR(of: m).containsOnce("define i32 @__main_void() {"))
    }
  #endif

}

extension StringProtocol {

  /// Returns `true` iff `self` contains exactly one occurrence of `s`.s
  fileprivate func containsOnce(_ s: String) -> Bool {
    if let i = self.firstRange(of: s) {
      return !self.suffix(from: i.upperBound).contains(s)
    } else {
      return false
    }
  }

}
