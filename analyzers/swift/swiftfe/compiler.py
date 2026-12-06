"""P3/F enrichment: resolved types and declarations from the Swift compiler's typed AST.

Mechanism (README "Choice of compiler interface"): `swift-frontend -frontend -dump-ast
-dump-ast-format json` for a batch of primary files of one module.  Every expression node carries
its resolved type (mangled), a byte range, and for references the declaration's USR and the
generic substitution map.  The syntax facts (syntax.py) keep the byte positions of every value
expression and every stage's name token, so each fact is matched to AST nodes by byte offset and
enriched with objects of level P3 (no project build) or F (the project's own build).

The compiler's output is untrusted text from untrusted code; it is parsed as JSON only.
"""
import json
import os
import re
import subprocess

from . import swtypes as T
from .expr import strip

STD_MODULES = {"Swift", "_Concurrency", "_StringProcessing", "Synchronization", "RegexBuilder", "_Volatile",
               "Distributed", "Observation", "_Differentiation", "Cxx", "CxxStdlib"}
REF_KINDS = ("declref_expr", "member_ref_expr", "overloaded_decl_ref_expr", "dynamic_member_ref_expr",
             "subscript_expr", "dynamic_subscript_expr", "unresolved_dot_expr", "constructor_ref_call_expr",
             "other_constructor_ref_expr", "unresolved_decl_ref_expr")
VALUE_PREF = ["declref_expr", "member_ref_expr", "subscript_expr", "call_expr", "array_expr", "paren_expr",
              "tuple_expr", "load_expr", "dot_syntax_call_expr", "binary_expr", "force_value_expr",
              "bind_optional_expr", "optional_evaluation_expr", "integer_literal_expr", "string_literal_expr",
              "dynamic_member_ref_expr", "type_expr"]


def iter_json_stream(text):
    dec = json.JSONDecoder()
    i, n = 0, len(text)
    while i < n:
        while i < n and text[i].isspace():
            i += 1
        if i >= n:
            break
        try:
            obj, j = dec.raw_decode(text, i)
        except json.JSONDecodeError:
            # skip to the next top-level object
            k = text.find('{"_kind":"source_file"', i + 1)
            if k < 0:
                break
            i = k
            continue
        i = j
        yield obj


class Demangler:
    """Batch demangling with `swift-demangle --compact` (one process per batch)."""

    def __init__(self, tool):
        self.tool = tool
        self.cache = {}

    def demangle_all(self, names):
        todo = sorted({n for n in names if n and n not in self.cache})
        for k in range(0, len(todo), 4000):
            chunk = todo[k:k + 4000]
            inp = []
            for n in chunk:
                inp.append(("$s" + n[2:]) if n.startswith("s:") else n)
            try:
                r = subprocess.run([self.tool, "--compact"], input="\n".join(inp) + "\n", capture_output=True,
                                   text=True, timeout=300)
                outs = r.stdout.split("\n")
            except Exception:
                outs = []
            for i, n in enumerate(chunk):
                self.cache[n] = outs[i] if i < len(outs) and outs[i] else None

    def get(self, n):
        return self.cache.get(n)


class FileIndex:
    """Nodes of one source file's typed AST, indexed by byte offset."""

    def __init__(self, sf):
        self.by_start = {}
        self.by_end = {}
        self.funcs = []      # (start, end, usr, name, generic_params(mangled), node)
        self.refs_by_usr = {}
        self.mangled = set()
        self.walk(sf, None)

    def walk(self, n, parent):
        if isinstance(n, dict):
            k = n.get("_kind")
            rg = n.get("range")
            if k and rg and isinstance(rg, dict) and "start" in rg:
                s, e = rg["start"], rg.get("end", rg["start"])
                if k.endswith("_expr") or k in ("func_decl", "constructor_decl", "accessor_decl"):
                    rec = {"kind": k, "start": s, "end": e, "type": n.get("type"), "node": n, "parent": parent,
                           "implicit": n.get("implicit", False)}
                    d = n.get("decl")
                    if isinstance(d, dict):
                        rec["decl_usr"] = d.get("decl_usr")
                        rec["decl_name"] = d.get("base_name")
                        subs = (d.get("substitutions") or {}).get("substitutions") or []
                        rec["subs"] = [(x.get("generic_param"), x.get("replacement_type")) for x in subs]
                        for _, rt in rec["subs"]:
                            self.mangled.add(rt)
                        if d.get("decl_usr"):
                            self.mangled.add(d["decl_usr"])
                            self.refs_by_usr.setdefault(d["decl_usr"], []).append(rec)
                    if n.get("type"):
                        self.mangled.add(n["type"])
                    self.by_start.setdefault(s, []).append(rec)
                    self.by_end.setdefault(e, []).append(rec)
                    if k in ("func_decl", "constructor_decl", "accessor_decl") and n.get("usr"):
                        gs = (n.get("generic_signature") or {}).get("generic_params") or []
                        for g in gs:
                            self.mangled.add(g)
                        nm = ((n.get("name") or {}).get("base_name") or {}).get("name")
                        self.funcs.append((s, e, n["usr"], nm, gs, n))
                        self.mangled.add(n["usr"])
                    parent = rec
            for key, v in n.items():
                if key in ("_kind", "range"):
                    continue
                if isinstance(v, (dict, list)):
                    self.walk(v, parent)
        elif isinstance(n, list):
            for x in n:
                self.walk(x, parent)

    def at_start(self, s, kinds=None):
        lst = self.by_start.get(s, [])
        if kinds:
            lst = [r for r in lst if r["kind"] in kinds]
        return lst

    def func_containing(self, off):
        best = None
        for f in self.funcs:
            if f[0] <= off <= f[1] and (best is None or f[1] - f[0] < best[1] - best[0]):
                best = f
        return best


