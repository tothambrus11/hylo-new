"""Loop sites: R-UNIT-3 (loop nests, body accesses), R-LOOP-*, R-RW-*, R-ORDER-3, R-IDIOM, R-STAB."""
import copy

from .caps import U, AXES, base, delta, ax_max, unknown_vec
from . import v2 as V2
from .common import TypeInfo, type_info, values_by_vid, binding_id
from .chain import Stage
from .facts import lv

COMM = {"+", "*", "min", "max", "&", "|", "^", "&&", "||"}


class Node:
    def __init__(self, loop, parent, anchor, depth):
        self.loop, self.parent, self.anchor, self.depth = loop, parent, anchor, depth
        self.children = []
        self.ivars = {iv["name"]: iv for iv in loop.get("induction", []) or []}
        self.acc = []        # attributed accesses: (access, textual node)
        self.calls = []      # attributed calls
        self.absorbed_into = None
        self.joint = False

    @property
    def foreach(self):
        return bool(self.loop.get("iterates") or self.loop.get("header"))

    def ancestors(self):
        n, out = self.parent, []
        while n is not None:
            out.append(n)
            n = n.parent
        return out


def _nodes(loop, parent, anchor, depth, out):
    n = Node(loop, parent, anchor, depth)
    out.append(n)
    if parent:
        parent.children.append(n)
    for ch in loop.get("loops", []) or []:
        _nodes(ch, n, ch.get("anchor") or anchor, depth + 1, out)
    return n


def _index_ivars(ix):
    if not ix:
        return []
    out = [t["ivar"] for t in ix.get("terms", []) or []]
    out += list(ix.get("midpoint", []) or [])
    return out


NOT_EXITS = ("assert", "panic", "abort")


def _clean_exits(loop):
    """R-EXIT v2: assertion failures, panics and aborts are not exits (also in nested loops); the check stays a body
    statement (a call) for order and idiom."""
    lp = dict(loop)
    if lp.get("exits"):
        nx = [x for x in lp["exits"] if x.get("kind") in NOT_EXITS]
        lp["exits"] = [x for x in lp["exits"] if x.get("kind") not in NOT_EXITS]
        if nx and "effects" in lp:
            lp["effects"] = list(lp["effects"]) + [{"kind": "call", "callee": x.get("kind"), "origin": "std"} for x in nx]
    if lp.get("loops"):
        lp["loops"] = [_clean_exits(c) for c in lp["loops"]]
    return lp


def _keyed_access(eng, vals, a):
    """R-EXCL-1 inside loops (E-LOOPKEYED): a subscript of an associative container or by a literal/String key."""
    ix = a.get("index") or {}
    if ix.get("key"):
        return True
    v = vals.get(a.get("value"))
    if v is not None:
        ti = type_info(v, eng.table)
        if ti.known and ti.cls in ("hash_map", "sorted_map", "hash_set", "sorted_set", "insertion_ordered_map"):
            return True
    kv = vals.get(ix.get("value")) if ix.get("value") else None
    if kv is not None:
        kt = type_info(kv, eng.table)
        if kt.known and kt.cls == "string":
            return True
    return False


def build_loop_units(eng, s):
    loop = _clean_exits(s.get("loop") or {})
    vals0 = values_by_vid(s)

    def strip_keyed(lp):
        lp = dict(lp)
        if lp.get("accesses"):
            lp["accesses"] = [a for a in lp["accesses"] if not _keyed_access(eng, vals0, a)]
        if lp.get("loops"):
            lp["loops"] = [strip_keyed(c) for c in lp["loops"]]
        return lp
    loop = strip_keyed(loop)
    nodes = []
    root = _nodes(loop, None, s["anchor"], 1, nodes)
    owner = {}
    derived_of = {}
    for n in nodes:
        for name, iv in n.ivars.items():
            owner[name] = n
            if iv.get("derived"):
                derived_of[name] = iv["derived"].get("of", [])
    stray = []   # accesses/calls that are separate sites
    for n in nodes:
        for a in n.loop.get("accesses", []) or []:
            ivs = []
            for iv in _index_ivars(a.get("index")):
                ivs += derived_of.get(iv, [iv])
            owners = {owner[i] for i in ivs if i in owner}
            if not owners:
                if a.get("syntax") == "element" or (a.get("index") or {}).get("indirect") or \
                        (a.get("index") or {}).get("unknown") or not a.get("index"):
                    n.acc.append((a, n))
                else:
                    stray.append(("access", a, n))
                continue
            if len(owners) == 1:
                o = owners.pop()
                o.acc.append((a, n))
            else:
                outer = min(owners, key=lambda x: x.depth)
                outer.acc.append((a, n))
                outer.joint = True
                for o in owners:
                    if o is not outer:
                        o.absorbed_into = outer
        for c in n.loop.get("calls", []) or []:
            ivs = _index_ivars(c.get("position"))
            owners = {owner[i] for i in ivs if i in owner}
            if owners:
                min(owners, key=lambda x: x.depth).calls.append((c, n))
            elif c.get("args_from_elements") or c.get("result_to_ivar") or c.get("element_ref") == "kept" or \
                    (c.get("value") and c.get("value") in (n.loop.get("condition_tests_empty"), (n.loop.get("drains") or {}).get("value"),
                                                           n.loop.get("reslices"))):
                # R-UNIT-3f/g/i: the worklist / draining / re-sliced container's calls belong to the loop
                n.calls.append((c, n))
            else:
                stray.append(("call", c, n))
                n.stray_calls = getattr(n, "stray_calls", 0) + 1
    _merge_absorbed(nodes)
    units = []
    for n in nodes:
        if n.absorbed_into is not None:
            if any(x is not n and x not in n.ancestors() for x in []) or n.acc or n.calls or n.foreach:
                if not n.acc and not n.calls and not n.foreach:
                    continue
            else:
                continue
        u = _build_node(eng, s, n, nodes)
        if u is not None:
            units.append(u)
    for kind, x, n in stray:
        u = _stray_unit(eng, s, kind, x)
        if u is not None:
            units.append(u)
    return units


