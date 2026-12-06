"""Unit tests for the pilot analysis glue (hand-built inputs).
Run: python3 -I -m unittest discover -s pilot/analysis -p 'test_*.py'"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pilot_data as D    # noqa: E402
import run_analysis as R  # noqa: E402


def lab(line, col, notes="", part="part1", path="a.swift", repo="r", fam="library"):
    return {"repo": repo, "anchor": {"path": path, "line": line, "col": col, "ordinal": 0}, "notes": notes,
            "_part": part, "kind_family": fam}


def task_a(tid, line, col, path="a.swift", repo="r"):
    return tid, {"task_id": tid, "sample": "A", "repo": repo, "path": path, "line": line,
                 "anchor": {"path": path, "line": line, "col": col}, "akey": (path, line, col, 0)}


class TestAssign(unittest.TestCase):
    def test_exact_line_relocated_and_b(self):
        tasks = dict([task_a("A1", 10, 5), task_a("A2", 20, 7), task_a("A3", 40, 3), task_a("A4", 60, 1)])
        tasks["B1"] = {"task_id": "B1", "sample": "B", "repo": "r", "path": "a.swift", "start_line": 1, "end_line": 50}
        labels = {"part1": [lab(10, 5), lab(20, 11), lab(36, 9, notes="anchor-differs; loop owns the access")]}
        answers = {t: {"task_id": t, "status": "labelled", "_part": "part1"} for t in ("A1", "A2", "A3", "B1")}
        answers["A4"] = {"task_id": "A4", "status": "nosite", "_part": "part1"}
        a = D.assign(tasks, labels, answers)
        self.assertEqual(a["A1"]["match"], "exact")
        self.assertEqual(a["A2"]["match"], "line")
        self.assertEqual(a["A3"]["match"], "relocated")       # line 36, marked anchor-differs
        self.assertEqual(a["A3"]["labels"][0]["anchor"]["line"], 36)
        self.assertEqual(a["A4"]["status"], "nosite")
        self.assertEqual(len(a["B1"]["labels"]), 3)          # every label anchored in lines 1..50

    def test_part_preference(self):
        tasks = dict([task_a("A1", 10, 5)])
        labels = {"part1": [lab(10, 5, part="part1")], "part2": [dict(lab(10, 5, part="part2"), x=2)]}
        answers = {"A1": {"task_id": "A1", "status": "labelled", "_part": "part2"}}
        self.assertEqual(D.assign(tasks, labels, answers)["A1"]["labels"][0]["_part"], "part2")


class TestRatio(unittest.TestCase):
    def test_wratio(self):
        # clusters a: w 1 hit, w 3 miss; b: w 2 hit -> (1 + 2)/(1 + 3 + 2) = 0.5 ; unweighted 2/3
        w = R.wratio([("a", 1, 1), ("a", 3, 0), ("b", 2, 1)], B=50)
        self.assertAlmostEqual(w["est"], 0.5)
        self.assertAlmostEqual(w["unweighted"], 2 / 3)
        self.assertEqual(w["clusters"], 2)


class TestSplits(unittest.TestCase):
    def test_example_dir_split(self):
        r1 = {"anchor": {"path": "Examples/App/x.swift"}, "context": {"code_role": "example"}, "stages": [], "sources": []}
        r2 = {"anchor": {"path": "Examples/App/x.swift"}, "context": {"code_role": "src"}, "stages": [], "sources": []}
        self.assertTrue(R.known_split(r1, r2, R.pair_fields(r1, r2)))


if __name__ == "__main__":
    unittest.main()
