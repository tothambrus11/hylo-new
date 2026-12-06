"""Library-family sites: operation mapping (table), canonical forms (R-CANON-*), sources and roles,
and required vectors from the operation table (R-OP) with propagation (R-PROP)."""
import copy

from .caps import U, AXES, base, delta, vmax, ax_max, ge, unknown_vec
from .common import (TypeInfo, type_info, element_kind, binding_id, FUNC_OPS, COMMUTATIVE_OPS)
from .facts import lv, lmax

LAZY_PASS = {"map", "filter", "filter_map", "inspect", "view", "enumerate", "take", "take_while", "drop", "drop_while", "step",
             "concat", "flatten", "flat_map", "intersperse", "split", "scan", "reverse", "zip", "window", "chunk", "group", "dedup",
             "slice", "drop_last", "cycle", "product", "merge", "set_algebra"}
FILTERLIKE = {"filter", "filter_map", "take_while", "drop_while", "flatten", "flat_map"}
ORDER_SEQ_LAZY = {"enumerate", "take", "drop", "window", "chunk", "group", "concat", "scan", "zip", "step", "take_while",
                  "drop_while"}   # R-ORDER O4/O5
SHORT_CIRCUIT = {"find", "contains", "any_all", "search_subseq", "is_sorted", "take_while"}
EXHAUSTIVE_TERMINALS = {"fold", "count", "min_max", "find_last", "for_each", "collect", "set_algebra"}
NOT_EXHAUSTIVE = {"find", "contains", "any_all", "search_subseq", "is_sorted", "index_read", "front", "back", "nth",
                  "binary_search", "is_empty", "raw_view", "erase", "insert", "swap_elements", "index_write", "size"}
SEQ_ARG_OPS = {"zip", "concat", "append", "merge", "set_algebra", "compare", "collect", "product", "map", "copy", "flatten"}


class Stage:
    def __init__(self, op, form, raw=None, anchor=None, native=None, syntax=None, args=None, entry=None, implicit=False):
        self.op, self.form, self.raw, self.anchor, self.native, self.syntax = op, form, raw, anchor, native, syntax
        self.args = args or {}
        self.entry = entry
        self.implicit = implicit
        self.inputs = []        # ('src', key) | ('stage', idx)
        self.flags = {}
        self.lvl = lv(raw) if raw else "P0"

    def record(self, idx_map):
        d = {"op": self.op or U, "form": self.form or U}
        if self.native:
            d["native"] = self.native
        if self.syntax:
            d["syntax"] = {"constructor": "call", "property": "method", "comprehension_clause": "comprehension",
                           "pattern": "subscript"}.get(
                self.syntax, self.syntax)
        ins = []
        for kind, x in self.inputs:
            if kind == "src":
                if x in idx_map:
                    ins.append(idx_map[x])
            else:
                ins.append(f"stage:{x}")
        if ins:
            d["inputs"] = ins
        args = {k: v for k, v in self.args.items() if k in ("k", "stable", "key", "commutative", "dims", "hashed", "from_end",
                                                             "lo", "hi", "ends", "unordered")}
        if args:
            d["args"] = args
        if self.form == "lazy":
            d["evaluation"] = "recompute"
        if self.anchor:
            d["anchor"] = {k: self.anchor[k] for k in ("path", "line", "col", "token", "ordinal") if k in self.anchor}
        return d


class Source:
    def __init__(self, key, value, ti, site_id):
        self.key, self.value, self.ti, self.site_id = key, value, ti, site_id
        self.read = False
        self.written = False
        self.sink_kind = None     # 'append' | 'assign'
        self.principal_of = None  # stage index where it is the principal (in-place target)
        self.entry_stage = None   # first stage that reads it
        self.flags = {}
        self.view = None

    @property
    def expr(self):
        return (self.value or {}).get("expr")


