"""Regression tests for the front-end defects of the pilot error analysis
(pilot/analysis/error-analysis/rust.md, cases in rust/cases.jsonl). Each test uses an excerpt of the
real pilot case (task id and file named in the docstring), reduced to what the defect needs; line
numbers in the assertions are those of the excerpt.

Run: /home/user/research-work/analyzers-rust/venv/bin/python -m unittest discover -s analyzers/rust/tests -v
"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from frontend.walker import FileWalker  # noqa: E402


def run(src, level="P2", path="lib.rs", kinds=("site",)):
    d = tempfile.mkdtemp()
    try:
        full = os.path.join(d, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as f:
            f.write(src)
        fw = FileWalker(d, path, level, stats={})
        fw.run()
        return [x for x in fw.finish() if x.get("fact") in kinds]
    finally:
        shutil.rmtree(d)


def at(facts, line, token=None):
    return [f for f in facts if f.get("anchor", {}).get("line") == line and
            (token is None or f["anchor"]["token"] == token)]


def val(site, expr):
    return [v for v in site["values"] if v["expr"] == expr]


class MacroLine(unittest.TestCase):
    """F-MACROLINE, T0511207788ae (basro/stylance-rs stylance-cli/src/lib.rs:235) and T559fe42b7616
    (anes-rs engine.rs:499): a first line shorter than the re-parse wrapper moved macro-argument sites
    one line up."""
    SRC = ("use std::{\n"
           "    borrow::Cow,\n"
           "};\n"
           "fn t(output: String) {\n"
           "        assert!(\n"
           "            output.contains(\"color: red\"),\n"
           "            \"output should contain original CSS body, got: {output}\"\n"
           "        );\n"
           "}\n")

    def test_anchor_on_spelling_line(self):
        fs = run(self.SRC)
        self.assertTrue(at(fs, 6, "contains"))
        self.assertFalse(at(fs, 5, "contains"))
        self.assertEqual(at(fs, 6, "contains")[0]["anchor"]["col"], 20)


class BindingIds(unittest.TestCase):
    """F-BINDID, T013c4a9effa2 (moonproxy-desktop src-tauri/src/process.rs:136/144): two sibling `let s`
    in match arms of one loop were one value (false retraversal)."""
    SRC = """fn f(rx: R) {
    while let Some(event) = rx.recv() {
        match event {
            CommandEvent::Stdout(bytes) => {
                let s = String::from_utf8_lossy(&bytes).to_string();
                for line in s.lines() {
                    emit(line);
                }
            }
            CommandEvent::Stderr(bytes) => {
                let s = String::from_utf8_lossy(&bytes).to_string();
                for line in s.lines() {
                    emit(line);
                }
            }
        }
    }
}
"""

    def test_sibling_locals_are_distinct_values(self):
        lp = at(run(self.SRC), 2, "while")[0]
        inner = lp["loop"]["loops"]
        recv = [l["header"]["stages"][0]["receiver"] for l in inner]
        self.assertEqual(len(set(recv)), 2)
        ids = {v["binding"]["id"] for v in val(lp, "s")}
        self.assertEqual(len(ids), 2)

    def test_shadowing_collect_links_copy(self):
        """T9fb9cf74c580/Tf8d85d22e1eb (stylance-rs lib.rs:100): `let mut files = files.iter().collect()`
        shadows the loop variable; the copy (R-CANON-5) must be reported with its source."""
        src = """fn w(crates: &[(C, Vec<R>)]) {
    for &(config, files) in crates {
        let mut files = files.iter().collect::<Vec<_>>();
        {
            files.sort_unstable_by(|a, b| key(a).cmp(&key(b)));
        }
    }
}
"""
        s = at(run(src), 5, "sort_unstable_by")[0]
        v = val(s, "files")
        self.assertEqual(len(v), 2)
        init = [x for x in v if x["binding"].get("init")][0]["binding"]["init"]
        self.assertEqual(init["kind"], "collect")
        self.assertTrue(init["first_use_is_this_site"])
        self.assertIn("of", init)

    def test_argument_pipeline_use_is_linked(self):
        """T9fb9cf74c580 (gtk-rs/gir src/codegen/function.rs:343): the lazy `bounds` is used as the base of
        an argument pipeline (`chain(bounds.clone().filter_map(..))`); the use was not linked."""
        src = """fn bounds(bounds: &Bounds, lifetimes: Vec<String>) {
    let bounds = bounds.iter().filter(|bound| bound.alias.is_none());
    let type_names = lifetimes
        .iter()
        .cloned()
        .chain(
            bounds
                .clone()
                .filter_map(|b| b.type_parameter_definition()),
        )
        .collect::<Vec<_>>();
}
"""
        b = at(run(src), 2, "filter")[0]
        self.assertEqual(b["result"]["use"], "bound")
        self.assertTrue(any(u["kind"] == "source_of" for u in b["result"]["binding"]["uses"]))


class SameFile(unittest.TestCase):
    """F-SAMEFILE, F-TUPLEFIELD, F-TEMPTYPE: information of the same file that P2 may use."""

    def test_method_return_of_same_file(self):
        """T6e2fce3a74a6 (arapat/sparrow src/head/scheduler/mod.rs:73) and Te2e000de97b9 (walnut
        rangeset.rs:231): `self.assign(..)` / `self.entries()` declared in the same file."""
        src = """struct Scheduler { n: usize }