def _body_observed(n):
    return "effects" in n.loop


def _merge_absorbed(nodes):
    """A loop nest absorbed into its outer loop (R-UNIT-3): the inner bodies are the nest's body."""
    for n in nodes:
        inner = [x for x in nodes if x.absorbed_into is n]
        if not inner:
            continue
        lp = dict(n.loop)
        for k in ("effects", "exits", "calls"):
            vals = list(lp.get(k, []) or [])
            for x in inner:
                vals += x.loop.get(k, []) or []
            if any(k in x.loop for x in [n] + inner):
                lp[k] = vals
        n.loop = lp


def _scalar_kind(eng, t):
    if not t:
        return None
    return eng.table.is_scalar_type(t)


def _live_children(n):
    return [c for c in n.children if c.absorbed_into is None]


def body_order(eng, n, u, src_key=None):
    """R-ORDER-3: 'none' only if the body consists only of order-insensitive updates."""
    if not _body_observed(n):
        return U
    u.rules.add("R-ORDER-3")
    if getattr(n, "stray_calls", 0):
        return "sequenced"      # a body statement that is not an order-insensitive update (a call of its own)
    for c in _live_children(n):
        if body_order(eng, c, u) != "none":
            return "sequenced"
    lp = n.loop
    exits = lp.get("exits", []) or []
    effects = lp.get("effects", []) or []
    for e in effects:
        k = e.get("kind")
        if k == "update":
            if e.get("op") not in COMM:
                return "sequenced"
            sk = _scalar_kind(eng, e.get("var_type"))
            if sk not in ("integer", "boolean"):
                return "sequenced"
        elif k == "assign":
            if not (e.get("rhs") == "const" and any(x.get("kind") == "break" for x in exits)):
                return "sequenced"
        elif k == "element_ref_escapes":
            return "sequenced"
        else:
            return "sequenced"
    for x in exits:
        if x.get("kind") in ("return", "throw", "try", "goto") or (x.get("kind") == "condition" and "element" in (x.get("depends") or [])):
            return "sequenced"
        if x.get("kind") == "break" and not any(e.get("kind") == "assign" and e.get("rhs") == "const" for e in effects):
            return "sequenced"
    reads = {}
    for a, _ in n.acc:
        if a.get("mode") in ("read", "readwrite"):
            reads.setdefault(_ixkey(a.get("index")), []).append(a["value"])
    for a, _ in n.acc:
        if a.get("mode") in ("write", "readwrite"):
            if a.get("syntax") == "element":
                continue
            if _ixkey(a.get("index")) not in reads:
                return "sequenced"
    for c, _ in n.calls:
        op = _call_op(eng, c, u)
        if op == "erase" and c.get("position") is not None:
            continue
        if op == "insert" and eng.sources_class(u, c) == "hash_set":
            continue
        return "sequenced"
    return "none"


def _ixkey(ix):
    if not ix:
        return None
    return (tuple(sorted((t["ivar"], str(t.get("coef", 1))) for t in ix.get("terms", []) or [])), ix.get("const", 0),
            ix.get("base", "start"))


def _call_entry(eng, c):
    st = {"name": c.get("name"), "syntax": c.get("syntax") or "method", "args": c.get("args") or []}
    for e in eng.table.op_candidates(st):
        if not e.get("syntax") or st["syntax"] in e["syntax"] or (not c.get("syntax") and "call" in e["syntax"]):
            return e
    return None


def _call_op(eng, c, u=None):
    st = {"name": c.get("name"), "syntax": c.get("syntax") or "method", "args": c.get("args") or []}
    ents = eng.table.op_candidates(st)
    ops = {e["op"] for e in ents if not e.get("syntax") or st["syntax"] in e["syntax"]}
    if not ops and not c.get("syntax"):
        # Julia mutators are free functions whose first argument is the receiver (push!(out, x))
        ops = {e["op"] for e in ents if not e.get("syntax") or "call" in e["syntax"]}
    if len(ops) == 1:
        return ops.pop()
    for o in ("append", "erase", "insert", "swap_elements", "index_write"):
        if o in ops:
            return o
    return U if ops else None


def _ivar_shape(iv):
    """(direction, step) of an induction variable from its updates: dir in inc/dec/mixed/unknown."""
    ds = [u.get("delta") for u in iv.get("updates", []) or []]
    if not ds:
        return "none", None
    ints = [d for d in ds if isinstance(d, int)]
    if any(d == "midpoint" for d in ds):
        return "midpoint", None
    if any(d in ("var",) for d in ds):
        return "var", None
    if any(d == "data" for d in ds):
        return "data", None
    if ints and all(d > 0 for d in ints):
        steps = set(ints)
        return "inc", (max(steps) if len(steps) == 1 else "mixed")
    if ints and all(d < 0 for d in ints):
        steps = set(ints)
        return "dec", (-min(steps) if len(steps) == 1 else "mixed")
    if not ints and all(d == "call" for d in ds):
        return "inc", 1
    return "mixed", None


