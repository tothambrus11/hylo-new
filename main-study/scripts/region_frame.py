"""Region frame for the main study (main-study/region-frame.md), tested on the pilot checkouts.

Definition (operational, all four languages):
  * A **function region** is the span of an outermost function-like definition: from the first
    line of its signature to its closing line. Nested functions, closures, lambdas and local
    types belong to the enclosing function region. Methods are outermost when their type body is
    not itself inside a function. C++/Rust/Swift: a brace body whose header is a function
    signature (C++: header with a parameter list, not a control statement, class/namespace/enum
    or initialiser; Rust: header with `fn`; Swift: `func`, `init`, `deinit`, `subscript`,
    accessor blocks and computed-property bodies). Julia: `function`/`macro` ... `end` blocks
    and one-statement short-form definitions `f(x) = ...`.
  * A **block region** groups the in-scope code lines of a file that lie outside every function
    region into consecutive blocks of B = 50 code lines (top-level code, type bodies, scripts).
  * Long functions: a function region with more than CAP = 200 code lines is split into
    ceil(len/CAP) consecutive parts of near-equal code-line counts; the labeller sees the whole
    function (D-003 scope) and labels the sites anchored in the part.
  * Code line = non-blank line that is not only comment; in-scope file = the language's
    extensions outside vendored and build-output paths (analyzers/common/sample_sites.py rules).
Every in-scope code line belongs to exactly one region.

Proxy strata per region from the syntax-level (P1) records in primary scope anchored in it:
  R  at least one predicted traversal site with class multipass or bidirectional (rare classes)
  T  at least one predicted traversal site (other classes)
  A  predicted access sites only
  N  no predicted site
The pilot's 50-line blocks (the regions that were labelled, D-015) get the same strata, for the
variance-reduction estimate in variance.py.

This is a reference implementation for testing the definition, not a parser: the front ends
must emit the spans themselves (region-frame.md lists the fact). Output (bulk) goes to
/home/user/research-work/main-design/regions/<language>/<slug>.json.gz and a summary to
main-study/out/region_frame.json.
Run: python3 -I main-study/scripts/region_frame.py [--lang cpp] [--jobs 2]
"""
import argparse
import gzip
import json
import os
import re
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
sys.path.insert(0, os.path.join(C.ROOT, "analyzers", "common"))
import sample_sites as SS  # noqa: E402

B = 50
CAP = 200
REGION_DIR = os.path.join(C.WORK, "regions")

# --------------------------------------------------------------------------- tokenisers

_BRACE_COMMON = r"""
 (?P<lc>//[^\n]*)
|(?P<bc>/\*.*?\*/)
|(?P<nl>\n)
|(?P<ws>[ \t\r\f\v]+)
|(?P<id>[A-Za-z_][A-Za-z0-9_]*)
|(?P<num>[0-9][0-9A-Za-z_.']*)
|(?P<p>::|->|[{}()\[\];,=<>:?&|.#~!+\-*/%^@'"`\\$])
"""
CPP_STR = r"""(?P<str>R"(?P<delim>[^(\s]{0,16})\(.*?\)(?P=delim)"|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])+')"""
RUST_STR = r"""(?P<str>b?r(?P<h>\#*)".*?"(?P=h)|b?"(?:\\.|[^"\\])*"|b?'(?:\\.|[^'\\\n])'|'\\u\{[0-9a-fA-F]+\}')"""
SWIFT_STR = r"""(?P<str>(?P<h>\#*)\"\"\".*?\"\"\"(?P=h)|(?P<h2>\#*)"(?:\\.|[^"\\\n])*"(?P=h2))"""

TOK = {
    "cpp": re.compile(CPP_STR + "|" + _BRACE_COMMON, re.S | re.X),
    "rust": re.compile(RUST_STR + "|" + _BRACE_COMMON, re.S | re.X),
    "swift": re.compile(SWIFT_STR + "|" + _BRACE_COMMON, re.S | re.X),
}
JL_TOK = re.compile(r"""
 (?P<bc>\#=.*?=\#)
|(?P<lc>\#[^\n]*)
|(?P<str>\"\"\"(?:\\.|[^\\])*?\"\"\"|"(?:\\.|[^"\\])*"|`(?:\\.|[^`\\])*`|(?<![\w)\]}'.])'(?:\\[^']{1,10}|[^\\'\n])')
|(?P<nl>\n)
|(?P<ws>[ \t\r\f\v]+)
|(?P<id>[A-Za-z_\u00a0-\uffff][A-Za-z0-9_!\u00a0-\uffff]*)
|(?P<num>[0-9][0-9A-Za-z_.]*)
|(?P<p>[()\[\]{};,=<>:?&|.'@$+\-*/%^~!\\])
""", re.S | re.X)

