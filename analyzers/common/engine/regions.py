"""Region frame inputs from front-end facts (main-study/region-frame.md §1, IR 2 §16.4-16.5).

Input: `file` facts with `code_lines` (list of line numbers) or `code_lines_rle` ([[first, count], ...]) and `function`
facts. Output (`python3 -m engine --frame FRAME.jsonl`): `file` entries with the engine's own R-CTX decisions
(engine/context.py) and the `function` facts: the input of main-study/tools/build_regions.py, which builds the
partition. `regions_for_file` is a reference partition used by the tests only.
"""
import json
import math

from .common import Res
from .context import code_role, vendored, generated

B = 50      # block length in code lines (region-frame §1.3)
CAP = 200   # long-function cap (§1.4)


def expand(rle_):
    """[[first, count], ...] -> line numbers (IR 2 code_lines_rle)."""
    out = []
    for r in rle_ or []:
        if isinstance(r, (list, tuple)) and len(r) == 2:
            out.extend(range(int(r[0]), int(r[0]) + int(r[1])))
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
    """Tool-readable frame input (main-study/tools/build_regions.py): one `file` entry per file with code lines,
    language, the engine's R-CTX decisions and analysed/reason, then the `function` facts unchanged."""
    n = nf = 0
    with open(path_out, "w") as fh:
        for p, ff in sorted(files.items()):
            lang, basis = eng.file_lang.get(p, (eng.lang, None))
            rules, res = set(), Res(eng.level)
            d = {"fact": "file", "path": p, "language": lang, "language_basis": basis,
                 "code_role": code_role(p, ff, {"anchor": {"path": p}}, eng.lang, eng.table, rules, res),
                 "vendored": vendored(p, ff, rules, res), "generated": generated(p, ff, rules, res)}
            cl = ff.get("code_lines")
            if isinstance(cl, list) and cl and isinstance(cl[0], int):
                d["code_lines_rle"] = rle(cl)
            elif ff.get("code_lines_rle"):
                d["code_lines_rle"] = ff["code_lines_rle"]
            fr = next((r for r in recs if r.get("record_type") == "file" and r.get("path") == p), None)
            d["analysed"] = fr["analysed"] if fr else True
            if fr and fr.get("reason"):
                d["reason"] = fr["reason"]
            fh.write(json.dumps(d) + "\n")
            n += 1
        for f in funcs:
            g = {k: ({kk: vv for kk, vv in v.items() if not kk.startswith("_")} if isinstance(v, dict) else v)
                 for k, v in f.items() if not k.startswith("_")}
            g["fact"] = "function"
            fh.write(json.dumps(g) + "\n")
            nf += 1
    return {"file_entries": n, "function_facts": nf}


def rle(lines):
    out = []
    for ln in sorted(set(lines)):
        if out and out[-1][0] + out[-1][1] == ln:
            out[-1][1] += 1
        else:
            out.append([ln, 1])
    return out