impl Scheduler {
    fn update(&mut self, idle_scanners: Vec<usize>) -> usize {
        let new_assigns = self.assign(idle_scanners);
        new_assigns.len()
    }
    fn assign(&mut self, idle_scanners: Vec<usize>) -> Vec<(String, usize)> {
        Vec::new()
    }
    pub fn entries(&self) -> &[Range] { &self.ranges[..] }
    fn alloc(&self) { for ent in self.entries() { use_it(ent); } }
}
"""
        fs = run(src)
        s = at(fs, 5, "len")[0]
        self.assertEqual(val(s, "new_assigns")[0]["types"][0]["canonical"], "Vec<(String, usize)>")
        lp = at(fs, 11, "for")[0]
        st = lp["loop"]["header"]["stages"][0]
        self.assertEqual(st["result_type"]["canonical"], "&[Range]")
        self.assertEqual(st["decl"]["origin"], "repo")

    def test_field_of_non_self_value(self):
        """Te2733f65d131 (glennib/hemli src/index.rs:90): `index.entries` with `index: &mut SecretIndex`."""
        src = """pub struct SecretIndex {
    pub entries: Vec<IndexEntry>,
}
pub fn remove_entry(index: &mut SecretIndex, namespace: &str) {
    index
        .entries
        .retain(|e| !(e.namespace == namespace));
}
"""
        s = at(run(src), 7, "retain")[0]
        self.assertEqual(val(s, "index.entries")[0]["types"][0]["canonical"], "Vec<IndexEntry>")

    def test_tuple_field(self):
        """Te560cc121e00 (sile/erl_parse tests/pbt_harness.rs:90): `self.0` of a same-file tuple struct."""
        src = """struct Seen(RefCell<BTreeSet<&'static str>>);
impl Seen {
    fn has(&self, label: &'static str) -> bool {
        self.0.borrow().contains(label)
    }
}
"""
        s = at(run(src), 4, "contains")[0]
        self.assertTrue(val(s, "self.0")[0]["types"][0]["canonical"].startswith("RefCell<"))

    def test_none_and_alloc_vec(self):
        """T76393dd45bcd (walnut rangeset.rs:293) and Tdb0aa481a3cd (rustcrypto/jose rsa.rs:144)."""
        src = """fn f(p: u32, q: u32) {
    let mut allocation = None;
    let r = allocation.map(|x| x + 1);
    let primes = alloc::vec![p, q];
    for prime in primes.iter() { g(prime); }
}
"""
        fs = run(src)
        self.assertEqual(val(at(fs, 3, "map")[0], "allocation")[0]["types"][0]["canonical"], "Option<_>")
        lp = at(fs, 5, "for")[0]
        self.assertEqual(val(lp, "primes")[0]["types"][0]["canonical"], "Vec<_>")


class Subscripts(unittest.TestCase):
    def test_const_range(self):
        """F-CONSTRANGE, Tb465164f9084 (dsprenkels/sss-cli src/bin/combine.rs:233): `&output[MSG_RANGE]`
        with `const MSG_RANGE: RangeFrom<usize> = 50..`."""
        src = """const MSG_RANGE: std::ops::RangeFrom<usize> = 50..;
fn f(output: Vec<u8>) -> Vec<u8> {
    let m = &output[MSG_RANGE];
    m.to_vec()
}
"""
        s = at(run(src), 3, "[")[0]
        a = s["chain"]["stages"][0]["args"][0]
        self.assertEqual(a["kind"], "range")
        self.assertEqual(a["lo"], {"base": "start", "offset": 50, "k": "constant"})

    def test_index_kind_literal(self):
        """E-RUSTIDX / IR 2 §16.3, Td78e395a82a3 (anes-rs parsers.rs:126): `parameters[0]`."""
        src = "fn f(parameters: &[u64]) -> u64 { parameters[0] }\n"
        a = at(run(src), 1, "[")[0]["chain"]["stages"][0]["args"][0]
        self.assertEqual(a["index"], {"terms": [], "const": 0, "k": "literal"})

    def test_scalar_receiver(self):
        """F-SCALAREXPR, Ted5422058a83 (gpu-descriptor allocator.rs:176): `(u32::MAX / x).min(max_sets)`."""
        src = "fn f(x: u32, max_sets: u32) -> u32 { (u32::MAX / x).min(max_sets) }\n"
        s = at(run(src), 1, "min")[0]
        self.assertTrue(s["values"][0].get("is_scalar"))

    def test_subscript_receiver_of_non_table_method(self):
        """F-SUBSCRECV, Tadfc693886b1 (sss-cli src/bin/combine.rs:130): `ciphertexts[0].as_ref()` in a
        call argument had no fact."""
        src = "fn f(ciphertexts: Vec<Vec<u8>>) { g(&ciphertexts[0].as_ref()); }\n"
        self.assertTrue(at(run(src), 1, "["))

    def test_field_write_through_subscript(self):
        """F-FIELDWRITE, Tf0c00321f3ec (gpu-descriptor erupt/src/lib.rs:67): `array[len]._type = ..`."""
        src = "fn f(array: &mut [Info], len: usize) { array[len]._type = 3; }\n"
        s = at(run(src), 1, "[")[0]
        self.assertEqual(s["result"]["use"], "assignment_target")
        self.assertEqual(s["chain"]["stages"][0].get("mode"), "write")

    def test_strided_index_with_variable_offset(self):
        """F-INDEXNORM, T3c7b0aaa61a6 (content-aware-resize src/lib.rs:77)."""
        src = "fn f(container: &mut Vec<u8>, w: u32, h: u32) {\n" \
              "    for i in 0..h { container[(w * i + w - 1) as usize] = 100; }\n}\n"
        lp = at(run(src), 2, "for")[0]
        ix = lp["loop"]["accesses"][0]["index"]
        self.assertEqual(ix["terms"], [{"ivar": "i", "coef": "var"}])


class Positions(unittest.TestCase):
    def test_if_let_position_used_by_range_subscript(self):
        """F-IFLET, T5af01582e3e4 (ecmwf/qubed coordinates/mod.rs:565): `to_pos` from `if let Some(..) =
        seg.find(..)` used to slice `seg` must be a position use."""
        src = """fn p(segments: Vec<String>) {
    for seg in &segments {
        if let Some(to_pos) = seg.find("/to/") {
            let start_str = &seg[..to_pos];
            let rest = &seg[to_pos + 4..];
            use_it(start_str, rest);
        }
    }
}
"""
        s = at(run(src), 3, "find")[0]
        kinds = [u["kind"] for u in s["result"]["binding"]["uses"]]
        self.assertEqual(kinds.count("position_arg"), 2)

    def test_tcplistener_incoming(self):
        """F-LOOPSRC, T2c6f3acf698e (multithread-cgi-server src/main.rs:82): `listener.incoming()`."""
        src = """use std::net::TcpListener;
fn main() {
    let listener = TcpListener::bind("x").unwrap();
    for stream in listener.incoming() { handle(stream); }
}
"""
        lp = at(run(src), 4, "for")[0]
        self.assertEqual(val(lp, "listener")[0]["types"][0]["canonical"], "TcpListener")
        self.assertTrue(lp["loop"]["header"]["stages"][0]["result_type"]["canonical"].startswith("Incoming"))


class Robustness(unittest.TestCase):
    def test_let_without_bindings_in_loop(self):
        """Main-study walk (lcpp-org/rustbca src/lib.rs, curve25519-dalek): `let _ = ..` in a loop body made the
        whole file fail (IndexError); found during the walk, fixed in the repair round."""
        src = "fn f(v: Vec<i32>) { for x in v.iter() { let _ = g(*x); } }\n"
        self.assertTrue(at(run(src), 1, "for"))


class RegionFrame(unittest.TestCase):
    """IR 2 §16.5: function facts for every function-like definition, ids shared with site facts."""
    SRC = """fn outer(v: Vec<i32>) -> i32 {
    fn inner(x: &[i32]) -> usize { x.len() }
    let f = |a: i32| a + 1;
    v.iter().map(|x| f(*x)).sum()
}
macro_rules! m { ($x:expr) => { $x.iter().count() }; }
"""

    def test_function_facts(self):
        fs = run(self.SRC, kinds=("site", "function"))
        fns = {f["id"]: f for f in fs if f["fact"] == "function"}
        kinds = sorted(f["kind"] for f in fns.values())
        self.assertEqual(kinds, ["closure", "closure", "function", "function", "macro"])
        outer = [f for f in fns.values() if f["name"] == "outer"][0]
        self.assertEqual((outer["start"], outer["end"], outer["outermost"]), ({"line": 1, "col": 1},
                                                                               {"line": 5, "col": 1}, True))
        inner = [f for f in fns.values() if f["name"] == "inner"][0]
        self.assertEqual(inner["parent"], outer["id"])
        self.assertFalse(inner["outermost"])
        # the nested function's site is found and points to its function fact
        s = [f for f in fs if f["fact"] == "site" and f["anchor"]["token"] == "len"][0]
        self.assertEqual(s["function"]["id"], inner["id"])
        for f in fs:
            if f["fact"] == "site":
                self.assertIn(f["function"]["id"], fns)

    def test_file_fact_code_lines(self):
        src = "// header\n\nfn a() {\n    /* c */\n    let x = 1; // t\n}\n"
        ff = run(src, kinds=("file",))[0]
        self.assertEqual(ff["code_lines_rle"], [[3, 1], [5, 2]])
        self.assertEqual(ff["line_count"], 6)


if __name__ == "__main__":
    unittest.main()