CPP_NOTFUNC_FIRST = {"if", "for", "while", "switch", "catch", "do", "else", "return", "case", "namespace", "class",
                     "struct", "union", "enum", "extern", "typedef", "using", "throw", "new", "delete", "sizeof",
                     "decltype", "static_assert", "co_return", "goto", "try"}
SWIFT_FUNC_KW = {"func", "init", "deinit", "subscript"}
SWIFT_ACCESSORS = {"get", "set", "willSet", "didSet", "_modify", "_read", "modify", "read"}
SWIFT_TYPE_KW = {"class", "struct", "enum", "extension", "protocol", "actor"}
JL_OPEN = {"function", "macro", "if", "for", "while", "begin", "let", "try", "do", "struct", "module", "baremodule",
           "quote"}


def tokens(text, lang):
    """Yields (line, kind, value) for code tokens; also returns the set of lines carrying code."""
    rx = JL_TOK if lang == "julia" else TOK[lang]
    line = 1
    code_lines = set()
    out = []
    pos = 0
    n = len(text)
    while pos < n:
        m = rx.match(text, pos)
        if not m:
            ch = text[pos]
            if ch == "\n":
                line += 1
            else:
                code_lines.add(line)
                out.append((line, "p", ch))
            pos += 1
            continue
        kind = m.lastgroup
        if kind in ("delim", "h", "h2"):
            kind = "str"
        v = m.group(0)
        if kind == "nl":
            line += 1
        elif kind in ("lc", "bc", "ws"):
            line += v.count("\n")
        else:
            if kind == "str":
                for k in range(v.count("\n") + 1):
                    code_lines.add(line + k)
                out.append((line, "str", ""))
                line += v.count("\n")
            else:
                code_lines.add(line)
                out.append((line, kind, v))
        pos = m.end()
    return out, code_lines


# --------------------------------------------------------------------------- span finders

def brace_functions(toks, lang):
    spans = []
    stack = []          # entries: "func" or "other"
    header = []         # tokens since the last ; { } at this level
    func_depth = 0
    for k, (ln, kind, v) in enumerate(toks):
        if kind == "p" and v == "{":
            isf = False
            if func_depth == 0:
                isf = _is_func_header(header, lang, stack)
            if isf:
                start = header[0][0] if header else ln
                stack.append(("func", start))
                func_depth += 1
            else:
                stack.append(("other", ln))
            header = []
        elif kind == "p" and v == "}":
            if stack:
                t, start = stack.pop()
                if t == "func":
                    func_depth -= 1
                    if func_depth == 0:
                        spans.append((start, ln))
            header = []
        elif kind == "p" and v == ";":
            header = []
        else:
            if kind == "p" and v == "#" and lang == "cpp":
                header = []          # preprocessor directive resets the header
                continue
            header.append((ln, kind, v))
            if len(header) > 400:
                header = header[-400:]
    return spans


