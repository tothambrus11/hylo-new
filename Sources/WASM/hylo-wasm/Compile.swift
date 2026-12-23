import Archivist
import BackEnd
import FoundationShim
import FrontEnd
import SwiftyLLVM
import WASMLinker

/// Compiles the module described by the `Request` in "/tmp/request.json" and writes a `Response` to
/// "/tmp/response.json". Returns `false` if linking failed, for reasons written to standard error.
///
/// The host provides both directories, and "/lib" with the files that programs are linked with.
@_expose(wasm, "compile")
@_cdecl("hylo_wasm_compile")
public func compile() -> Bool {
  do {
    let d = try Data(contentsOf: URL(fileURLWithPath: "/tmp/request.json"))
    var response = Response()
    let linked = try compile(JSONDecoder().decode(Request.self, from: d), into: &response)
    try JSONEncoder().encode(response).write(to: URL(fileURLWithPath: "/tmp/response.json"))
    return linked
  } catch {
    fatalError("\(error)")
  }
}

/// The directory to which the paths of source files are relative.
private let root = URL(fileURLWithPath: "/")

/// A program containing only the standard library, which is slow to load.
private let standardLibrary: Program = {
  do {
    var p = Program()
    var a = ReadableArchive(try Data(contentsOf: URL(fileURLWithPath: "/lib/Hylo.hylomodule")))
    try p.load(module: FrontEnd.Module.standardLibraryName, from: &a)
    return p
  } catch {
    fatalError("cannot load the standard library: \(error)")
  }
}()

/// What to compile.
private struct Request: Decodable {

  /// A phase after which compilation can stop.
  enum Phase: String, Decodable { case parsing, scoping, typing }

  /// Something the compiler can produce.
  enum Artifact: String, Decodable {

    /// Hylo IR, before and after mandatory passes.
    case rawIR = "raw-ir", ir

    /// LLVM IR and WebAssembly text.
    case llvm, assembly

    /// "/tmp/main.wasm", a WASI command.
    case executable

    /// "/tmp/<module>.hylomodule" and "/tmp/<module>.o", with which other modules can be compiled.
    case library

  }

  /// The name of the module.
  let module: String

  /// The contents of the module's source files, keyed by path.
  let files: [String: String]

  /// The artifacts to produce.
  let emit: Set<Artifact>

  /// LLVM's optimization level, from 0 to 3.
  let optimization: Int

  /// `true` iff the module depends on the standard library.
  let standardLibrary: Bool

  /// The phase after which compilation stops, if it should stop before lowering.
  let stopAfter: Phase?

}

/// The result of a compilation.
private struct Response: Encodable {

  /// The issues found in the module.
  var diagnostics: [Issue] = []

  /// The textual artifacts that were requested.
  var artifacts: [String: String] = [:]

}

/// A diagnostic, with 1-based lines and UTF-16 columns.
private struct Issue: Encodable {

  let level, message, file: String
  let line, column, endLine, endColumn: Int

  /// The diagnostic and its notes as `hc` prints them.
  let rendered: String

  let notes: [Issue]

  /// Creates an instance describing `d`.
  init(_ d: Diagnostic) {
    level = "\(d.level)"
    message = d.message
    file = d.site.source.name.gnuPath(relativeTo: root)!
    let (s, e) = (d.site.start.lineAndUTF16Offset, d.site.end.lineAndUTF16Offset)
    (line, column, endLine, endColumn) = (s.line + 1, s.offset + 1, e.line + 1, e.offset + 1)
    var r = ""
    d.render(into: &r, showingPaths: .relative(to: root), style: .unstyled)
    rendered = r
    notes = d.notes.map(Issue.init)
  }

}

/// Compiles the module described by `request`, writing textual artifacts to `response`, and returns
/// `false` iff linking failed.
private func compile(_ request: Request, into response: inout Response) throws -> Bool {
  var p = request.standardLibrary ? standardLibrary : Program()
  let m = p.demandModule(.init(request.module))
  if request.standardLibrary { p[m].addDependency(FrontEnd.Module.standardLibraryName) }
  for (path, contents) in request.files.sorted(by: { $0.key < $1.key }) {
    let n = FileName.local(root.appendingPathComponent(path))
    p[m].addSource(SourceFile(name: n, contents: contents))
  }
  defer { response.diagnostics = p[m].diagnostics.sorted().map(Issue.init) }

  // Front end.
  if p[m].containsError || request.stopAfter == .parsing { return true }
  p.assignScopes(m)
  if p[m].containsError || request.stopAfter == .scoping { return true }
  p.assignTypes(m, loggingInferenceWhere: nil)
  if p[m].containsError || request.stopAfter == .typing { return true }
  p.lower(m)
  if p[m].containsError { return true }
  if request.emit.contains(.rawIR) { response.artifacts["raw-ir"] = p.show(p[m].ir) }
  p.applyTransformationPasses(m)
  if p[m].containsError { return true }
  if request.emit.contains(.ir) { response.artifacts["ir"] = p.show(p[m].ir) }

  // Back end.
  if request.emit.isDisjoint(with: [.llvm, .assembly, .executable, .library]) { return true }
  if request.emit.contains(.library) {
    try p.archive(module: m).write(into: URL(fileURLWithPath: "/tmp/\(request.module).hylomodule"))
  }

  let o: OptimizationLevel = [.none, .less, .default, .aggressive][request.optimization]
  let t = try TargetSpecification(target: Target("wasm32-unknown-wasip1"))
  var llvm = try p.compileToLLVM(m, target: TargetMachine(target: t, optimization: o))
  if p[m].containsError { return true }
  llvm.runDefaultModulePasses(optimization: o)

  if request.emit.contains(.llvm) { response.artifacts["llvm"] = llvm.llCode() }
  if request.emit.contains(.assembly) {
    response.artifacts["assembly"] = try llvm.compile(.assembly).utf8Decoded
  }
  if request.emit.isDisjoint(with: [.executable, .library]) { return true }

  let object = "/tmp/\(request.module).o"
  try llvm.write(.objectFile, to: object)
  if !request.emit.contains(.executable) { return true }

  // With the stack at the start of memory, a program that overflows it traps.
  return hylo_wasm_link(
    """
    wasm-ld -o /tmp/main.wasm --stack-first -z stack-size=1048576 \
    \(object) \(request.standardLibrary ? "/lib/Hylo.o" : "") \
    /lib/crt1-command.o /lib/shims.o /lib/libc.a /lib/libclang_rt.builtins-wasm32.a
    """)
}
