import Driver
import Foundation
import FrontEnd
import HostUtilities
import Subprocess
import SwiftyLLVM
import Testing
import Utilities

#if canImport(System)
import System
#else
import SystemPackage
#endif

/// Tests that programs composed of multiple modules can be linked and executed.
@Suite
struct LinkageTests {

  /// The name of a module together with its source code.
  private typealias ModuleSource = (name: FrontEnd.Module.Name, source: String)

  /// The optimization levels with which programs are compiled.
  ///
  /// Optimizations matter because they may discard symbols that are not used in their module.
  private static let optimizations: [OptimizationLevel] = [.none, .aggressive]

  /// The declaration of a function whose implementation requires the conformances of a pair.
  private static let duplicate = """
    @inline(never)
    public fun duplicate<T is Copyable>(x: sink T) -> {T, T} {
      sink let a = x
      return (a.copy(), a)
    }
    """

  @Test("Different modules can synthesize the same tuple conformance", arguments: optimizations)
  func tupleConformanceDefinedTwice(_ o: OptimizationLevel) async throws {
    try await expectSuccess(
      [
        (
          "A",
          """
          \(Self.duplicate)
          public fun f() -> Int {
            let (x, y) = duplicate((2, 3))
            return x.0 + y.1
          }
          """
        ),
        (
          "Main",
          """
          import A
          fun g<T is Copyable>(x: sink T) -> {T, T} {
            sink let a = x
            return (a.copy(), a)
          }
          public fun main() {
            let (x, y) = g((2, 3))
            precondition((x.0 + y.1) == 5)
            precondition(f() == 5)
          }
          """
        ),
      ],
      optimization: o)
  }

  @Test("Inlined code can use tuple conformances from its module", arguments: optimizations)
  func tupleConformanceUsedAfterInlining(_ o: OptimizationLevel) async throws {
    try await expectSuccess(
      [
        (
          "A",
          """
          \(Self.duplicate)
          @inline(always)
          public fun f() -> Int {
            let (x, y) = duplicate((2, 3))
            return x.0 + y.1
          }
          """
        ),
        (
          "Main",
          """
          import A
          public fun main() { precondition(f() == 5) }
          """
        ),
      ],
      optimization: o)
  }

  @Test("Type witness constructors are defined where they are used", arguments: optimizations)
  func typeWitnessConstructorOfImportedType(_ o: OptimizationLevel) async throws {
    try await expectSuccess(
      [
        (
          "A",
          """
          struct Hidden<T> {
            var x: T
            var y: T
          }
          public struct Pair<T> {
            public var x: T
            public var y: T
          }
          public struct Outer<T> {
            var x: Hidden<T>
            var y: T
          }
          """
        ),
        (
          "Main",
          """
          import A
          @inline(never)
          fun size_of_pair<T>(x: Metatype<T>) -> Int { Metatype<Pair<T>>.size() }
          @inline(never)
          fun size_of_outer<T>(x: Metatype<T>) -> Int { Metatype<Outer<T>>.size() }
          public fun main() {
            precondition(size_of_pair(Int32) == 8)
            precondition(size_of_outer(Int32) == 12)
          }
          """
        ),
      ],
      optimization: o)
  }

  /// Compiles each element of `modules` separately, links them into an executable, and expects its
  /// execution to succeed.
  ///
  /// Each module depends on those that precede it. The last one defines the program's entry point.
  private func expectSuccess(
    _ modules: [ModuleSource], optimization: OptimizationLevel
  ) async throws {
    var driver = try Driver(targetSpecification: .host(), optimization: optimization)
    let standardLibrary = try await driver.cachedStandardLibraryArtifacts()
    try await driver.installCachedStandardLibrary()

    try await FileManager.default.withUniqueTemporaryDirectory { (root) in
      var objects = [standardLibrary.library, standardLibrary.shims]
      var dependencies: [FrontEnd.Module.Name] = []

      for (name, source) in modules {
        let sources = root.appending(component: name)
        try FileManager.default.createDirectory(at: sources, withIntermediateDirectories: true)
        try source.write(
          to: sources.appending(component: "\(name).hylo"), atomically: true, encoding: .utf8)

        let m = driver.program.demandModule(name)
        for d in dependencies { driver.program[m].addDependency(d) }
        try await driver.load(name, withSourcesAt: sources)
        try driver.compileToLLVM(m)
        try objects.append(contentsOf: driver.generateObjects(modules: [m], inDirectory: root))
        dependencies.append(name)
      }

      let executable = root.appending(component: "main" + Host.binaryExecutableSuffix)
      try await driver.linkExecutable(from: objects, writingTo: executable)
      let r = try await executeSubprocess(.path(.init(executable.path)))
      #expect(r.terminationStatus.isSuccess, "\(r.standardError)")
    }
  }

}
