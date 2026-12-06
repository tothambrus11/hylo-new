"""C++ pilot run (pilot/run-protocol.md): eligibility screening, P0-P3 on eligible units, F on eligible
phase-2 candidates; facts and run.json stored per unit and level. The engine is not run (D-014).

  <venv>/bin/python -I pilot_cpp.py [--units pilot/units.csv] [--checkouts DIR] [--out DIR] [--only slug,...]

Scheduling: at most two slots run at once; P0-P3 tasks take one slot each, an F task takes both and
builds with two parallel jobs. Each task is skipped when its run.json already exists (resumable).
"""
import argparse
import concurrent.futures as cf
import csv
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CPP = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(CPP, "..", ".."))
COMMON = os.path.join(ROOT, "analyzers", "common")
sys.path.insert(0, CPP)
sys.path.insert(0, COMMON)

from cppfe.repo import list_files, submodule_paths, in_submodule  # noqa: E402
from cppfe.syntax import file_fact  # noqa: E402
from engine import context as ectx  # noqa: E402  (the codebook's context rules, read-only use)

SRC_EXT = (".cpp", ".cc", ".cxx", ".c++", ".C", ".cp", ".ino")
HDR_ALWAYS = (".hpp", ".hh", ".hxx", ".h++", ".ipp", ".tpp", ".inl", ".tcc")
CXX_TOKENS = re.compile(rb"\bnamespace\s+[A-Za-z_{]|\btemplate\s*<|\bclass\s+[A-Za-z_]\w*\s*[:{]|\bstd::|\bpublic:|\bprivate:")
L_MIN = 300


class _R:
    def add(self, *a):
        pass

    def use(self, *a):
        pass


def is_cpp_file(rel, data):
    """Per-file extension rule used for screening (protocol E12/E4): C++ sources, C++-only header
    extensions, and `.h` headers that contain a C++-only token (namespace, template, class with a
    body or base, std::, access specifiers). `.c` files are C, not C++."""
    if rel.endswith(SRC_EXT) or rel.endswith(HDR_ALWAYS):
        return True
    if rel.endswith(".h"):
        return bool(CXX_TOKENS.search(data))
    return False


def norm_hash(data):
    """Content hash with comments and whitespace removed (design 5.1)."""
    t = re.sub(rb"/\*.*?\*/", b"", data, flags=re.S)
    t = re.sub(rb"//[^\n]*", b"", t)
    t = re.sub(rb"\s+", b"", t)
    return hashlib.sha256(t).hexdigest()


def screen(co):
    files = list_files(co)
    subs = submodule_paths(co)
    out = {"files": 0, "lines": 0, "vendored_lines": 0, "generated_lines": 0, "hashes": set()}
    for rel in files:
        try:
            data = open(os.path.join(co, rel), "rb").read()
        except OSError:
            continue
        if not is_cpp_file(rel, data):
            continue
        n = sum(1 for line in data.split(b"\n") if line.strip())
        ff = file_fact(rel, data, [], in_submodule(rel, subs))
        v = ectx.vendored(rel, ff, _R(), _R())
        g = ectx.generated(rel, ff, _R(), _R())
        out["files"] += 1
        out["lines"] += n
        if v:
            out["vendored_lines"] += n
        elif g:
            out["generated_lines"] += n
        if not v and not g:
            out["hashes"].add(norm_hash(data))
    out["kept_lines"] = out["lines"] - out["vendored_lines"] - out["generated_lines"]
    return out


def jaccard(a, b):
    return len(a & b) / len(a | b) if a or b else 0.0


class Slots:
    def __init__(self, n=2):
        self.n, self.c = n, threading.Condition()

    def take(self, k):
        with self.c:
            while self.n < k:
                self.c.wait()
            self.n -= k

    def give(self, k):
        with self.c:
            self.n += k
            self.c.notify_all()


def validate_facts(path):
    import jsonschema
    schema = json.load(open(os.path.join(COMMON, "ir.schema.json")))
    v = jsonschema.Draft202012Validator(schema)
    n = bad = 0
    first = None
    with open(path) as f:
        for line in f:
            if not line.strip():
                continue
            n += 1
            errs = list(v.iter_errors(json.loads(line)))
            if errs:
                bad += 1
                if first is None:
                    first = jsonschema.exceptions.best_match(errs).message[:200]
    return {"facts": n, "invalid": bad, "first_error": first}