def _build_node(eng, s, n, nodes):
    from .core import Unit
    lp = n.loop
    vals = values_by_vid(s)
    u = Unit(eng, s, n.anchor)
    u.family = "loop"
    u.res.use("kind", lv(lp))
    observed = _body_observed(n)
    order = body_order(eng, n, u)
    exits = lp.get("exits", []) or []
    data_exit = any("element" in (x.get("depends") or []) for x in exits) or "element" in (lp.get("condition_reads") or [])
    if not observed and not exits:
        data_exit = None
    # ---------------------------------------------------------------- for-each loops (header pipeline + for_each)
    if n.foreach:
        fu = _foreach_unit(eng, s, n, u, order, data_exit)
        return fu
    # ---------------------------------------------------------------- index and cursor loops
    st = Stage("for_each", "terminal", syntax="loop", anchor=n.anchor)
    st.lvl = lv(lp)
    u.stages.append(st)
    u.consumption = {"mode": "loop", "into": None}
    u.res.use("consumption", lv(lp))
    if not n.acc and not n.calls:
        # loop over iterator/pointer/state cursors with no explicit accesses (getline, while let)
        cur = [iv for iv in n.ivars.values() if iv.get("kind") in ("iterator", "pointer", "state") and iv.get("of") in vals]
        if not cur:
            if not n.ivars and not observed:
                # P0/P1 without body facts: a loop of unknown shape
                u.kind = U
                u.add_source("?", None, TypeInfo())
                u.sources["?"].role = U
                u.req["?"] = unknown_vec()
                u.early = U
                u.idiom = U
                u.escapes = U
                return u
            u.rules.add("R-EXCL-8")
            eng._reject_rule = "R-EXCL-8"
            return None
    kinds = {iv.get("kind") for iv in n.ivars.values()}
    integer_index = any(n.ivars.get(t["ivar"], {}).get("kind") == "integer" for a, _ in n.acc
                        for t in (a.get("index") or {}).get("terms", []) or []) or \
        any(iv.get("derived") for iv in n.ivars.values())
    if not integer_index and any(iv.get("kind") == "integer" for iv in n.ivars.values()) and n.acc:
        integer_index = True
    if not integer_index and any(n.ivars.get(t["ivar"], {}).get("kind") == "integer" for c, _ in n.calls
                                 for t in (c.get("position") or {}).get("terms", []) or []):
        integer_index = True
    if integer_index:
        u.kind = "index_loop"
    elif kinds & {"iterator", "pointer", "state"} or "traversal" in (lp.get("condition_reads") or []):
        u.kind = "cursor_loop"
    elif n.joint:
        u.kind = "index_loop"
    else:
        u.kind = U
    # sources
    per = {}
    for a, tn in n.acc:
        v = vals.get(a["value"])
        if v is None:
            continue
        key = eng._src(u, s, v, st)
        per.setdefault(key, {"acc": [], "calls": []})["acc"].append(a)
    for c, tn in n.calls:
        v = vals.get(c["value"])
        if v is None:
            continue
        key = eng._src(u, s, v, st)
        per.setdefault(key, {"acc": [], "calls": []})["calls"].append(c)
    for iv in n.ivars.values():
        if iv.get("kind") in ("iterator", "pointer", "state") and iv.get("of") in vals:
            key = eng._src(u, s, vals[iv["of"]], st)
            per.setdefault(key, {"acc": [], "calls": []})
    st.inputs = [("src", k) for k in u.order]
    # prefix bounds (R-LOOP-4) and exhaustion
    prefix = False
    unknown_bound = False
    lockstep_ends = set()
    for iv in _all_ivars(n):
        b = iv.get("bound") or {}
        if b.get("kind") == "end" and b.get("of") in vals:
            lockstep_ends.add(binding_id(vals[b["of"]]) or b["of"])
    for iv in _all_ivars(n):
        b = iv.get("bound")
        if b is None:
            continue
        bk = b.get("kind")
        if bk in ("var", "const") and not _reaches_end(eng, s, n, iv, b, vals):
            prefix = True
            u.rules.add("R-LOOP-4")
    # R-DIR-6: a descending loop from a variable interior start stops after a count unrelated to the length
    for iv in _all_ivars(n):
        d_, _ = _ivar_shape(iv)
        if d_ == "dec" and (iv.get("init") or {}).get("kind") in ("param", "var"):
            prefix = True
            u.rules.add("R-DIR-6")
    # R-PASS-3a: a cursor resumed from an earlier loop
    for iv in _all_ivars(n):
        c_ = iv.get("continues") or {}
        if c_.get("site") in eng.sites and not (c_.get("copied") or c_.get("compared_other") or c_.get("revisited")):
            from .core import anchor_of
            u.continues = anchor_of(eng.sites[c_["site"]]["anchor"])
            u.continues_site = c_["site"]
            u.rules.add("R-PASS-3a")
    early_count = prefix
    if data_exit and early_count:
        u.early = "data_and_count"
    elif data_exit:
        u.early = "data"
    elif early_count:
        u.early = "count"
    elif data_exit is None:
        u.early = U
    else:
        u.early = "none"
    u.res.use("early_exit", lv(lp))
    reads_any_ivar_kinds = set()
    for key in u.order:
        src = u.sources[key]
        info = per.get(key, {"acc": [], "calls": []})
        req, used, pat = _source_req(eng, u, n, src, info, vals, order, data_exit, prefix, lockstep_ends)
        u.req[key] = req
        u.used[key] = used
        if pat:
            u.access_pattern[key] = pat
    if n.joint:
        u.nest_depth = 1 + max(x.depth for x in nodes if x.absorbed_into is n) - n.depth if \
            any(x.absorbed_into is n for x in nodes) else None
        u.rules.add("R-UNIT-3")
    u.idiom = _idiom(eng, n, u, data_exit)
    u.escapes = False
    # R-EXCL-8 v2: an index passed to a callee together with the source positions it; the loop escapes
    if any(_call_op(eng, c) is None and c.get("position") is not None for c, _ in n.calls):
        u.escapes, u.escape_kinds = True, ["passed_unknown"]
        u.rules.add("R-SCOPE")
    if any(x.get("returns") == "position" for x in exits):
        pass
    return u


