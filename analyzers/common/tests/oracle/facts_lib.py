"""Helpers for writing ideal (level-F) site facts for the conformance corpus by hand.

Anchors are computed from the corpus files (line of the `SITE <id>` marker, byte column of the
named token), so that the facts stay correct if the corpus is re-indented.
"""
import json
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
CONF = os.path.join(ROOT, "spec", "conformance")


class Corpus:
    def __init__(self, lang):
        self.lang = lang
        self.dir = os.path.join(CONF, lang)
        self.lines = {}
        self.facts = []
        self.ids = set()

    def _lines(self, f):
        if f not in self.lines:
            with open(os.path.join(self.dir, f), "rb") as fh:
                self.lines[f] = fh.read().split(b"\n")
        return self.lines[f]

    def line_of(self, f, marker):
        pat = re.compile(rb"\bSITE (?:I\d+\.[a-z]\s+)*" + re.escape(marker.encode()) + rb"\b")
        for i, l in enumerate(self._lines(f), 1):
            if pat.search(l) and b"HELPER-SITE" not in l and b"NOSITE" not in l:
                return i
        raise KeyError(f"{f}: marker SITE {marker} not found")

    def line_containing(self, f, text, after=0):
        for i, l in enumerate(self._lines(f), 1):
            if i > after and text.encode() in l:
                return i
        raise KeyError(f"{f}: no line containing {text!r}")

    def anc(self, f, marker, token, nth=0, line=None):
        ln = line or self.line_of(f, marker)
        raw = self._lines(f)[ln - 1]
        tok = token.encode()
        pos = -1
        for _ in range(nth + 1):
            pos = raw.find(tok, pos + 1)
            if pos < 0:
                raise KeyError(f"{f}:{ln}: token {token!r} (#{nth}) not found")
        return {"path": f, "line": ln, "col": pos + 1, "token": token}

    def ancl(self, f, text, token, nth=0, after=0):
        return self.anc(f, None, token, nth, line=self.line_containing(f, text, after))

    def file_fact(self, f, included_by=None):
        heads = []
        for l in self._lines(f)[:20]:
            s = l.decode("utf-8", "replace")
            m = re.search(r"(//|#|/\*)(.*?)(\*/)?$", s)
            if m and not s.strip().startswith("#include") and not s.strip().startswith("#pragma") and \
                    not s.strip().startswith("#define") and not s.strip().startswith("#!["):
                heads.append(m.group(2).strip())
        d = {"fact": "file", "path": f, "language": self.lang, "lvl": "P0", "head_comments": heads}
        if included_by:
            d["included_by"] = included_by
        self.facts.append(d)

    def add(self, fid, anchor, construct, body, fn=None, values=None, result=None, ctx=None, inst=None):
        assert fid not in self.ids, fid
        self.ids.add(fid)
        d = {"fact": "site", "id": fid, "lvl": "P0", "anchor": anchor, "construct": construct}
        if fn:
            d["function"] = fn
        if ctx:
            d["context"] = ctx
        if values:
            d["values"] = values
        d[construct] = body
        if result is not None:
            d["result"] = result
        if inst:
            d["instantiations"] = inst
        self.facts.append(d)
        return fid

    def write(self, path):
        with open(path, "w") as f:
            f.write(json.dumps({"fact": "run", "ir_version": "2", "front_end": {"name": f"oracle-{self.lang}", "version": "1"},
                                "language": self.lang, "level": "F"}) + "\n")
            for x in self.facts:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")


# ------------------------------------------------------------------ fact constructors
def T(canonical, element=None, spelled=None, via="declaration", lvl="P2", gp=None):
    d = {"canonical": canonical, "via": via, "lvl": lvl}
    if element:
        d["element"] = element
    if spelled:
        d["spelled"] = spelled
    if gp:
        d["generic_param"] = gp
    return d


def V(vid, expr, types=None, bid=None, decl="param", init=None, reassigned=False, lvl="P1", **kw):
    d = {"vid": vid, "expr": expr, "lvl": lvl}
    if bid:
        b = {"name": expr.split(".")[0].split("[")[0], "id": bid, "decl": decl, "reassigned": reassigned}
        if init:
            b["init"] = init
        d["binding"] = b
    if types:
        d["types"] = types if isinstance(types, list) else [types]
    d.update(kw)
    return d


def FN(fid, name, generic=None, lvl="P1"):
    d = {"id": fid, "name": name, "kind": "function", "lvl": lvl}
    if generic:
        d["generic_params"] = generic
    return d


def S(name, syntax="call", receiver=None, args=None, q=None, spelled=None, anchor=None, lvl="P0", origin="std", **kw):
    d = {"name": name, "syntax": syntax, "lvl": lvl}
    if q:
        d["qualifier"] = q
    if spelled:
        d["spelled"] = spelled
    if anchor:
        d["anchor"] = anchor
    if receiver is not None:
        d["receiver"] = receiver
    d["args"] = args or []
    d["arity"] = len(d["args"])
    if origin:
        d["decl"] = {"qualified": spelled or ((q + "::") if q else "") + name, "origin": origin, "lvl": "P3"}
    d.update(kw)
    return d


def A(kind, lvl="P1", **kw):
    d = {"kind": kind, "lvl": lvl}
    d.update(kw)
    return d


def it(v, pos, sign=None, k=None, value=None):
    d = A("iter", value=v, pos=pos)
    if sign:
        d["offset"] = {"sign": sign, "k": k or "literal"}
        if value is not None:
            d["offset"]["value"] = value
    return d


def val(v, **kw):
    return A("value", value=v, **kw)


def clo(kind="predicate", op=None, params=1):
    sh = {"kind": kind}
    if op:
        sh["op"] = op
    return A("closure", closure={"params": params, "shape": sh})


def fnarg(name):
    return A("function", name=name)


def lit(x):
    return A("literal", literal=str(x))


def var(name, constant=False):
    return A("variable", name=name, constant=constant)


def stg(n):
    return A("stage", stage=f"stage:{n}")


def idx(v, **ix):
    return A("index", value=v, index=ix)


def R(use, lvl="P1", **kw):
    d = {"use": use, "lvl": lvl}
    d.update(kw)
    return d


def bound(name, bid, uses, lvl="P1"):
    return R("bound", lvl=lvl, binding={"name": name, "id": bid, "reassigned": False, "uses": uses})


def IV(name, kind="integer", init=None, bound=None, updates=None, of=None, derived=None, lvl="P1"):
    d = {"name": name, "kind": kind, "lvl": lvl}
    if of:
        d["of"] = of
    if init is not None:
        d["init"] = init
    if bound is not None:
        d["bound"] = bound
    if updates is not None:
        d["updates"] = updates
    if derived:
        d["derived"] = derived
    return d


def ix(*terms, const=0, base=None):
    d = {"terms": [{"ivar": t[0], "coef": t[1]} if isinstance(t, tuple) else {"ivar": t, "coef": 1} for t in terms],
         "const": const}
    if base:
        d["base"] = base
    return d


def acc(v, index, mode="read", syntax="subscript", **kw):
    d = {"value": v, "index": index, "mode": mode, "syntax": syntax}
    d.update(kw)
    return d


def upd(var_, op="+", rhs="element", vt="int", cond=False):
    return {"kind": "update", "var": var_, "var_type": vt, "op": op, "rhs": rhs, "conditional": cond, "lvl": "P2"}