def _is_func_header(h, lang, stack):
    if not h:
        return False
    vals = [v for _, _, v in h]
    ids = [v for _, kind, v in h if kind == "id"]
    if lang == "rust":
        return "fn" in ids
    if lang == "swift":
        if any(v in SWIFT_FUNC_KW for v in ids):
            return True
        if len(vals) == 1 and vals[0] in SWIFT_ACCESSORS:
            return True
        # computed property: var x: T {   (no '=' in the header), at type scope
        if "var" in ids and "=" not in vals and ":" in vals and vals[-1] not in ("in",):
            return True
        if vals[-1] in SWIFT_ACCESSORS and len(vals) <= 3:
            return True
        return False
    # cpp
    first = next((v for v in vals if v not in ("template", "inline", "static", "constexpr", "virtual", "explicit")), "")
    if first in CPP_NOTFUNC_FIRST or vals[0] in CPP_NOTFUNC_FIRST:
        # `extern "C" {` and `namespace x {`; template<...> class X { ...
        return False
    if any(v in ("class", "struct", "union", "enum", "namespace") for v in ids[:6]) and ")" not in vals[-3:]:
        return False
    if "(" not in vals:
        return False
    # '=' at paren depth 0 before the first '(' means an initialiser (lambda or brace-init)
    depth = 0
    for v in vals:
        if v == "(":
            break
        if v in ("<",):
            depth += 1
        elif v in (">",):
            depth -= 1
        elif v == "=" and depth <= 0:
            return False
    last = vals[-1]
    if last in (")", "const", "override", "final", "noexcept", "volatile", "&", "mutable", "]", "try") or \
            last.isidentifier() or last == ">":
        # control flow on the same header line (e.g. `else if (x) {`) is excluded above
        if vals[0] in (",", "?", ":") and "(" not in vals[:2]:
            return False
        return True
    return False


SHORT_DEF = re.compile(r"^\s*(?:@\w+\s+)*(?:function\s+)?(?:[\w.!]+|\([^)]*\))(?:\{[^}]*\})?\(.*\)\s*(?:::\s*[^=]+?)?\s*(?:where\b[^=]*)?=(?![=>])")


def julia_functions(toks, text_lines):
    spans = []
    stack = []           # block keywords
    depth = 0            # () [] {} depth
    fstart = None
    last_kind = None
    prev_val = None
    # short-form detection on statement starts at top level of blocks
    starts = set()
    for k, (ln, kind, v) in enumerate(toks):
        if kind == "p" and v in "([{":
            depth += 1
        elif kind == "p" and v in ")]}":
            depth = max(0, depth - 1)
        elif kind == "id" and depth == 0:
            if v in JL_OPEN and not (prev_val == "." or prev_val == ":"):
                if v in ("function", "macro") and fstart is None:
                    fstart = (ln, len(stack))
                stack.append(v)
            elif v in ("struct",):
                stack.append(v)
            elif v == "end":
                if stack:
                    stack.pop()
                    if fstart is not None and len(stack) == fstart[1]:
                        spans.append((fstart[0], ln))
                        fstart = None
        prev_val = v
        last_kind = kind
    # short-form one-line definitions outside function spans
    infunc = set()
    for s, e in spans:
        infunc.update(range(s, e + 1))
    for i, t in enumerate(text_lines, 1):
        if i in infunc:
            continue
        if SHORT_DEF.match(t) and not t.lstrip().startswith(("if ", "elseif ", "while ", "for ", "return ", "const ", "global ", "local ")):
            # extend while brackets are open
            bal = t.count("(") + t.count("[") - t.count(")") - t.count("]")
            e = i
            while (bal > 0 or _continues(text_lines[e - 1])) and e < len(text_lines):
                e += 1
                bal += text_lines[e - 1].count("(") + text_lines[e - 1].count("[") - text_lines[e - 1].count(")") - text_lines[e - 1].count("]")
            spans.append((i, e))
            infunc.update(range(i, e + 1))
    return sorted(spans)


def _continues(t):
    t = t.split("#")[0].rstrip()
    return t.endswith(("=", "||", "&&", "?", ":", ",", "+", "-", "*", "/", "->", "(", "["))


# --------------------------------------------------------------------------- regions