def _reaches_end(eng, s, n, iv, b, vals):
    """R-LOOP-4 (v2): (1) a size query or a listed derived form (a local initialised from the size, `size ÷ k` as the
    outer bound of a nest that jointly indexes with inner bound k); (2) the creation length of a source (F2: same
    tokens after normalisation, not invalidated before this loop); (3) a lockstep partner's size (handled by the
    caller: bound kind `end`). Everything else is a prefix."""
    if b.get("via_local"):
        return True
    fs = b.get("from_size_of") or b.get("x_from_size_of")
    nest_derived = (n.joint or any(x.absorbed_into is n for x in _all_nodes(n))) and \
        any((x.get("bound") or {}).get("from_size_of") or (x.get("bound") or {}).get("x_from_size_of") for x in _all_ivars(n))
    if fs or nest_derived:
        # size ÷ k as the outer bound of a nest jointly indexing i*k + j with inner bound k (R-LOOP-4.1)
        return bool(nest_derived)
    toks = V2.norm_tokens(b.get("tokens") or (b.get("name") if b.get("kind") == "var" else None)
                          or (str(b.get("value")) if b.get("kind") == "const" else None))
    if toks is None:
        return False
    for v in vals.values():
        init = ((v.get("binding") or {}).get("init") or {})
        ln = init.get("length") or {}
        if not ln:
            continue
        cands = [ln.get("tokens")] + list(ln.get("dims") or [])
        if any(V2.norm_tokens(c) == toks for c in cands if c is not None) and s["id"] not in (ln.get("invalidated_before") or []):
            b["_end"] = True          # R-LOOP-4.2: the creation length
            return True
    return False


def _all_nodes(n):
    out = []
    for c in n.children:
        out.append(c)
        out += _all_nodes(c)
    return out


def _all_ivars(n):
    out = list(n.ivars.values())
    for c in n.children:
        if c.absorbed_into is n:
            out += _all_ivars(c)
    return out


