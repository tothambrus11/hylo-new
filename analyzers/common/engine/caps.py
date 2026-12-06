"""Capability vectors (schema.md section 4) and the codebook's Delta notation."""
import copy

AXES = ["passes", "direction", "access", "size", "position", "stability", "mutation", "element", "order"]
ORDER = {
    "passes": ["single", "restartable", "multi"],
    "direction": ["forward", "reverse_only", "double_ended", "reverse_step"],
    "access": ["sequential", "random", "contiguous"],
    "size": ["none", "finite", "exact"],
    "position": ["none", "equality", "ordered"],
    "stability": ["none", "stable"],
    "element": ["value", "reference"],
    "order": ["none", "sequenced", "sorted"],
}
MUT = ["swap", "assign", "append", "structural"]
BASE = {"passes": "single", "direction": "forward", "access": "sequential", "size": "none", "position": "none",
        "stability": "none", "mutation": [], "element": "value", "order": "none"}
VAL2AX = {v: ax for ax, vs in ORDER.items() for v in vs}
VAL2AX.update({"infinite": "size", "transient": "element", "proxy": "element"})
U = "unknown"


def base():
    return copy.deepcopy(BASE)


def unknown_vec():
    return {ax: ([U] if ax == "mutation" else U) for ax in AXES}


def delta(*vals):
    """Delta{...} -> full vector.  delta('multi', 'finite', 'swap')."""
    v = base()
    for t in vals:
        for tok in t.split():
            if tok in MUT:
                if tok not in v["mutation"]:
                    v["mutation"].append(tok)
            else:
                v[VAL2AX[tok]] = tok
    return v


def is_unknown(v, ax):
    return v[ax] == [U] if ax == "mutation" else v[ax] == U


def ax_max(ax, a, b):
    """Maximum of two required values on one axis; unknown dominates (the engine never guesses)."""
    if ax == "mutation":
        if U in a or U in b:
            return [U]
        return [m for m in MUT if m in a or m in b]
    if a == U or b == U:
        return U
    o = ORDER[ax]
    return a if o.index(a) >= o.index(b) else b


def vmax(a, b):
    return {ax: ax_max(ax, a[ax], b[ax]) for ax in AXES}


def ge(ax, a, b):
    """a >= b on an ordered axis (both known)."""
    if a == U or b == U:
        return None
    o = ORDER[ax]
    if a not in o or b not in o:
        return None
    return o.index(a) >= o.index(b)


def req_min(req, write_behind=False, raw_view=False):
    """codebook R-REQ-MIN."""
    m = copy.deepcopy(req)
    if not (raw_view and req["access"] == "contiguous"):
        m["access"] = "sequential" if req["access"] != U else U
    m["direction"] = "forward" if req["direction"] != U else U
    if req["size"] == "exact":
        m["size"] = "finite"
    if req["passes"] == U:
        m["passes"] = U
    else:
        keep = (U not in req["mutation"] and "swap" in req["mutation"]) or write_behind or \
            req["position"] in ("equality", "ordered")
        m["passes"] = "multi" if (req["passes"] == "multi" and keep) else "single"
    return m


def fmt(v):
    """Delta string for diagnostics."""
    out = []
    for ax in AXES:
        if ax == "mutation":
            out += v[ax]
        elif v[ax] != BASE[ax]:
            out.append(v[ax])
    return "{" + ", ".join(out) + "}"
