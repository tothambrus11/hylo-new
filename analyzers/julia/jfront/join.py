"""Join typed facts (typed/typer.jl, levels P3 and F) to the syntactic site facts (P1/P2).

Julia's typed code carries file and line but no columns. The join key of a site is
(file, line span, name): a site belongs to the method instance(s) whose typed code has
statements on the site's anchor line (the innermost such method: closures are methods of their
own); a *variable* of the site takes the type of the slot of that name in the method instance; an
*expression* takes the result type of the call on the site's lines whose callee is the
expression's head function; a *stage* takes the result type and the dispatched method of the call
on its anchor line whose callee is the stage's name. A join is *ambiguous* when more than one
candidate with different types remains (two methods on one line, two calls of the same function on
one line); the first candidate is then used and the ambiguity counted (README, "join").

Every added object carries the level of the run (P3 or F). Sites that no inferred method
instance covers stay without compiler types (unreached); values whose inferred type is not
concrete stay without type facts (abstract). Both shares are reported in run.json.
"""
import json
import os
import re

STAGE_CALLEES = {"[": {"getindex", "setindex!", "view", "maybeview", "dotview"}, "@view": {"view", "maybeview"},
                 "∈": {"in", "∈"}, "∉": {"in", "∉"}, "for": {"Generator"}, "if": {"Filter", "filter"},
                 "=": {"setindex!", "getindex"}}
EXPR_HEAD = re.compile(r"^([A-Za-z_][\w.!]*)\s*\(")


class Typed:
    def __init__(self, path):
        self.methods, self.mis, self.typeinfo, self.status, self.errors = {}, {}, {}, {}, []
        self.globals = {}
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                d = json.loads(line)
                k = d.get("kind")
                if k == "method":
                    self.methods[d["key"]] = d
                elif k == "mi":
                    self.mis.setdefault(d["method"], []).append(d)
                elif k == "typeinfo":
                    self.typeinfo[d["type"]] = d
                elif k == "status":
                    self.status = d
                elif k == "error":
                    self.errors.append(d)
                elif k == "global":
                    prev = self.globals.get(d["name"])
                    if prev is not None and prev.get("type") != d.get("type"):
                        d = dict(d, concrete=False, x_ambiguous=True)     # same name, different types: not used
                    self.globals[d["name"]] = d
        # closures without line information (comprehension and generator bodies): placed at the line of the
        # call in another method that receives the closure object (`Base.Generator(#f##0, itr)`)
        homeless = {m["closure_type"]: key for key, m in self.methods.items() if m.get("file") == "?" and m.get("closure_type")}
        if homeless:
            for key, lst in self.mis.items():
                m = self.methods.get(key)
                if m is None or m.get("file") == "?":
                    continue
                for mi in lst:
                    for c in mi.get("calls", []):
                        for a in c.get("args", []):
                            k2 = homeless.get(a)
                            if k2 is not None and self.methods[k2].get("file") == "?":
                                self.methods[k2]["file"] = m["file"]
                                self.methods[k2]["line"] = c["line"]
                                for mi2 in self.mis.get(k2, []):
                                    mi2["lines"] = [c["line"]]
                                    for c2 in mi2.get("calls", []):
                                        c2["line"] = c["line"]
        self.by_file = {}
        self.lines = {}
        for key, m in self.methods.items():
            if m.get("file") == "?":
                continue
            ls = {m["line"]}
            for mi in self.mis.get(key, []):
                ls |= set(mi.get("lines") or [])
            self.lines[key] = ls
            self.by_file.setdefault(m["file"], []).append(key)
        # calls by function name, for points of instantiation
        self.calls_by_f = {}
        for key, lst in self.mis.items():
            m = self.methods.get(key)
            if m is None:
                continue
            for mi in lst:
                for c in mi.get("calls", []):
                    self.calls_by_f.setdefault(c["f"], []).append((m["file"], c))


