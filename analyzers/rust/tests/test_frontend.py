"""Unit tests for the Rust front end's own logic (not the engine's).

Run (one command, from anywhere):
    /home/user/research-work/analyzers-rust/venv/bin/python -m unittest discover -s analyzers/rust/tests -v
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from frontend import build, rtypes  # noqa: E402
from frontend.oracle import Oracle  # noqa: E402
from frontend.ts import MacroArgs, macro_rule_bodies, parse, text  # noqa: E402
from frontend.walker import FileWalker  # noqa: E402


def facts_for(src, level="P2", oracle_lines=None, path="lib.rs"):
    d = tempfile.mkdtemp()
    try:
        with open(os.path.join(d, path), "w") as f:
            f.write(src)
        oracle = None
        if oracle_lines is not None:
            od = os.path.join(d, "_oracle")
            os.makedirs(od)
            with open(os.path.join(od, "x.jsonl"), "w") as f:
                for o in oracle_lines:
                    f.write(json.dumps(o) + "\n")
            oracle = Oracle(d, od, level)
        fw = FileWalker(d, path, level, oracle=oracle, stats={})
        fw.run()
        return [x for x in fw.finish() if x.get("fact") == "site"]
    finally:
        shutil.rmtree(d)


def by_line(facts, line, construct=None):
    return [f for f in facts if f["anchor"]["line"] == line and (construct is None or f["construct"] == construct)]


def all_lvls(o, out=None):
    out = set() if out is None else out
    if isinstance(o, dict):
        if "lvl" in o:
            out.add(o["lvl"])
        for v in o.values():
            all_lvls(v, out)
    elif isinstance(o, list):
        for v in o:
            all_lvls(v, out)
    return out


class TypeSpellings(unittest.TestCase):
    def test_strip_refs_keeps_slices_and_str(self):
        self.assertEqual(rtypes.strip_refs("&Vec<i32>"), "Vec<i32>")
        self.assertEqual(rtypes.strip_refs("&mut std::vec::Vec<i32>"), "Vec<i32>")
        self.assertEqual(rtypes.strip_refs("&[i32]"), "&[i32]")
        self.assertEqual(rtypes.strip_refs("&mut [u8]"), "&mut [u8]")
        self.assertEqual(rtypes.strip_refs("&'a str"), "&str")
        self.assertEqual(rtypes.strip_refs("&[i32; 3]"), "[i32; 3]")

    def test_element_of(self):
        self.assertEqual(rtypes.element_of("Vec<Vec<i32>>"), "Vec<i32>")
        self.assertEqual(rtypes.element_of("HashMap<i32, String>"), "(i32, String)")
        self.assertEqual(rtypes.element_of("[f64; 4]"), "f64")
        self.assertEqual(rtypes.element_of("&[u8]"), "u8")
        self.assertIsNone(rtypes.element_of("Foo"))

    def test_literal_types(self):
        self.assertEqual(rtypes.literal_type("0"), "{integer}")
        self.assertEqual(rtypes.literal_type("0.0"), "{float}")
        self.assertEqual(rtypes.literal_type("1i64"), "i64")
        self.assertEqual(rtypes.literal_type("2.5f32"), "f32")
        self.assertEqual(rtypes.literal_type("0xff"), "{integer}")


class MacroReparse(unittest.TestCase):
    def test_argument_positions_are_preserved(self):
        src = b"fn f(v: &Vec<i32>) {\n    assert!(v.iter().all(|x| *x > 0));\n    let w = vec![0; v.len()];\n}\n"
        tree = parse(src)
        ma = MacroArgs(src, tree)
        self.assertEqual(len(ma.regions), 2)
        for start, (delim, exprs, name) in ma.regions.items():
            for e in exprs:
                self.assertEqual(text(e), src[e.start_byte:e.end_byte].decode())
        # the `all` token of the re-parsed argument sits where it is in the file
        delim, exprs, name = ma.regions[src.index(b"assert")]
        self.assertEqual(name, "assert")
        self.assertEqual(exprs[0].start_point, (1, 12))

    def test_macro_rules_body_metavariables(self):
        src = b"macro_rules! s {\n    ($v:expr) => {\n        for x in $v.iter() { let _ = x; }\n    };\n}\n"
        bodies = macro_rule_bodies(src, parse(src))
        self.assertEqual(len(bodies), 1)
        name, blk, metas, _ = bodies[0]
        self.assertEqual(name, "s")
        self.assertIn("v", metas)
        self.assertEqual(blk.start_point[0], 1)


class Loops(unittest.TestCase):
    def test_index_loop_normalised(self):
        fs = facts_for("fn f(a: &Vec<i32>) -> i32 {\n    let mut s = 0;\n    for i in 0..a.len() {\n        s += a[i];\n"
                       "    }\n    s\n}\n")
        lp = by_line(fs, 3, "loop")[0]["loop"]
        iv = lp["induction"][0]
        self.assertEqual(iv["init"]["kind"], "start")
        self.assertEqual(iv["bound"]["kind"], "end")
        self.assertEqual(iv["updates"], [{"delta": 1}])
        self.assertEqual(lp["accesses"][0]["index"], {"terms": [{"ivar": "i", "coef": 1}], "const": 0})
        self.assertEqual(lp["effects"][0]["op"], "+")
        self.assertEqual(lp["effects"][0]["rhs"], "element")
        self.assertEqual(lp["effects"][0]["var_type"], {"value": "{integer}", "lvl": "P2"})
        # the size query in the header is a candidate whose result is the loop bound
        ln = by_line(fs, 3, "chain")[0]
        self.assertEqual(ln["result"]["use"], "loop_bound")

    def test_reverse_range_and_step(self):
        fs = facts_for("fn f(a: &Vec<i32>, o: &mut Vec<i32>) {\n    for i in (0..a.len()).rev() {\n        o.push(a[i]);\n"
                       "    }\n    for j in (0..a.len()).step_by(3) {\n        o.push(a[j]);\n    }\n}\n")
        rev = by_line(fs, 2, "loop")[0]["loop"]["induction"][0]
        self.assertEqual(rev["updates"], [{"delta": -1}])
        self.assertEqual(rev["init"]["kind"], "end")
        self.assertEqual(rev["init"]["offset"], -1)
        self.assertTrue(rev["bound"]["inclusive"])
        st = by_line(fs, 5, "loop")[0]["loop"]["induction"][0]
        self.assertEqual(st["updates"], [{"delta": 3}])

    def test_converging_and_binary_search(self):
        fs = facts_for("fn p(a: &Vec<i32>) -> bool {\n    let (mut i, mut j) = (0, a.len());\n    while i + 1 < j {\n"
                       "        if a[i] != a[j - 1] { return false; }\n        i += 1;\n        j -= 1;\n    }\n    true\n}\n"
                       "fn b(a: &Vec<i32>, x: i32) -> bool {\n    let (mut lo, mut hi) = (0, a.len());\n"
                       "    while lo < hi {\n        let mid = lo + (hi - lo) / 2;\n        if a[mid] < x { lo = mid + 1; }"
                       " else { hi = mid; }\n    }\n    false\n}\n")
        lp = by_line(fs, 3, "loop")[0]["loop"]
        ivs = {iv["name"]: iv for iv in lp["induction"]}
        self.assertEqual(ivs["i"]["bound"], {"kind": "ivar", "ivar": "j", "offset": -1})
        self.assertEqual(ivs["j"]["init"]["kind"], "end")
        self.assertEqual(ivs["j"]["updates"], [{"delta": -1}])
        self.assertEqual(lp["exits"][0]["depends"], ["element"])
        # the size query initialises an induction variable
        self.assertEqual(by_line(fs, 2, "chain")[0]["result"]["use"], "ivar_init")
        bs = by_line(fs, 12, "loop")[0]["loop"]
        names = {iv["name"]: iv for iv in bs["induction"]}
        self.assertEqual(names["mid"]["derived"], {"kind": "midpoint", "of": ["lo", "hi"]})
        self.assertEqual(bs["accesses"][0]["index"], {"midpoint": ["lo", "hi"]})
        self.assertIn({"delta": "midpoint", "conditional": True}, names["lo"]["updates"])

    def test_nested_subscript_attribution(self):
        fs = facts_for("fn f(m: &Vec<Vec<i32>>) -> i32 {\n    let mut s = 0;\n    for i in 0..m.len() {\n"
                       "        for j in 0..m[i].len() {\n            s += m[i][j];\n        }\n    }\n    s\n}\n")
        lp = by_line(fs, 3, "loop")[0]["loop"]
        inner = lp["loops"][0]
        self.assertTrue(any(a["index"] == {"terms": [{"ivar": "i", "coef": 1}], "const": 0} for a in lp["accesses"]))
        self.assertEqual(inner["accesses"][0]["index"], {"terms": [{"ivar": "j", "coef": 1}], "const": 0})
        # no stray subscript sites
        self.assertFalse([f for f in fs if f["construct"] == "chain" and f["chain"]["stages"][0]["name"] == "["])

    def test_while_let_cursor(self):
        fs = facts_for("fn f(v: &Vec<i32>) -> i32 {\n    let mut s = 0;\n    let mut it = v.iter();\n"
                       "    while let Some(&x) = it.next() {\n        s += x;\n    }\n    s\n}\n")
        lp = by_line(fs, 4, "loop")[0]["loop"]
        self.assertEqual(lp["syntax"], "while_let")
        self.assertEqual(lp["induction"][0]["kind"], "iterator")
        bind = by_line(fs, 3, "chain")[0]
        self.assertEqual(bind["result"]["binding"]["uses"][0]["kind"], "source_of")


class Chains(unittest.TestCase):
    def test_stage_order_and_absence_test(self):
        fs = facts_for("fn f(v: &Vec<i32>, x: i32) -> bool {\n    v.binary_search(&x).is_ok()\n}\n"
                       "fn g(v: &Vec<i32>) -> usize {\n    v.iter().filter(|&&x| x > 0).count()\n}\n")
        a = by_line(fs, 2)[0]
        self.assertEqual([s["name"] for s in a["chain"]["stages"]], ["binary_search"])
        self.assertEqual(a["result"]["use"], "absence_test")
        b = by_line(fs, 5)[0]
        self.assertEqual([s["name"] for s in b["chain"]["stages"]], ["iter", "filter", "count"])
        self.assertEqual(b["chain"]["stages"][1]["args"][0]["closure"]["shape"]["kind"], "predicate")
        self.assertEqual(b["anchor"]["token"], "count")

    def test_position_argument_links_producer(self):
        fs = facts_for("fn f(v: &mut Vec<i32>, x: i32) {\n    if let Some(i) = v.iter().position(|&y| y == x) {\n"
                       "        v.remove(i);\n    }\n}\n")
        prod = by_line(fs, 2)[0]
        use = by_line(fs, 3)[0]
        arg = use["chain"]["stages"][0]["args"][0]
        self.assertEqual(arg["kind"], "position")
        self.assertEqual(arg["site"], prod["id"])
        kinds = [u["kind"] for u in prod["result"]["binding"]["uses"]]
        self.assertIn("absence_test", kinds)
        self.assertIn("position_arg", kinds)

    def test_assignment_target_and_lazy_binding(self):
        fs = facts_for("fn f(v: &mut Vec<i32>, k: usize) {\n    v[k] = 1;\n}\n"
                       "fn g(v: &Vec<i32>) -> f64 {\n    let e = v.iter().filter(|&&x| x % 2 == 0);\n"
                       "    let mut s = 0.0;\n    for &x in e {\n        s = s * 0.5 + x as f64;\n    }\n    s\n}\n")
        self.assertEqual(by_line(fs, 2)[0]["result"]["use"], "assignment_target")
        self.assertEqual(by_line(fs, 2)[0]["chain"]["stages"][0]["mode"], "write")
        bind = by_line(fs, 5)[0]
        loop = by_line(fs, 7, "loop")[0]
        self.assertEqual(bind["result"]["binding"]["uses"], [{"kind": "source_of", "site": loop["id"], "lvl": "P1"}])
        eff = loop["loop"]["effects"][0]
        self.assertEqual((eff["op"], eff["rhs"]), ("other", "elements"))

    def test_macro_argument_and_body_sites(self):
        src = ("macro_rules! sum_all {\n    ($v:expr, $acc:ident) => {\n        for x in $v.iter() {\n"
               "            $acc += x;\n        }\n    };\n}\n"
               "fn f(v: &Vec<i32>) {\n    assert!(v.iter().all(|&x| x > 0));\n}\n")
        fs = facts_for(src)
        body = by_line(fs, 3, "loop")[0]
        self.assertEqual(body["context"]["macro"]["role"], "body")
        self.assertEqual(body["values"][0]["expr"], "$v")
        self.assertEqual(body["loop"]["effects"][0]["var"], "$acc")
        arg = by_line(fs, 9)[0]
        self.assertEqual(arg["context"]["macro"]["role"], "argument")
        self.assertEqual(arg["anchor"]["col"], 22)
        self.assertEqual(arg["result"]["use"], "condition")

    def test_recursion(self):
        fs = facts_for("fn r(s: &[i32]) -> i32 {\n    if s.is_empty() {\n        0\n    } else {\n"
                       "        s[0] + r(&s[1..])\n    }\n}\n")
        rec = [f for f in fs if f["construct"] == "recursion"][0]
        self.assertEqual(rec["recursion"]["calls"][0]["derivation"], {"kind": "drop_front", "k": 1})
        self.assertEqual(rec["recursion"]["base_case"], "empty")
        self.assertEqual(rec["recursion"]["combine"]["shape"], {"kind": "binop", "op": "+"})
        self.assertEqual(rec["anchor"]["token"], "r")


class Levels(unittest.TestCase):
    SRC = "fn f(v: &Vec<i32>) -> i32 {\n    v.iter().sum()\n}\n"

    def test_p1_has_no_types(self):
        fs = facts_for(self.SRC, level="P1")
        self.assertTrue(all_lvls(fs) <= {"P0", "P1"})
        self.assertNotIn("types", fs[0]["values"][0])

    def test_p2_types_are_marked(self):
        fs = facts_for(self.SRC, level="P2")
        t = fs[0]["values"][0]["types"][0]
        self.assertEqual((t["canonical"], t["via"], t["lvl"]), ("Vec<i32>", "declaration", "P2"))
        self.assertEqual(fs[0]["chain"]["stages"][1]["receiver_is_iterator"], {"value": True, "lvl": "P2"})

    def test_compiler_facts_attach_at_f(self):
        o = [{"k": "crate", "name": "x", "root": "lib.rs", "files": ["lib.rs"], "errors": 0},
             {"k": "e", "ek": "path", "f": "lib.rs", "s": [2, 4, 2, 5], "ty": "&std::vec::Vec<i32>", "local": [1, 5]},
             {"k": "e", "ek": "method", "f": "lib.rs", "s": [2, 4, 2, 18], "ty": "i32", "name": "sum", "ns": [2, 13],
              "rty": "std::slice::Iter<'_, i32>", "riter": True, "def": "std::iter::Iterator::sum", "origin": "std",
              "krate": "core", "trait": "std::iter::Iterator"}]
        fs = facts_for(self.SRC, level="F", oracle_lines=o)
        ty = [t for t in fs[0]["values"][0]["types"] if t["via"] == "compiler"][0]
        self.assertEqual((ty["canonical"], ty["lvl"]), ("Vec<i32>", "F"))
        st = fs[0]["chain"]["stages"][1]
        self.assertEqual(st["decl"], {"qualified": "std::iter::Iterator::sum", "origin": "std", "lvl": "F",
                                      "trait": "std::iter::Iterator", "kind": "method", "owner": "Iterator"})


class BuildOutcomes(unittest.TestCase):
    def test_classification(self):
        self.assertEqual(build.classify([], "", True, [])[0], "timeout")
        self.assertEqual(build.classify([], "error: failed to run custom build command for `x-sys v1`", False, [])[0],
                         "build-script-failure")
        self.assertEqual(build.classify([], "error[E0554]: `#![feature]` may not be used on the stable release channel",
                                        False, [])[0], "toolchain-mismatch")
        self.assertEqual(build.classify([], "error: failed to download `nalgebra v0.5.1`", False, [])[0],
                         "dependency-failure")
        msg = [{"reason": "compiler-message", "package_id": "path+file:///w#me@0.1.0",
                "message": {"level": "error", "rendered": "error[E0308]: mismatched types"}}]
        self.assertEqual(build.classify(msg, "", False, ["path+file:///w#me@0.1.0"])[0], "partial")
        self.assertEqual(build.classify([], "", False, [])[0], "ok")

    def test_p3_roots_without_manifest(self):
        d = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(d, "sub"))
            for rel, body in (("lib.rs", "mod a;\n"), ("a.rs", "fn x() {}\n"), ("sub/solo.rs", "fn y() {}\n")):
                with open(os.path.join(d, rel), "w") as f:
                    f.write(body)
            roots = sorted({os.path.relpath(t["root"], d) for t in build.p3_targets(d, None)})
            self.assertEqual(roots, ["lib.rs", "sub/solo.rs"])
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