def clean_type(dm):
    """Demangled compact type -> canonical spelling used by the tables."""
    if not dm:
        return None
    t = dm.strip()
    t = re.sub(r"^@lvalue\s+", "", t)
    t = re.sub(r"^inout\s+", "", t)
    t = re.sub(r"^__owned\s+|^__shared\s+", "", t)
    if t in ("<<error type>>", "") or "<<error type>>" in t:
        return None
    return T.canonical(t)


class Enricher:
    def __init__(self, level, demangler, repo_modules=()):
        self.level = level
        self.dm = demangler
        self.repo_modules = set(repo_modules)
        self.stats = {"values_typed": 0, "values_seen": 0, "stages_resolved": 0, "stages_seen": 0,
                      "instantiations": 0}

    # ------------------------------------------------------------------ helpers
    def origin(self, usr, qualified):
        if not usr:
            return "unknown"
        mod = None
        if qualified:
            m = re.match(r"\(extension in ([\w.]+)\):", qualified)
            if m:
                mod = m.group(1)
            else:
                m = re.match(r"([\w]+)\.", qualified)
                if m:
                    mod = m.group(1)
        if mod is None:
            return "unknown"
        if mod in STD_MODULES:
            return "std"
        if mod in self.repo_modules:
            return "repo"
        return "dependency"

    def type_fact(self, mangled, gp_names=None):
        dm = self.dm.get(mangled) if mangled else None
        can = clean_type(dm)
        if can is None:
            return None
        d = {"spelled": dm, "canonical": can, "via": "compiler", "lvl": self.level}
        el = T.element(can)
        if el:
            d["element"] = el
        if gp_names:
            base = can.split(".")[0]
            if can in gp_names:
                d["generic_param"] = gp_names[can]
            elif base in gp_names:
                d["generic_param"] = gp_names[base]
        return d

    def gp_map(self, idx, off, fn_fact):
        """demangled generic param name (A, B, A1, …) -> source name, for the function containing `off`."""
        f = idx.func_containing(off)
        out = {}
        if f is None:
            return out
        srcs = [g["name"] for g in (fn_fact or {}).get("generic_params", []) if g.get("kind") in ("type", "some", "any")]
        for i, g in enumerate(f[4]):
            dm = self.dm.get(g)
            if dm:
                out[dm] = srcs[i] if i < len(srcs) else dm
        return out

    def node_for_expr(self, idx, e):
        """The AST node of an expression given its byte span in the source."""
        if e is None:
            return None
        cands = idx.at_start(e.start)
        if not cands:
            return None
        # FE-f-implicit-self-type: a member used without `self.` has an implicit `self` reference at the same
        # offset; its type is the enclosing type's, not the member's
        explicit = [r for r in cands if not (r.get("implicit") and r["kind"] == "declref_expr")]
        if explicit:
            cands = explicit
        # the AST end is the start of the expression's last token
        best = None
        for r in cands:
            if r["end"] >= e.end or not r.get("type"):
                continue
            score = (r["end"], -VALUE_PREF.index(r["kind"]) if r["kind"] in VALUE_PREF else -99)
            if best is None or score > best[0]:
                best = (score, r)
        return best[1] if best else None

    def decl_for_stage(self, idx, st_expr, tok, name, syntax):
        cands = []
        if syntax == "subscript":
            for r in idx.at_start(st_expr.start if st_expr is not None else tok):
                if r["kind"] in ("subscript_expr", "dynamic_subscript_expr") and r["end"] >= tok:
                    cands.append(r)
        elif syntax == "property":
            for r in idx.by_end.get(tok, []):
                if r["kind"] in ("member_ref_expr", "dynamic_member_ref_expr", "declref_expr", "unresolved_dot_expr") \
                        and r.get("decl_usr") is not None:
                    cands.append(r)
        else:
            for r in idx.at_start(tok):
                if r["kind"] in REF_KINDS and (r.get("decl_usr") or r["kind"] == "overloaded_decl_ref_expr"):
                    cands.append(r)
            if not cands:
                for r in idx.by_end.get(tok, []):
                    if r["kind"] in ("member_ref_expr", "unresolved_dot_expr", "declref_expr"):
                        cands.append(r)
        for r in cands:
            if r.get("decl_usr"):
                return r
        return cands[0] if cands else None

    def result_node(self, idx, st_expr, syntax):
        if st_expr is None:
            return None
        return self.node_for_expr(idx, st_expr)

    # ------------------------------------------------------------------ main
    def collect_mangled(self, indexes):
        names = set()
        for idx in indexes.values():
            names |= idx.mangled
        self.dm.demangle_all(names)

    def enrich_file(self, ff, idx, sites_by_id):
        lvl = self.level
        for s in ff.sites:
            fact_fn = s.fn or {}
            off = None
            try:
                off = sum(1 for _ in ()) or None
            except Exception:
                off = None
            # values
            for v in s.values.items:
                e = ff.value_exprs.get((s.id, v["vid"]))
                if e is None:
                    continue
                self.stats["values_seen"] += 1
                node = self.node_for_expr(idx, e)
                if node is None:
                    continue
                gpm = self.gp_map(idx, e.start, fact_fn)
                tf = self.type_fact(node.get("type"), gpm)
                if tf is None:
                    continue
                if v.get("x_optional_chain") and tf["canonical"].startswith("Optional<"):
                    inner = tf["canonical"][len("Optional<"):-1]
                    tf = dict(tf, canonical=inner)
                    if T.element(inner):
                        tf["element"] = T.element(inner)
                    else:
                        tf.pop("element", None)
                v.setdefault("types", []).append(tf)
                self.stats["values_typed"] += 1
            # stages
            stage_lists = []
            if s.construct == "chain":
                stage_lists.append(s.body.get("stages", []))
            elif s.construct == "loop":
                stage_lists.extend(self.loop_headers(s.body))
            for k, st in enumerate(stage_lists[0] if stage_lists and s.construct == "chain" else []):
                self.enrich_stage(ff, idx, s, k, st, fact_fn)
            if s.construct == "loop":
                for hdr in stage_lists:
                    for k, st in enumerate(hdr):
                        self.enrich_stage(ff, idx, s, k, st, fact_fn)
            # the binding's compiler type (`into` of a materialised result)
            r = s.result
            if r and r.get("use") == "bound" and s.construct == "chain":
                pass

    def loop_headers(self, L):
        out = []
        if L.get("header"):
            out.append(L["header"].get("stages", []))
        for sub in L.get("loops", []) or []:
            out.extend(self.loop_headers(sub))
        return out

    def enrich_stage(self, ff, idx, s, k, st, fact_fn):
        se = ff.stage_exprs.get((s.id, k))
        if se is None:
            return
        st_expr, tok = se
        self.stats["stages_seen"] += 1
        r = self.decl_for_stage(idx, st_expr, tok, st.get("name"), st.get("syntax"))
        if r is not None and r.get("decl_usr"):
            q = self.dm.get(r["decl_usr"])
            org = self.origin(r["decl_usr"], q)
            dec = {"qualified": q or r["decl_usr"], "origin": org, "lvl": self.level}
            # IR 2 (16.2): kind, owner and the module of a third-party declaration
            nm = st.get("name")
            syn = st.get("syntax")
            dec["kind"] = "subscript" if syn == "subscript" else ("constructor" if syn == "constructor" or
                                                                   (q or "").split("(")[0].endswith(".init")
                                                                   else ("method" if syn in ("method", "property")
                                                                         else "function"))
            own = decl_owner(q)
            if own:
                dec["owner"] = own
            if org == "dependency":
                mod = decl_module(q)
                if mod:
                    dec["module"] = mod
            st["decl"] = dec
            self.stats["stages_resolved"] += 1
        elif r is not None and r["kind"] in ("overloaded_decl_ref_expr", "unresolved_dot_expr",
                                             "unresolved_decl_ref_expr"):
            st["decl"] = {"qualified": st.get("name"), "origin": "unknown", "lvl": self.level}
        rn = self.result_node(idx, st_expr, st.get("syntax"))
        if rn is not None:
            gpm = self.gp_map(idx, tok, fact_fn)
            tf = self.type_fact(rn.get("type"), gpm)
            if tf is not None:
                st["result_type"] = tf
        # receiver is an iterator rather than a container
        if st.get("syntax") in ("method", "property") and isinstance(st.get("receiver"), str) \
                and st["receiver"].startswith("v"):
            pass

    # ------------------------------------------------------------------ instantiations (F only)
    def instantiations(self, ffs, indexes, file_of_site=None):
        if self.level != "F":
            return
        usr_refs = {}
        for path, idx in indexes.items():
            for usr, refs in idx.refs_by_usr.items():
                for r in refs:
                    if r.get("subs") and r["kind"] in ("declref_expr", "member_ref_expr", "constructor_ref_call_expr"):
                        usr_refs.setdefault(usr, []).append((path, r))
        for path, ff in ffs.items():
            idx = indexes.get(path)
            if idx is None:
                continue
            for s in ff.sites:
                fn = s.fn or {}
                if not fn.get("generic_params"):
                    continue
                off = self.anchor_offset(ff, s.anchor)
                f = idx.func_containing(off)
                if f is None or not f[4]:
                    continue
                gp_dm = [self.dm.get(g) for g in f[4]]
                seen = set()
                insts = []
                for rpath, r in usr_refs.get(f[2], []):
                    subs = r["subs"]
                    targs = []
                    repl = {}
                    for gpm, rt in subs:
                        a = self.dm.get(gpm)
                        b = clean_type(self.dm.get(rt))
                        if a in gp_dm and b:
                            targs.append(b)
                            repl[a] = b
                    if not targs or any(t in gp_dm for t in targs):
                        continue
                    key = tuple(targs)
                    if key in seen:
                        continue
                    seen.add(key)
                    rff = ffs.get(rpath)
                    at = rff.anchor(r["start"], rff.tok_text(r["start"])) if rff is not None else \
                        {"path": rpath, "line": 0, "col": 0, "token": f[3] or "?"}
                    vals = []
                    for v in s.values.items:
                        for t in v.get("types", []):
                            if t.get("via") == "compiler" and t.get("generic_param") is not None:
                                c = t["canonical"]
                                new = repl.get(c)
                                if new is None:
                                    continue
                                vals.append({"vid": v["vid"], "types": [{"canonical": new, "element": T.element(new) or None,
                                                                         "via": "compiler", "lvl": "F"}]})
                                if vals[-1]["types"][0]["element"] is None:
                                    del vals[-1]["types"][0]["element"]
                                break
                    insts.append({"type_args": targs, "at": at, "values": vals, "lvl": "F"})
                if insts:
                    s.extra["instantiations"] = insts
                    self.stats["instantiations"] += len(insts)

    def anchor_offset(self, ff, a):
        lines = ff.src.split(b"\n")
        return sum(len(l) + 1 for l in lines[:a["line"] - 1]) + a["col"] - 1


