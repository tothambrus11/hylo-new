"""Tests of main-study/tools on planted inputs; every expected number is computed by hand in the
comment next to it.
Run: python3 -I -m unittest discover -s main-study/tools/tests -v
"""
import copy
import hashlib
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import toolkit as K            # noqa: E402
import build_regions as BR     # noqa: E402
import sample_regions as SR    # noqa: E402
import audit_labels as AU      # noqa: E402
import double_label as DL      # noqa: E402
import apply_adjudication as AJ  # noqa: E402
import accuracy as AC          # noqa: E402
V = K.V

COMMIT = "c" * 40
BASE = {"passes": "single", "direction": "forward", "access": "sequential", "size": "finite", "position": "none",
        "stability": "none", "mutation": [], "element": "value", "order": "none"}


def rec(path, line, col=3, fam="library", cls="single", level="P1", status=None, repo="https://h/o/r",
        name="p1", vendored=False, lang="rust", sclass="contiguous_growable", **kw):
    req = dict(BASE)
    if cls == "multipass":
        req["passes"] = "multi"
    elif cls == "bidirectional":
        req["direction"] = "double_ended"
    elif cls == "random":
        req["access"] = "random"
    kind = {"library": "call", "loop": "foreach_loop", "access": "access"}[fam]
    op = {"library": "fold", "loop": "for_each", "access": "index_read"}[fam]
    r = {"schema_version": "2", "record_type": "site", "anchor": {"path": path, "line": line, "col": col, "ordinal": 0},
         "repo": repo, "commit": COMMIT, "language": lang, "analyzer": {"name": name, "version": "1", "level": level},
         "function": "f", "kind": kind, "kind_family": fam, "stages": [{"op": op, "form": "terminal"}],
         "sources": [{"id": "s0", "role": "input", "expr": "v", "structure": {"class": sclass}, "required": req}],
         "consumption": {"mode": "loop" if fam == "loop" else "scalar", "into": None}, "early_exit": "none",
         "mutation": "none", "execution": "sequential", "escapes": False,
         "context": {"code_role": "src", "macro": "none", "vendored": vendored, "generated": False}}
    if fam == "access":
        r["stages"][0]["args"] = {"k": "variable"}
        r["access_class"] = "computed_index"
    if status:
        r["site_status"] = status
        if status == "undetermined":
            r["status_basis"] = "external_type"
    r.update(kw)
    return r