# ---------------------------------------------------------------------------- mapping
class Mapper:
    def __init__(self, eng, site, values):
        self.eng, self.site, self.values = eng, site, values
        self.table = eng.table

    def vinfo(self, vid):
        v = self.values.get(vid)
        return type_info(v, self.table) if v else TypeInfo()

    def receiver_info(self, st, mapped_prev):
        r = st.get("receiver")
        if r is None:
            return None, None
        if isinstance(r, str) and r.startswith("stage:"):
            return "stage", None
        v = self.values.get(r)
        if v is not None and self.eng.value_is_pipeline(v):
            return "stage", None
        return "value", self.vinfo(r)

    def seq_inputs(self, st):
        """yield TypeInfo (or 'stage') for every input that may be a sequence."""
        out = []
        r = st.get("receiver")
        if r:
            if r.startswith("stage:"):
                out.append("stage")
            else:
                out.append(self.vinfo(r))
        for a in st.get("args", []) or []:
            k = a.get("kind")
            if k in ("stage",):
                out.append("stage")
            elif k in ("value", "iter", "range", "index", "inserter") and a.get("value"):
                v = self.values.get(a["value"])
                if v is not None and self.eng.value_is_pipeline(v):
                    out.append("stage")
                else:
                    out.append(self.vinfo(a["value"]))
            elif k == "keyword" and a.get("arg"):
                pass
        return out

    def has_seq_input(self, st):
        ins = self.seq_inputs(st)
        if any(x == "stage" or (isinstance(x, TypeInfo) and x.known and x.cls != "not_a_sequence") for x in ins):
            return True
        if ins and all(isinstance(x, TypeInfo) and x.cls == "not_a_sequence" for x in ins):
            return False
        if not ins:
            return False
        return None

    def cond(self, when, st):
        """True / False / None (facts insufficient)."""
        if not when:
            return True
        res = True

        def comb(v):
            nonlocal res
            if v is False:
                res = False
            elif v is None and res is not False:
                res = None

        kind, ti = self.receiver_info(st, None)
        if kind is None:
            # free functions (Julia, C++ algorithms): the first sequence-like argument plays the receiver's part
            for a in st.get("args") or []:
                if a.get("kind") in ("value", "iter", "range") and a.get("value") in self.values:
                    v = self.values[a["value"]]
                    kind, ti = ("stage", None) if self.eng.value_is_pipeline(v) else ("value", self.vinfo(a["value"]))
                    break
                if a.get("kind") == "stage":
                    kind, ti = "stage", None
                    break
        for k, want in when.items():
            if k == "receiver_class" or k == "receiver_not_class":
                if kind == "stage":
                    v = "lazy_adaptor" in want
                elif ti is None or not ti.known:
                    v = None
                else:
                    v = ti.cls in want
                comb(v if k == "receiver_class" else (None if v is None else not v))
            elif k == "receiver_is_iterator":
                if st.get("receiver_is_iterator") is not None:
                    v = bool(st["receiver_is_iterator"])
                elif kind == "stage":
                    v = True
                elif ti is not None and ti.known:
                    v = ti.cls in ("generator", "io", "lazy_adaptor")
                elif kind is None:
                    v = False
                else:
                    v = None
                comb(v == want if v is not None else None)
            elif k in ("has_sequence_input", "no_sequence_input"):
                h = self.has_seq_input(st)
                if k == "no_sequence_input":
                    h = None if h is None else (not h)
                comb(h if want else (None if h is None else not h))
            elif k == "receiver_scalar":
                comb(None if ti is None or not ti.known else (ti.cls == "not_a_sequence") == want)
            elif k == "label":
                args = st.get("args") or []
                lab = args[0].get("label") if args else None
                comb(lab == want)
            elif k == "label_not":
                args = st.get("args") or []
                lab = args[0].get("label") if args else None
                comb(lab not in want)
            elif k == "arity":
                n = st.get("arity", len(st.get("args") or []))
                comb(n == want)
            elif k == "has_index_arg":
                comb(any(a.get("kind") == "index" for a in st.get("args") or []) == want)
            elif k == "arity_min":
                n = st.get("arity", len(st.get("args") or []))
                comb(n >= want)
            elif k == "value_inputs_min":
                n = self.count_ranges(st)
                comb(n >= want)
            elif k == "args_subscripts_same_value":
                ix = [a for a in st.get("args") or [] if a.get("kind") == "index"]
                comb(len(ix) == 2 and ix[0].get("value") == ix[1].get("value"))
            elif k == "iter_pair_args":
                comb(self.count_ranges(st) >= 1)
            elif k in ("receiver_direction_min", "receiver_direction_below"):
                d = self.receiver_direction(st)
                if d is None:
                    comb(None)
                else:
                    ok = ge("direction", d, want)
                    comb(ok if k == "receiver_direction_min" else (None if ok is None else not ok))
            elif k == "container_class":
                vs = [a for a in st.get("args") or [] if a.get("kind") == "value" and a.get("value") in self.values]
                if st.get("receiver") and st["receiver"] in self.values:
                    vs.append({"value": st["receiver"]})
                if not vs:
                    comb(None)
                else:
                    cti = self.vinfo(vs[-1]["value"])
                    comb(None if not cti.known else cti.cls in want)
            elif k == "syntax":
                comb(st.get("syntax") in want if st.get("syntax") else None)
            elif k == "qualifiers":
                comb(st.get("qualifier") in want if st.get("qualifier") else None)
            elif k in ("no_sink_value", "no_keyword"):
                pass
            else:
                comb(None)
        return res

    def unqualified_std_only(self, st):
        """C++: every row for this name is std-qualified and no argument shows ADL into std (an iterator pair or a
        value of a std type)."""
        ents = [e for e in self.table.op_candidates(st) if not e.get("syntax") or "call" in e["syntax"]]
        if not ents or not all(e.get("qualifiers") for e in ents):
            return False
        for a in st.get("args") or []:
            if a.get("kind") in ("iter", "range", "stage", "exec_policy", "inserter"):
                return False
            if a.get("kind") == "value" and a.get("value") in self.values:
                ti = self.vinfo(a["value"])
                if ti.known and ti.std is not False:
                    return False
                if not ti.known and not (self.values[a["value"]].get("types")):
                    return False          # facts do not show the type: keep the candidate
        return True

    def receiver_direction(self, st, depth=0):
        """Provided direction of a stage's receiver, through adaptor rows (as_base, min:X) down to the base value."""
        from .caps import ORDER
        r = st.get("receiver")
        if r is None or depth > 20:
            return None
        if r.startswith("stage:"):
            j = int(r.split(":")[1])
            prev = self.eng._mapped_cache.get((self.site["id"], j))
            raw = ((self.site.get("chain") or {}).get("stages") or [])
            praw = raw[j] if j < len(raw) else None
            if praw is None:
                return None
            base = self.receiver_direction(praw, depth + 1)
            if prev is None or prev.op == "view":
                return base
            a = self.table.adaptor(prev.op) if prev.op else None
            if a is None:
                return None
            d = a["provided"]["direction"]
            if d == "as_base":
                return base
            if d.startswith("min:"):
                cap = d[4:]
                if base is None:
                    return None
                o = ORDER["direction"]
                return base if o.index(base) <= o.index(cap) else cap
            return d if d in ORDER["direction"] else None
        ti = self.vinfo(r)
        if ti.known and ti.prov:
            return ti.prov["direction"]
        return None

    def count_ranges(self, st):
        n = 0
        seen = []
        for a in st.get("args") or []:
            if a.get("kind") == "iter" and a.get("pos") in ("begin", "rbegin"):
                seen.append(a.get("value"))
            elif a.get("kind") == "iter" and a.get("pos") in ("end", "rend") and a.get("value") in seen:
                n += 1
            elif a.get("kind") == "value":
                ti = self.vinfo(a["value"])
                v = self.values.get(a["value"])
                if (ti.known and ti.cls != "not_a_sequence") or (v is not None and self.eng.value_is_pipeline(v)):
                    n += 1
        if st.get("receiver") and not st["receiver"].startswith("stage:"):
            pass
        return n

    def map(self, st):
        """-> ('op', entry) | ('excl', rule) | ('none', None) | ('ambiguous', [entries])."""
        from . import v2 as V2
        if st.get("syntax") == "subscript" and V2.keyed_subscript(st, self.values, self.table):
            return "excl", "R-EXCL-1"
        if st.get("syntax") == "subscript" and (st.get("arity") == 0 or (st.get("arity") is None and not st.get("args"))) \
                and self.eng.lang == "julia":
            r = st.get("receiver")
            ti = self.vinfo(r) if r and not str(r).startswith("stage:") else None
            if ti is None or not ti.known or ti.cls not in ("contiguous_growable", "fixed_array"):
                return "excl", "R-EXCL-2"     # r[] on a Ref / zero-dimensional box (R-EXCL-2 v2)
        d = st.get("decl") or {}
        if d and st.get("syntax") not in ("subscript", "comprehension_clause"):
            origin = d.get("origin")
            # R-EXCL-7a / R-EXCL-11 (E-DECL): not a sequence operation; a chain or loop that only consumes its
            # result keeps going with that result as an opaque value, a site made only of such calls is rejected
            if origin == "repo":
                st["_excl_callee"] = "R-EXCL-7"
                return "none", None
            if origin in ("dependency", "third_party") and not self.table.listed_third_party(d, st):
                st["_excl_callee"] = "R-EXCL-11"
                return "none", None
        if self.eng.lang == "cpp" and st.get("syntax") == "call" and not st.get("qualifier") and self.unqualified_std_only(st):
            return "none", None               # E-UNQUAL: an unqualified call with no std argument is not std's algorithm
        if st.get("syntax") == "pattern":
            # R-UNIT-11: destructuring a sequence into a fixed number of names is one index_read access
            return "op", {"op": "index_read", "form": "terminal", "names": [st.get("name")], "status": "codebook",
                          "source": "codebook R-UNIT-11 v2"}
        for e in self.table.op_candidates(st):
            if e.get("beats_collisions") and self.cond(e.get("when"), st) is True:
                return "op", e
        for c in self.table.collisions(st):
            if self.cond(c["when"], st) is True:
                return "excl", c["rule"]
        cands = []
        for e in self.table.op_candidates(st):
            if e.get("qualifiers") and st.get("qualifier") and st["qualifier"] not in e["qualifiers"]:
                continue
            if e.get("syntax") and st.get("syntax") and st["syntax"] not in e["syntax"]:
                continue
            c = self.cond(e.get("when"), st)
            if c is False:
                continue
            cands.append((e, c))
        if not cands:
            return "none", None
        sure = [e for e, c in cands if c is True]
        keys = {(e["op"], e["form"]) for e, _ in cands}
        if len(keys) == 1:
            return "op", (sure[0] if sure else cands[0][0])
        if len(sure) >= 1 and len({(e["op"], e["form"]) for e in sure}) == 1 and len(sure) == len(cands):
            return "op", sure[0]
        if sure and all(c is True for _, c in cands[:1]):
            return "op", cands[0][0]
        return "ambiguous", [e for e, _ in cands]