def run_level(unit, slug, co, level, out_root, slots, py):
    d = os.path.join(out_root, slug, level)
    if os.path.exists(os.path.join(d, "run.json")):
        return
    os.makedirs(d, exist_ok=True)
    k = 2 if level == "F" else 1
    slots.take(k)
    try:
        work = os.path.join(out_root, "_work", f"{slug}-{level}")
        shutil.rmtree(work, ignore_errors=True)
        facts = os.path.join(work, "facts.jsonl")
        cmd = [os.path.join(CPP, "analyze"), "--level", level, "--repo", co, "--repo-id", unit["unit_key"],
               "--commit", unit["head_sha"], "--out", os.path.join(work, "unused.jsonl"),
               "--run-meta", os.path.join(d, "run.json.tmp"), "--work", work, "--keep-facts", facts, "--facts-only",
               "--jobs", "2", "--build-timeout", "1200", "--extract-budget", "600"]
        if level == "F" and unit["frame_source"] in ("conan", "vcpkg"):
            cmd += ["--registry", unit["frame_source"], "--packages", unit["package_names"]]
        t0 = time.time()
        try:
            subprocess.run(cmd, timeout=3 * 3600 if level == "F" else 2 * 3600, capture_output=True)
        except subprocess.TimeoutExpired:
            pass
        meta = {}
        if os.path.exists(os.path.join(d, "run.json.tmp")):
            meta = json.load(open(os.path.join(d, "run.json.tmp")))
            os.remove(os.path.join(d, "run.json.tmp"))
        else:
            meta = {"level": level, "error": "analyzer did not finish", "wall_seconds": round(time.time() - t0, 1)}
        if os.path.exists(facts):
            meta["facts_validation"] = validate_facts(facts)
            with open(facts, "rb") as fi, gzip.open(os.path.join(d, "facts.jsonl.gz"), "wb") as fo:
                shutil.copyfileobj(fi, fo)
        log = os.path.join(work, f"log.{level}.txt")
        if level in ("P3", "F") and os.path.exists(log):
            shutil.copy(log, os.path.join(d, "build.log"))
        meta["unit_key"] = unit["unit_key"]
        meta["work_dir"] = "(deleted)"
        with open(os.path.join(d, "run.json"), "w") as f:
            json.dump(meta, f, indent=2)
        shutil.rmtree(work, ignore_errors=True)
    finally:
        slots.give(k)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", default=os.path.join(ROOT, "pilot", "units.csv"))
    ap.add_argument("--checkouts", default="/home/user/research-work/pilot-units/cpp")
    ap.add_argument("--out", default="/home/user/research-work/pilot-runs/cpp")
    ap.add_argument("--only", default=None)
    ap.add_argument("--levels", default="P0,P1,P2,P3,F")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rows = sorted([r for r in csv.DictReader(open(a.units)) if r["language"] == "cpp"], key=lambda r: int(r["draw_order"]))
    co_out = {}
    for line in open(os.path.join(a.checkouts, "checkout.tsv")).read().splitlines()[1:]:
        p = line.split("\t")
        co_out[p[1]] = (p[3], p[4] if len(p) > 4 else "")
    # screening, in draw order (E3 compares with earlier units)
    scr_path = os.path.join(a.out, "screening.json")
    screening = json.load(open(scr_path)) if os.path.exists(scr_path) else {}
    earlier = []
    for r in rows:
        slug = "__".join(r["repository_url"].rstrip("/").split("/")[-2:]).lower()
        co = os.path.join(a.checkouts, slug)
        res = {"slug": slug, "checkout": co_out.get(slug, ("NR-clone", "not attempted"))[0]}
        if res["checkout"] == "OK":
            s = screen(co)
            res.update({k: s[k] for k in ("files", "lines", "vendored_lines", "generated_lines", "kept_lines")})
            dup = None
            for (es, eh) in earlier:
                if s["hashes"] and jaccard(s["hashes"], eh) >= 0.8:
                    dup = es
                    break
            if s["files"] == 0:
                res["eligibility"] = "INEL-E12"
            elif s["kept_lines"] < L_MIN:
                res["eligibility"] = "INEL-E4" if s["lines"] < L_MIN else "INEL-E7"
            elif dup:
                res["eligibility"] = "INEL-E3"
                res["duplicate_of"] = dup
            else:
                res["eligibility"] = "OK"
            earlier.append((slug, s["hashes"]))
        else:
            res["eligibility"] = "not screened"
        screening[r["unit_key"]] = res
        print(slug, res.get("eligibility"), res.get("kept_lines"), file=sys.stderr)
    json.dump(screening, open(scr_path, "w"), indent=1)
    only = set(a.only.split(",")) if a.only else None
    levels = a.levels.split(",")
    slots = Slots(2)
    tasks = []
    for r in rows:
        sc = screening[r["unit_key"]]
        if sc["eligibility"] != "OK" or (only and sc["slug"] not in only):
            continue
        co = os.path.join(a.checkouts, sc["slug"])
        for L in levels:
            if L == "F" and r["phase2_candidate"] != "1":
                continue
            tasks.append((r, sc["slug"], co, L))
    # cheap levels first, then P3, then F
    order = {"P0": 0, "P1": 0, "P2": 0, "P3": 1, "F": 2}
    tasks.sort(key=lambda t: (order[t[3]], int(t[0]["draw_order"])))
    with cf.ThreadPoolExecutor(max_workers=2) as ex:
        futs = [ex.submit(run_level, r, slug, co, L, a.out, slots, sys.executable) for (r, slug, co, L) in tasks]
        for f in cf.as_completed(futs):
            f.result()
    print("PILOT DONE", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