def _source_req(eng, u, n, src, info, vals, order, data_exit, prefix, lockstep_ends):
    acc, calls = info["acc"], info["calls"]
    ivars = {}
    for iv in _all_ivars(n):
        ivars[iv["name"]] = iv
    req = base()
    used = None
    pat = None
    reads = [a for a in acc if a.get("mode") in ("read", "readwrite")]
    writes = [a for a in acc if a.get("mode") in ("write", "readwrite")]
    cur = [iv for iv in n.ivars.values() if iv.get("kind") in ("iterator", "pointer", "state") and
           iv.get("of") and binding_id(vals.get(iv["of"])) == binding_id(src.value) and binding_id(src.value)]
    if not cur:
        cur = [iv for iv in n.ivars.values() if iv.get("kind") in ("iterator", "pointer", "state") and
               vals.get(iv.get("of")) is src.value]
    prov_acc = src.ti.prov["access"] if src.ti.prov else U
    rules = u.rules
    used_obs = base()
    jump = False

    def do_jump(p):
        nonlocal jump, pat
        jump = True
        pat = p
        if prov_acc in ("random", "contiguous"):
            req["access"] = "random"
        elif prov_acc == U:
            req["access"] = "random"
            rules.add("R-ACC-CONV")
        rules.add("R-ACC")

    used_ivars = []
    for a in acc:
        for t in (a.get("index") or {}).get("terms", []) or []:
            if t["ivar"] not in used_ivars:
                used_ivars.append(t["ivar"])
        for m in (a.get("index") or {}).get("midpoint", []) or []:
            pass
    for c in calls:
        for t in ((c.get("position") or {}).get("terms", []) or []):
            if t["ivar"] not in used_ivars:
                used_ivars.append(t["ivar"])
    for iv in cur:
        if iv["name"] not in used_ivars:
            used_ivars.append(iv["name"])
    integer_access = any(n2 in ivars and ivars[n2].get("kind") == "integer" for n2 in used_ivars) or \
        any((a.get("index") or {}).get("midpoint") for a in acc)
    if integer_access:
        used_obs["access"] = "random"
    exhausted = True if data_exit is False else (None if data_exit is None else False)
    full_bound = False
    for name in used_ivars:
        iv = ivars.get(name, {})
        b = iv.get("bound") or {}
        if b.get("kind") in ("end", "sentinel", "start") or (b.get("kind") == "ivar") or b.get("from_size_of") or b.get("_end"):
            full_bound = True
    if not used_ivars and not acc and calls:
        full_bound = True
    if prefix:
        exhausted = False
    # ---- shape
    if any((a.get("index") or {}).get("midpoint") for a in acc):
        pat = "halving"
        u.idiom_hint = "binary_search"
        if prov_acc in ("random", "contiguous") or prov_acc == U:
            req.update(passes="multi", access="random", size="exact", order="sorted")
            if prov_acc == U:
                rules.add("R-ACC-CONV")
        else:
            req["order"] = "sorted"
        u.reqmin_override[src.key] = "sorted"
        rules.update({"R-IDIOM", "R-ORDER-4", "R-ACC"})
        used_obs["position"] = "ordered"
        exhausted = False
    elif any((a.get("index") or {}).get("indirect") for a in acc):
        do_jump("random")
    elif acc and all((a.get("index") or {}).get("unknown") or (not a.get("index") and a.get("syntax") != "element")
                     for a in acc):
        do_jump("random")          # R-ACC-5 (v2): a non-affine index is a jump (random iff provided random)
        rules.add("R-ACC-5")
    elif any(any(not isinstance(t.get("coef", 1), int) for t in (a.get("index") or {}).get("terms", []) or []) for a in acc):
        # loop nest jointly indexing one source (R-LOOP-2)
        inner = max((ivars[t["ivar"]] for a in acc for t in (a.get("index") or {}).get("terms", []) or [] if t["ivar"] in ivars),
                    key=lambda iv: _depth_of(n, iv["name"]))
        unit_coef = any(t["ivar"] == inner["name"] and t.get("coef", 1) == 1 for a in acc
                        for t in (a.get("index") or {}).get("terms", []) or [])
        if unit_coef:
            pat = "nested_storage_order"
        else:
            pat = "nested_cross_order"
            do_jump("nested_cross_order")
            req["passes"] = ax_max("passes", req["passes"], "restartable")
        rules.add("R-LOOP-2")
    else:
        shapes = {name: _ivar_shape(ivars.get(name, {})) for name in used_ivars}
        incs = [nm for nm, (d, _) in shapes.items() if d == "inc"]
        decs = [nm for nm, (d, _) in shapes.items() if d == "dec"]
        if len(used_ivars) >= 2 and incs and decs:
            i, j = incs[0], decs[0]
            ji = ivars.get(j, {}).get("init") or {}
            if ji.get("kind") == "end":
                req["direction"] = "double_ended"
                pat = "converging"
                rules.add("R-RW-6")
                used_obs["position"] = "ordered"
            else:
                req["direction"] = "reverse_step"
        elif len(incs) >= 2:
            req["passes"] = "multi"
            pat = "two_cursor_forward"
            rules.add("R-PASS-4")
            wix = {t["ivar"] for a in writes for t in (a.get("index") or {}).get("terms", []) or []}
            rix = {t["ivar"] for a in reads for t in (a.get("index") or {}).get("terms", []) or []}
            if wix and wix != rix:
                u.write_behind.add(src.key)
        elif decs:
            j = decs[0]
            iv = ivars.get(j, {})
            init = iv.get("init") or {}
            if init.get("kind") == "end" or (init.get("kind") == "start" and False):
                req["direction"] = "reverse_only"
                pat = "dec_unit" if shapes[j][1] == 1 else "dec_const"
                rules.add("R-RW-5")
            elif init.get("kind") == "ivar":
                req["direction"] = "reverse_step"
                req["passes"] = ax_max("passes", req["passes"], "restartable")
                pat = "dec_unit"
                rules.update({"R-DIR", "R-RW-11"})
            else:
                do_jump("dec_var")
            used_obs["direction"] = "reverse_step"
        elif incs:
            i = incs[0]
            iv = ivars.get(i, {})
            d, stp = shapes[i]
            init = iv.get("init") or {}
            if stp == 1 or stp == "mixed" or stp is None:
                pat = "inc_unit" if stp == 1 else "inc_data"
                rules.add("R-RW-1")
            else:
                pat = "inc_const"
                rules.add("R-RW-2")
            if init.get("kind") == "ivar":
                req["passes"] = ax_max("passes", req["passes"], "restartable")
                rules.add("R-RW-11")
            elif init.get("kind") == "var" and not iv.get("continues"):
                do_jump("inc_var")
            elif init.get("kind") == "end":
                pass
            if any((a.get("index") or {}).get("base") == "end" for a in acc):
                req["size"] = "exact"
                u.extra_exact.add(src.key)
                rules.add("R-SIZE-3")
        else:
            for nm, (d, _) in shapes.items():
                if d in ("var",):
                    do_jump("inc_var")
                elif d == "data":
                    do_jump("inc_data")
                    rules.add("J6")
            if not pat and cur:
                pat = "inc_unit"
        # constant offsets a[i-1] (R-LOOP-3)
        if any((a.get("index") or {}).get("const") for a in acc if not (a.get("index") or {}).get("base") == "end"):
            rules.add("R-LOOP-3")
    # ---- R-FALLBACK: accesses whose shape no rule covers -> required = used
    if pat is None and acc and not jump and not used_ivars:
        rules.add("R-FALLBACK")
        if integer_access or prov_acc in ("random", "contiguous"):
            req["access"] = "random" if prov_acc != "sequential" else "sequential"
    rkeys = {_ixkey(a.get("index")) for a in reads}
    if writes and reads and any(_ixkey(w.get("index")) not in rkeys for w in writes):
        u.write_behind.add(src.key)
        if used_ivars and all(_ivar_shape(ivars.get(nm, {}))[0] == "inc" for nm in used_ivars) and \
                any((w.get("index") or {}).get("const", 0) < max((r.get("index") or {}).get("const", 0) for r in reads)
                    for w in writes):
            req["passes"] = ax_max("passes", req["passes"], "multi")   # forward: read ahead, write behind (two positions)
            rules.add("R-PASS-4")
    # ---- exhaustion and size
    reading_calls = [c for c in calls if _call_op(eng, c) in ("back", "front", "erase") or
                     (_call_op(eng, c) is None and c.get("position") is not None)]
    is_sink = bool(writes or calls) and not reads and not cur and not reading_calls
    if reading_calls and not reads:
        reads = reading_calls
    if exhausted and (full_bound or n.joint or lockstep_ends) and not is_sink:
        req["size"] = ax_max("size", req["size"], "finite")
        rules.add("R-SIZE-1")
    elif exhausted is None and not is_sink and req["size"] != "exact":
        req["size"] = U
    if req["direction"] in ("reverse_only", "double_ended"):
        req["size"] = ax_max("size", req["size"], "finite")
        rules.add("R-SIZE-2")
        for nm in used_ivars:
            init = (ivars.get(nm, {}).get("init") or {})
            if init.get("kind") == "end" and init.get("of") in vals and vals[init["of"]] is not src.value and \
                    binding_id(vals[init["of"]]) != binding_id(src.value):
                req["size"] = "exact"          # lockstep partner read from the leader's end (R-ZIP-REV v2)
                rules.add("R-ZIP-REV")
    if req["direction"] == "double_ended":
        req["passes"] = "single" if req["passes"] in ("single", "restartable") else req["passes"]
    # ---- mutation
    mut = []
    if writes:
        mut.append("assign")
    stable = False
    for c in calls:
        op = _call_op(eng, c)
        ent = _call_entry(eng, c) or {}
        if op is None and c.get("position") is not None:
            continue                      # position passed to a callee (R-EXCL-8 v2): an escape, not a mutation
        if op in ("back", "front"):
            if op == "back":
                req["direction"] = ax_max("direction", req["direction"], "reverse_only")
                req["size"] = ax_max("size", req["size"], "finite")     # R-SIZE-2
            continue
        if op == "erase" and (ent.get("args") or {}).get("at_back"):
            req["direction"] = ax_max("direction", req["direction"], "reverse_only")
            req["size"] = ax_max("size", req["size"], "finite")
        if op == "append":
            mut.append("append")
        elif op in ("insert", "erase"):
            mut.append("structural")
            pos_iv = [t["ivar"] for t in (c.get("position") or {}).get("terms", []) or []]
            if any(ivars.get(p, {}).get("kind") == "iterator" for p in pos_iv) and not c.get("result_to_ivar"):
                stable = True
        elif op == "swap_elements":
            mut.append("swap")
        elif op is None or op == U:
            mut.append(U)
    if U in mut:
        req["mutation"] = [U]
    else:
        req["mutation"] = [m for m in ("swap", "assign", "append", "structural") if m in mut]
    if stable:
        req["stability"] = "stable"
        rules.add("R-STAB")
    if "structural" in mut:
        rules.add("R-LOOP-5")
    # ---- element references
    if any(a.get("element_ref") == "kept" for a in acc) or any(c.get("element_ref") == "kept" for c in calls):
        req["element"] = "reference"
        used_obs["element"] = "reference"
        rules.add("R-ELEM")
    # ---- order
    role_sink = is_sink
    if req["order"] != "sorted":
        req["order"] = "none" if role_sink else (order if order != "none" or not role_sink else "none")
        if role_sink:
            req["order"] = "none"
    # ---- positions returned (R-RESULT)
    if any(x.get("returns") == "position" for x in n.loop.get("exits", []) or []):
        req["passes"] = ax_max("passes", req["passes"], "multi")
        req["position"] = ax_max("position", req["position"], "equality")
        rules.add("R-RESULT")
    # sinks: no size requirement (R-SIZE-4)
    if role_sink:
        req["size"] = "none"
        rules.add("R-SIZE-4")
    src.role = "sink" if role_sink else ("inout" if (writes or [c for c in calls if _call_op(eng, c) in
                                                                         ("insert", "erase", "swap_elements", "append")]) else "input")
    if role_sink and calls and all(_call_op(eng, c) == "append" for c in calls):
        src.sink_kind = "append"
    # used (R-USED)
    if any((ivars.get(nm, {}).get("bound") or {}).get("kind") == "end" and
           (ivars.get(nm, {}).get("kind") == "integer") for nm in used_ivars):
        used_obs["size"] = "exact"
    used = {ax: ax_max(ax, req[ax], used_obs[ax]) if ax != "mutation" else req[ax] for ax in AXES}
    return req, used, pat


