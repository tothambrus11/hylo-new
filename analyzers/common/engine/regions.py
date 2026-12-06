"""Region frame from front-end facts (main-study/region-frame.md §1, IR 2 §16.4-16.5).

Input: `file` facts with `code_lines` (run-length list of in-scope code lines) and `function` facts (start, end,
outermost). Output: one JSON line per region {path, region_id, kind, start, end, code_lines, code_role, vendored,
generated, language, functions}, written by `python3 -m engine --frame FRAME.jsonl`. The context flags are the
engine's own R-CTX decisions (engine/context.py), so the frame and the records agree on scope.
"""
import json
import math

from .common import Res
from .context import code_role, vendored, generated

B = 50      # block length in code lines (region-frame §1.3)
CAP = 200   # long-function cap (§1.4)


def expand(rle):
    out = []
    for r in rle or []:
        if isinstance(r, (list, tuple)) and len(r) == 2:
            out.extend(range(int(r[0]), int(r[1]) + 1))
    return out


def regions_for_file(path, code_lines, funcs):
    """Partition of the in-scope code lines of one file (§1.2-1.5)."""
    lines = sorted(set(code_lines))
    owner = {}
    outer = sorted([f for f in funcs if f.get("outermost")], key=lambda f: ((f.get("start") or {}).get("line", 0),
                                                                           (f.get("start") or {}).get("col", 0)))
    spans = []
    for f in outer:
        s, e = (f.get("start") or {}).get("line"), (f.get("end") or {}).get("line")
        if not s or not e or e < s:
            continue
        spans.append((s, e, f))
    for s, e, f in spans:
        for ln in lines:
            if s <= ln <= e and ln not in owner:     # a line shared by two definitions belongs to the first (§1.5)
                owner[ln] = f
    out = []
    for s, e, f in spans:
        mine = [ln for ln in lines if owner.get(ln) is f]
        if not mine:
            continue
        if len(mine) > CAP:
            parts = math.ceil(len(mine) / CAP)
            size = len(mine) / parts
            for p in range(parts):
                chunk = mine[int(round(p * size)):int(round((p + 1) * size))]
                if chunk:
                    out.append(("function-part", chunk, f))
        else:
            out.append(("function", mine, f))
    rest = [ln for ln in lines if ln not in owner]
    for i in range(0, len(rest), B):
        out.append(("block", rest[i:i + B], None))
    return out


def write_frame(path_out, eng, files, funcs, recs):
    by_file = {}
    for f in funcs:
        by_file.setdefault(f.get("path"), []).append(f)
    n = 0
    files_without_lines = 0
    with open(path_out, "w") as fh:
        for p, ff in sorted(files.items()):
            cl = expand(ff.get("code_lines"))
            if not cl:
                files_without_lines += 1
                continue
            lang, _ = eng.file_lang.get(p, (eng.lang, None))
            rules, res = set(), Res(eng.level)
            ctx = {"code_role": code_role(p, ff, {"anchor": {"path": p}}, eng.lang, eng.table, rules, res),
                   "vendored": vendored(p, ff, rules, res), "generated": generated(p, ff, rules, res)}
            for kind, chunk, f in regions_for_file(p, cl, by_file.get(p, [])):
                d = {"path": p, "region_id": f"{p}:{chunk[0]}-{chunk[-1]}", "kind": kind, "start": chunk[0],
                     "end": chunk[-1], "code_lines": len(chunk), "language": lang}
                d.update(ctx)
                if f is not None:
                    d["function"] = f.get("id")
                fh.write(json.dumps(d) + "\n")
                n += 1
    return {"regions": n, "files_without_code_lines": files_without_lines}
