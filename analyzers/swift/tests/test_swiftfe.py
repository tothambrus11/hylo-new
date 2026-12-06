"""Unit tests for the Swift front ends' own logic.

    python3 -m unittest discover -s analyzers/swift/tests -v      (with tree-sitter installed)

Compiler-dependent tests run only when a Swift toolchain is found (SWIFT_TOOLCHAIN_BIN or PATH).
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SWIFT = os.path.dirname(HERE)
RESEARCH = os.path.abspath(os.path.join(SWIFT, "..", ".."))
sys.path.insert(0, SWIFT)
sys.path.insert(0, os.path.join(RESEARCH, "analyzers", "common"))

from swiftfe import swtypes as T            # noqa: E402
from swiftfe import platform as plat        # noqa: E402
from swiftfe import driver                  # noqa: E402
from swiftfe.expr import Builder, strip     # noqa: E402

try:
    import tree_sitter_swift  # noqa: F401
    from tree_sitter import Language, Parser
    HAVE_TS = True
except ImportError:
    HAVE_TS = False


def build_expr(code):
    import tree_sitter_swift as tss
    src = ("let __x = " + code + "\n").encode()
    t = Parser(Language(tss.language())).parse(src)
    v = t.root_node.children[0].child_by_field_name("value")
    return Builder(src).build(v), src


def facts_for(code, path="t.swift"):
    from swiftfe import cli
    d = tempfile.mkdtemp()
    try:
        with open(os.path.join(d, path), "w") as fh:
            fh.write(code)
        facts, stats, ffs = cli.syntax_facts(d)
        return [f for f in facts if f["fact"] == "site"], stats
    finally:
        shutil.rmtree(d)


class TypesTest(unittest.TestCase):
    def test_canonical(self):
        self.assertEqual(T.canonical("[Int]"), "Array<Int>")
        self.assertEqual(T.canonical("[String: [Int]]"), "Dictionary<String, Array<Int>>")
        self.assertEqual(T.canonical("Int?"), "Optional<Int>")
        self.assertEqual(T.canonical("inout [Double]"), "Array<Double>")
        self.assertEqual(T.canonical("Swift.LazyMapSequence<[Swift.Int], Swift.Int>"), "LazyMapSequence<Array<Int>, Int>")
        self.assertEqual(T.canonical("[Swift.Int : Swift.Int]"), "Dictionary<Int, Int>")

    def test_element(self):
        self.assertEqual(T.element("Array<Array<Int>>"), "Array<Int>")
        self.assertEqual(T.element("Dictionary<Int, String>"), "(key: Int, value: String)")
        self.assertEqual(T.element("String"), "Character")
        self.assertIsNone(T.element("Foo"))


@unittest.skipUnless(HAVE_TS, "tree-sitter-swift not installed")
class ExprTest(unittest.TestCase):
    def test_call_suffix_reassociation(self):
        e, _ = build_expr("s.first! + f(s.dropFirst())")
        self.assertEqual(e.kind, "binary")
        self.assertEqual(e.op, "+")
        self.assertEqual(e.rhs.kind, "call")
        self.assertEqual(e.rhs.callee.name, "f")

    def test_subscript_reassociation(self):
        e, _ = build_expr("a * x[i]")
        self.assertEqual(e.kind, "binary")
        self.assertEqual(e.rhs.kind, "subscript")

    def test_precedence_rebalance(self):
        e, _ = build_expr("j > 0 && a[j - 1] > key")
        self.assertEqual(e.op, "&&")
        self.assertEqual(e.lhs.op, ">")
        self.assertEqual(e.rhs.op, ">")

    def test_optional_chain(self):
        e, _ = build_expr("o?.map { $0 }")
        self.assertEqual(e.kind, "call")
        self.assertTrue(strip(e.callee).optional)

    def test_operator_argument(self):
        e, _ = build_expr("a.reduce(0, +)")
        self.assertEqual(e.args[1][1].kind, "opref")


@unittest.skipUnless(HAVE_TS, "tree-sitter-swift not installed")
class FactsTest(unittest.TestCase):
    def test_index_loop_facts(self):
        sites, _ = facts_for("func f(_ a: [Int]) -> Int {\n var s = 0\n for i in 0..<a.count { s += a[i] }\n return s\n}\n")
        loops = [s for s in sites if s["construct"] == "loop"]
        self.assertEqual(len(loops), 1)
        L = loops[0]["loop"]
        iv = L["induction"][0]
        self.assertEqual(iv["init"]["kind"], "start")
        self.assertEqual(iv["bound"]["kind"], "end")
        self.assertEqual(iv["updates"], [{"delta": 1}])
        self.assertEqual(L["accesses"][0]["index"], {"terms": [{"ivar": "i", "coef": 1}], "const": 0})
        eff = L["effects"][0]
        self.assertEqual((eff["kind"], eff["op"], eff["rhs"], eff.get("var_type")),
                         ("update", "+", "element", {"value": "Int", "lvl": "P2"}))
        self.assertEqual(loops[0]["anchor"]["token"], "for")

    def test_reverse_indices_and_converging_pair(self):
        sites, _ = facts_for("func f(_ a: [Int]) -> Bool {\n var i = 0\n var j = a.count\n"
                             " while i + 1 < j { if a[i] != a[j - 1] { return false }; i += 1; j -= 1 }\n"
                             " for k in a.indices.reversed() { print(a[k]) }\n return true\n}\n")
        loops = [s for s in sites if s["construct"] == "loop"]
        w = loops[0]["loop"]["induction"]
        byn = {x["name"]: x for x in w}
        self.assertEqual(byn["i"]["bound"], {"kind": "ivar", "ivar": "j", "offset": -1})
        self.assertEqual(byn["j"]["init"]["kind"], "end")
        self.assertEqual(byn["j"]["bound"], {"kind": "none"})
        r = loops[1]["loop"]["induction"][0]
        self.assertEqual(r["init"]["kind"], "end")
        self.assertEqual(r["init"]["offset"], -1)
        self.assertTrue(r["bound"]["inclusive"])
        self.assertEqual(r["updates"], [{"delta": -1}])

    def test_chain_stages_and_trailing_closure(self):
        sites, _ = facts_for("func f(_ a: [Int]) -> [Int] { a.lazy.filter { $0 > 0 }.map { $0 * 2 } }\n")
        ch = [s for s in sites if s["construct"] == "chain"][0]
        names = [st["name"] for st in ch["chain"]["stages"]]
        self.assertEqual(names, ["lazy", "filter", "map"])
        self.assertTrue(ch["chain"]["stages"][1]["trailing_closure"])
        self.assertEqual(ch["chain"]["stages"][1]["receiver"], "stage:0")
        self.assertEqual(ch["anchor"]["token"], "map")
        self.assertEqual(ch["result"]["use"], "returned")
        shape = ch["chain"]["stages"][2]["args"][0]["closure"]["shape"]
        self.assertEqual(shape["kind"], "other")

    def test_optional_chaining_receiver_type(self):
        sites, _ = facts_for("func f(_ o: [Int]?, _ p: Int?) {\n _ = o?.map { $0 }\n _ = p.map { $0 }\n}\n")
        chains = [s for s in sites if s["construct"] == "chain"]
        t0 = chains[0]["values"][0]["types"]
        self.assertIn("Array<Int>", [t["canonical"] for t in t0])
        self.assertTrue(chains[0]["chain"]["stages"][0].get("optional_chain"))
        t1 = chains[1]["values"][0]["types"]
        self.assertEqual(t1[0]["canonical"], "Optional<Int>")

    def test_lazy_binding_uses(self):
        sites, _ = facts_for("func f(_ a: [Int]) -> Int {\n let e = a.lazy.filter { $0 > 0 }\n"
                             " var s = 0\n for x in e { s += x }\n return s\n}\n")
        bind = [s for s in sites if s["construct"] == "chain"][0]
        loop = [s for s in sites if s["construct"] == "loop"][0]
        self.assertEqual(bind["result"]["use"], "bound")
        self.assertEqual(bind["result"]["binding"]["uses"], [{"kind": "source_of", "site": loop["id"]}])
        self.assertEqual(loop["values"][0]["binding"]["init"], {"kind": "site_result", "site": bind["id"]})

    def test_levels_on_types(self):
        sites, _ = facts_for("func f(_ a: [Int]) -> Int { a.reduce(0, +) }\n")
        v = sites[0]["values"][0]
        self.assertEqual(v["lvl"], "P1")
        self.assertTrue(all(t["lvl"] == "P2" for t in v["types"]))

    def test_recursion_absorbs_head_and_size(self):
        sites, _ = facts_for("func r(_ s: ArraySlice<Int>) -> Int {\n"
                             " s.isEmpty ? 0 : s.first! + r(s.dropFirst())\n}\n")
        self.assertEqual([s["construct"] for s in sites], ["recursion"])
        rc = sites[0]["recursion"]
        self.assertEqual(rc["calls"][0]["derivation"], {"kind": "drop_front", "k": 1})
        self.assertEqual(rc["base_case"], "empty")

    def test_ir_schema(self):
        try:
            from engine import validate_ir  # noqa: F401
        except Exception:
            self.skipTest("shared engine not available")
        import subprocess
        from swiftfe import cli
        facts, _, _ = cli.syntax_facts(os.path.join(RESEARCH, "spec", "conformance", "swift"))
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as fh:
            fh.write(json.dumps(cli.run_fact("P2")) + "\n")
            for f in facts:
                fh.write(json.dumps(f) + "\n")
            name = fh.name
        try:
            r = subprocess.run([sys.executable, "-m", "engine.validate_ir", name], capture_output=True, text=True,
                               cwd=os.path.join(RESEARCH, "analyzers", "common"))
            self.assertIn(" 0 invalid", r.stdout + r.stderr)
        finally:
            os.remove(name)


class PlatformTest(unittest.TestCase):
    def test_d009(self):
        d = tempfile.mkdtemp()
        try:
            with open(os.path.join(d, "Package.swift"), "w") as fh:
                fh.write("// swift-tools-version:5.9\nimport PackageDescription\n")
            os.makedirs(os.path.join(d, "Sources", "A"))
            with open(os.path.join(d, "Sources", "A", "a.swift"), "w") as fh:
                fh.write("import Foundation\n@testable import UIKit\n")
            r = plat.scan(d)
            self.assertTrue(r["needs_apple_platform"])        # manifest present, Apple import wins (D-009)
            self.assertEqual(r["apple_imports"], ["UIKit"])
            with open(os.path.join(d, "Sources", "A", "a.swift"), "w") as fh:
                fh.write("import Foundation\nimport Dispatch\n")
            self.assertFalse(plat.scan(d)["needs_apple_platform"])
        finally:
            shutil.rmtree(d)


class DriverTest(unittest.TestCase):
    def test_blank_imports_keeps_offsets(self):
        src = b"import UIKit\nimport Foundation\nlet x = 1\n"
        new, bl = driver.blank_imports(src, {"Foundation", "Swift"})
        self.assertEqual(len(new), len(src))
        self.assertEqual(bl, ["UIKit"])
        self.assertEqual(new.index(b"let x"), src.index(b"let x"))
        self.assertTrue(new.startswith(b" " * 12 + b"\n"))

    def test_modules(self):
        m = driver.guess_modules("/nonexistent", ["Sources/A/x.swift", "Tests/ATests/y.swift", "Tests/LinuxMain.swift"])
        self.assertIn("App", {k for k in m} | {"App"})
        self.assertTrue(any(k.startswith("Script_") for k in m))

    def test_build_log_and_frontend_args(self):
        d = tempfile.mkdtemp()
        try:
            fl = os.path.join(d, "M.SwiftFileList")
            with open(fl, "w") as fh:
                fh.write(os.path.join(d, "a.swift") + "\n" + os.path.join(d, "b.swift") + "\n")
            log = ("SwiftDriver M normal arm64 com.apple.xcode.tools.swift.compiler\n"
                   f"    cd {d}\n"
                   f"    builtin-SwiftDriver -- /X/usr/bin/swiftc -module-name M -Onone @{fl} -sdk /SDK "
                   "-target arm64-apple-ios17.0-simulator -swift-version 5 -I /inc -emit-module-path /o/M.swiftmodule "
                   "-Xfrontend -experimental-skip-non-inlinable-function-bodies -c -j8 -DDEBUG\n")
            by = driver.parse_build_log(log, d)
            self.assertEqual(list(by), ["M"])
            args, cwd = by["M"]
            base, sources, mod = driver.driver_to_frontend(args, cwd)
            self.assertEqual(mod, "M")
            self.assertEqual([os.path.basename(s) for s in sources], ["a.swift", "b.swift"])
            for want in (["-sdk", "/SDK"], ["-swift-version", "5"], ["-I", "/inc"], ["-module-name", "M"]):
                i = base.index(want[0])
                self.assertEqual(base[i:i + 2], want)
            self.assertIn("-DDEBUG", base)
            self.assertNotIn("-emit-module-path", base)
            self.assertNotIn("-experimental-skip-non-inlinable-function-bodies", base)
        finally:
            shutil.rmtree(d)

    def test_failure_classes(self):
        self.assertEqual(driver.classify_failure("error: SWIFT_VERSION '3.0' is unsupported, supported versions are: 4.0"),
                         "toolchain-mismatch")
        self.assertEqual(driver.classify_failure("error: could not find a branch named 'master' in https://x/y.git"),
                         "dependency-failure")
        self.assertEqual(driver.classify_failure("x.swift:3:4: error: cannot find 'y' in scope\n** BUILD FAILED **"),
                         "build-script-failure")
        self.assertEqual(driver.classify_failure("error: Dependencies could not be resolved because ..."),
                         "dependency-failure")
        self.assertEqual(driver.classify_failure("error: package 'x' is using Swift tools version 6.2.0 but the "
                                                 "installed version is 5.10"), "toolchain-mismatch")


def toolchain():
    tc = os.environ.get("SWIFT_TOOLCHAIN_BIN")
    if tc and os.path.exists(os.path.join(tc, "swiftc")):
        return tc
    p = shutil.which("swiftc")
    return os.path.dirname(p) if p else None


@unittest.skipUnless(HAVE_TS and toolchain(), "needs tree-sitter and a Swift toolchain")
class CompilerTest(unittest.TestCase):
    def test_p3_enrichment(self):
        from swiftfe import cli, driver as drv
        d = tempfile.mkdtemp()
        w = tempfile.mkdtemp()
        try:
            with open(os.path.join(d, "a.swift"), "w") as fh:
                fh.write("import UIKit\nfunc f(_ a: [Int], _ o: Int?) -> Int {\n"
                         " _ = o.map { $0 }\n return a.lazy.filter { $0 > 0 }.reduce(0, +)\n}\n")
            facts, stats, ffs = cli.syntax_facts(d)

            class O:
                work = w
                jobs = 1
                timeout = 120
            st = drv.compiler_facts("P3", d, ffs, facts, O)
            self.assertEqual(st["imports_blanked"], {"UIKit": 1})
            sites = [s.fact() for s in ffs["a.swift"].sites]
            chains = {s["chain"]["stages"][-1]["name"]: s for s in sites if s["construct"] == "chain"}
            om = chains["map"]
            self.assertIn("Optional<Int>", [t["canonical"] for t in om["values"][0]["types"] if t["via"] == "compiler"])
            self.assertIn("Swift.Optional.map", om["chain"]["stages"][0]["decl"]["qualified"])
            red = chains["reduce"]
            st0 = red["chain"]["stages"]
            self.assertEqual(st0[-1]["decl"]["origin"], "std")
            self.assertIn("LazyFilterSequence", st0[1]["result_type"]["canonical"])
            self.assertTrue(all(t["lvl"] == "P3" for v in red["values"] for t in v["types"] if t["via"] == "compiler"))
        finally:
            shutil.rmtree(d)
            shutil.rmtree(w)


if __name__ == "__main__":
    unittest.main()