def _depth_of(n, name):
    if name in n.ivars:
        return n.depth
    for c in n.children:
        d = _depth_of(c, name)
        if d:
            return d
    return 0


def _idiom(eng, n, u, data_exit):
    """R-IDIOM: the closed list of loop signatures; null otherwise."""
    if getattr(u, "idiom_hint", None) == "binary_search":
        u.rules.add("R-IDIOM")
        return "binary_search"
    lp = n.loop
    if not _body_observed(n):
        return U
    if _live_children(n):
        return None
    effects = lp.get("effects", []) or []
    exits = lp.get("exits", []) or []
    writes = [a for a, _ in n.acc if a.get("mode") in ("write", "readwrite")]
    calls = [c for c, _ in n.calls]
    reads = [a for a, _ in n.acc if a.get("mode") in ("read", "readwrite")]
    res = None
    # converging pattern
    conv = any(v == "converging" for v in u.access_pattern.values())
    if len(effects) == 1 and not exits and not writes and not calls:
        e = effects[0]
        if e.get("kind") == "update" and e.get("op") in ("min", "max") and e.get("rhs") in ("element", "elements"):
            res = "min_max"
        elif e.get("kind") == "update" and e.get("op") not in (None, "other") and e.get("rhs") in ("element", "elements") \
                and not e.get("conditional"):
            res = "fold"
        elif e.get("kind") == "update" and e.get("rhs") == "const" and e.get("op") == "+":
            res = "count"
    elif not effects and exits and not writes and not calls:
        if conv and all(x.get("returns") == "const" for x in exits):
            res = "compare"
    elif exits and not writes and not calls and all(x.get("kind") in ("break", "return") for x in exits):
        if any(e.get("kind") == "assign" and e.get("rhs") in ("element", "position") for e in effects) and \
                all(e.get("kind") == "assign" for e in effects):
            res = "find"
        elif all(e.get("kind") == "assign" and e.get("rhs") == "const" for e in effects):
            res = "any_all"
    elif not effects and not exits and writes and not calls and reads and all(
            any(n.ivars.get(t["ivar"], {}).get("secondary") for t in (w.get("index") or {}).get("terms", []) or [])
            for w in writes):
        # R-IDIOM v2: writes through a secondary cursor are a map (every element) or a filter (conditional advance)
        sec = [iv for iv in n.ivars.values() if iv.get("secondary")]
        res = "filter" if any(up.get("conditional") for iv in sec for up in iv.get("updates", []) or []) else "map"
    elif not effects and not exits and writes and not calls:
        if all(a.get("syntax") != "element" and a.get("mode") == "write" for a in writes) and n.ivars and all(
                _ixkey(w.get("index")) in {_ixkey(r.get("index")) for r in reads} for w in writes) and \
                any(r["value"] != w["value"] for r in reads for w in writes) and _full_from_start(n):
            res = "map"
        elif not reads and all((w.get("index") or {}).get("terms") for w in writes):
            res = "fill"
        elif conv:
            res = "reverse"
    elif not effects and not exits and calls and not writes:
        ops = {_call_op(eng, c) for c in calls}
        if ops == {"append"}:
            cond = any(c.get("conditional") for c in calls)
            from_el = all(c.get("args_from_elements") for c in calls)
            if from_el and not cond and _full_from_start(n) and (all(
                    not (r.get("index") or {}).get("const") for r in reads) or len({_ixkey(r.get("index")) for r in reads}) == 1):
                res = "map"
            elif from_el and cond:
                res = "filter"
    elif not effects and not exits and calls and writes:
        pass
    if res:
        u.rules.add("R-IDIOM")
    return res


