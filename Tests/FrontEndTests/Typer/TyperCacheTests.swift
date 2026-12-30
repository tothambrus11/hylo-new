import FrontEnd
import XCTest

final class TyperCacheTests: XCTestCase {

  func testRebuildsCacheWhenModuleCountChanges() {
    var p = Program(forTesting: true)
    let m = p.demandModule("Main")
    _ = p[m].addSource("fun f() {}")
    p.assignScopes(m)
    p.assignTypes(m, loggingInferenceWhere: nil)

    _ = p.demandModule("Extra")
    p.assignTypes(m, loggingInferenceWhere: nil)
    XCTAssertFalse(p.containsError, "\(p.diagnostics)")
  }

  func testRebuildsCacheWhenSourceCountChanges() {
    var p = Program(forTesting: true)
    let m = p.demandModule("Main")
    _ = p[m].addSource("fun f() {}")
    p.assignScopes(m)
    p.assignTypes(m, loggingInferenceWhere: nil)

    _ = p[m].addSource("fun g() {}")
    p.assignScopes(m)
    p.assignTypes(m, loggingInferenceWhere: nil)
    XCTAssertFalse(p.containsError, "\(p.diagnostics)")
  }

}