# ====================================================================== region frame
class TestPartition(unittest.TestCase):
    def test_functions_parts_blocks(self):
        # code lines 1-3 (top level), f = 5-9 (code 5..9), g starts on f's last line 9 and ends 12,
        # top level 14-15, h = 20-31 with 12 code lines (cap 5 -> 3 parts of 4), top level 40
        code = [1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15] + list(range(20, 32)) + [40]
        spans = [(5, 9, "f"), (9, 12, "g"), (20, 31, "h"), (21, 22, "nested")]
        regs = BR.partition("a.rs", code, spans, B=3, cap=5)
        got = [(r["kind"], r["start"], r["end"], r["code_lines"], r["ranges"]) for r in regs]
        self.assertEqual(got[:2], [("function", 5, 9, 5, [[5, 9]]),
                                   ("function", 10, 12, 3, [[10, 12]])])     # shared line 9 belongs to f
        # h: 12 code lines, cap 5 -> ceil(12/5) = 3 parts of ceil(12/3) = 4: 20-23, 24-27, 28-31
        self.assertEqual([(g[1], g[2], g[3]) for g in got[2:5]], [(20, 23, 4), (24, 27, 4), (28, 31, 4)])
        self.assertEqual({g[0] for g in got[2:5]}, {"function-part"})
        # blocks of 3 code lines over 1,2,3 | 14,15,40: the second block skips h (20-31) -> two ranges
        self.assertEqual(got[5:], [("block", 1, 3, 3, [[1, 3]]), ("block", 14, 40, 3, [[14, 15], [40, 40]])])
        self.assertEqual(sum(r["code_lines"] for r in regs), len(code))     # partition: every code line once

    def test_outermost(self):
        spans = [(1, 10, "a", None), (2, 3, "lam", None), (12, 14, "b", None)]
        self.assertEqual(BR.outermost(spans), [(1, 10, "a"), (12, 14, "b")])
        flagged = [(1, 10, "a", True), (2, 3, "lam", False), (12, 14, "b", True)]
        self.assertEqual(BR.outermost(flagged), [(1, 10, "a"), (12, 14, "b")])

    def test_strata(self):
        regs = BR.partition("a.rs", list(range(1, 21)), [(1, 5, "f"), (6, 10, "g"), (11, 15, "h")], B=50)
        recs = [rec("a.rs", 2, cls="multipass"), rec("a.rs", 3, cls="random"),          # f: R
                rec("a.rs", 7, cls="random"),                                          # g: T (random is not rare)
                rec("a.rs", 12, fam="access"), rec("a.rs", 13, status="not_site", cls="multipass"),  # h: A
                rec("a.rs", 17, vendored=True),                                        # block: vendored -> N
                rec("a.rs", 18, status="undetermined", fam="access")]                  # block: A (undetermined counts)
        st = BR.assign_strata(regs, recs)
        self.assertEqual([r["stratum"] for r in regs], ["R", "T", "A", "A"])
        self.assertEqual((regs[0]["p_trav"], regs[0]["p_rare"], regs[0]["p_above"]), (2, 1, 2))
        self.assertEqual(st, {"records": 5, "records_not_counted": 2})

    def test_build_from_facts_and_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            facts = os.path.join(d, "facts.jsonl")
            K.write_jsonl(facts, [
                {"fact": "file", "path": "src/a.rs", "language": "rust", "code_lines_rle": [[1, 4], [10, 6]]},
                {"fact": "file", "path": "vendor/b.rs", "language": "rust", "vendored": True, "code_lines": [1]},
                {"fact": "function", "id": "src/a.rs:f@10", "kind": "function", "name": "f",
                 "start": {"line": 10, "col": 1}, "end": {"line": 15, "col": 1}, "parent": None, "outermost": True},
                {"fact": "function", "id": "src/a.rs:c@11", "kind": "closure", "name": "c",
                 "start": [11, 5], "end": [12, 2], "parent": "src/a.rs:f@10", "outermost": False}])
            out = BR.build("rust", "R", COMMIT, None, [facts], [rec("src/a.rs", 11, repo="R")])
            self.assertEqual(out["span_source"], "facts")
            # src/a.rs: function 10-15 (6 code lines), block of code lines 1-4; vendor/b.rs out of scope
            self.assertEqual([(r["kind"], r["start"], r["end"], r["stratum"]) for r in out["regions"]],
                             [("function", 10, 15, "T"), ("block", 1, 4, "N")])
            self.assertEqual(out["skipped_files"], {"path rules / R-CTX-GEN": 1})     # vendor/: path rule
            self.assertEqual(out["scope_source"], "facts+path_rules")
            # fallback: a checkout without function facts
            co = os.path.join(d, "co")
            os.makedirs(os.path.join(co, "src"))
            with open(os.path.join(co, "src", "m.rs"), "w") as f:
                f.write("use x;\n\nfn a() {\n    let v = 1;\n}\n\nstatic Y: i32 = 2;\n")
            with open(os.path.join(co, "src", "h.h"), "w") as f:
                f.write("int f(void);\n")
            with open(os.path.join(co, "src", "c.c"), "w") as f:
                f.write("int f(void) { return 1; }\n")
            out = BR.build("rust", "R", COMMIT, co, [], [])
            self.assertEqual(out["span_source"], "reference_span_finder")
            self.assertTrue(out["warnings"][0].startswith("span source: reference span finder"))
            self.assertEqual([(r["kind"], r["start"], r["end"]) for r in out["regions"]],
                             [("function", 3, 5), ("block", 1, 7)])
            self.assertEqual(out["regions"][1]["ranges"], [[1, 1], [7, 7]])    # skips fn a (3-5)
            out = BR.build("cpp", "R", COMMIT, co, [], [])
            # h.h is C by R-LANG-2 (no C++ token, the repository has a .c file): no cpp region at all
            self.assertEqual((out["regions"], out["skipped_files"]), ([], {"R-LANG-2: C header": 1}))


