"""Reading site facts (ir.md) and applying the level filter (ir.md section 3)."""
import copy
import json

LEVELS = ["P0", "P1", "P2", "P3", "F"]
RANK = {l: i for i, l in enumerate(LEVELS)}


def lmax(*ls):
    ls = [l for l in ls if l]
    if not ls:
        return None
    return max(ls, key=lambda l: RANK[l])


def _filter(obj, inherited, level):
    """Delete objects above `level`; annotate every kept dict with its effective level `_lvl`."""
    if isinstance(obj, dict):
        lv = obj.get("lvl", inherited)
        if lv is not None and RANK[lv] > RANK[level]:
            return None
        out = {}
        for k, v in obj.items():
            if k == "lvl":
                continue
            fv = _filter(v, lv, level)
            if fv is None and isinstance(v, dict):
                continue
            out[k] = fv
        out["_lvl"] = lv or "P0"
        return out
    if isinstance(obj, list):
        res = []
        for x in obj:
            fx = _filter(x, inherited, level)
            if fx is None and isinstance(x, dict):
                continue
            res.append(fx)
        return res
    return obj


def load(path, level):
    """Return (run, files_by_path, sites list) after the level filter."""
    run, files, sites = None, {}, []
    with open(path) as f:
        for ln, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            raw = json.loads(line)
            kind = raw.get("fact")
            filt = _filter(copy.deepcopy(raw), raw.get("lvl", "P0"), level)
            if filt is None:
                continue
            if kind == "run":
                run = filt
            elif kind == "file":
                files[filt["path"]] = filt
            elif kind == "site":
                sites.append(filt)
            else:
                raise ValueError(f"{path}:{ln}: unknown fact kind {kind!r}")
    return run, files, sites


def lv(obj, default="P0"):
    if isinstance(obj, dict):
        return obj.get("_lvl", default)
    return default
