#!/usr/bin/env python3
"""Region frame of one repository (main-study/region-frame.md section 1) with the proxy stratum
of every region (sampling-plan.md section 5; region-frame.md 1.7).

  python3 -I main-study/tools/build_regions.py --lang rust --repo URL --commit SHA
          --checkout DIR [--facts facts.jsonl[.gz] ...] [--records P1/records.jsonl[.gz] ...]
          --out regions.json[.gz] [--no-fallback]

Spans. With front-end facts (region-frame.md 2) the frame is built from them alone:
  * `function` facts, one per function-like definition:
      {"fact": "function", "id", "path", "kind", "name", "start": {"line", "col"},
       "end": {"line", "col"}, "parent", "outermost"}
    (`start`/`end` may also be [line, col]; `path` may be omitted when `id` starts with
    "path:"; without `outermost`, spans nested in another span are dropped);
  * `file` facts or v2 `file` records: {"path", "language", "code_lines": [..] or
    "code_lines_rle": [[first, count], ..], "code_role", "vendored", "generated", "analysed",
    "reason"}; a file whose language is outside the population, that is vendored or generated,
    or that was not analysed for `outside_population`, `generated_excluded` or `size_cap` is out
    of scope. Without code lines in the facts the code lines are read from the checkout.
These field names are this tool's reading of region-frame.md section 2; the front ends do not
emit them yet. Until they do, the reference span finder main-study/scripts/region_frame.py
(a token scanner) stands in for the spans; the output then says
"span_source": "reference_span_finder" and the reason, and the tool prints a warning.

Partition (region-frame.md 1.2-1.6): outermost function spans sorted by start; a line shared by
two definitions belongs to the first; a function with more than CAP = 200 code lines is split
into ceil(n/200) parts of near-equal code-line counts; the remaining in-scope code lines of a
file are cut into consecutive blocks of B = 50 code lines. Each region carries `ranges`, the
line ranges that hold its anchors: [start, end] for functions and parts; for a block, its code
lines merged across blank and comment lines but never across a function region (a block's
lines need not be contiguous). region_id = "path:start-end".

Strata (region-frame.md 1.7) from the syntax-level records anchored in the region (counted
candidates: `site` or `undetermined`; vendored and generated records excluded, test code kept):
R = a predicted traversal site of class multipass or bidirectional; T = otherwise a predicted
traversal site; A = otherwise a predicted access site; N = none. Q = A u N for allocation.
"""
import argparse
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import toolkit as K  # noqa: E402
V = K.V

SIZE_CAP = 3_000_000          # bytes; the reference implementation turns larger files into blocks only
OUT_OF_SCOPE_REASONS = {"outside_population", "generated_excluded", "size_cap"}


# ---------------------------------------------------------------------- facts
def _line(x):
    if isinstance(x, dict):
        return x.get("line")
    if isinstance(x, (list, tuple)) and x:
        return x[0]
    return x if isinstance(x, int) else None


def _fact_path(f):
    if f.get("path"):
        return f["path"]
    st = f.get("start")
    if isinstance(st, dict) and st.get("path"):
        return st["path"]
    fid = f.get("id") or ""
    return fid.split(":", 1)[0] if ":" in fid else None


def expand_rle(rle):
    out = []
    for a, n in rle:
        out.extend(range(a, a + n))
    return out


def load_facts(paths):
    """Returns (function spans {path: [(start, end, name, outermost or None)]}, file facts {path: fact})."""
    funcs, files = defaultdict(list), {}
    for p in paths or []:
        for f in K.read_jsonl(p):
            kind = f.get("fact") or f.get("record_type")
            if kind == "function":
                path, s, e = _fact_path(f), _line(f.get("start")), _line(f.get("end"))
                if path and s and e:
                    funcs[path].append((s, e, f.get("name"), f.get("outermost")))
            elif kind == "file" and f.get("path"):
                files[f["path"]] = f
    return funcs, files


def outermost(spans):
    """Keep outermost spans: facts' own flag when given, else drop spans inside an earlier one."""
    if spans and all(x[3] is not None for x in spans):
        keep = [x for x in spans if x[3]]
    else:
        keep = []
        for x in sorted(spans, key=lambda x: (x[0], -x[1])):
            if keep and x[0] >= keep[-1][0] and x[1] <= keep[-1][1]:
                continue
            keep.append(x)
    return sorted(((s, e, n) for s, e, n, *_ in keep), key=lambda x: (x[0], -x[1]))