class Joiner:
    def __init__(self, typed, level, repo_root, coverage=None):
        self.T, self.level, self.root = typed, level, repo_root
        self.coverage = coverage or {}
        self.reach = {}
        self.src_lines = {}
        self.stats = {"sites": 0, "resolved": 0, "abstract": 0, "unreached": 0, "resolved_static_only": 0,
                      "values_joined": 0, "values_abstract": 0, "values_ambiguous": 0, "values_unmatched": 0,
                      "stages_joined": 0, "stages_ambiguous": 0, "stages_unmatched": 0, "methods_ambiguous": 0,
                      "instantiations": 0, "sites_executed": 0, "sites_with_coverage_data": 0}

    # ------------------------------------------------------------------ helpers
    def line_text(self, path, line):
        if path not in self.src_lines:
            try:
                with open(os.path.join(self.root, path), "rb") as f:
                    self.src_lines[path] = f.read().split(b"\n")
            except OSError:
                self.src_lines[path] = []
        ls = self.src_lines[path]
        return ls[line - 1] if 0 < line <= len(ls) else b""

    def covering(self, path, span, line):
        cands = []
        for key in self.T.by_file.get(path, []):
            ls = self.T.lines[key]
            if line in ls:
                cands.append(key)
        if not cands:
            for key in self.T.by_file.get(path, []):
                ls = self.T.lines[key]
                if any(span[0] <= x <= span[1] for x in ls):
                    cands.append(key)
        # innermost first: the method with the fewest lines (a closure inside a function)
        cands.sort(key=lambda k: (max(self.T.lines[k]) - min(self.T.lines[k]), k))
        return cands

    def tfact(self, tstr, via):
        d = {"canonical": tstr, "via": via, "lvl": self.level}
        ti = self.T.typeinfo.get(tstr)
        if ti is not None:
            if ti.get("eltype") and ti["eltype"] != "?":
                d["element"] = ti["eltype"]
            m = ti.get("methods") or {}
            names = {"getindex_int": "getindex", "setindex_int": "setindex!", "push": "push!", "deleteat": "deleteat!"}
            mt = {names.get(k, k): v for k, v in m.items()}
            mt["supertypes"] = ti.get("isa") or []
            mt["iteratorsize"] = ti.get("iteratorsize")
            mt["module"] = ti.get("module")
            mt["origin"] = ti.get("origin")
            d["method_table"] = mt
        return d

    def value_type(self, v, mi, span):
        """(type string, concrete) of one value in one method instance, or (None, None)."""
        b = v.get("binding") or {}
        name = b.get("name")
        expr = (v.get("expr") or "").strip()
        if name and expr == name and name in (mi.get("slots") or {}):
            s = mi["slots"][name]
            return s["t"], s["c"]
        # expression: the call on the site's lines whose callee is the expression's head
        head = None
        m = EXPR_HEAD.match(expr)
        if m:
            head = m.group(1).split(".")[-1]
        elif re.match(r"^[\w.]+\[", expr):
            head = "getindex"
        elif re.match(r"^[^\[\]()]*:[^:]", expr) and not expr.startswith(":"):
            head = ":"
        elif expr.startswith("(") and "," in expr:
            head = "tuple"
        if head is None:
            return None, None
        hits = {}
        for c in mi.get("calls", []):
            if span[0] <= c["line"] <= span[1] and c["f"] == head:
                hits[(c["ret"], c["retc"])] = c
        if not hits:
            return None, None
        if len(hits) > 1:
            self.stats["values_ambiguous"] += 1
        t, conc = list(hits.keys())[0]
        return t, conc

    # ------------------------------------------------------------------ one site
    def join_site(self, site):
        self.stats["sites"] += 1
        a = site["anchor"]
        path, line = a["path"], a["line"]
        span = site.get("x_span") or [line, line]
        cov = self.coverage.get(path)
        if cov is not None:
            self.stats["sites_with_coverage_data"] += 1
            if any(span[0] <= x <= span[1] for x in cov):
                self.stats["sites_executed"] += 1
                site["x_executed"] = {"value": True, "lvl": self.level}
        keys = [k for k in self.covering(path, span, line) if any("slots" in mi for mi in self.T.mis.get(k, []))]
        if ((site.get("context") or {}).get("macro") or {}).get("role") == "body":
            # one record per macro definition: the types of its expansions belong to the call sites
            self.stats["abstract"] += 1
            site["x_type_status"] = {"value": "abstract", "lvl": self.level, "x_reason": "macro body"}
            return
        got_globals = self.join_globals(site)
        if not keys:
            if got_globals:
                self.stats["resolved"] += 1
                self.stats["resolved_from_globals"] = self.stats.get("resolved_from_globals", 0) + 1
                site["x_type_status"] = {"value": "resolved", "lvl": self.level,
                                         "x_reason": "global variables with run-time types"}
                return
            self.stats["unreached"] += 1
            site["x_type_status"] = {"value": "unreached", "lvl": self.level}
            return
        values = site.get("values", []) or []
        # the method the site belongs to: the innermost covering method that knows the site's variables
        names = {(v.get("binding") or {}).get("name") for v in values if v.get("binding")}
        def score(k):
            sl = set()
            for mi in self.T.mis.get(k, []):
                sl |= set((mi.get("slots") or {}).keys())
            return len(names & sl)
        best = max(score(k) for k in keys)
        top = [k for k in keys if score(k) == best]
        if len(top) > 1 and len({self.T.methods[k]["line"] for k in top}) > 1:
            self.stats["methods_ambiguous"] += 1
        key = top[0]
        meth = self.T.methods[key]
        mis = [mi for mi in self.T.mis.get(key, []) if "slots" in mi]
        relevant = [v for v in values if not v.get("is_scalar") and not (v.get("expr") or "").startswith("$")]
        generic = meth.get("generic")
        if generic and meth.get("name", "").startswith("#") and (site.get("function") or {}).get("kind") != "lambda":
            # a closure the compiler made for a comprehension or generator body: its argument is the
            # comprehension variable, not a parameter the programmer left untyped; it is as concrete as
            # the method around it (one specialisation), else its types are abstract here
            specs = {tuple(mi.get("spec", [])) for mi in mis if mi.get("spec_concrete")}
            if len(specs) == 1:
                generic = False
                mis = [mi for mi in mis if mi.get("spec_concrete")]
        status = "resolved"
        static_only = all(mi.get("source") == "static" for mi in mis)
        if not generic:
            mi = mis[0]
            via = "compiler" if mi.get("source") == "static" else "trace"
            for v in values:
                t, conc = self.value_type(v, mi, span)
                if t is None:
                    if v in relevant:
                        self.stats["values_unmatched"] += 1
                        status = "abstract" if status == "resolved" else status
                    continue
                if conc:
                    v.setdefault("types", []).append(self.tfact(t, via))
                    self.stats["values_joined"] += 1
                else:
                    self.stats["values_abstract"] += 1
                    if v in relevant:
                        status = "abstract"
                        v["x_compiler_type"] = {"value": t, "concrete": False, "lvl": self.level}
            self.join_stages(site, mi, via)
            self.join_effects(site, mi)
        else:
            insts = []
            for mi in mis:
                if not mi.get("spec_concrete"):
                    continue
                vals = []
                for v in values:
                    t, conc = self.value_type(v, mi, span)
                    if t is not None and conc:
                        vals.append({"vid": v["vid"], "types": [self.tfact(t, "trace" if mi.get("source") != "static" else "compiler")]})
                if not vals:
                    continue
                ent = {"type_args": mi["spec"], "values": vals, "lvl": self.level}
                at = self.instantiation_point(meth, mi)
                if at is not None:
                    ent["at"] = at
                insts.append(ent)
            if insts and self.level == "F":
                site["instantiations"] = insts
                self.stats["instantiations"] += len(insts)
            elif not insts:
                status = "abstract"
            self.add_generic_params(site, meth)
        if status == "resolved" and static_only:
            self.stats["resolved_static_only"] += 1
        self.stats[status] += 1
        site["x_type_status"] = {"value": status, "lvl": self.level}

    def join_globals(self, site):
        """Top-level code that the test suite ran but that is not a method (scripts, test files outside `@testset`
        blocks): its global variables take the run-time types the suite left in Main (`via: trace`, F only).
        Returns True when the site got at least one type this way."""
        if self.level != "F" or not self.T.globals:
            return False
        got = False
        for v in site.get("values", []) or []:
            b = v.get("binding") or {}
            if b.get("decl") not in ("global", None) or "." in (b.get("name") or "."):
                continue
            if any(t.get("lvl") in ("P3", "F") for t in v.get("types", []) or []):
                continue
            g = self.T.globals.get(b.get("name"))
            if g is None or not g.get("concrete"):
                continue
            t = self.tfact(g["type"], "trace")
            if t is None:
                continue
            v.setdefault("types", []).append(t)
            self.stats["values_joined"] += 1
            self.stats["values_from_globals"] = self.stats.get("values_from_globals", 0) + 1
            got = True
        return got

    def file_reach(self, ff):
        """Whether the level reached a file: methods of it were inferred (P3: evaluated definitions; F: loaded code)
        or the test suite executed lines of it (F coverage)."""
        path = ff.get("path")
        nm = len(self.T.by_file.get(path, []))
        cov = self.coverage.get(path)
        ex = len(cov) if cov is not None else None
        reached = nm > 0 or bool(ex)
        ff["x_reached"] = {"value": reached, "lvl": self.level, "x_methods": nm,
                           **({"x_executed_lines": ex} if ex is not None else {})}
        if self.level == "F" and not reached:
            # IR 2 section 16.4: at F a source file the build did not load is not analysed (`not_in_build`); its
            # syntactic sites are not part of the F output (the comparison counts the coverage loss)
            ff["analysed"] = False
            ff["reason"] = "not_in_build"
        self.stats["files_reached"] = self.stats.get("files_reached", 0) + (1 if reached else 0)
        self.stats["files_julia"] = self.stats.get("files_julia", 0) + 1
        self.reach[path] = reached

    def instantiation_point(self, meth, mi):
        for file, c in self.T.calls_by_f.get(meth["name"], []):
            if c.get("args") == mi["spec"]:
                txt = self.line_text(file, c["line"])
                col = txt.find(meth["name"].encode())
                if col >= 0:
                    return {"path": file, "line": c["line"], "col": col + 1, "token": meth["name"]}
        return None

    def add_generic_params(self, site, meth):
        fn = site.get("function")
        if not fn:
            return
        have = {g.get("name") for g in fn.get("generic_params", [])}
        names = meth.get("argnames", [])[1:]
        for nm, decl, conc in zip(names, meth.get("decl", []), meth.get("concrete_args", [])):
            if conc or nm in have or not nm:
                continue
            fn.setdefault("generic_params", []).append({"name": nm, "constraint": decl if decl != "Any" else "unconstrained",
                                                        "kind": "untyped" if decl == "Any" else "abstract", "lvl": self.level})

    def stage_lists(self, site):
        out = []
        ch = site.get("chain")
        if ch:
            out.append(ch.get("stages", []))
        lp = site.get("loop")
        stack = [lp] if lp else []
        while stack:
            x = stack.pop()
            if x.get("header"):
                out.append(x["header"].get("stages", []))
            stack.extend(x.get("loops", []) or [])
        c = site.get("comprehension")
        if c:
            for g in c.get("generators", []):
                if g.get("header"):
                    out.append(g["header"].get("stages", []))
        return out

    def join_stages(self, site, mi, via):
        for stages in self.stage_lists(site):
            for st in stages:
                an = st.get("anchor")
                if not an:
                    continue
                names = STAGE_CALLEES.get(st.get("name"), {st.get("name")})
                hits = {}
                for c in mi.get("calls", []):
                    if c["line"] == an["line"] and c["f"] in names:
                        hits.setdefault((c["ret"], c.get("qualified")), c)
                if not hits:
                    self.stats["stages_unmatched"] += 1
                    continue
                if len(hits) > 1:
                    self.stats["stages_ambiguous"] += 1
                c = list(hits.values())[0]
                self.stats["stages_joined"] += 1
                if c.get("retc"):
                    st["result_type"] = self.tfact(c["ret"], via)
                if c.get("qualified"):
                    st["decl"] = {"qualified": c["qualified"], "origin": c.get("origin", "unknown"), "lvl": self.level}

    def join_effects(self, site, mi):
        lp = site.get("loop")
        stack = [lp] if lp else []
        slots = mi.get("slots") or {}
        while stack:
            x = stack.pop()
            for e in x.get("effects", []) or []:
                if e.get("kind") == "update" and "var_type" not in e and e.get("var") in slots and slots[e["var"]]["c"]:
                    e["var_type"] = {"value": slots[e["var"]]["t"], "lvl": self.level}
            stack.extend(x.get("loops", []) or [])


