"""Regression tests for the repair round (D-023): one test per front-end defect of
pilot/analysis/error-analysis/swift.md, each built from the real pilot case (the code lines are
copied from the pilot checkout named in the test, with the minimum of surrounding declarations
needed to make the snippet self-contained), plus the IR 2 facts and the robustness rules.

    python3 -m unittest discover -s analyzers/swift/tests -v
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SWIFT = os.path.dirname(HERE)
RESEARCH = os.path.abspath(os.path.join(SWIFT, "..", ".."))
sys.path.insert(0, SWIFT)
sys.path.insert(0, os.path.join(RESEARCH, "analyzers", "common"))

try:
    import tree_sitter_swift  # noqa: F401
    HAVE_TS = True
except ImportError:
    HAVE_TS = False


def run_files(files, **kw):
    from swiftfe import cli
    d = tempfile.mkdtemp()
    try:
        for path, code in files.items():
            full = os.path.join(d, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w" if isinstance(code, str) else "wb") as fh:
                fh.write(code)
        facts, stats, ffs = cli.syntax_facts(d, **kw)
        return facts, stats
    finally:
        shutil.rmtree(d)


def sites(code, path="t.swift"):
    facts, _ = run_files({path: code})
    return [f for f in facts if f["fact"] == "site"]


def at(ss, line, token=None):
    out = [s for s in ss if s["anchor"]["line"] == line and (token is None or s["anchor"]["token"] == token)]
    return out


def value(site, expr):
    for v in site.get("values", []):
        if v["expr"] == expr:
            return v
    return None


def canon(v):
    return [t.get("canonical") for t in (v or {}).get("types", [])]


@unittest.skipUnless(HAVE_TS, "tree-sitter-swift not installed")
class FrontEndDefects(unittest.TestCase):
    def test_literal_subscript(self):
        # FE-literal-subscript, layoutbox/pinlayout Sources/PinLayout+Between.swift:55 (`coordinates[0].x`)
        ss = sites("func between(_ coordinates: [CGPoint]) -> CGFloat {\n"
                   "    return coordinates[0].x\n}\n")
        s = at(ss, 2, "[")[0]
        self.assertEqual(s["chain"]["stages"][0]["args"][0],
                         {"kind": "index", "index": {"terms": [], "const": 0, "k": "literal"}})

    def test_literal_subscript_end_relative_and_named_constant(self):
        # R-ACCESS index kinds: `a[a.count - 1]` is literal from the end; a `let` global is a constant
        ss = sites("let center = 2\nfunc f(_ a: [Int]) -> Int { a[a.count - 1] + a[center] }\n")
        idx = [s["chain"]["stages"][-1]["args"][0]["index"] for s in ss if s["anchor"]["token"] == "["]
        self.assertIn({"terms": [], "const": -1, "base": "end", "k": "literal"}, idx)
        self.assertTrue(any(i.get("k") == "constant" and i.get("names") == ["center"] for i in idx))

    def test_interpolation(self):
        # FE-interpolation-missing, jimismith/swiftelasticsearch Generated/msearch.swift:58
        ss = sites('func msearch(index: [String], type: [String]) -> String {\n'
                   '    let url = "/\\(index.joined(separator: ","))/\\(type.joined(separator: ","))/_msearch"\n'
                   '    return url\n}\n')
        self.assertEqual(len(at(ss, 2, "joined")), 2)

    def test_call_in_loop_body_condition(self):
        # FE-call-in-loop-condition-missing, tumingke0/layoutkeeper Sources/MacAdapters/SystemVolume.swift:47
        ss = sites("func names(_ ids: [UInt32]) -> [String] {\n    var out: [String] = []\n"
                   "    for id in ids where id != 0 {\n        let n = name(id)\n"
                   "        if !out.contains(n) { out.append(n) }\n    }\n    return out.sorted()\n}\n")
        self.assertEqual(len(at(ss, 5, "contains")), 1)

    def test_loop_in_closure(self):
        # FE-loop-in-closure-missing, kasei/kineo Sources/Kineo/SPARQL/IDQueryPlan.swift:1063 (the function
        # failed on `if let current = current`, whose initialiser names the variable itself)
        ss = sites("func evaluate(_ branches: [AnyIterator<Int>]) -> AnyIterator<Int> {\n"
                   "    var branches = branches\n    var current = branches.popLast()\n"
                   "    return AnyIterator {\n        while true {\n            if let current = current {\n"
                   "                if let element = current.next() {\n                    return element\n"
                   "                }\n            }\n            guard !branches.isEmpty else { return nil }\n"
                   "            current = branches.popLast()\n        }\n    }\n}\n")
        self.assertEqual(len(at(ss, 5, "while")), 1)

    def test_dictionary_constructor_type(self):
        # FE-p2-dict-constructor-type, nerdishbynature/requestkit Sources/RequestKit/Router.swift:418
        ss = sites("let RequestKitErrorKey = \"k\"\nfunc f(_ json: Any) {\n"
                   "    var userInfo = [String: Any]()\n    userInfo[RequestKitErrorKey] = json as Any?\n}\n")
        s = at(ss, 4, "[")[0]
        self.assertEqual(canon(value(s, "userInfo")), ["Dictionary<String, Any>"])
        ix = s["chain"]["stages"][0]["args"][0]["index"]
        self.assertIn("value", ix)    # the key's type (String) is reported with the index

    def test_dictionary_literal_type_and_literal_key(self):
        # FE-p2-dict-literal-type, jimismith/swiftelasticsearch Requests/Generated/Query.swift:422
        ss = sites("func f(_ tieBreaker: Double) -> [String: Any] {\n    var dict = [\"multi_match\": [:]]\n"
                   "    dict[\"multi_match\"]?[\"tie_breaker\"] = tieBreaker\n    return dict\n}\n")
        ks = [s for s in ss if s["anchor"]["line"] == 3 and s["anchor"]["token"] == "["]
        self.assertTrue(ks)
        self.assertTrue(any(canon(value(s, "dict")) and canon(value(s, "dict"))[0].startswith("Dictionary<String")
                            for s in ks))
        self.assertTrue(all(st["args"][0]["index"] == {"key": "string"}
                            for s in ks for st in s["chain"]["stages"] if st["syntax"] == "subscript"))

    def test_static_member(self):
        # FE-static-member, shagedorn/staterestorationdemo StateRestorationDemo/SecondViewController.swift:37,55
        ss = sites("class SecondViewController {\n    private static let cities = [\"Dresden\", \"Cologne\"]\n"
                   "    func f(_ selectedIndex: Int) -> String? {\n        let a = Self.cities.first\n"
                   "        return Self.cities[selectedIndex]\n    }\n}\n")
        for line in (4, 5):
            s = at(ss, line)[0]
            v = value(s, "Self.cities")
            self.assertEqual(canon(v), ["Array<String>"])
            self.assertEqual(v["binding"]["declared_in"], "same_file")

    def test_optional_binding_type(self):
        # FE-optional-binding-type, jimismith/swiftelasticsearch Requests/Generated/Query.swift:212
        ss = sites("struct QueryItem { func asJson() -> Int { 0 } }\nstruct Bool_ {\n"
                   "    public let must: [QueryItem]?\n    func json() -> [Int] {\n"
                   "        if let must = self.must {\n            return must.map { $0.asJson() }\n"
                   "        }\n        return []\n    }\n}\n")
        s = at(ss, 6, "map")[0]
        self.assertEqual(canon(value(s, "must")), ["Array<QueryItem>"])

    def test_cast_type(self):
        # FE-p2-cast-type, superhighfives/pika PikaTests/ExporterTests.swift:79
        ss = sites("func t(_ parsed: [String: Any]) throws {\n"
                   "    let colors = try XCTUnwrap(parsed[\"colors\"] as? [[String: String]])\n"
                   "    _ = colors.map { $0[\"foreground\"] }\n}\n")
        s = at(ss, 3, "map")[0]
        self.assertEqual(canon(value(s, "colors")), ["Array<Dictionary<String, String>>"])

    def test_constructor_init_type(self):
        # FE-p2-constructor-type, frazer-rbsn/log.swift Tests/LogTests/LogTests.swift:50
        ss = sites("func t(_ path: String, _ level: Int) {\n"
                   "    let logFileString = try! String.init(contentsOfFile: path, encoding: .utf8)\n"
                   "    _ = logFileString.contains(\": \\(level)\")\n}\n")
        s = at(ss, 3, "contains")[0]
        self.assertEqual(canon(value(s, "logFileString")), ["String"])

    def test_member_chain_type(self):
        # FE-p2-member-chain-type, kasei/kineo Sources/Kineo/Util/Log.swift:74
        ss = sites("struct Frame {\n    var counts: [String:Int]\n}\nstruct Log {\n    var stack: [Frame]\n"
                   "    public func count(for item: String) -> Int {\n"
                   "        return self.stack.last!.counts[item, default: 0]\n    }\n}\n")
        s = at(ss, 7, "[")[0]
        self.assertEqual(canon(value(s, "self.stack.last!.counts")), ["Dictionary<String, Int>"])

    def test_sequence_argument_member_and_literal(self):
        # FE-seq-arg-not-value, drmohundro/swxmlhash Source/LazyXMLParser.swift:124 and
        # writronic/macursor MaCursor/SwiftUI/Services/RoleMapper.swift:86
        ss = sites("struct Stack { var items: [String] = [] }\n"
                   "func f(_ elementStack: Stack, _ ops: [(key: String, value: Int)], _ key: String) -> Bool {\n"
                   "    var words = key.split(separator: \" \")\n"
                   "    if words.starts(with: [\"copy\", \"of\"]) { words.removeFirst(2) }\n"
                   "    return ops.map { $0.key }.starts(with: elementStack.items)\n}\n")
        for line in (4, 5):
            s = at(ss, line, "starts")[0]
            self.assertEqual(s["chain"]["stages"][-1]["args"][0]["kind"], "value")

    def test_receiver_operator_split(self):
        # FE-receiver-operator-not-split, dreymonde/time Tests/TimeTests/Spectre/Reporters.swift:221
        ss = sites("func f(_ position: [String], _ name: String) -> String {\n"
                   "    let message = (position + [name]).joined(separator: \" \")\n    return message\n}\n")
        s = at(ss, 2, "joined")[0]
        self.assertEqual([st["name"] for st in s["chain"]["stages"]], ["+", "joined"])

    def test_member_declared_in_other_file(self):
        # FE-no-binding-member, maustinstar/swiftui-drawer Sources/Drawer/Drawer+Computed.swift:19
        ss = sites("extension Drawer {\n    internal var activeBound: ClosedRange<CGFloat> {\n"
                   "        return heights.min()!...heights.max()!\n    }\n}\n")
        ids = set()
        for tok in ("min", "max"):
            s = at(ss, 3, tok)[0]
            b = value(s, "heights")["binding"]
            self.assertEqual(b["declared_in"], "other_file")
            ids.add(b["id"])
        self.assertEqual(len(ids), 1)

    def test_element_not_a_position(self):
        # FE-site-result-as-position, pujiaxin33/jxbottomsheetview JXBottomSheetView/ViewController.swift:50
        ss = sites("func add(_ dataSource: inout [String]) {\n"
                   "    let dishs = [\"a\", \"b\"]\n    let index = Int(arc4random()%UInt32(dishs.count))\n"
                   "    let dish = dishs[index]\n    dataSource.insert(dish, at: 0)\n}\n")
        s = at(ss, 5, "insert")[0]
        args = s["chain"]["stages"][0]["args"]
        self.assertNotEqual(args[0]["kind"], "position")
        self.assertEqual(args[1], {"kind": "index", "index": {"terms": [], "const": 0, "k": "literal"}, "label": "at"})

    def test_free_function_not_implicit_self(self):
        # FE-free-func-as-method, maustinstar/swiftui-drawer Sources/Drawer/Drawer+Modifiers.swift:35
        ss = sites("extension Drawer {\n    public func spring(_ spring: CGFloat) -> CGFloat {\n"
                   "        return max(spring, 0)\n    }\n}\n")
        s = at(ss, 3, "max")[0]
        self.assertEqual(s["chain"]["stages"][0]["syntax"], "call")
        self.assertNotIn("implicit_self", s["chain"]["stages"][0])

    def test_position_used_through_bound(self):
        # FE-result-use-member, vapor/http Sources/HTTPKit/Headers/HTTPHeaders+Basic.swift:27
        ss = sites("func basic(_ string: String) -> String? {\n"
                   "    guard let range = string.range(of: \"Basic \") else {\n        return nil\n    }\n"
                   "    return String(string[range.upperBound...])\n}\n")
        s = at(ss, 2, "range")[0]
        self.assertTrue(any(u["kind"] == "position_arg" for u in s["result"]["binding"]["uses"]))

    def test_exit_dependence_through_do_catch(self):
        # FE-exit-dependence, brightdigit/sublimation Demo/SublimationDemoApp/ContentView.swift:64
        ss = sites("func run(_ urls: AsyncStream<URL>) async {\n    for await baseURL in urls {\n"
                   "        var shouldCancel = false\n        let serverResponse: String\n        do {\n"
                   "            serverResponse = try await getServerResponse(from: baseURL)\n"
                   "            shouldCancel = true\n        } catch {\n"
                   "            serverResponse = error.localizedDescription\n        }\n"
                   "        print(serverResponse)\n        if shouldCancel {\n            break\n        }\n"
                   "    }\n}\n")
        s = at(ss, 2, "for")[0]
        brk = [x for x in s["loop"].get("exits", []) if x["kind"] == "break"]
        self.assertTrue(brk and "element" in brk[0].get("depends", []))

    def test_recursion_derivation_absorbed(self):
        # FE-recursion-derivation-not-absorbed, keithpitsui/paversparsec Parsec/Token/Tokens.swift:55
        ss = sites("func walk(_ ts: [Int], _ rs: [Int]) -> Int {\n    guard let t = ts.first else { return 0 }\n"
                   "    if t == rs.count { return walk(Array(ts.dropFirst()), rs) }\n    return 1\n}\n")
        self.assertFalse([s for s in at(ss, 3) if s["construct"] == "chain" and s["anchor"]["token"] == "Array"])
        self.assertTrue([s for s in ss if s["construct"] == "recursion"])

    def test_size_compared_with_zero(self):
        # R-CANON-14 / ir.md 16.6 `result.zero_test` (corpus I165)
        ss = sites("func f(_ a: [Int]) -> Bool {\n    a.count > 0\n}\n")
        self.assertTrue(at(ss, 2, "count")[0]["result"].get("zero_test"))

    def test_recursion_params_and_exits(self):
        # ir.md 16.6 recursion `params` and `exits` (corpus I169: lockstep comparison with a mismatch exit)
        ss = sites("func isPrefix(_ p: ArraySlice<Int>, _ s: ArraySlice<Int>) -> Bool {\n"
                   "    if p.isEmpty { return true }\n    if s.isEmpty || p.first != s.first { return false }\n"
                   "    return isPrefix(p.dropFirst(), s.dropFirst())\n}\n")
        r = [x for x in ss if x["construct"] == "recursion"][0]["recursion"]
        self.assertEqual(len(r["params"]), 2)
        self.assertEqual(r["exits"], [{"kind": "return", "depends": ["element"], "returns": "const",
                                       "conditional": True}])

    def test_tuple_type_with_closure_is_not_a_dictionary(self):
        # FE-type-canonical-tuple, marcosgriselli/easytransitions NavigationTransitionConfigurator.swift:65
        from swiftfe import swtypes as T
        self.assertEqual(T.canonical("[(block: () -> Void, delayOffset: Double)]"),
                         "Array<(block: () -> Void, delayOffset: Double)>")


@unittest.skipUnless(HAVE_TS, "tree-sitter-swift not installed")
class IR2Facts(unittest.TestCase):
    def test_function_facts(self):
        facts, _ = run_files({"a.swift": "struct S {\n    var x: Int { get { 1 } set { } }\n"
                                         "    func f(_ a: [Int]) -> [Int] {\n        func g() {}\n"
                                         "        return a.map { $0 + 1 }\n    }\n"
                                         "    subscript(i: Int) -> Int { i }\n}\n"})
        fns = {f["id"]: f for f in facts if f["fact"] == "function"}
        kinds = sorted((f["kind"], f["name"], f["outermost"]) for f in fns.values())
        self.assertIn(("method", "f", True), kinds)
        self.assertIn(("method", "g", False), kinds)
        self.assertIn(("closure", "<closure>", False), kinds)
        self.assertIn(("accessor", "x", True), kinds)
        self.assertIn(("accessor", "get", False), kinds)
        self.assertIn(("accessor", "subscript", True), kinds)
        f = fns["a.swift:S.f#3"]
        self.assertEqual((f["start"], f["end"]), ({"line": 3, "col": 5}, {"line": 6, "col": 5}))
        site = [s for s in facts if s["fact"] == "site" and s["anchor"]["token"] == "map"][0]
        self.assertIn(site["function"]["id"], fns)

    def test_file_facts(self):
        facts, _ = run_files({"a.swift": "// header\n\nimport Foundation\n/* a\n b */\nlet x = 1 // c\n"})
        f = [x for x in facts if x["fact"] == "file"][0]
        self.assertEqual(f["code_lines_rle"], [[3, 1], [6, 1]])
        self.assertEqual(f["head_comments"][0], "// header")
        self.assertEqual(f["line_count"], 6)

    def test_sequence_uses_and_status_facts(self):
        ss = sites("func f(_ a: Thing) -> Int {\n    for x in a { print(x) }\n    return a.count + a[0]\n}\n")
        s = at(ss, 3, "count")[0]
        v = value(s, "a")
        self.assertEqual({u["kind"] for u in v["sequence_uses"]}, {"foreach", "int_subscript"})
        self.assertEqual(v["searched"], ["declaration", "uses"])
        self.assertEqual(v["binding"]["declared_in"], "same_file")

    def test_same_file_callee_decl(self):
        # I147: a call of a function defined in the repository (R-EXCL-7a) - the declaration is visible at P1
        ss = sites("func contains(_ a: [Int], _ x: Int) -> Bool { a.contains(x) }\n"
                   "func g(_ a: [Int], _ x: Int) -> Bool { contains(a, x) }\n")
        s = at(ss, 2, "contains")[0]
        self.assertEqual(s["chain"]["stages"][0]["decl"]["origin"], "repo")

    def test_conditional_compilation(self):
        ss = sites("func f(_ a: [Int]) -> Int {\n    var s = 0\n    #if FAST\n    for x in a { s += x }\n"
                   "    #else\n    for x in a { s += x }\n    #endif\n    return s\n}\n")
        loops = [s for s in ss if s["construct"] == "loop"]
        self.assertEqual(len(loops), 2)
        self.assertTrue(all(s["context"]["conditional"] for s in loops))


@unittest.skipUnless(HAVE_TS, "tree-sitter-swift not installed")
class Robustness(unittest.TestCase):
    def test_parse_recovery(self):
        # tree-sitter-swift 0.7.4 swallows the rest of the file after `for n in 0... { }` (corpus I144);
        # the declarations after it are re-parsed alone
        code = ("func a(_ log: inout [Int]) -> Never {\n    for n in 0... { log.append(n) }\n"
                "    fatalError(\"x\")\n}\n\nfunc sinkCall() {}\nfunc b(_ a: [Int]) -> Int {\n    a[0]\n}\n")
        ss = sites(code)
        self.assertTrue(at(ss, 8, "["))

    def test_size_cap_and_generated(self):
        big = "let a = 1\n" * 120000
        gen = "// Code generated by protoc. DO NOT EDIT.\nfunc f(_ a: [Int]) -> Int { a.count }\n"
        facts, st = run_files({"big.swift": big, "g.swift": gen, "ok.swift": "func h(_ a: [Int]) -> Int { a[0] }\n"})
        ff = {f["path"]: f for f in facts if f["fact"] == "file"}
        self.assertEqual(ff["big.swift"]["reason"], "size_cap")
        self.assertEqual(ff["g.swift"]["reason"], "generated_excluded")
        self.assertTrue(ff["ok.swift"]["analysed"])
        self.assertEqual((st["files_size_cap"], st["files_generated"], st["files_analysed"]), (1, 1, 1))

    def test_unit_time_limit(self):
        files = {f"f{i}.swift": "func h(_ a: [Int]) -> Int { a[0] }\n" * 400 for i in range(40)}
        facts, st = run_files(files, time_limit=0.05)
        self.assertTrue(st["timed_out"])
        reasons = [f.get("reason") for f in facts if f["fact"] == "file"]
        self.assertIn("time_limit", reasons)
        self.assertEqual(len([f for f in facts if f["fact"] == "file"]), 40)

    def test_unparsable_file_does_not_crash(self):
        facts, st = run_files({"bad.swift": b"\xff\xfe func (((( {{{ ]]] \x00\x01 let = = =\n"})
        self.assertEqual(len([f for f in facts if f["fact"] == "file"]), 1)


class PlatformRule(unittest.TestCase):
    def test_guarded_imports(self):
        from swiftfe import platform as P
        d = tempfile.mkdtemp()
        try:
            with open(os.path.join(d, "Package.swift"), "w") as fh:
                fh.write("// swift-tools-version:5.9\n")
            with open(os.path.join(d, "a.swift"), "w") as fh:
                fh.write("#if canImport(UIKit)\nimport UIKit\n#else\nimport AppKit\n#endif\n"
                         "#if os(iOS)\nimport SwiftUI\n#endif\nimport Foundation\n")
            r = P.scan(d)
            self.assertFalse(r["needs_apple_platform"])
            self.assertEqual(r["guarded_apple_imports"], ["AppKit", "SwiftUI", "UIKit"])
            with open(os.path.join(d, "b.swift"), "w") as fh:
                fh.write("#if DEBUG\nimport Combine\n#endif\n")
            self.assertTrue(P.scan(d)["needs_apple_platform"])
        finally:
            shutil.rmtree(d)


def _toolchain():
    b = os.environ.get("SWIFT_TOOLCHAIN_BIN")
    if b and os.path.exists(os.path.join(b, "swiftc")):
        return b
    p = shutil.which("swiftc")
    return os.path.dirname(p) if p else None


@unittest.skipUnless(HAVE_TS and _toolchain(), "needs tree-sitter-swift and a Swift toolchain")
class SemanticCoverage(unittest.TestCase):
    def test_p3_records_typechecked_files(self):
        # FE-f-dump-coverage: run.json and the file facts say which files the level type-checked
        d = tempfile.mkdtemp()
        out = tempfile.mkdtemp()
        try:
            with open(os.path.join(d, "a.swift"), "w") as fh:
                fh.write("public func f(_ a: [Int]) -> Int { a.reduce(0, +) }\n")
            env = dict(os.environ)
            env["PYTHONPATH"] = SWIFT + os.pathsep + os.path.join(RESEARCH, "analyzers", "common")
            env["PATH"] = _toolchain() + os.pathsep + env.get("PATH", "")
            facts = os.path.join(out, "facts.jsonl")
            stats = os.path.join(out, "stats.json")
            subprocess.run([sys.executable, "-m", "swiftfe", "facts", "--level", "P3", "--repo", d, "--out", facts,
                            "--stats", stats, "--work", os.path.join(out, "w")], env=env, check=True,
                           capture_output=True, timeout=600)
            with open(stats) as fh:
                st = json.load(fh)
            self.assertEqual(st["files_typechecked"], 1)
            self.assertEqual(st["typed_share"], 1.0)
            with open(facts) as fh:
                ff = [json.loads(l) for l in fh]
            f = [x for x in ff if x["fact"] == "file"][0]
            self.assertEqual(f["x_typechecked"], {"value": True, "lvl": "P3"})
            self.assertTrue([x for x in ff if x["fact"] == "function"])
        finally:
            shutil.rmtree(d)
            shutil.rmtree(out)


@unittest.skipUnless(HAVE_TS and _toolchain(), "needs tree-sitter-swift and a Swift toolchain")
class SemanticImplicitSelf(unittest.TestCase):
    def test_implicit_self_member_type(self):
        # FE-no-binding-member at P3/F, maustinstar/swiftui-drawer Sources/Drawer/Drawer+Computed.swift:19: the
        # compiler type of `heights` was the enclosing type (the implicit `self` reference at the same offset)
        d = tempfile.mkdtemp()
        out = tempfile.mkdtemp()
        try:
            with open(os.path.join(d, "a.swift"), "w") as fh:
                fh.write("public struct Drawer<A> {\n    var heights: [Double] = [1, 2]\n}\n")
            with open(os.path.join(d, "b.swift"), "w") as fh:
                fh.write("extension Drawer {\n    var activeBound: ClosedRange<Double> {\n"
                         "        return heights.min()!...heights.max()!\n    }\n}\n")
            env = dict(os.environ)
            env["PYTHONPATH"] = SWIFT + os.pathsep + os.path.join(RESEARCH, "analyzers", "common")
            env["PATH"] = _toolchain() + os.pathsep + env.get("PATH", "")
            facts = os.path.join(out, "facts.jsonl")
            subprocess.run([sys.executable, "-m", "swiftfe", "facts", "--level", "P3", "--repo", d, "--out", facts,
                            "--work", os.path.join(out, "w")], env=env, check=True, capture_output=True, timeout=600)
            with open(facts) as fh:
                ff = [json.loads(l) for l in fh]
            s = [x for x in ff if x["fact"] == "site" and x["anchor"]["token"] == "min"][0]
            v = value(s, "heights")
            self.assertEqual([t["canonical"] for t in v["types"] if t.get("via") == "compiler"], ["Array<Double>"])
            self.assertEqual(v["binding"]["declared_in"], "other_file")
        finally:
            shutil.rmtree(d)
            shutil.rmtree(out)


if __name__ == "__main__":
    unittest.main()
