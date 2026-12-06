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


# x_ fields filed by front-end teams and adopted as optional IR fields (ir.md changelog): x_name -> name
X_RENAME = {"x_mode": "mode", "x_passes_param_to": "passes_param_to", "x_imports": "imports", "x_where_clause": "header_filter",
            "x_var_type": "var_type", "x_optional_chain": "optional_chain", "x_implicit_self": "implicit_self",
            "x_subscripts": "subscripts", "x_trait": "trait", "x_method_table": "method_table", "x_comprehension": "comprehension_of",
            "x_from_size_of": "from_size_of"}
BOXED = ("var_type", "receiver_is_iterator", "element_ref")


def _normalize(obj):
    """Before the level filter: adopt x_ spellings; turn `<field>` + `x_<field>_lvl` into a {value, lvl} box."""
    if isinstance(obj, list):
        for x in obj:
            _normalize(x)
        return
    if not isinstance(obj, dict):
        return
    for xk, k in X_RENAME.items():
        if xk in obj and k not in obj:
            obj[k] = obj[xk]
    if obj.get("x_readwrite") and "mode" not in obj:
        obj["mode"] = "readwrite"
    if obj.get("x_compound_op") and obj.get("use") == "assignment_target":
        obj["compound_op"] = obj["x_compound_op"]
    if obj.get("x_returned_from") == "closure" and "from_closure" not in obj:
        obj["from_closure"] = True
    for k in BOXED:
        lk = f"x_{k}_lvl"
        if k in obj and lk in obj and not isinstance(obj[k], dict):
            obj[k] = {"value": obj[k], "lvl": obj[lk]}
    for v in list(obj.values()):
        _normalize(v)


def _unbox(obj):
    """After the level filter: a surviving {value, lvl} box of a boxed field becomes its value."""
    if isinstance(obj, list):
        for x in obj:
            _unbox(x)
        return
    if not isinstance(obj, dict):
        return
    for k in BOXED:
        if isinstance(obj.get(k), dict):
            obj[k] = obj[k].get("value")
    for v in obj.values():
        _unbox(v)


def load(path, level, bad=None, functions=None):
    """Return (run, files_by_path, sites list) after the level filter. Gzip input is read when the name ends in
    .gz. Unreadable lines are skipped and listed in `bad` (a list) when given, else raise. `function` facts (IR 2
    §16.5) are appended to `functions` when a list is given (else ignored)."""
    import gzip
    run, files, sites = None, {}, []
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8", errors="replace") as f:
        it = enumerate(f, 1)
        while True:
            try:
                ln, line = next(it)
            except StopIteration:
                break
            except (EOFError, OSError) as ex:      # truncated gzip: keep what was read
                if bad is None:
                    raise
                bad.append({"line": None, "error": f"read error: {ex}"[:200]})
                break
            line = line.strip()
            if not line:
                continue
            try:
                raw = json.loads(line)
                if not isinstance(raw, dict):
                    raise ValueError("not a JSON object")
            except ValueError as ex:
                if bad is None:
                    raise
                bad.append({"line": ln, "error": str(ex)[:200]})
                continue
            kind = raw.get("fact")
            _normalize(raw)
            filt = _filter(copy.deepcopy(raw), raw.get("lvl", "P0"), level)
            _unbox(filt)
            if filt is None:
                continue
            if kind == "run":
                run = filt
            elif kind == "file":
                files[filt["path"]] = filt
            elif kind == "site":
                sites.append(filt)
            elif kind == "function":
                if functions is not None:
                    functions.append(filt)
            else:
                if bad is None:
                    raise ValueError(f"{path}:{ln}: unknown fact kind {kind!r}")
                bad.append({"line": ln, "error": f"unknown fact kind {kind!r}"})
    return run, files, sites


def lv(obj, default="P0"):
    if isinstance(obj, dict):
        return obj.get("_lvl", default)
    return default