# ====================================================================== region sample
class TestEngineFrame(unittest.TestCase):
    def test_frame_decides_scope(self):
        with tempfile.TemporaryDirectory() as d:
            fr = os.path.join(d, "frame.jsonl")
            fn = lambda p, s, e: {"fact": "function", "id": f"{p}:f@{s}", "path": p, "kind": "function", "name": "f",
                                  "start": {"line": s, "col": 1}, "end": {"line": e, "col": 1}, "parent": None,
                                  "outermost": True}
            K.write_jsonl(fr, [
                {"fact": "file", "path": "src/a.rs", "language": "rust", "code_role": "src", "vendored": False,
                 "generated": False, "analysed": True, "code_lines_rle": [[1, 2], [5, 3]]},
                # vendored by the engine (no path rule would say so): out of scope
                {"fact": "file", "path": "src/b.rs", "language": "rust", "code_role": "src", "vendored": True,
                 "generated": False, "analysed": True, "code_lines_rle": [[1, 5]]},
                {"fact": "file", "path": "src/c.rs", "language": "rust", "code_role": "src", "vendored": False,
                 "generated": True, "analysed": True, "code_lines": [1, 2]},
                {"fact": "file", "path": "src/d.rs", "language": "rust", "code_role": "test", "vendored": False,
                 "generated": False, "analysed": False, "reason": "size_cap", "code_lines": [1]},
                # test code stays in scope (the strata keep test code)
                {"fact": "file", "path": "tests/e.rs", "language": "rust", "code_role": "test", "vendored": False,
                 "generated": False, "analysed": True, "code_lines": [3]},
                fn("src/a.rs", 5, 7)])
            out = BR.build("rust", "R", COMMIT, None, None, [], frame=fr)
            self.assertEqual(out["scope_source"], "engine_frame")
            self.assertEqual([(r["path"], r["kind"], r["start"], r["end"]) for r in out["regions"]],
                             [("src/a.rs", "function", 5, 7), ("src/a.rs", "block", 1, 2), ("tests/e.rs", "block", 3, 3)])
            self.assertEqual(out["skipped_files"], {"engine frame: out of scope": 3})

    def test_facts_head_comment_and_header_token(self):
        with tempfile.TemporaryDirectory() as d:
            facts = os.path.join(d, "facts.jsonl")
            K.write_jsonl(facts, [
                {"fact": "run", "ir_version": "2", "repo_has_c_files": True},
                {"fact": "file", "path": "gen.cpp", "language": "cpp", "head_comments": ["// Generated by Cython 0.29"],
                 "code_lines": [1]},
                {"fact": "file", "path": "c.h", "language": "cpp", "cpp_only_token": {"value": False},
                 "code_lines": [1]},
                {"fact": "file", "path": "k.h", "language": "cpp", "cpp_only_token": {"value": True, "token": "::"},
                 "code_lines": [1, 2]},
                {"fact": "function", "id": "k.h:f@1", "path": "k.h", "kind": "function", "name": "f",
                 "start": {"line": 1, "col": 1}, "end": {"line": 2, "col": 1}, "parent": None, "outermost": True}])
            out = BR.build("cpp", "R", COMMIT, None, [facts], [])
            self.assertEqual([r["path"] for r in out["regions"]], ["k.h"])
            self.assertEqual(out["skipped_files"], {"path rules / R-CTX-GEN": 1, "R-LANG-2: C header": 1})

    @unittest.skipUnless(os.path.exists("/home/user/research-work/pilot-runs-v2/rust/glennib__hemli/P1/facts.jsonl.gz"),
                         "repaired front-end facts not present")
    def test_engine_frame_on_pilot_facts(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            fr, rc = os.path.join(d, "frame.jsonl"), os.path.join(d, "rec.jsonl")
            p = subprocess.run([sys.executable, "-m", "engine", "--facts",
                                "/home/user/research-work/pilot-runs-v2/rust/glennib__hemli/P1/facts.jsonl.gz",
                                "--language", "rust", "--level", "P1", "--repo", "R", "--commit", COMMIT, "--out", rc,
                                "--frame", fr], cwd=K.COMMON, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            out = BR.build("rust", "R", COMMIT, None, None, K.read_jsonl(rc), frame=fr)
            self.assertEqual((out["span_source"], out["scope_source"]), ("facts", "engine_frame"))
            self.assertGreater(len(out["regions"]), 0)
            self.assertEqual(sum(r["code_lines"] for r in out["regions"]), out["code_lines"])   # a partition


class TestSample(unittest.TestCase):
    def test_slots(self):
        A = SR.allocate_slots
        self.assertEqual(A({"R": 2, "T": 5, "Q": 9}), {"R": 1, "T": 1, "Q": 1})
        self.assertEqual(A({"R": 0, "T": 5, "Q": 10}), {"R": 0, "T": 2, "Q": 1})    # R's slot to T
        self.assertEqual(A({"R": 2, "T": 0, "Q": 5}), {"R": 1, "T": 0, "Q": 2})     # T's slot to Q
        self.assertEqual(A({"R": 0, "T": 1, "Q": 5}), {"R": 0, "T": 1, "Q": 2})     # T full -> Q
        self.assertEqual(A({"R": 3, "T": 3, "Q": 0}), {"R": 1, "T": 2, "Q": 0})     # Q's slot to T (assumption)
        self.assertEqual(A({"R": 0, "T": 1, "Q": 1}), {"R": 0, "T": 1, "Q": 1})     # two regions: labelled whole
        self.assertEqual(A({"R": 0, "T": 0, "Q": 7}), {"R": 0, "T": 0, "Q": 3})

    def test_prn_matches_sampling_convention(self):
        h = hashlib.sha256("S|region|rust|https://h/o/r|a.rs:1-5".encode()).hexdigest()
        self.assertEqual(K.prn("S", "rust", "https://h/o/r|a.rs:1-5", "region"), int(h, 16) / 2 ** 256)
        sys.path.insert(0, os.path.join(K.ROOT, "sampling", "scripts"))
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("sampling_common",
                                                          os.path.join(K.ROOT, "sampling", "scripts", "common.py"))
            sc = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(sc)
            self.assertEqual(sc.prn("S", "rust", "k", salt="double"), K.prn("S", "rust", "k", "double"))
        finally:
            sys.path.pop(0)

    def frame(self, repo, strata):
        regs = []
        for i, s in enumerate(strata):
            regs.append({"region_id": f"a.rs:{10 * i + 1}-{10 * i + 5}", "path": "a.rs", "kind": "function",
                         "start": 10 * i + 1, "end": 10 * i + 5, "ranges": [[10 * i + 1, 10 * i + 5]], "code_lines": 5,
                         "stratum": s, "p_trav": int(s in "RT"), "p_above": int(s == "R"), "p_rare": int(s == "R"),
                         "p_access": int(s == "A"), "p_undetermined": 0})
        return {"repo": repo, "commit": COMMIT, "regions": regs, "span_source": "facts"}

    def test_draw_probabilities_and_selection(self):
        fr = self.frame("https://h/o/r", ["R", "T", "T", "A", "N", "N", "N"])
        drawn, M, m = SR.draw_repo(fr, "https://h/o/r", "rust", "S")
        self.assertEqual((M, m), ({"R": 1, "T": 2, "Q": 4}, {"R": 1, "T": 1, "Q": 1}))
        pis = {d["draw_stratum"]: d["pi_r_given_i"] for d in drawn}
        self.assertEqual(pis, {"R": 1.0, "T": 0.5, "Q": 0.25})      # 1/1, 1/2, 1/4
        q = [r for r in fr["regions"] if r["stratum"] in "AN"]
        best = min(q, key=lambda r: K.prn("S", "rust", "https://h/o/r|" + r["region_id"], "region"))
        self.assertEqual(next(d["region_id"] for d in drawn if d["draw_stratum"] == "Q"), best["region_id"])

    def test_run_tasks_batches_doubles(self):
        frames = [self.frame(f"https://h/o/r{i}", ["R", "T", "A", "N", "N"]) for i in range(8)]
        repos = {f"https://h/o/r{i}": {"repo": f"https://h/o/r{i}", "commit": COMMIT, "stratum": "H|T2", "pi_i": 0.1,
                                       "w_i": 10.0, "frame_domain": "H", "build_status": "ok", "full_arm": "1",
                                       "N_h": "", "n_h": "", "L_i": "", "D_i": "", "takeall": "", "slug": ""}
                 for i in range(8)}
        with tempfile.TemporaryDirectory() as d:
            res, drawn, tasks, batch = SR.run("rust", repos, frames, "S", d, batch_size=10)
            # 8 repositories x 3 regions = 24; doubles round(0.25 x 24) = 6; tasks 30 -> 3 batches of 10
            self.assertEqual((res["regions"], res["doubles"], res["tasks"]), (24, 6, 30))
            self.assertEqual(sorted(res["batches"].values()), [10, 10, 10])
            dbl = sorted(drawn, key=lambda r: r["prn_double"])[:6]
            self.assertEqual({r["region_key"] for r in drawn if r["double"]}, {r["region_key"] for r in dbl})
            for r in drawn:
                if r["double"]:
                    self.assertEqual(len(set(r["batches"])), 2)            # two copies, two batches
            for b in res["batches"]:
                for t in K.read_jsonl(os.path.join(d, "rust", b, "tasks.jsonl")):
                    self.assertLessEqual(set(t), {"task_id", "repo", "commit", "path", "start_line", "end_line",
                                                  "line_ranges"})              # nothing else in a task
                    self.assertEqual(t["commit"], COMMIT)
            regs, tk = K.load_manifest(os.path.join(d, "_manifests", "rust"))
            self.assertEqual((len(regs), len(tk)), (24, 30))
            r = next(iter(regs.values()))
            self.assertAlmostEqual(r["site_weight"], 10.0 / r["pi_r_given_i"])
            self.assertTrue(os.path.exists(os.path.join(d, "_manifests", "rust", "frame_totals.csv")))
        repos["https://h/o/r0"]["commit"] = ""
        with self.assertRaises(SystemExit):
            SR.run("rust", repos, frames, "S", None)

    def test_batches_separate_copies(self):
        tasks = [{"task_id": f"t{i}", "region_key": f"r{i}"} for i in range(5)] + [{"task_id": "u0", "region_key": "r0"}]
        batch, nb = SR.make_batches(tasks, "rust", "S", 50, {"r0"})
        self.assertEqual(nb, 2)                                             # forced to two batches
        self.assertNotEqual(batch["t0"], batch["u0"])


# ====================================================================== audit
class TestAudit(unittest.TestCase):
    def test_integrity_and_logs(self):
        with tempfile.TemporaryDirectory() as d:
            tA = {"task_id": "T1", "repo": "R", "commit": COMMIT, "path": "a.rs", "start_line": 1, "end_line": 10}
            tB = {"task_id": "T2", "repo": "R", "commit": COMMIT, "path": "b.rs", "start_line": 1, "end_line": 10}
            K.write_jsonl(os.path.join(d, "rust", "b001", "tasks.jsonl"), [tA])
            K.write_jsonl(os.path.join(d, "rust", "b002", "tasks.jsonl"), [tB])
            K.write_jsonl(os.path.join(d, "rust", "b001", "labels.jsonl"),
                          [rec("a.rs", 3, repo="R", name="lab1", level="L"),
                           rec("a.rs", 3, repo="R", name="lab1", level="L"),            # duplicate anchor
                           rec("a.rs", 30, repo="R", name="lab1", level="L"),           # outside the task's range
                           rec("a.rs", 5, repo="R", name="lab2", level="L")])           # foreign id
            K.write_jsonl(os.path.join(d, "rust", "b001", "answers.jsonl"),
                          [{"task_id": "T1", "status": "labelled"}, {"task_id": "T2", "status": "nosite"}])
            K.write_jsonl(os.path.join(d, "rust", "b002", "labels.jsonl"), [rec("b.rs", 2, repo="R", name="lab2", level="L")])
            K.write_jsonl(os.path.join(d, "rust", "b002", "answers.jsonl"), [{"task_id": "T2", "status": "labelled"}])
            l1, l2 = os.path.join(d, "l1.log"), os.path.join(d, "l2.log")
            base = "instructions: never open _manifests or records.jsonl\n"
            with open(l1, "w") as f:
                f.write(base + "cat labels/rust/b002/labels.jsonl\nzcat out/P1/records.jsonl.gz\nls /w/b002/x.py\n")
            with open(l2, "w") as f:
                f.write(base + "reading spec/codebook.md\n")
            asg = {"b001": {"labeller": "lab1", "workdir": "/w/b001", "log": l1},
                   "b002": {"labeller": "lab2", "workdir": "/w/b002", "log": l2}}
            res = AU.audit(d, "rust", asg)
            a, b = res["batches"]["b001"], res["batches"]["b002"]
            self.assertEqual((a["foreign_ids"], a["duplicate_anchors"], a["records_outside_tasks"],
                              a["answers_outside_tasks"], a["unanswered_tasks"]), (1, 1, 1, 1, 0))
            lg = a["log"]
            self.assertEqual(lg["other_batches"], 1)                          # labels/rust/b002
            self.assertEqual(lg["other_workdirs"], 1)                         # /w/b002
            # records.jsonl: 2 in log 1, 1 in log 2 -> baseline 1, one beyond; _manifests: 1 each -> none
            self.assertEqual(lg["analyzer_output_beyond_baseline"], {r"records\.jsonl": 1, "/P[0-3]/": 1})
            self.assertEqual(lg["manifests_beyond_baseline"], {})
            self.assertEqual((a["verdict"], b["verdict"]), ("fail", "pass"))
            md = AU.markdown(res)
            self.assertIn("| b002 | lab2 |", md)


# ====================================================================== double labelling
def setup_double(d):
    """Two doubled regions in two batches; region 1: L1 and L2 agree on a site at line 3 and
    disagree on its class; L2 has an extra site at line 7. Region 2: identical labels."""
    regions = [{"language": "rust", "repo": "R", "commit": COMMIT, "stratum": "h", "pi_i": 0.5, "w_i": 2.0,
                "frame_domain": "H", "build_status": "ok", "full_arm": 1, "region_id": rid, "region_key": f"R|{rid}",
                "path": p, "kind": "function", "start": 1, "end": 10, "ranges": [[1, 10]], "code_lines": 10,
                "region_stratum": "T", "draw_stratum": "T", "M_g": 2, "m_g": 1, "pi_r_given_i": 0.5, "pi_r": 0.25,
                "site_weight": 4.0, "double": 1, "task_ids": [f"T{n}a", f"T{n}b"], "batches": ["b001", "b002"]}
               for n, (rid, p) in enumerate([("a.rs:1-10", "a.rs"), ("b.rs:1-10", "b.rs")], 1)]
    md = os.path.join(d, "_manifests", "rust")
    K.write_csv(os.path.join(md, "regions.csv"), regions)
    K.write_csv(os.path.join(md, "tasks.csv"),
                [{"task_id": "T1a", "region_key": "R|a.rs:1-10", "copy": 1, "batch": "b001"},
                 {"task_id": "T1b", "region_key": "R|a.rs:1-10", "copy": 2, "batch": "b002"},
                 {"task_id": "T2a", "region_key": "R|b.rs:1-10", "copy": 1, "batch": "b001"},
                 {"task_id": "T2b", "region_key": "R|b.rs:1-10", "copy": 2, "batch": "b002"}])
    L1 = [rec("a.rs", 3, repo="R", level="L", name="lab1", cls="single"),
          rec("b.rs", 4, repo="R", level="L", name="lab1", cls="random")]
    L2 = [rec("a.rs", 3, repo="R", level="L", name="lab2", cls="multipass"),
          rec("a.rs", 7, repo="R", level="L", name="lab2", fam="loop"),
          rec("b.rs", 4, repo="R", level="L", name="lab2", cls="random")]
    K.write_jsonl(os.path.join(d, "rust", "b001", "labels.jsonl"), L1)
    K.write_jsonl(os.path.join(d, "rust", "b002", "labels.jsonl"), L2)
    K.write_jsonl(os.path.join(d, "rust", "b001", "answers.jsonl"), [{"task_id": "T1a", "status": "labelled"},
                                                                     {"task_id": "T2a", "status": "labelled"}])
    K.write_jsonl(os.path.join(d, "rust", "b002", "answers.jsonl"), [{"task_id": "T1b", "status": "labelled"},
                                                                     {"task_id": "T2b", "status": "labelled"}])
    return md


class TestDoubleLabel(unittest.TestCase):
    def test_agreement_items_adjudication_error(self):
        with tempfile.TemporaryDirectory() as d:
            md = setup_double(d)
            adj = os.path.join(d, "_adjudication", "rust")
            res, items = DL.run("rust", d, md, adj)
            # status pairs over anchor unions: a.rs:3 site/site, a.rs:7 absent/site, b.rs:4 site/site -> 2/3
            self.assertAlmostEqual(res["status"]["raw"]["est"], 2 / 3)
            self.assertEqual(res["status"]["n"], 3)
            # needed class over site/site matches: single/multipass, random/random -> 1/2
            self.assertAlmostEqual(res["fields"]["needed_class"]["raw"]["est"], 0.5)
            self.assertEqual(len(items), 1)                                   # only region 1 disagrees
            groups = items[0]["groups_in_dispute"]
            self.assertEqual(groups, ["detection", "fields", "required"])   # needed_class; required.passes
            self.assertEqual(items[0]["L2"]["labeller"], "lab2")
            # decision: L2 is right
            K.write_jsonl(os.path.join(adj, "decisions.jsonl"), [{"item_id": items[0]["item_id"], "choose": "L2"}])
            s = AJ.apply("rust", d, md, adj)
            self.assertEqual(s["counts"], {"agreed": 1, "decided": 1, "unresolved": 0, "not answered by both": 0})
            ref = K.read_jsonl(os.path.join(adj, "reference", "labels.jsonl"))
            self.assertEqual(sorted((r["anchor"]["path"], r["anchor"]["line"]) for r in ref),
                             [("a.rs", 3), ("a.rs", 7), ("b.rs", 4)])
            out = DL.label_error("rust", d, md, os.path.join(adj, "reference"), adj)
            # copy 1 vs reference: a.rs:3 y0 -> y1 (multipass); a.rs:7 none -> y0 (loop, single);
            # b.rs:4 y1 -> y1 (random)
            self.assertEqual(sorted(map(tuple, out["pairs"])), [("none", "y0", "R"), ("y0", "y1", "R"), ("y1", "y1", "R")])
            em = out["error_model"]
            # sensitivity = P(obs y1 | true y1) = 1/2; specificity = P(obs y0 | true y0) = 0/1
            self.assertAlmostEqual(em["sens"], 0.5)
            self.assertAlmostEqual(em["spec"], 0.0)
            self.assertAlmostEqual(out["site_existence_factor_rn"], 3 / 2)     # true sites 3, seen 2
            self.assertAlmostEqual(out["disagreement_rate"], 2 / 3)


# ====================================================================== accuracy
class TestAccuracy(unittest.TestCase):
    def setUp(self):
        # one stratum, two repositories A (w 2) and B (w 4); A: regions a1 (pi .5), a2 (pi .25); B: b1 (pi 1)
        def reg(repo, rid, path, pi, w, build):
            return {"region_key": f"{repo}|{rid}", "repo": repo, "commit": COMMIT, "path": path, "ranges": [[1, 10]],
                    "pi_r_given_i": pi, "w_i": w, "stratum": "h", "N_h": None, "build_status": build,
                    "frame_domain": "H", "full_arm": 1, "slug": repo}
        self.regions = [reg("A", "a1", "a1.rs", 0.5, 2.0, "ok"), reg("A", "a2", "a2.rs", 0.25, 2.0, "ok"),
                        reg("B", "b1", "b1.rs", 1.0, 4.0, "failed")]
        self.labels = {"A|a1": [rec("a1.rs", 2, repo="A", level="L"), rec("a1.rs", 4, repo="A", level="L")],
                       "A|a2": [rec("a2.rs", 2, repo="A", level="L", cls="random")],
                       "B|b1": [rec("b1.rs", 2, repo="B", level="L"), rec("b1.rs", 5, repo="B", level="L",
                                                                          status="undetermined")]}
        self.records = {("A", "P1"): [rec("a1.rs", 2, repo="A"), rec("a1.rs", 9, repo="A"),
                                      rec("a2.rs", 2, repo="A", cls="single")],
                        ("B", "P1"): [rec("b1.rs", 2, repo="B"), rec("b1.rs", 5, repo="B")],
                        ("A", "F"): [rec("a1.rs", 2, repo="A", level="F")]}
        self.repos = AC.repos_from_regions(self.regions)

    def test_detection_weighted_and_unweighted(self):
        res = AC.run("rust", self.regions, self.labels, self.records, ["P1"], self.repos)
        d = res["levels"]["P1"]["detection"]
        p = d["site_only.precision"]
        # site only. a1: T {2, 9}, R {2, 4}, exact 1; a2: T {2}, R {2}, exact 1; b1: T {2, 5}, R {2}, exact 1
        # precision unweighted (1 + 1 + 1)/(2 + 1 + 2) = 3/5
        self.assertAlmostEqual(p["unweighted"], 3 / 5)
        # weighted: A: Y = 1/.5 + 1/.25 = 6, N = 2/.5 + 1/.25 = 8; B: Y = 1, N = 2
        # (2*6 + 4*1)/(2*8 + 4*2) = 16/24
        self.assertAlmostEqual(p["est"], 16 / 24)
        r = d["site_only.recall"]
        # recall: A: Y = 6, N = 2/.5 + 1/.25 = 8; B: Y = 1, N = 1 -> (12 + 4)/(16 + 4) = 0.8; unweighted 3/4
        self.assertAlmostEqual(r["est"], 0.8)
        self.assertAlmostEqual(r["unweighted"], 0.75)
        # undetermined as site adds b1:5 on both sides: B: Y = 2, N = 2 -> recall (12 + 8)/(16 + 8)
        self.assertAlmostEqual(d["undetermined_as_site.recall"]["est"], 20 / 24)
        # by build status (domain): failed = B only -> precision 1/2
        self.assertAlmostEqual(res["levels"]["P1"]["by_build_status"]["failed"]["site_only.precision"]["est"], 0.5)
        f = res["levels"]["P1"]["fields"]["needed_class"]
        # site/site matches: a1:2 single/single, a2:2 random/single, b1:2 single/single
        # weighted: A: Y = 1/.5 + 0 = 2, N = 1/.5 + 1/.25 = 6; B: Y = 1, N = 1 -> (4 + 4)/(12 + 4) = 0.5
        self.assertAlmostEqual(f["est"], 0.5)
        self.assertAlmostEqual(f["unweighted"], 2 / 3)
        conf = res["levels"]["P1"]["confusion_weighted"]["needed_class"]
        # site weights w/pi: a1 2/.5 = 4, a2 2/.25 = 8, b1 4/1 = 4
        self.assertEqual(conf, {"single": {"single": 8.0}, "random": {"single": 8.0}})

    def test_undetermined_prediction_view(self):
        reg = [{"region_key": "C|c1", "repo": "C", "commit": COMMIT, "path": "c.rs", "ranges": [[1, 10]],
                "pi_r_given_i": 1.0, "w_i": 1.0, "stratum": "h", "N_h": None, "build_status": "ok",
                "frame_domain": "H", "full_arm": 0, "slug": "c"}]
        labels = {"C|c1": [rec("c.rs", 2, repo="C", level="L"), rec("c.rs", 4, repo="C", level="L")]}
        records = {("C", "P1"): [rec("c.rs", 2, repo="C"), rec("c.rs", 4, repo="C", status="undetermined"),
                                 rec("c.rs", 6, repo="C", status="undetermined")]}
        d = AC.run("rust", reg, labels, records, ["P1"], AC.repos_from_regions(reg))["levels"]["P1"]
        det = d["detection"]
        # site only: T {2}, R {2, 4} -> precision 1/1, recall 1/2
        self.assertEqual((det["site_only.precision"]["unweighted"], det["site_only.recall"]["unweighted"]), (1.0, 0.5))
        # undetermined predictions as sites: T {2, 4, 6}, R {2, 4} -> precision 2/3, recall 2/2
        self.assertAlmostEqual(det["predicted_undetermined_as_site.precision"]["unweighted"], 2 / 3)
        self.assertAlmostEqual(det["predicted_undetermined_as_site.recall"]["unweighted"], 1.0)
        self.assertEqual(d["coverage_mechanism"], {"none": 1})

    def test_full_level_coverage_and_proxy_against_full(self):
        analysed = {"A": {"a1.rs"}}                       # a2.rs not in the build
        res = AC.run("rust", self.regions, self.labels, self.records, ["P1", "F"], self.repos, analysed)
        f = res["levels"]["F"]
        self.assertEqual((f["regions"], f["regions_outside_reach"]), (2, 1))
        self.assertEqual(f["coverage_mechanism"], {"analysed_files": 1})
        # the engine's file records instead: only a file with analysed false is outside
        recs = dict(self.records)
        recs[("A", "F")] = self.records[("A", "F")] + [
            {"schema_version": "2", "record_type": "file", "repo": "A", "commit": COMMIT, "path": "a2.rs",
             "language": "rust", "analysed": False, "reason": "not_in_build", "analyzer": {"name": "f", "version": "1",
                                                                                            "level": "F"}}]
        g = AC.run("rust", self.regions, self.labels, recs, ["F"], self.repos)["levels"]["F"]
        self.assertEqual((g["regions_outside_reach"], g["coverage_mechanism"]), (1, {"file_records": 1}))
        # recall over a1 only: R {2, 4}, exact 1 -> 1/2 (a2's label is outside reach, not a miss)
        self.assertAlmostEqual(f["detection"]["site_only.recall"]["unweighted"], 0.5)
        # outside reach share: a1 0 of 2, a2 1 of 1: weighted (0 + 1/.25)/(2/.5 + 1/.25) = 4/8
        self.assertAlmostEqual(f["detection"]["site_only.outside_reach_share"]["est"], 0.5)
        pv = res["levels"]["P1"]["against_full_level"]
        # inside A's regions: F {a1:2}; P1 {a1:2, a1:9, a2:2}; exact 1 -> precision 1/3, recall 1/1
        self.assertAlmostEqual(pv["precision"]["unweighted"], 1 / 3)
        self.assertAlmostEqual(pv["recall"]["unweighted"], 1.0)
        on = res["levels"]["P1"]["on_full_level_repositories"]["detection"]["site_only.precision"]
        self.assertAlmostEqual(on["unweighted"], 2 / 3)    # P1 on A only: (1 + 1)/(2 + 1)
        md = AC.markdown(res)
        self.assertIn("### Proxy against full level", md)


class TestCommandLines(unittest.TestCase):
    def test_layout_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            md = setup_double(d)
            K.write_jsonl(os.path.join(d, "rec", "r", "P1", "records.jsonl"),
                          [rec("a.rs", 3, repo="R"), rec("b.rs", 9, repo="R")])
            od = os.path.join(d, "acc")
            self.assertEqual(AC.main(["--lang", "rust", "--labels-root", d, "--records-root", os.path.join(d, "rec"),
                                      "--levels", "P1", "--out-dir", od]), 0)
            res = K.read_json(os.path.join(od, "accuracy.json"))
            det = res["levels"]["P1"]["detection"]
            # copy-1 labels (no reference yet): a.rs:3 and b.rs:4; records a.rs:3, b.rs:9 -> 1/2 and 1/2
            self.assertAlmostEqual(det["site_only.recall"]["unweighted"], 0.5)
            self.assertAlmostEqual(det["site_only.precision"]["unweighted"], 0.5)
            self.assertEqual(DL.main(["--lang", "rust", "--labels-root", d]), 0)
            self.assertTrue(os.path.exists(os.path.join(d, "_adjudication", "rust", "items.md")))
            self.assertEqual(AU.main(["--lang", "rust", "--labels-root", d, "--md", os.path.join(d, "a.md")]), 0)


class TestReferenceFrame(unittest.TestCase):
    UNIT = "glennib__hemli"

    @unittest.skipUnless(os.path.isdir("/home/user/research-work/pilot-units/rust/glennib__hemli") and
                         os.path.exists("/home/user/research-work/main-design/regions/rust/glennib__hemli.json.gz"),
                         "pilot checkout or reference frame not present")
    def test_same_regions_as_reference_implementation(self):
        ref = K.read_json(f"/home/user/research-work/main-design/regions/rust/{self.UNIT}.json.gz")
        recs = K.read_jsonl(f"/home/user/research-work/pilot-records/rust/{self.UNIT}/P1/records.jsonl.gz")
        out = BR.build("rust", ref["repo"], COMMIT, f"/home/user/research-work/pilot-units/rust/{self.UNIT}", [], recs)
        key = lambda r: (r["path"], r["start"], r["end"], r["kind"], r["stratum"])
        self.assertEqual(sorted(map(key, out["regions"])), sorted(map(key, ref["regions"])))


if __name__ == "__main__":
    unittest.main()