def fold_op_of(entry, st):
    """Binary operation of a fold: from the entry default or from a closure/function argument."""
    op = (entry.get("args") or {}).get("fold_op")
    idx = entry.get("fold_op_arg")
    args = st.get("args") or []
    cands = []
    if idx is not None:
        if idx == -1:
            cands = [a for a in args if a.get("kind") in ("closure", "function")]
        elif -len(args) <= idx < len(args):
            cands = [args[idx]]
    for a in cands:
        if a.get("kind") == "function":
            return FUNC_OPS.get(a.get("name"), a.get("name") or "other")
        if a.get("kind") == "closure":
            sh = (a.get("closure") or {}).get("shape") or {}
            if sh.get("kind") == "binop":
                return sh.get("op")
            return "other"
    return op


def has_key_arg(entry, st):
    args = st.get("args") or []
    if (entry.get("args") or {}).get("key"):
        return True
    if entry.get("key_by_name") and st.get("name") in entry["key_by_name"]:
        return True
    if entry.get("key_args"):
        return any(a.get("kind") in ("projection", "closure", "function") for a in args)
    if entry.get("key_if_label"):
        return any(a.get("label") == entry["key_if_label"] for a in args) or bool(st.get("trailing_closure"))
    if entry.get("key_if_closure"):
        return any(a.get("kind") in ("closure", "function") for a in args) or bool(st.get("trailing_closure"))
    if entry.get("key_if_function_arg"):
        return any(a.get("kind") in ("closure", "function") for a in args)
    if entry.get("key_if_keyword"):
        return any(a.get("kind") == "keyword" and a.get("keyword") in entry["key_if_keyword"] for a in args)
    return False


def k_kind(entry, st):
    a = entry.get("args") or {}
    if a.get("k"):
        return a["k"]
    idx = entry.get("k_arg")
    if idx is None:
        return None
    args = [x for x in (st.get("args") or []) if x.get("kind") not in ("closure",)]
    if idx >= len(args):
        return entry.get("k_default", "absent")
    x = args[idx]
    if x.get("kind") == "literal":
        return "literal"
    if x.get("kind") == "variable":
        return "constant" if x.get("constant") else "variable"
    return "variable"
