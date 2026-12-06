"""Context rules: R-CTX-ROLE, R-CTX-VENDOR, R-CTX-GEN, R-CTX-HEADER, R-CTX-MACRO (codebook section 3)."""
import fnmatch
import os
import re

from .facts import lmax, lv

TEST_SEG = {"test", "tests", "Tests", "testing", "spec", "__tests__", "unittest", "unittests"}
TEST_FILE = ["*_test.*", "*_tests.*", "test_*.*", "*Tests.swift", "*_unittest.*"]
BENCH_SEG = {"bench", "benches", "benchmark", "benchmarks", "Benchmarks"}
EX_SEG = {"example", "examples", "samples", "demo", "demos", "tutorial", "tutorials"}
DOC_SEG = {"docs", "doc"}
VENDOR_SEG = {"vendor", "third_party", "third-party", "thirdparty", "external", "extern", "deps", "node_modules", "Pods",
              "Carthage"}
GEN_NAMES = ["*.pb.cc", "*.pb.h", "*_pb2.*", "*.g.*", "*_generated.*", "*.generated.swift"]
GEN_DIRS = {"build", "target", ".build", "out"}
GEN_RE = re.compile(r"generated", re.I)
GEN_CO = re.compile(r"do not edit|automatically|@generated", re.I)
HEADER_EXT = (".h", ".hh", ".hpp", ".hxx", ".inl", ".ipp")


def code_role(path, file_fact, site, lang, table, rules, res):
    segs = path.split("/")
    dirs, name = segs[:-1], segs[-1]
    role, used = None, "P0"
    # build configuration wins when known (P3/F)
    br = (file_fact or {}).get("build_role")
    if isinstance(br, dict) and br.get("value"):
        role, used = br["value"], lv(br)
    if role is None:
        if any(d in TEST_SEG for d in dirs) or any(fnmatch.fnmatch(name, p) for p in TEST_FILE):
            role = "test"
        elif lang == "julia" and path.endswith("test/runtests.jl"):
            role = "test"
        elif any(d in BENCH_SEG for d in dirs):
            role = "bench"
        elif any(d in EX_SEG for d in dirs):
            role = "example"
        elif name in ("build.rs", "Package.swift") or path.endswith("deps/build.jl") or name == "CMakeLists.txt":
            role = "build"
        elif any(d in DOC_SEG for d in dirs):
            role = "doc"
    if role is None:
        ctx = site.get("context") or {}
        attrs = ctx.get("enclosing_attrs") or []
        if attrs:
            if any(a in table.t.get("test_attrs", []) for a in attrs):
                role, used = "test", lv(ctx)
            elif any(a in table.t.get("bench_attrs", []) for a in attrs):
                role, used = "bench", lv(ctx)
        if role is None and lang == "julia" and file_fact:
            if any(p.endswith("test/runtests.jl") for p in file_fact.get("included_by", [])):
                role, used = "test", lv(file_fact)
    if role is None:
        role = "src"
    rules.add("R-CTX-ROLE")
    res.use("context", used)
    return role


def vendored(path, file_fact, rules, res):
    segs = path.split("/")[:-1]
    v = any(s in VENDOR_SEG for s in segs) and not path.endswith("deps/build.jl")
    if ".build/checkouts" in path:
        v = True
    if file_fact and file_fact.get("is_submodule"):
        v = True
    iu = (file_fact or {}).get("identical_upstream")
    if isinstance(iu, dict) and iu.get("value"):
        v = True
        res.use("context", lv(iu))
    rules.add("R-CTX-VENDOR")
    return v


def generated(path, file_fact, rules, res):
    g = False
    for c in (file_fact or {}).get("head_comments", []) or []:
        if GEN_RE.search(c) and GEN_CO.search(c):
            g = True
    name = path.split("/")[-1]
    if any(fnmatch.fnmatch(name, p) for p in GEN_NAMES):
        g = True
    segs = path.split("/")[:-1]
    if any(s in GEN_DIRS or s.startswith("cmake-build-") for s in segs):
        g = True
    if (file_fact or {}).get("sibling_templates"):
        g = True
    rules.add("R-CTX-GEN")
    return g


def header(path, file_fact, lang, rules):
    if lang != "cpp":
        return None
    inc = (file_fact or {}).get("included_by")
    if inc:
        rules.add("R-CTX-HEADER")
        return True
    return False


def build_context(site, file_fact, lang, table, rules, res, generic=None, text_op=None):
    path = site["anchor"]["path"]
    ctx = {"code_role": code_role(path, file_fact, site, lang, table, rules, res),
           "macro": "none", "vendored": vendored(path, file_fact, rules, res),
           "generated": generated(path, file_fact, rules, res)}
    res.use("context", lv(file_fact) if file_fact else "P0")
    m = ((site.get("context") or {}).get("macro") or {})
    if m.get("role") in ("argument", "body"):
        ctx["macro"] = m["role"]
        if m.get("name"):
            ctx["macro_name"] = m["name"]
        rules.add("R-CTX-MACRO")
        res.use("context", lv(site.get("context")))
    h = header(path, file_fact, lang, rules)
    if h is not None:
        ctx["header"] = h
    if generic is not None:
        ctx["generic"] = generic
    if text_op:
        ctx["text_op"] = True
    return ctx