def read_coverage(copy_root):
    """Executed lines per file from Julia's `*.jl.<pid>.cov` files in the analysed copy."""
    cov = {}
    for dp, dns, fns in os.walk(copy_root):
        for fn in fns:
            m = re.match(r"(.+\.jl)\.\d+\.cov$", fn)
            if not m:
                continue
            rel = os.path.relpath(os.path.join(dp, m.group(1)), copy_root).replace(os.sep, "/")
            lines = cov.setdefault(rel, set())
            with open(os.path.join(dp, fn), errors="replace") as f:
                for i, ln in enumerate(f, 1):
                    head = ln[:9].strip()
                    if head and head != "-" and head.isdigit() and int(head) > 0:
                        lines.add(i)
    return cov


def join_files(facts_in, typed_path, level, repo_root, facts_out, coverage=None):
    T = Typed(typed_path)
    J = Joiner(T, level, repo_root, coverage)
    # pass 1: which files the level reached (file facts precede their sites, but decide before writing anything)
    with open(facts_in) as fi:
        for line in fi:
            if '"fact": "file"' in line:
                d = json.loads(line)
                if d.get("language") == "julia" and d.get("analysed", True):
                    J.file_reach(dict(d))
    dropped = 0
    with open(facts_in) as fi, open(facts_out, "w") as fo:
        for line in fi:
            d = json.loads(line)
            if d.get("fact") in ("site", "function") and level == "F" and \
                    J.reach.get((d.get("anchor") or {}).get("path") or d.get("path"), True) is False:
                dropped += d.get("fact") == "site"
                continue
            if d.get("fact") == "run":
                d["level"] = level
                d["front_end"] = {"name": "julia-typed", "version": "0.2.0"}
            elif d.get("fact") == "site":
                J.join_site(d)
            elif d.get("fact") == "file" and d.get("language") == "julia" and d.get("analysed", True):
                J.file_reach(d)
            fo.write(json.dumps(d, ensure_ascii=False) + "\n")
    J.stats["files_reached"] = sum(1 for v in J.reach.values() if v)
    J.stats["files_julia"] = len(J.reach)
    J.stats["sites_dropped_not_in_build"] = dropped
    return J.stats, T.status
