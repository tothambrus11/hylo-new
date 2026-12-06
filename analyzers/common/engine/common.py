"""Helpers shared by the chain, loop and record modules."""
from .caps import U, AXES, unknown_vec
from .facts import lmax, lv, RANK
from .tables import provided_from_entry

COMMUTATIVE_OPS = {"+", "*", "min", "max", "&", "|", "^", "&&", "||", "std::plus", "std::multiplies", "plus", "*", "Base.:+"}
FUNC_OPS = {"std::plus": "+", "std::plus<>": "+", "std::multiplies": "*", "std::multiplies<>": "*", "+": "+", "*": "*",
            "min": "min", "max": "max", "&": "&", "|": "|", "&&": "&&", "||": "||"}
LIBRARY_FAMILY = {"call", "pipeline", "comprehension", "broadcast"}
ACCESS_OPS = {"index_read", "index_write", "front", "back", "size", "is_empty", "raw_view", "swap_elements", "insert", "erase",
              "append", "slice"}
NON_TRAVERSAL_OPS = {"size", "is_empty", "index_read", "index_write", "front", "back", "raw_view", "swap_elements", "insert",
                     "erase", "append"}


class Res:
    """Resolution tracker (schema.md section 6): field -> highest level of the facts consulted."""

    def __init__(self, cap):
        self.cap = cap
        self.d = {}

    def use(self, field, lvl):
        if lvl is None:
            return
        if RANK[lvl] > RANK[self.cap]:
            lvl = self.cap
        self.d[field] = lmax(self.d.get(field), lvl)

    def get(self, field, default="P0"):
        return self.d.get(field, default)


def values_by_vid(site):
    return {v["vid"]: v for v in site.get("values", []) or []}


def binding_id(value):
    b = (value or {}).get("binding") or {}
    return b.get("id")


class TypeInfo:
    """What the engine knows about one value's type."""

    def __init__(self, cls=None, prov=None, basis=None, traits=None, unit=None, std=None, entry=None, env=None, lvl=None,
                 element=None, canonical=None, generic_param=None):
        self.cls, self.prov, self.basis, self.traits, self.unit, self.std = cls, prov, basis, traits, unit, std
        self.entry, self.env, self.lvl, self.element, self.canonical, self.generic_param = entry, env, lvl, element, canonical, generic_param

    @property
    def known(self):
        return self.cls is not None


def type_info(value, table, view=None):
    """Match the value's type facts against the table (best = lowest level that matches)."""
    if not value:
        return TypeInfo()
    if value.get("is_scalar"):
        return TypeInfo(cls="not_a_sequence", lvl=lv(value))
    best = None
    element, gp = None, None
    for t in sorted(value.get("types", []) or [], key=lambda t: RANK[lv(t)]):
        if t.get("element") and element is None:
            element = t["element"]
        if t.get("generic_param"):
            gp = t["generic_param"]
        e, env = table.match_type(t)
        if e is not None and best is None:
            prov, basis, traits, cls, unit, std = provided_from_entry(e, view)
            best = TypeInfo(cls, prov, basis, traits, unit, std, e, env, lv(t), None, t.get("canonical") or t.get("spelled"))
    if best is None:
        for t in value.get("types", []) or []:
            d = t.get("defines")
            if t.get("origin") == "repo" and isinstance(d, list) and d:
                # R-PROV-6 / R-EXCL-7a exemption (E-USERDEF): a repository sequence type is class user_defined
                mt = {"iterate": "ok" if "iteration_protocol" in d else "", "getindex": "ok" if "int_subscript" in d else ""}
                ti = provided_from_method_table(mt, lv(t))
                ti.element, ti.generic_param = element, gp
                ti.canonical = t.get("canonical") or t.get("spelled")
                return ti
        for t in value.get("types", []) or []:
            mt = t.get("method_table")
            if isinstance(mt, dict) and mt:
                ti = provided_from_method_table(mt, lv(t))
                ti.element, ti.generic_param = element, gp
                ti.canonical = t.get("canonical") or t.get("spelled")
                return ti
        ti = TypeInfo(lvl=None)
        ti.element, ti.generic_param = element, gp
        # a known scalar type is not a sequence
        for t in value.get("types", []) or []:
            if table.is_scalar_type(t.get("canonical") or t.get("spelled")):
                ti.cls, ti.lvl = "not_a_sequence", lv(t)
        if gp:
            ti.lvl = None
        return ti
    best.element, best.generic_param = element, gp
    if gp:
        best.cls = None   # generic: class decided by the constraint, not by a matching default
    return best


def element_kind(ti, table):
    """integer / boolean / float / None (unknown) for R-ORDER-2."""
    if ti is None or not ti.element:
        return None
    k = table.is_scalar_type(ti.element)
    if k:
        return k
    return "other"


def provided_from_method_table(mt, lvl):
    """R-PROV-JULIA for a type absent from the per-type table: the trait rows of schema §7.4 applied to the
    methods a front end found applicable ('ok'). Passes stay unknown (only the per-type table decides them)."""
    def ok(*names):
        return any(str(mt.get(n, "")).lower() in ("ok", "true", "yes") for n in names)
    sup = set(mt.get("supertypes", []) or [])
    v = unknown_vec()
    v["direction"] = "forward" if ok("iterate") else U
    if ok("iterate(::Iterators.Reverse{T})", "iterate_reverse"):
        v["direction"] = "reverse_only"
    if ok("getindex", "getindex(::T, ::Int)") or "AbstractArray" in sup:
        v.update(access="random", position="ordered", direction="reverse_step")
        if ok("length", "size") or "AbstractArray" in sup:
            v["size"] = "exact"
    elif ok("iterate"):
        v["access"] = "sequential"
    if ok("pointer", "strides") or "DenseArray" in sup:
        v["access"] = "contiguous"
    muts = []
    if ok("setindex!", "setindex!(::T, _, ::Int)"):
        muts += ["swap", "assign"]
    if ok("push!", "append!"):
        muts.append("append")
    if ok("deleteat!", "insert!", "resize!", "filter!"):
        muts.append("structural")
    v["mutation"] = [m for m in ("swap", "assign", "append", "structural") if m in muts]
    v["element"] = "value"
    v["stability"] = U
    basis = {ax: ("type" if not (v[ax] == U or v[ax] == [U]) else U) for ax in AXES}
    return TypeInfo("user_defined", v, basis, None, None, False, None, None, lvl)