def _full_from_start(n):
    for iv in n.ivars.values():
        init = iv.get("init") or {}
        if init.get("kind") == "start" and init.get("offset", 0) != 0:
            return False
        if init.get("kind") in ("ivar", "var"):
            return False
    return True


def _foreach_unit(eng, s, n, u, order, data_exit):
    """for-each loop: header pipeline + iterated value + body (R-UNIT-3 'stages first, then for_each')."""
    lp = n.loop
    vals = values_by_vid(s)
    producer = eng.merge_into.get(s["id"]) if n.parent is None else None
    pbind, last = None, None
    hdr_passthrough = False
    if producer:
        r = eng._collect_segment(u, eng.sites[producer], None, None)
        if isinstance(r, int):
            last = r
            pbind = ((eng.sites[producer].get("result") or {}).get("binding") or {}).get("id")
            u.rules.add("R-UNIT-2")
    if lp.get("header"):
        hid = s["id"] + "#hdr" + str(n.depth)
        hs = {"id": hid, "construct": "chain", "chain": lp["header"], "values": s.get("values"), "anchor": s["anchor"],
              "_lvl": s.get("_lvl"), "function": s.get("function")}
        eng.sites[hid] = hs
        eng.map_site(hs)
        r = eng._collect_segment(u, hs, pbind, last)
        if r == "excl":
            return None
        if isinstance(r, int):
            last = r
        elif r is None and u.order:
            hdr_passthrough = True   # header without sequence operations (as_ref()): the loop iterates its source
    if lp.get("header_filter"):
        fl = Stage("filter", "lazy", native="where", syntax="loop")
        fl.lvl = lv(lp)
        it0 = lp.get("iterates")
        if last is not None:
            fl.inputs = [("stage", last)]
        elif it0 in vals:
            fl.inputs = [("src", eng._src(u, s, vals[it0], fl))]
        u.stages.append(fl)
        last = len(u.stages) - 1
        lp = dict(lp, iterates="stage:x")
    ft = Stage("for_each", "terminal", syntax="loop", anchor=n.anchor)
    ft.lvl = lv(lp)
    it = lp.get("iterates")
    if hdr_passthrough:
        it = None
    if last is not None and (not it or it.startswith("stage:") or (vals.get(it) and binding_id(vals[it]) == pbind)):
        ft.inputs = [("stage", last)]
    elif hdr_passthrough:
        ft.inputs = [("src", u.order[0])]
    elif it in vals:
        v = vals[it]
        if pbind and binding_id(v) == pbind and last is not None:
            ft.inputs = [("stage", last)]
        else:
            key = eng._src(u, s, v, ft)
            ft.inputs = [("src", key)]
    else:
        u.add_source("?", None, TypeInfo())
        ft.inputs = [("src", "?")]
    ft.flags["order"] = order
    if order == "none" and any(a.get("syntax") == "element" and a.get("mode") in ("write", "readwrite") for a, _ in n.acc):
        ft.flags["positional_write"] = True
    ft.flags["exhaustive"] = None if data_exit is None else (not data_exit)
    ft.flags["early"] = U if data_exit is None else ("data" if data_exit else "none")
    u.stages.append(ft)
    eng._canonicalise(u, s)
    u.kind = "foreach_loop"
    u.family = "loop"
    u.consumption = {"mode": "loop", "into": None}
    u.res.use("consumption", lv(lp))
    u.pos_used = False
    u.pos_compared = False
    u.escapes = False if _body_observed(n) else U
    eng._requirements_chain(u, s)
    # body: writes through the element, sinks fed from elements, element references
    principal = [k for k, x in ft.inputs if k == "src"]
    iter_keys = [k for k in u.order]
    elem_reads = any(e.get("rhs") in ("element", "elements") for e in lp.get("effects", []) or []) or \
        any(a.get("syntax") == "element" and a.get("mode") in ("read", "readwrite") for a, _ in n.acc) or \
        any(c.get("args_from_elements") for c, _ in n.calls) or bool(lp.get("exits"))
    elem_ref = lambda v: any(t.get("element_is_reference") for t in ((v or {}).get("types") or []))  # noqa: E731
    for a, tn in n.acc:
        av0 = vals.get(a.get("value"))
        if a.get("syntax") == "element" and a.get("through") and elem_ref(av0):
            u.rules.add("R-MUT")      # R-MUT v2: a write through a reference element does not mutate the container
            continue
        if a.get("syntax") != "element" and a.get("index") and av0 is not None and binding_id(av0) not in iter_keys and \
                not any(u.sources[k].value is av0 for k in iter_keys):
            # an element subscript of another source through a loop variable (R-UNIT-3a: the element is a loop
            # variable): a data-dependent jump, order none (O3 v2), no size
            key = eng._src(u, s, av0, ft)
            r = base()
            pa = u.sources[key].ti.prov["access"] if u.sources[key].ti.prov else U
            if pa in ("random", "contiguous") or pa == U:
                r["access"] = "random"
                if pa == U:
                    u.rules.add("R-ACC-CONV")
            if a.get("mode") in ("write", "readwrite"):
                r["mutation"] = ["assign"]
            u.req[key] = r
            u.sources[key].role = "sink" if a.get("mode") == "write" else ("inout" if a.get("mode") == "readwrite" else "input")
            u.rules.add("R-ACC")
            continue
        if a.get("syntax") == "element" and a.get("mode") in ("write", "readwrite"):
            av = vals.get(a.get("value"))
            targets = [k for k in iter_keys if av is not None and (k == binding_id(av) or u.sources[k].value is av)] or iter_keys
            for k in targets:
                if u.sources[k].role != "sink":
                    u.req[k]["mutation"] = ax_max("mutation", u.req[k]["mutation"], ["assign"])
                    # elements assigned without being read (a fill through the element): role sink (schema §3.2)
                    if a.get("mode") == "write" and not elem_reads and _body_observed(n):
                        u.sources[k].role = "sink"
                        u.req[k]["order"] = "none"
                    else:
                        u.sources[k].role = "inout"
        if a.get("element_ref") == "kept":
            for k in iter_keys:
                u.req[k]["element"] = "reference"
                u.rules.add("R-ELEM")
    for c, tn in n.calls:
        v = vals.get(c["value"])
        if v is None:
            continue
        key = eng._src(u, s, v, ft)
        src = u.sources[key]
        op = _call_op(eng, c)
        if c.get("element_ref") == "kept":
            for k in iter_keys:
                u.req[k]["element"] = "reference"
                u.rules.add("R-ELEM")
        if key in iter_keys:
            # structural change of the traversed source through the element (rare in for-each loops)
            u.req[key]["mutation"] = ax_max("mutation", u.req[key]["mutation"], ["structural" if op in ("insert", "erase") else
                                                                                  "append" if op == "append" else U])
            continue
        r = base()
        r["mutation"] = ["append"] if op == "append" else (["structural"] if op in ("insert", "erase") else [U])
        u.req[key] = r
        src.role = "sink"
        src.sink_kind = "append"
        u.rules.add("R-UNIT-3")
    for e in lp.get("effects", []) or []:
        if e.get("kind") == "element_ref_escapes":
            for k in iter_keys:
                u.req[k]["element"] = "reference"
    # R-EXCL-8 on the for-each path (E-EXCL8RANGE): a loop over an integer range whose element positions no source
    if not n.acc and not n.calls and u.order and _body_observed(n) and \
            all(u.sources[k].ti.cls == "integer_range" for k in u.order) and \
            all(st.op in ("for_each", "reverse", "step", "take", "drop") for st in u.stages):
        u.rules.add("R-EXCL-8")
        eng._reject_rule = "R-EXCL-8"
        return None
    u.idiom = _idiom_foreach(eng, n, u)
    for k in u.order:
        if k not in u.used and u.sources[k].role != "sink":
            u.used[k] = copy.deepcopy(u.req[k])
    return u