def file_regions(path, rel, lang):
    """Returns (regions, line -> local region index, code lines, non-blank lines)."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return [], {}, 0, 0
    lines = text.split("\n")
    if len(text) > 3_000_000:      # file-size cap (D-023); such files become blocks only
        code = {i for i, t in enumerate(lines, 1) if t.strip()}
        spans = []
    else:
        toks, code = tokens(text, lang)
        spans = julia_functions(toks, lines) if lang == "julia" else brace_functions(toks, lang)
    nonblank = sum(1 for t in lines if t.strip())
    regs, lmap = [], {}
    covered = set()
    for s, e in spans:
        cl = sorted(x for x in code if s <= x <= e)
        covered.update(range(s, e + 1))
        if not cl:
            continue
        nparts = max(1, -(-len(cl) // CAP))
        size = -(-len(cl) // nparts)
        bounds = []
        for p in range(nparts):
            part = cl[p * size:(p + 1) * size]
            if part:
                bounds.append(part)
        for p, part in enumerate(bounds):
            lo = s if p == 0 else part[0]
            hi = e if p == len(bounds) - 1 else bounds[p + 1][0] - 1
            idx = len(regs)
            regs.append({"path": rel, "kind": "function" if len(bounds) == 1 else "function-part",
                         "start": lo, "end": hi, "fstart": s, "fend": e, "code_lines": len(part),
                         "part": p, "nparts": len(bounds)})
            for x in range(lo, hi + 1):
                lmap[x] = idx
    rest = sorted(x for x in code if x not in covered)
    for k in range(0, len(rest), B):
        blk = rest[k:k + B]
        idx = len(regs)
        regs.append({"path": rel, "kind": "block", "start": blk[0], "end": blk[-1], "code_lines": len(blk)})
        for x in blk:
            lmap[x] = idx
    return regs, lmap, len(code), nonblank


def repo_frame(args):
    lang, unit = args
    root = os.path.join(C.CHECKOUTS, lang, unit["slug"])
    if not os.path.isdir(root):
        return unit["repo"], None
    regs, code_total, nonblank_total = [], 0, 0
    linemap = {}
    nfiles = 0
    for dp, dns, fs in os.walk(root):
        dns[:] = sorted(d for d in dns if d != ".git")
        for f in sorted(fs):
            rel = os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/")
            if not SS._in_scope_file(rel, lang):
                continue
            fr, lm, c, nb = file_regions(os.path.join(dp, f), rel, lang)
            off = len(regs)
            regs += fr
            for x, i in lm.items():
                linemap[(rel, x)] = off + i
            code_total += c
            nonblank_total += nb
            nfiles += 1
    # proxy counts per region from P1 records (primary scope)
    for r in regs:
        r.update({"p_trav": 0, "p_above": 0, "p_rare": 0, "p_access": 0})
    rec_stats = Counter()
    blocks50 = defaultdict(lambda: {"p_trav": 0, "p_above": 0, "p_rare": 0, "p_access": 0})
    for rec in C.iter_level_records(lang, unit["slug"], "P1"):
        ctx = rec.get("context") or {}
        if ctx.get("vendored") or ctx.get("generated"):
            continue
        a = rec.get("anchor") or {}
        p, ln = a.get("path"), a.get("line")
        fam = rec.get("kind_family")
        trav = fam in C.TRAVERSAL
        cls = C.V.needed_class(rec)
        hit = linemap.get((p, ln))
        fn = rec.get("function") or ""
        rec_stats["records"] += 1
        if hit is None:
            rec_stats["outside_any_region"] += 1
        else:
            kind = regs[hit]["kind"]
            top = fn in ("<toplevel>", "")
            lam = fn.startswith("#") or fn.startswith("<anon") or fn.startswith("closure")
            who = "toplevel" if top else ("lambda" if lam else "function")
            rec_stats[f"{who}_record_in_{'block' if kind == 'block' else 'function'}"] += 1
        targets = [regs[hit]] if hit is not None else []
        b = blocks50[(p, ((ln - 1) // B) * B + 1)]
        targets.append(b)
        for t in targets:
            if trav:
                t["p_trav"] += 1
                if cls in ("multipass", "bidirectional", "random"):
                    t["p_above"] += 1
                if cls in ("multipass", "bidirectional"):
                    t["p_rare"] += 1
            elif fam == "access":
                t["p_access"] += 1
    for r in regs:
        r["stratum"] = stratum_of(r)
    # pilot 50-line blocks: in-scope non-blank lines per aligned block (sample-B frame)
    b50 = []
    for dp, dns, fs in os.walk(root):
        dns[:] = sorted(d for d in dns if d != ".git")
        for f in sorted(fs):
            rel = os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/")
            if not SS._in_scope_file(rel, lang):
                continue
            cnt = Counter()
            try:
                with open(os.path.join(dp, f), encoding="utf-8", errors="replace") as fh:
                    for n, t in enumerate(fh, 1):
                        if t.strip():
                            cnt[((n - 1) // B) * B + 1] += 1
            except OSError:
                continue
            for s, c in cnt.items():
                bb = dict(blocks50.get((rel, s), {"p_trav": 0, "p_above": 0, "p_rare": 0, "p_access": 0}))
                bb.update({"path": rel, "start": s, "len": c})
                bb["stratum"] = stratum_of(bb)
                b50.append(bb)
    os.makedirs(os.path.join(REGION_DIR, lang), exist_ok=True)
    with gzip.open(os.path.join(REGION_DIR, lang, unit["slug"] + ".json.gz"), "wt") as f:
        json.dump({"repo": unit["repo"], "regions": regs, "blocks50": b50, "code_lines": code_total,
                   "nonblank": nonblank_total, "files": nfiles, "rec_stats": rec_stats}, f)
    return unit["repo"], summarise(regs, b50, code_total, nonblank_total, nfiles, rec_stats)


def stratum_of(r):
    if r["p_rare"] > 0:
        return "R"
    if r["p_trav"] > 0:
        return "T"
    if r["p_access"] > 0:
        return "A"
    return "N"


def summarise(regs, b50, code_total, nonblank, nfiles, rec_stats):
    sizes = [r["code_lines"] for r in regs]
    kinds = Counter(r["kind"] for r in regs)
    cl_by_kind = Counter()
    for r in regs:
        cl_by_kind[r["kind"]] += r["code_lines"]
    strata = Counter(r["stratum"] for r in regs)
    cl_by_stratum = Counter()
    for r in regs:
        cl_by_stratum[r["stratum"]] += r["code_lines"]
    return {"regions": len(regs), "kinds": dict(kinds), "code_lines": code_total, "nonblank": nonblank, "files": nfiles,
            "covered_code_lines": sum(sizes), "code_lines_by_kind": dict(cl_by_kind), "sizes": sizes,
            "strata": dict(strata), "code_lines_by_stratum": dict(cl_by_stratum), "rec_stats": dict(rec_stats),
            "b50_strata": dict(Counter(b["stratum"] for b in b50)), "b50_n": len(b50),
            "p_trav_by_stratum": {s: sum(r["p_trav"] for r in regs if r["stratum"] == s) for s in "RTAN"}}


def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    return xs[min(len(xs) - 1, int(q * (len(xs) - 1) + 0.5))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", action="append")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    langs = a.lang or C.LANGS
    allsum = {}
    p = os.path.join(C.OUT, "region_frame.json")
    if os.path.exists(p):
        allsum = json.load(open(p))
    for lang in langs:
        units = C.load_units(lang)
        todo = [(lang, u) for u in units.values() if u["eligible"]]
        with Pool(a.jobs) as pool:
            res = dict(pool.map(repo_frame, todo, chunksize=1))
        per = {k: v for k, v in res.items() if v}
        sizes = [s for v in per.values() for s in v["sizes"]]
        fsz = []
        for v in per.values():
            pass
        agg = {
            "repos": len(per), "regions": sum(v["regions"] for v in per.values()),
            "kinds": dict(sum((Counter(v["kinds"]) for v in per.values()), Counter())),
            "code_lines": sum(v["code_lines"] for v in per.values()),
            "covered_code_lines": sum(v["covered_code_lines"] for v in per.values()),
            "code_lines_by_kind": dict(sum((Counter(v["code_lines_by_kind"]) for v in per.values()), Counter())),
            "strata": dict(sum((Counter(v["strata"]) for v in per.values()), Counter())),
            "code_lines_by_stratum": dict(sum((Counter(v["code_lines_by_stratum"]) for v in per.values()), Counter())),
            "rec_stats": dict(sum((Counter(v["rec_stats"]) for v in per.values()), Counter())),
            "size_quantiles": {q: pct(sizes, q) for q in (0.1, 0.25, 0.5, 0.75, 0.9, 0.99)},
            "size_mean": sum(sizes) / len(sizes) if sizes else None,
            "regions_per_repo": sorted(v["regions"] for v in per.values()),
            "per_repo": {k: {kk: vv for kk, vv in v.items() if kk != "sizes"} for k, v in per.items()},
        }
        allsum[lang] = agg
        print(lang, agg["repos"], agg["regions"], agg["kinds"], agg["strata"], agg["size_quantiles"], agg["rec_stats"])
        C.dump("region_frame.json", allsum)


if __name__ == "__main__":
    main()