def decl_module(q):
    if not q:
        return None
    m = re.match(r"\(extension in ([\w.]+)\):", q) or re.match(r"([\w]+)\.", q)
    return m.group(1) if m else None


def decl_owner(q):
    """`Swift.Dictionary.subscript(_:)` -> Dictionary; `(extension in Swift):Swift.Sequence.map` -> Sequence."""
    if not q:
        return None
    q = re.sub(r"^\(extension in [\w.]+\):", "", q)
    q = re.sub(r"<[^<>]*>", "", re.sub(r"<[^<>]*>", "", q))
    head = q.split("(")[0]
    parts = [x for x in head.split(".") if x]
    if len(parts) >= 3:
        return parts[-2]
    if len(parts) == 2 and parts[0][:1].isupper() and parts[0] not in STD_MODULES:
        return parts[0]
    return None


def enrich(level, ffs, ast_by_path, demangle_tool, repo_modules=()):
    """ffs: path -> FileFE (syntax facts, mutated in place); ast_by_path: path -> source_file JSON."""
    dm = Demangler(demangle_tool)
    en = Enricher(level, dm, repo_modules)
    indexes = {p: FileIndex(sf) for p, sf in ast_by_path.items()}
    en.collect_mangled(indexes)
    for p, idx in indexes.items():
        ff = ffs.get(p)
        if ff is None:
            continue
        en.enrich_file(ff, idx, None)
    en.instantiations(ffs, indexes)
    return en.stats