def _idiom_foreach(eng, n, u):
    lp = n.loop
    if not _body_observed(n):
        return U
    if _live_children(n):
        return None
    effects = lp.get("effects", []) or []
    exits = lp.get("exits", []) or []
    calls = [c for c, _ in n.calls]
    writes = [a for a, _ in n.acc if a.get("mode") in ("write", "readwrite")]
    res = None
    if len(effects) == 1 and not exits and not calls and not writes:
        e = effects[0]
        if e.get("kind") == "update" and e.get("op") in ("min", "max"):
            res = "min_max"
        elif e.get("kind") == "update" and e.get("op") not in (None, "other") and e.get("rhs") in ("element", "elements") \
                and not e.get("conditional"):
            res = "fold"
        elif e.get("kind") == "update" and e.get("rhs") == "const" and e.get("op") == "+":
            res = "count"
    elif exits and not calls and not writes and all(x.get("kind") in ("break", "return") for x in exits):
        if any(e.get("kind") == "assign" and e.get("rhs") in ("element", "position") for e in effects) and \
                all(e.get("kind") == "assign" for e in effects):
            res = "find"
        elif effects and all(e.get("kind") == "assign" and e.get("rhs") == "const" for e in effects):
            res = "any_all"
    elif not effects and not exits and calls and not writes:
        if {_call_op(eng, c) for c in calls} == {"append"} and all(c.get("args_from_elements") for c in calls):
            res = "filter" if any(c.get("conditional") for c in calls) else "map"
    if res:
        u.rules.add("R-IDIOM")
    return res


def _stray_unit(eng, s, kind, x):
    """An access or call in a loop body that is not through the loop's induction variables: its own site."""
    from .core import Unit
    if not x.get("anchor"):
        return None
    vals = values_by_vid(s)
    v = vals.get(x.get("value"))
    u = Unit(eng, s, x["anchor"])
    u.kind, u.family = "access", "access"
    if kind == "access":
        op = "index_write" if x.get("mode") == "write" else "index_read"
        st = Stage(op, "in_place" if op == "index_write" else "terminal", syntax=x.get("syntax"), anchor=x.get("anchor"))
        st.flags["index"] = [x.get("index") or {"unknown": True}]
    else:
        op = _call_op(eng, x) or U
        st = Stage(op, "in_place" if op in ("append", "insert", "erase", "swap_elements") else U, anchor=x.get("anchor"),
                   native=x.get("spelled") or x.get("name"), syntax="method")
    st.lvl = lv(x)
    u.stages.append(st)
    if v is not None:
        key = eng._src(u, s, v, st)
        st.inputs = [("src", key)]
    u.consumption = {"mode": "in_place" if st.form == "in_place" else "scalar", "into": None}
    u.res.use("consumption", lv(x))
    eng._requirements_chain(u, s)
    u.early = "none"
    return u