# ---------------------------------------------------------------------- partition
def partition(path, code_lines, spans, B=K.B_BLOCK, cap=K.CAP):
    """region-frame.md 1.2-1.6 for one file. code_lines: iterable of in-scope code line numbers;
    spans: [(start, end, name)] of outermost functions. Returns the file's regions."""
    code = sorted(set(code_lines))
    regs = []
    func_lines = set()
    prev_end = 0
    for s, e, name in sorted(spans, key=lambda x: (x[0], -x[1])):
        if e <= prev_end:                    # nested in or equal to the previous span
            continue
        s = max(s, prev_end + 1)             # a shared line belongs to the first definition
        prev_end = e
        func_lines.update(range(s, e + 1))
        cl = [x for x in code if s <= x <= e]
        if not cl:
            continue
        nparts = max(1, -(-len(cl) // cap))
        size = -(-len(cl) // nparts)
        parts = [cl[p * size:(p + 1) * size] for p in range(nparts)]
        parts = [p for p in parts if p]
        for p, part in enumerate(parts):
            lo = s if p == 0 else part[0]
            hi = e if p == len(parts) - 1 else parts[p + 1][0] - 1
            regs.append({"region_id": f"{path}:{lo}-{hi}", "path": path,
                         "kind": "function" if len(parts) == 1 else "function-part",
                         "start": lo, "end": hi, "ranges": [[lo, hi]], "code_lines": len(part),
                         "fstart": s, "fend": e, "part": p, "nparts": len(parts), "function": name})
    rest = [x for x in code if x not in func_lines]
    fl_sorted = sorted(func_lines)
    import bisect

    def func_between(a, b):
        i = bisect.bisect_right(fl_sorted, a)
        return i < len(fl_sorted) and fl_sorted[i] < b
    for k in range(0, len(rest), B):
        blk = rest[k:k + B]
        ranges = [[blk[0], blk[0]]]
        for x in blk[1:]:
            if func_between(ranges[-1][1], x):
                ranges.append([x, x])
            else:
                ranges[-1][1] = x
        regs.append({"region_id": f"{path}:{blk[0]}-{blk[-1]}", "path": path, "kind": "block",
                     "start": blk[0], "end": blk[-1], "ranges": ranges, "code_lines": len(blk), "function": None})
    return regs


# ---------------------------------------------------------------------- reference span finder
def _reference():
    sys.path.insert(0, os.path.join(K.MS, "scripts"))
    import region_frame as RF  # noqa: E402  (main-study/scripts/region_frame.py, read only)
    return RF


def scan_file(text, lang, RF=None):
    """Code lines and outermost function spans of one file by the reference span finder."""
    RF = RF or _reference()
    lines = text.split("\n")
    if len(text) > SIZE_CAP:
        return {i for i, t in enumerate(lines, 1) if t.strip()}, []
    toks, code = RF.tokens(text, lang)
    spans = RF.julia_functions(toks, lines) if lang == "julia" else RF.brace_functions(toks, lang)
    return code, [(s, e, None) for s, e in spans]


def code_lines_of(text, lang, RF=None):
    return scan_file(text, lang, RF)[0]


# ---------------------------------------------------------------------- strata
def stratum_of(r):
    if r["p_rare"] > 0:
        return "R"
    if r["p_trav"] > 0:
        return "T"
    if r["p_access"] > 0:
        return "A"
    return "N"


def assign_strata(regions, records):
    """Counts predicted candidates per region and sets `stratum` (region-frame.md 1.7)."""
    by_path = K.index_regions(regions)
    for r in regions:
        r.update({"p_trav": 0, "p_rare": 0, "p_above": 0, "p_access": 0, "p_undetermined": 0})
    stats = Counter()
    for rec in records:
        if rec.get("record_type") != "site":
            continue
        if not K.predicted(rec):
            stats["records_not_counted"] += 1
            continue
        a = rec.get("anchor") or {}
        reg = K.region_of_anchor(by_path, a.get("path"), a.get("line"))
        stats["records"] += 1
        if reg is None:
            stats["outside_any_region"] += 1
            continue
        if V.site_status(rec) == "undetermined":
            reg["p_undetermined"] += 1
        fam = rec.get("kind_family")
        if fam in V.TRAVERSAL_FAMILIES:
            cls = V.needed_class(rec)
            reg["p_trav"] += 1
            if cls in ("multipass", "bidirectional"):
                reg["p_rare"] += 1
            if cls in ("multipass", "bidirectional", "random"):
                reg["p_above"] += 1
        elif fam == "access":
            reg["p_access"] += 1
    for r in regions:
        r["stratum"] = stratum_of(r)
    return dict(stats)


# ---------------------------------------------------------------------- one repository
_GEN_HEAD = re.compile(r"(generated.*(do not edit|automatically|@generated))|(@generated)|(generated\s+by\s+\S+)", re.I)


def generated_by_head(head_comments):
    """codebook R-CTX-GEN (content half, v2): a comment in the first 20 lines says the file is
    generated (`generated` with `do not edit` / `automatically` / `@generated`, or `Generated by
    <tool>`). Front ends report `head_comments`; they do not decide `generated` (ir.md 1, 16.4)."""
    return any(_GEN_HEAD.search(c or "") for c in head_comments or [])


def _file_records(records):
    return {r.get("path"): r for r in records or [] if r.get("record_type") == "file"}


def build(lang, repo, commit, checkout=None, facts=None, records=None, allow_fallback=True, frame=None):
    """Region frame of one repository. Scope (which files are in scope, and their code lines):
      engine_frame     --frame, the engine's frame output (`python3 -m engine --frame`): its file
                       entries carry the engine's own R-LANG, R-CTX-ROLE/VENDOR/GEN decisions and
                       analysed/reason; only the files it lists are considered;
      facts+path_rules front-end facts: code lines, analysed/reason and head comments from the file
                       facts, vendored and generated by validate.py's v2 path rules and the R-CTX-GEN
                       head-comment rule, language by R-LANG (cpp_only_token / repo_has_c_files);
      path_rules       no facts: the path rules, R-LANG on the file text, the reference scanner.
    The engine's `file` records among --records (analysed: false with outside_population,
    generated_excluded or size_cap) exclude files in the last two modes."""
    if frame:
        funcs, ffacts = load_facts([frame])
        scope_source = "engine_frame"
    else:
        funcs, ffacts = load_facts(facts)
        scope_source = "facts+path_rules" if ffacts else "path_rules"
    run_facts = [f for p in (facts or []) for f in K.read_jsonl(p) if f.get("fact") == "run"] if not frame else []
    use_facts = bool(funcs)
    warnings = []
    if not use_facts:
        if not allow_fallback:
            raise SystemExit("no function facts and --no-fallback given")
        why = ("no function facts given" if not (facts or frame) else
               "the facts hold no `function` facts (region-frame.md 2, ir.md 16.5)")
        warnings.append(f"span source: reference span finder main-study/scripts/region_frame.py ({why})")
        print("build_regions: WARNING " + warnings[-1], file=sys.stderr)
    if checkout is None and not (use_facts and ffacts and all(
            ("code_lines" in f or "code_lines_rle" in f) for f in ffacts.values())):
        raise SystemExit("a checkout is needed (facts without code lines, or no facts)")
    RF = None if (use_facts and checkout is None) else _reference()
    frec = _file_records(records)
    files = {}
    all_files = []
    if checkout:
        for dp, dns, fs in os.walk(checkout):
            dns[:] = sorted(d for d in dns if d != ".git")
            for f in sorted(fs):
                all_files.append(os.path.relpath(os.path.join(dp, f), checkout).replace(os.sep, "/"))
    has_c = any(V.lang_of_path(x)[0] == "c" for x in all_files)
    if run_facts and "repo_has_c_files" in run_facts[0]:
        has_c = bool(run_facts[0]["repo_has_c_files"])
    if frame:
        files = {p: (os.path.join(checkout, p) if checkout else None) for p in ffacts}
        missing = [x for x in all_files if V.lang_of_path(x)[0] == lang and x not in ffacts]
        if missing:
            warnings.append(f"{len(missing)} {lang} files of the checkout are not in the engine frame (out of scope)")
    elif checkout:
        files = {rel: os.path.join(checkout, rel) for rel in all_files}
    else:
        files = {p: None for p in ffacts}
    regions, n_files, code_total = [], 0, 0
    skipped = Counter()
    for rel in sorted(files):
        ff = ffacts.get(rel)
        quick, _ = V.lang_of_path(rel)
        if frame:
            if ff.get("language") != lang:
                continue
            if ff.get("vendored") or ff.get("generated") or \
                    (ff.get("analysed") is False and ff.get("reason") in OUT_OF_SCOPE_REASONS):
                skipped["engine frame: out of scope"] += 1
                continue
        else:
            fr = frec.get(rel)
            if fr is not None and fr.get("analysed") is False and fr.get("reason") in OUT_OF_SCOPE_REASONS:
                skipped["engine file record: out of scope"] += 1
                continue
            if quick not in (None, lang):
                continue
            if ff is not None:
                if ff.get("analysed") is False and (ff.get("reason") or ff.get("not_analysed_reason")) in OUT_OF_SCOPE_REASONS:
                    skipped["file facts: not analysed"] += 1
                    continue
                if V.vendored_path(rel, lang) or V.generated_path(rel) or generated_by_head(ff.get("head_comments")) \
                        or ff.get("is_submodule"):
                    skipped["path rules / R-CTX-GEN"] += 1
                    continue
                if quick is None:                     # `.h`: R-LANG-2 from the fact, else from the text
                    if lang != "cpp":
                        continue
                    tok = ff.get("cpp_only_token")
                    is_cpp = (tok.get("value") if isinstance(tok, dict) else bool(tok)) if tok is not None else None
                    if is_cpp is None and files[rel] is not None:
                        try:
                            with open(files[rel], encoding="utf-8", errors="replace") as fh:
                                is_cpp = V.header_is_cpp(fh.read(), False)
                        except OSError:
                            is_cpp = True
                    if not is_cpp and has_c:
                        skipped["R-LANG-2: C header"] += 1
                        continue
        text = None
        facts_have_lines = ff is not None and ("code_lines" in ff or "code_lines_rle" in ff)
        if files[rel] is not None and (not use_facts or not facts_have_lines or (quick is None and ff is None)):
            try:
                with open(files[rel], encoding="utf-8", errors="replace") as fh:
                    text = fh.read()
            except OSError:
                skipped["unreadable"] += 1
                continue
        if ff is None and not V.in_scope_path(rel, lang, text, has_c):
            if lang == "cpp" and quick is None and not V.vendored_path(rel, lang) and not V.generated_path(rel):
                skipped["R-LANG-2: C header"] += 1
            continue
        if use_facts:
            if ff is not None and "code_lines" in ff:
                code = set(ff["code_lines"])
            elif ff is not None and "code_lines_rle" in ff:
                code = set(expand_rle(ff["code_lines_rle"]))
            else:
                code = code_lines_of(text, lang, RF)
            spans = outermost(funcs.get(rel, []))
        else:
            code, spans = scan_file(text, lang, RF)
        regs = partition(rel, code, spans)
        regions += regs
        n_files += 1
        code_total += len(code)
    stats = assign_strata(regions, records or [])
    out = {"repo": repo, "commit": commit, "language": lang, "frame_definition": "main-study/region-frame.md 1",
           "span_source": "facts" if use_facts else "reference_span_finder", "scope_source": scope_source,
           "files": n_files, "code_lines": code_total, "regions": regions,
           "strata": dict(Counter(r["stratum"] for r in regions)),
           "kinds": dict(Counter(r["kind"] for r in regions)),
           "proxy": {"records_counted": stats.get("records", 0),
                     "outside_any_region": stats.get("outside_any_region", 0),
                     "records_not_counted": stats.get("records_not_counted", 0),
                     "analyzer": next(((x.get("analyzer") or {}) for x in (records or []) if x.get("analyzer")), {})},
           "skipped_files": dict(skipped), "warnings": warnings}
    return out


def load_records(paths):
    recs = []
    for p in paths or []:
        recs += K.read_jsonl(p)
    return recs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--lang", required=True, choices=K.LANGS)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--checkout")
    ap.add_argument("--frame", help="the engine's frame output (python3 -m engine --frame): preferred source of "
                    "scope (code_role, vendored, generated, analysed/reason) and function facts")
    ap.add_argument("--facts", nargs="*", default=[], help="raw front-end facts (when no engine frame is given)")
    ap.add_argument("--records", nargs="*", default=[], help="syntax-level (P1) records for the strata")
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-fallback", action="store_true", help="fail instead of using the reference span finder")
    a = ap.parse_args(argv)
    recs = load_records(a.records)
    lv = {(r.get("analyzer") or {}).get("level") for r in recs if r.get("record_type") == "site"}
    if recs and lv - {"P1"}:
        print(f"build_regions: WARNING strata from levels {sorted(map(str, lv))}, the plan uses P1", file=sys.stderr)
    out = build(a.lang, a.repo, a.commit, a.checkout, a.facts, recs, not a.no_fallback, a.frame)
    K.write_json(a.out, out)
    print(f"{a.repo}: {len(out['regions'])} regions {out['strata']} (spans: {out['span_source']}; scope: "
          f"{out['scope_source']})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
