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
