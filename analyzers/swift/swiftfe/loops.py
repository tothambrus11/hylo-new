"""Loop facts (ir.md section 7) from the syntax tree: induction variables, accesses, calls, exits and
effects, all as observed.  Used by syntax.FnCtx."""
import re

from .expr import strip, Expr
from .syntax_util import LOOP_TYPES_U as LOOP_TYPES

MUTATING = {"append", "insert", "remove", "removeAll", "removeFirst", "removeLast", "removeSubrange",
            "replaceSubrange", "popLast", "popFirst", "swapAt", "sort", "reverse", "shuffle", "partition"}
NUMERIC_CONVERSIONS = {"Double", "Float", "Int", "UInt", "CGFloat", "Int64", "Int32", "UInt64", "UInt32"}


class LoopB:
    def __init__(self, fx, node):
        self.fx = fx
        self.ff = fx.ff
        self.node = node
        self.site = None

    # ------------------------------------------------------------------ entry
    def build(self):
        fx, ff = self.fx, self.ff
        kw = self.node.children[0]
        self.site = ff.new_site("loop", kw.start_byte, ff.text(kw) if ff.text(kw) in ("for", "while", "repeat")
                                else ff.tok_text(self.node.start_byte), fx.fn)
        fx.loop_stack.append(self)
        saved_loop = getattr(fx, "cur_loop", None)
        try:
            body = self.loop_obj(self.node, [], set(), set(), outermost=True)
        finally:
            fx.cur_loop = saved_loop
            fx.loop_stack.pop()
        body["lvl"] = "P1"
        body.pop("anchor", None)
        self.site.body = body
        self.site.context = fx.context()
        ff.chain_exprs[self.site.id] = None
        ff.commit(self.site)
        return self.site

    # ------------------------------------------------------------------ one loop statement (possibly nested)
    def loop_obj(self, node, outer_ivars, outer_elems, outer_counters, outermost=False):
        fx, ff, s = self.fx, self.ff, self.site
        t = node.type
        kw = node.children[0]
        L = {"syntax": None, "anchor": ff.anchor(kw.start_byte, ff.text(kw)),
             "accesses": [], "calls": [], "exits": [], "effects": [], "loops": [], "body_sites": []}
        self.L = L
        ivars = []          # ivar dicts of this loop
        elems = set(outer_elems)
        counters = set(outer_counters)
        names_iv = set(outer_ivars)
        derived = {}
        saved_scope = fx.scope
        from .syntax import Scope
        fx.scope = Scope(saved_scope)
        body_stmts = None
        cond_expr = None
        if t == "for_statement":
            txt_head = ff.text(node)[: (node.child_by_field_name("collection").start_byte - node.start_byte)
                                      if node.child_by_field_name("collection") is not None else 10]
            L["syntax"] = "for_await" if re.search(r"\bawait\b", txt_head) else "for_in"
            pat = node.child_by_field_name("item")
            coll = node.child_by_field_name("collection")
            names, destr = self.pattern_names(pat)
            ce = ff.b.build(coll) if coll is not None else None
            rng = self.int_range(ce, names_iv)
            line = node.start_point[0] + 1
            for nm in names:
                if nm != "_":
                    fx.declare(nm, "loop_var", pat if pat is not None else node, line)
            if rng is not None and len(names) == 1:
                iv = {"name": names[0], "kind": "integer", "init": rng["init"], "bound": rng["bound"],
                      "updates": [{"delta": rng["delta"]}], "lvl": "P1"}
                if rng.get("range"):
                    iv["range"] = rng["range"]
                ivars.append(iv)
                names_iv.add(names[0])
            else:
                split = fx.chain_split(ce) if ce is not None else None
                if split is not None:
                    root, stages = split
                    rv = fx.value_for_expr(s, root) if root is not None else None
                    if root is not None:
                        fx.root_ref(root, s)
                        if stages[0].get("optional"):
                            fx.optional_receiver(s, rv, strip(root))
                    st = fx.build_stages(s, stages, rv, ce)
                    for i, x in enumerate(st):
                        ex = ff.stage_exprs.get((s.id, i))
                    L["header"] = {"stages": st, "lvl": "P1"}
                    L["iterates"] = f"stage:{len(st) - 1}"
                    if stages[-1]["name"] == "enumerated" and len(names) == 2:
                        counters.add(names[0])
                        elems.add(names[1])
                    else:
                        elems.update(n for n in names if n != "_")
                elif ce is not None:
                    vid = fx.value_for_expr(s, ce)
                    L["iterates"] = vid
                    r0 = strip(ce)
                    if r0 is not None and r0.kind == "name":
                        v = fx.lookup(r0.name, r0.start)
                        fx.add_ref(v, {"kind": "source_of", "site": s.id, "_pos": r0.start})
                    # R-STATUS-1.2(a): the value is iterated by a for-each loop
                    fx.note_seq_use(fx.var_of_expr(r0), "foreach", kw.start_byte, ff.text(kw))
                    elems.update(n for n in names if n != "_")
                L["element"] = {"names": names, "binding": "destructure" if destr else "value"}
            for ch in node.children:
                if ch.type == "where_clause":
                    L["header_filter"] = True
                    wexpr = [c for c in ch.children if c.is_named and c.type != "where_keyword"]
                    if wexpr:
                        cond_expr = ff.b.build(wexpr[0])
            body_stmts = [ch for ch in node.children if ch.type == "statements"]
        elif t == "while_statement":
            conds = [(i, ch) for i, ch in enumerate(node.children) if node.field_name_for_child(i) == "condition"
                     and ch.is_named]
            is_let = any(ch.type == "value_binding_pattern" for _, ch in conds)
            L["syntax"] = "while_let" if is_let else "while"
            body_stmts = [ch for ch in node.children if ch.type == "statements"]
            if is_let:
                bind_names = [ff.text(ch) for i, ch in enumerate(node.children)
                              if node.field_name_for_child(i) == "bound_identifier"]
                for nm in bind_names:
                    fx.declare(nm, "loop_var", node, node.start_point[0] + 1)
                exprs = [ch for _, ch in conds if ch.type != "value_binding_pattern" and ch.is_named]
                ce = ff.b.build(exprs[0]) if exprs else None
                L["condition_reads"] = ["traversal"]
                elems.update(bind_names)
                self.while_let_source(ce, L, ivars, names_iv)
            else:
                cond_expr = ff.b.build(conds[0][1]) if conds else None
        elif t == "repeat_while_statement":
            L["syntax"] = "do_while"
            body_stmts = [ch for ch in node.children if ch.type == "statements"]
            c = node.child_by_field_name("condition")
            cond_expr = ff.b.build(c) if c is not None else None
        # ---------------- induction variables of while / repeat loops (cursors)
        upd = self.scan_updates(body_stmts)
        if t in ("while_statement", "repeat_while_statement") or True:
            cand = set()
            if cond_expr is not None and t != "for_statement":
                for sub in cond_expr.walk():
                    if sub.kind == "name":
                        cand.add(sub.name)
            # cursors: names updated by constant deltas and used inside subscripts in the body
            for nm in upd:
                if self.used_in_subscript(body_stmts, nm):
                    cand.add(nm)
            for nm in sorted(cand):
                if nm in names_iv or nm in elems or nm not in upd:
                    continue
                v = fx.lookup(nm, node.start_byte)
                if v is None or v.decl not in ("local", "param"):
                    continue
                kinds = [u["delta"] for u in upd[nm]]
                if not kinds:
                    continue
                iv = {"name": nm, "kind": "integer", "updates": upd[nm], "lvl": "P1"}
                if self.is_index_var(v):
                    iv["kind"] = "iterator"
                ivars.append(iv)
                names_iv.add(nm)
            # derived midpoints: `let mid = lo + (hi - lo) / 2` in the body
            for st in body_stmts or []:
                for ch in st.children:
                    if ch.type == "property_declaration":
                        for nm, sp, init in ff.pdecl_names(ch):
                            if init is not None:
                                m = self.midpoint_of(ff.b.build(init), names_iv)
                                if m:
                                    derived[nm] = m
                                    ivars.append({"name": nm, "kind": "integer",
                                                  "derived": {"kind": "midpoint", "of": m}, "lvl": "P1"})
            # inits and bounds for cursor ivars
            for iv in ivars:
                if "derived" in iv or "init" in iv:
                    continue
                v = fx.lookup(iv["name"], node.start_byte)
                iv["init"] = self.init_pos(v, names_iv, node)
                iv["bound"] = {"kind": "none"}
            if cond_expr is not None and t != "for_statement":
                self.bounds_from_condition(cond_expr, ivars, names_iv)
        # ---------------- condition reads and the condition's own accesses
        fx.cur_loop = self
        self.ivset = names_iv
        self.elems = elems
        self.counters = counters
        self.derived = derived
        self.assigned_in_body = set(upd.keys()) | self.assigned_names(body_stmts)
        if cond_expr is not None:
            r = self.reads(cond_expr)
            if t != "for_statement":
                cr = set(L.get("condition_reads", []))
                if "element" in r:
                    cr.add("element")
                    L["exits"].append({"kind": "condition", "depends": ["element"], "conditional": True})
                if r - {"element", "ivar", "counter", "const"}:
                    cr.add("other")
                if cr:
                    L["condition_reads"] = sorted(cr)
            else:
                # for-in `where` clause: elements filtered (observation only)
                pass
            self.scan(cond_expr, "read", cond=True)
        # ---------------- body
        for st in body_stmts or []:
            self.walk(st, conditional=False, cond_reads=set())
        # ---------------- relate literal starts to the source the ivar indexes
        for iv in ivars:
            for key in ("init", "bound"):
                p = iv.get(key)
                if p and p.get("kind") == "const" and (p.get("_rel_start") or p.get("_rel_start_bound")):
                    src = self.first_indexed_source(L, iv["name"]) or self.only_source(L, ivars)
                    if src is not None and key == "init" and p.get("_rel_start"):
                        iv[key] = {"kind": "start", "of": src, "offset": p["value"]}
                    elif src is not None and key == "bound" and p.get("_rel_start_bound"):
                        iv[key] = {"kind": "start", "of": src, "offset": p["value"],
                                   "inclusive": bool(p.get("inclusive"))}
                        p = iv[key]
                if p:
                    p.pop("_rel_start", None)
                    p.pop("_rel_start_bound", None)
        L["induction"] = ivars
        for k in ("accesses", "calls", "exits", "loops", "body_sites"):
            if not L[k]:
                del L[k]
        if not L.get("induction"):
            del L["induction"]
        fx.scope = saved_scope
        return L

    # ------------------------------------------------------------------ patterns and ranges
    def pattern_names(self, pat):
        if pat is None:
            return [], False
        txt = self.ff.text(pat)
        names = re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\b_\b", re.sub(r"\b(let|var|case)\b", "", txt))
        destr = "(" in txt or "," in txt
        return names, destr

    def int_range(self, ce, outer_ivars):
        """Integer range forms of a for-in header -> {init, bound, delta, range} (ir.md 7.1)."""
        fx, s = self.fx, self.site
        e = strip(ce)
        if e is None:
            return None
        rev = False
        drop_first = 0
        drop_last = 0
        base = e
        # peel .reversed(), .dropFirst(k), .dropLast(k)
        while base is not None and base.kind == "call" and base.callee is not None \
                and strip(base.callee).kind == "member" and strip(base.callee).name in ("reversed", "dropFirst", "dropLast"):
            m = strip(base.callee)
            k = 1
            if base.args and strip(base.args[0][1]).kind == "literal":
                try:
                    k = int(strip(base.args[0][1]).name)
                except ValueError:
                    return None
            elif base.args:
                return None
            if m.name == "reversed":
                rev = not rev
            elif m.name == "dropFirst":
                if rev:
                    drop_last += k
                else:
                    drop_first += k
            else:
                if rev:
                    drop_first += k
                else:
                    drop_last += k
            base = strip(m.target)
        init = bound = None
        delta = 1
        rvid = None
        if base is None:
            return None
        if base.kind == "member" and base.name == "indices" and base.target is not None:
            of = fx.value_for_expr(s, base.target)
            fx.root_ref(base.target, s)
            init = {"kind": "start", "of": of, "offset": 0}
            bound = {"kind": "end", "of": of, "offset": 0}
            rvid = fx.value_for_expr(s, base)
        elif base.kind == "range" and base.lhs is not None and base.rhs is not None:
            init = self.pos_expr(base.lhs, outer_ivars, rel_start=True)
            bound = self.pos_expr(base.rhs, outer_ivars)
            if base.op == "..." and "offset" in bound:
                bound["offset"] += 1
            elif base.op == "..." and bound.get("kind") == "const":
                bound["value"] = bound["value"] + 1 if isinstance(bound.get("value"), int) else bound["value"]
            rvid = fx.value_for_expr(s, base)
        elif base.kind == "call" and base.callee is not None and strip(base.callee).kind == "name" \
                and strip(base.callee).name == "stride":
            args = {l: a for l, a in base.args}
            if "from" not in args or ("to" not in args and "through" not in args):
                return None
            init = self.pos_expr(args["from"], outer_ivars, rel_start=True)
            hi = args.get("to") or args.get("through")
            bound = self.pos_expr(hi, outer_ivars)
            by = strip(args.get("by"))
            if by is not None and by.kind == "literal":
                try:
                    delta = int(by.name)
                except ValueError:
                    delta = "var"
            elif by is not None and by.kind == "prefix" and by.op == "-" and strip(by.target).kind == "literal":
                delta = -int(strip(by.target).name)
            else:
                delta = "var"
            if "through" in args and "offset" in bound and isinstance(delta, int) and delta > 0:
                bound["offset"] += 1
            if isinstance(delta, int) and delta < 0:
                # descending stride: from is the start of the traversal, `to` the lower limit
                bound["inclusive"] = "through" in args
            rvid = fx.value_for_expr(s, base)
        else:
            return None
        if init is None or bound is None:
            return None
        if drop_first and "offset" in init:
            init["offset"] += drop_first
        if drop_last and "offset" in bound:
            bound["offset"] -= drop_last
        if rev:
            # visit from the last position down to the first
            new_init = dict(bound)
            if "offset" in new_init:
                new_init["offset"] -= 1
            elif new_init.get("kind") == "const" and isinstance(new_init.get("value"), int):
                new_init["value"] -= 1
            new_bound = dict(init)
            new_bound["inclusive"] = True
            new_bound.pop("_rel_start", None)
            init, bound = new_init, new_bound
            delta = -1 if delta == 1 else (-delta if isinstance(delta, int) else delta)
        return {"init": init, "bound": bound, "delta": delta, "range": rvid}

    def pos_expr(self, e, ivars, rel_start=False):
        """Normalise a position expression relative to a source (ir.md 7.1)."""
        fx, s = self.fx, self.site
        lf = fx.linear(e, set(ivars), s)
        if lf is None or lf.get("special"):
            return {"kind": "var"}
        if lf["terms"]:
            if len(lf["terms"]) == 1 and not lf.get("vars"):
                (n, c), = lf["terms"].items()
                if c == 1:
                    return {"kind": "ivar", "ivar": n, "offset": lf["const"]}
            return {"kind": "var"}
        if lf.get("base") == "end" and lf.get("of") is not None and not lf.get("vars"):
            of = fx.value_for_expr(s, lf["of"])
            d = {"kind": "end", "of": of, "offset": lf["const"]}
            e0 = strip(e)
            if e0 is not None and e0.kind in ("name", "binary"):
                nm = self.local_size_name(e0)
                if nm:
                    d["via_local"] = nm
                    v = fx.lookup(nm, e0.start)
                    fx.add_ref(v, {"kind": "loop_bound", "site": s.id, "_pos": e0.start})
            else:
                fx.root_ref(lf["of"], s)
            return d
        if lf.get("base") == "start" and lf.get("of") is not None and not lf.get("vars"):
            of = fx.value_for_expr(s, lf["of"])
            return {"kind": "start", "of": of, "offset": lf["const"]}
        if lf.get("vars"):
            names = lf.get("var_names") or []
            if len(names) == 1 and lf["const"] == 0:
                d = {"kind": "var", "name": names[0]}
                v = fx.lookup(names[0], strip(e).start if strip(e) is not None else None)
                if v is not None:
                    fx.add_ref(v, {"kind": "loop_bound", "site": s.id, "_pos": strip(e).start})
                    if v.decl == "param":
                        pass
                    if v.init is not None:
                        ie = fx.ff.b.build(v.init)
                        for sub in ie.walk():
                            if sub.kind == "member" and sub.name == "count" and sub.target is not None:
                                d["from_size_of"] = fx.value_for_expr(s, sub.target)
                                break
                return d
            return {"kind": "var"}
        d = {"kind": "const", "value": lf["const"]}
        if rel_start:
            d["_rel_start"] = True
        return d

    def local_size_name(self, e0):
        for sub in e0.walk():
            if sub.kind == "name":
                v = self.fx.lookup(sub.name, sub.start)
                if v is not None and v.init is not None and v.decl == "local":
                    t = self.ff.text(v.init)
                    if re.search(r"\.(count|endIndex)\b", t):
                        return sub.name
        return None

    def while_let_source(self, ce, L, ivars, names_iv):
        """`while let x = it.next()` (iterator cursor) or `while let line = readLine()` (stream)."""
        fx, s = self.fx, self.site
        e = strip(ce)
        if e is None:
            return
        if e.kind == "call" and e.callee is not None and strip(e.callee).kind == "member" \
                and strip(e.callee).name == "next":
            it = strip(strip(e.callee).target)
            if it is not None and it.kind == "name":
                v = fx.lookup(it.name, it.start)
                iv = {"name": it.name, "kind": "iterator", "updates": [{"delta": 1}], "lvl": "P1"}
                if v is not None and v.init is not None:
                    ie = strip(self.ff.b.build(v.init))
                    if ie is not None and ie.kind == "call" and strip(ie.callee).kind == "member" \
                            and strip(ie.callee).name == "makeIterator":
                        src = strip(strip(ie.callee).target)
                        of = fx.value_for_expr(s, src)
                        fx.root_ref(src, s)
                        iv["of"] = of
                        iv["init"] = {"kind": "start", "of": of, "offset": 0}
                        iv["bound"] = {"kind": "end", "of": of, "offset": 0}
                    else:
                        iv["init"] = {"kind": "var"}
                        iv["bound"] = {"kind": "none"}
                elif v is not None and v.decl == "param":
                    vid = fx.value_for_expr(s, it)
                    iv["of"] = vid
                    iv["init"] = {"kind": "param"}
                    iv["bound"] = {"kind": "none"}
                ivars.append(iv)
                names_iv.add(it.name)
                return
        # a stream read by a call (`readLine()`): the call's value is the traversed source
        vid = fx.value_for_expr(s, e)
        L["iterates"] = vid
        if e.kind == "call":
            fx.expr(e.callee, None) if False else None

    def is_index_var(self, v):
        if v is None or v.init is None:
            return False
        t = self.ff.text(v.init)
        return bool(re.search(r"\.(startIndex|endIndex|makeIterator\(\))\b", t)) or ".index(" in t

    def init_pos(self, v, ivars, loop_node):
        if v is None:
            return {"kind": "var"}
        if v.decl == "param":
            return {"kind": "param"}
        if v.init is None:
            return {"kind": "var"}
        # assignments between the declaration and the loop make the initial value unknown
        if any(v.pos < p < loop_node.start_byte for p in v.assigns):
            return {"kind": "var"}
        e = self.ff.b.build(v.init)
        p = self.pos_expr(e, ivars - {v.name}, rel_start=True)
        self.fx.add_ref(v, {"kind": "ivar_init", "site": self.site.id, "_pos": v.pos})
        return p

    def bounds_from_condition(self, cond, ivars, names_iv):
        fx = self.fx
        byname = {iv["name"]: iv for iv in ivars}
        comps = []

        def split_and(e):
            e = strip(e)
            if e is not None and e.kind == "binary" and e.op == "&&":
                split_and(e.lhs)
                split_and(e.rhs)
            elif e is not None:
                comps.append(e)
        split_and(cond)
        for c in comps:
            if c.kind != "binary" or c.op not in ("<", "<=", ">", ">=", "!="):
                continue
            la = fx.linear(c.lhs, names_iv, self.site)
            lb = fx.linear(c.rhs, names_iv, self.site)
            if la is None or lb is None or la.get("special") or lb.get("special"):
                continue
            op = c.op
            for side, (x, y, xe, ye, o) in enumerate(((la, lb, c.lhs, c.rhs, op), (lb, la, c.rhs, c.lhs, self.flip(op)))):
                if len(x["terms"]) != 1 or x.get("vars"):
                    continue
                if side == 1 and y["terms"]:
                    # two induction variables compared: the bound belongs to the left-hand one (ir.md 13.6)
                    continue
                (n, coef), = x["terms"].items()
                if coef != 1 or n not in byname or "derived" in byname[n]:
                    continue
                iv = byname[n]
                if iv.get("bound", {}).get("kind") not in (None, "none"):
                    continue
                dec = all(isinstance(u.get("delta"), int) and u["delta"] < 0 for u in iv.get("updates", [])) \
                    and bool(iv.get("updates"))
                if o in (">", ">=") and not dec:
                    continue
                if o in ("<", "<=") and dec:
                    continue
                if y["terms"]:
                    if len(y["terms"]) == 1 and not y.get("vars"):
                        (m, c2), = y["terms"].items()
                        if c2 == 1:
                            off = y["const"] - x["const"]
                            if o == "<=" or o == ">=":
                                off += 1 if o == "<=" else 0
                            iv["bound"] = {"kind": "ivar", "ivar": m, "offset": off}
                    continue
                bp = self.pos_expr(ye, names_iv, rel_start=True)
                if bp.pop("_rel_start", False):
                    bp["_rel_start_bound"] = True
                if "offset" in bp:
                    bp["offset"] -= x["const"]
                elif bp.get("kind") == "const" and isinstance(bp.get("value"), int):
                    bp["value"] -= x["const"]
                if o in ("<", "!="):
                    pass
                elif o == "<=":
                    if "offset" in bp:
                        bp["offset"] += 1
                elif o in (">", ">="):
                    if bp.get("kind") == "const" and bp.get("_rel_start"):
                        src = None
                        bp = {"kind": "const", "value": bp["value"], "_rel_start": True}
                    bp["inclusive"] = (o == ">=")
                iv["bound"] = bp
                if bp.get("kind") == "const" and bp.get("_rel_start") and o in (">", ">="):
                    iv["_lower_const"] = True
        for iv in ivars:
            b = iv.get("bound")
            if b and b.get("kind") == "const" and iv.pop("_lower_const", False):
                src = None
                # j > 0 / j >= 0 with j indexing a source: the limit is the start of that source
                b["_rel_start_bound"] = True

    def flip(self, op):
        return {"<": ">", ">": "<", "<=": ">=", ">=": "<=", "!=": "!="}.get(op, op)

    def midpoint_of(self, e, ivs):
        e = strip(e)
        if e is None:
            return None
        names = [x.name for x in e.walk() if x.kind == "name"]
        t = self.ff.etext(e).replace(" ", "")
        cand = [n for n in names if n in ivs]
        if len(set(cand)) == 2 and ("/2" in t or ">>1" in t):
            a, b = sorted(set(cand), key=names.index)
            return [a, b]
        return None

    def scan_updates(self, body_stmts):
        """var -> [update dicts] for assignments in the body (excluding nested loops' bodies)."""
        ff = self.ff
        out = {}

        def visit(n, conditional):
            t = n.type
            if t in LOOP_TYPES or t == "lambda_literal":
                return
            if t == "assignment":
                tgt = n.child_by_field_name("target")
                res = n.child_by_field_name("result")
                op = None
                for c in n.children:
                    if not c.is_named and ff.text(c).endswith("="):
                        op = ff.text(c)
                if tgt is not None:
                    te = strip(ff.b.build(tgt))
                    if te is not None and te.kind == "name":
                        re_ = ff.b.build(res) if res is not None else None
                        d = self.update_kind(te.name, op, re_)
                        if d is not None:
                            if conditional:
                                d["conditional"] = True
                            out.setdefault(te.name, []).append(d)
            if t == "call_expression":
                e = ff.b.build(n)
                if e.kind == "call" and e.callee is not None and strip(e.callee).kind == "member" \
                        and strip(e.callee).name == "formIndex":
                    for lab, a in e.args:
                        a0 = strip(a)
                        if a0 is not None and a0.kind == "prefix" and a0.op == "&" and strip(a0.target).kind == "name":
                            d = {"delta": 1 if lab == "after" else (-1 if lab == "before" else "var")}
                            if conditional:
                                d["conditional"] = True
                            out.setdefault(strip(a0.target).name, []).append(d)
            cond = conditional or t in ("if_statement", "guard_statement", "switch_statement", "switch_entry",
                                        "ternary_expression")
            for c in n.children:
                if t == "if_statement" and n.field_name_for_child(list(n.children).index(c)) == "condition":
                    continue
                visit(c, cond if c.type in ("statements", "if_statement", "switch_entry") else conditional)
        for st in body_stmts or []:
            for c in st.children:
                visit(c, False)
        return out

    def update_kind(self, name, op, rhs):
        r = strip(rhs)
        if op in ("+=", "-="):
            if r is not None and r.kind == "literal" and r.lit == "int":
                k = int(r.name.replace("_", ""), 0)
                return {"delta": k if op == "+=" else -k}
            if r is not None and r.kind == "name":
                v = self.fx.lookup(r.name, r.start)
                if v is not None and v.decl in ("param",) or (v is not None and not v.mutable and v.decl == "local"):
                    return {"delta": "var"}
            return {"delta": "data"}
        if op == "=":
            if r is None:
                return None
            if r.kind == "binary" and r.op in ("+", "-") and strip(r.lhs) is not None and strip(r.lhs).kind == "name":
                ln = strip(r.lhs).name
                rr = strip(r.rhs)
                if ln == name and rr is not None and rr.kind == "literal" and rr.lit == "int":
                    k = int(rr.name)
                    return {"delta": k if r.op == "+" else -k}
                if ln != name and rr is not None and rr.kind == "literal":
                    return {"delta": "midpoint"} if self.is_mid_name(ln) else {"delta": "data"}
            if r.kind == "name" and self.is_mid_name(r.name):
                return {"delta": "midpoint"}
            if r.kind == "call" and r.callee is not None and strip(r.callee).kind == "member" \
                    and strip(r.callee).name == "index":
                labs = {l: a for l, a in r.args}
                if "after" in labs:
                    return {"delta": 1}
                if "before" in labs:
                    return {"delta": -1}
                if "offsetBy" in labs:
                    o = strip(labs["offsetBy"])
                    if o is not None and o.kind == "literal":
                        return {"delta": int(o.name)}
                    return {"delta": "var"}
            if r.kind == "call":
                return {"delta": "call"}
            return {"delta": "data"}
        if op in ("*=", "/=", ">>=", "<<="):
            return {"delta": "data"}
        return None

    def is_mid_name(self, n):
        return n in ("mid", "middle", "m", "pivot", "half") or "mid" in n.lower()

    def used_in_subscript(self, body_stmts, nm):
        ff = self.ff
        pat = re.compile(r"\[[^\]]*\b" + re.escape(nm) + r"\b[^\]]*\]")
        for st in body_stmts or []:
            if pat.search(ff.text(st)):
                return True
        return False

    def assigned_names(self, body_stmts):
        ff = self.ff
        out = set()
        for st in body_stmts or []:
            for m in re.finditer(r"([A-Za-z_]\w*)\s*(\+|-|\*|/)?=(?!=)", ff.text(st)):
                out.add(m.group(1))
        return out

    def only_source(self, L, ivars):
        srcs = {a["value"] for a in L.get("accesses", [])}
        for iv in ivars:
            for key in ("init", "bound"):
                p = iv.get(key) or {}
                if p.get("of"):
                    srcs.add(p["of"])
        return srcs.pop() if len(srcs) == 1 else None

    def first_indexed_source(self, L, ivname):
        for a in L.get("accesses", []):
            ix = a.get("index") or {}
            for t in ix.get("terms", []):
                if t.get("ivar") == ivname:
                    return a["value"]
        for c in L.get("calls", []):
            ix = c.get("position") or {}
            for t in (ix.get("terms") or []):
                if t.get("ivar") == ivname:
                    return c["value"]
        for sub in L.get("loops", []):
            r = self.first_indexed_source(sub, ivname)
            if r:
                return r
        return None

    # ------------------------------------------------------------------ reads
    def reads(self, e, in_index=False):
        """{'element', 'ivar', 'counter', 'const', 'invariant', 'other'} read by an expression."""
        out = set()
        e = strip(e)
        if e is None:
            return out
        k = e.kind
        if k == "literal":
            out.add("const")
        elif k == "name":
            if e.name in self.elems or self.is_elem_local(e.name):
                out.add("element")
            elif e.name in self.ivset:
                out.add("ivar")
            elif e.name in self.counters:
                out.add("counter")
            elif e.name in self.assigned_in_body:
                out.add("other")
            else:
                out.add("invariant")
        elif k == "subscript":
            idx_reads = set()
            for _, a in e.args:
                idx_reads |= self.reads(a, True)
            if idx_reads & {"ivar", "counter", "element"} or (self.derived and any(
                    strip(a) is not None and strip(a).kind == "name" and strip(a).name in self.derived for _, a in e.args)):
                out.add("element")
            else:
                out.add("element") if idx_reads <= {"const", "invariant"} and False else out.add("other")
            out |= self.reads(e.target, in_index) - {"invariant"}
        elif k == "call":
            c = strip(e.callee)
            if c is not None and c.kind == "name" and c.name in NUMERIC_CONVERSIONS:
                for _, a in e.args:
                    out |= self.reads(a, in_index)
            else:
                for _, a in e.args:
                    out |= self.reads(a, in_index)
                if c is not None and c.kind == "member" and c.target is not None:
                    out |= self.reads(c.target, in_index)
                out.add("other_call")
        elif k == "member":
            out |= self.reads(e.target, in_index) if e.target is not None else set()
        else:
            for c in e.children():
                out |= self.reads(c, in_index)
        return out

    def is_elem_local(self, name):
        v = self.fx.scope.lookup(name)
        return v is not None and getattr(v, "element_of", None) == "loop-element"

    def rhs_class(self, rhs):
        r = strip(rhs)
        if r is None:
            return "other"
        rd = self.reads(r)
        if rd <= {"const"}:
            return "const"
        if self.single_element(r):
            return "element"
        if rd & {"ivar", "counter"} and "element" in rd:
            return "index"
        if rd & {"ivar", "counter"}:
            return "index"
        if "element" in rd and rd <= {"element", "const", "invariant", "other_call"}:
            return "elements"
        return "other"

    def single_element(self, r):
        r = strip(r)
        if r is None:
            return False
        if r.kind == "name" and (r.name in self.elems or self.is_elem_local(r.name)):
            return True
        if r.kind == "subscript" and "element" in self.reads(r) and len(r.args) == 1 \
                and not (self.reads(r.target) & {"element"}):
            return True
        if r.kind == "call" and strip(r.callee) is not None and strip(r.callee).kind == "name" \
                and strip(r.callee).name in NUMERIC_CONVERSIONS and len(r.args) == 1:
            return self.single_element(r.args[0][1])
        if r.kind == "member" and r.target is not None:
            return self.single_element(r.target)
        if r.kind == "postfix" and r.target is not None:
            return self.single_element(r.target)
        return False

    # ------------------------------------------------------------------ body walk
    def walk(self, st, conditional, cond_reads):
        ff, fx, L = self.ff, self.fx, self.L
        t = st.type
        if t == "statements":
            for c in st.children:
                if c.is_named:
                    self.walk(c, conditional, cond_reads)
            return
        if t in LOOP_TYPES:
            if t == "for_statement":
                coll = st.child_by_field_name("collection")
                ce = strip(ff.b.build(coll)) if coll is not None else None
                if ce is not None and ce.kind == "subscript" and strip(ce.target) is not None \
                        and strip(ce.target).kind in ("name", "member", "subscript"):
                    # `for x in m[i]` inside the loop over i: the outer loop reads the row m[i] (R-UNIT-3h),
                    # as for a nested subscript m[i][j] (ir.md 7.2)
                    self.access(ce, "read")
            saved = (self.L, self.ivset, self.elems, self.counters, self.derived, self.assigned_in_body)
            inner = self.loop_obj(st, self.ivset, self.elems, self.counters)
            self.L, self.ivset, self.elems, self.counters, self.derived, self.assigned_in_body = saved
            fx.cur_loop = self
            L["loops"].append(inner)
            self.L = L
            # accesses in the nested loop's header are evaluated in this body
            return
        if t in ("if_statement", "guard_statement"):
            reads = set(cond_reads)
            pending = None
            kids = list(st.children)
            for i, ch in enumerate(kids):
                f = st.field_name_for_child(i)
                if not ch.is_named:
                    continue
                if ch.type == "value_binding_pattern" and f == "condition":
                    pending = "bind"
                elif ch.type == "simple_identifier" and f == "bound_identifier":
                    pending = ff.text(ch)
                elif f == "condition":
                    e = ff.b.build(ch)
                    r = self.reads(e)
                    reads |= r
                    if isinstance(pending, str):
                        v = fx.declare(pending, "local", ch, ch.start_point[0] + 1, None, ch)
                        v.unwrap_init = True
                        if "element" in r:
                            v.element_of = "loop-element"
                        self.scan(e, "read", ctx_use="bound", var=v)
                    else:
                        self.scan(e, "read", ctx_use="condition")
                    pending = None
            for ch in kids:
                if ch.type == "statements":
                    self.walk(ch, True, reads)
                elif ch.type == "if_statement":
                    self.walk(ch, True, reads)
            return
        if t == "switch_statement":
            reads = set(cond_reads)
            for ch in st.children:
                if ch.type == "switch_entry":
                    for s2 in ch.children:
                        if s2.type == "statements":
                            self.walk(s2, True, reads)
                elif ch.is_named:
                    e = ff.b.build(ch)
                    reads |= self.reads(e)
                    self.scan(e, "read", ctx_use="condition")
            return
        if t == "property_declaration":
            for nm, sp, init in ff.pdecl_names(st):
                v = fx.declare(nm, "local", st, st.start_point[0] + 1, sp, init,
                               "var" in ff.text(st).split("=")[0].split())
                if init is not None:
                    e = ff.b.build(init)
                    if nm in self.derived:
                        continue
                    r = self.reads(e)
                    if "element" in r:
                        v.element_of = "loop-element"
                    s = self.scan(e, "read", ctx_use="bound", var=v)
                    if s is not None:
                        v.site_result = s.id
            return
        if t == "assignment":
            self.assignment(st, conditional, cond_reads)
            return
        if t == "control_transfer_statement":
            words = ff.text(st).split()
            kw = words[0] if words else ""
            res = st.child_by_field_name("result")
            if kw == "continue":
                return
            if kw == "break":
                L["exits"].append(self.exit_obj("break", cond_reads, conditional))
                return
            if kw == "return":
                d = self.exit_obj("return", cond_reads, conditional)
                d["returns"] = self.returns_class(ff.b.build(res)) if res is not None else "none"
                L["exits"].append(d)
                if res is not None:
                    self.scan(ff.b.build(res), "read", ctx_use="returned")
                return
            if kw == "throw":
                L["exits"].append(self.exit_obj("throw", cond_reads, conditional))
                return
            return
        if t == "do_statement":
            # FE-exit-dependence: when a `try` in the do block reads an element, whether the statements after
            # it run depends on that element (a throw skips them); so do flags they set
            dep = set(cond_reads)
            for ch in st.children:
                if ch.type == "statements":
                    for sub in ch.children:
                        if sub.is_named and "try" in ff.text(sub)[:400]:
                            e_try = ff.b.build(sub)
                            if e_try is not None and "element" in self.reads(e_try):
                                dep.add("element")
                                break
                            if sub.type == "assignment":
                                r_ = sub.child_by_field_name("result")
                                if r_ is not None and "element" in self.reads(ff.b.build(r_)):
                                    dep.add("element")
                                    break
            for ch in st.children:
                if ch.type == "statements":
                    self.walk(ch, conditional or ("element" in dep and "element" not in cond_reads), dep)
                elif ch.type == "catch_block":
                    for c2 in ch.children:
                        if c2.type == "statements":
                            self.walk(c2, True, cond_reads)
            return
        if t in ("comment", "multiline_comment"):
            return
        # expression statement
        e = ff.b.build(st)
        e0 = strip(e)
        if e is not None and e.kind == "try":
            L["exits"].append({"kind": "try", "depends": ["other"], "conditional": True})
        if e0 is None:
            return
        if self.mutating_call(e0, conditional):
            return
        before = len(L["body_sites"])
        site = self.scan(e0, "read", ctx_use="discarded")
        if site is None and e0.kind == "call":
            c = strip(e0.callee)
            callee = c.name if c is not None and c.kind in ("name", "member") else "?"
            d = {"kind": "call", "callee": callee, "args_from_elements": any("element" in self.reads(a)
                                                                              for _, a in e0.args)}
            if conditional:
                d["conditional"] = True
            if callee in ff.file_funcs:
                d["origin"] = "repo"
            L["effects"].append(d)
        elif site is None and e0.kind not in ("call",):
            L["effects"].append({"kind": "other", "text": ff.etext(e0)[:60]})

    def exit_obj(self, kind, cond_reads, conditional):
        dep = sorted({x if x in ("element", "ivar") else "other" for x in cond_reads
                      if x not in ("const", "invariant")} - set()) or (["other"] if conditional else [])
        dep = ["ivar" if d == "ivar" else d for d in dep]
        d = {"kind": kind, "conditional": bool(conditional)}
        if dep:
            d["depends"] = sorted(set(dep))
        return d

    def returns_class(self, e):
        e = strip(e)
        if e is None:
            return "none"
        if e.kind == "literal":
            return "const"
        if self.single_element(e):
            return "element"
        if e.kind == "name" and e.name in self.ivset:
            return "position"
        return "other"

    def mutating_call(self, e0, conditional):
        """`out.append(x)`, `a.remove(at: i)`, `a.insert(x, at: i + 1)` -> loop `calls` (ir.md 7.3)."""
        fx, ff, L, s = self.fx, self.ff, self.L, self.site
        if e0.kind != "call" or e0.callee is None:
            return False
        c = strip(e0.callee)
        if c is None or c.kind != "member" or c.name not in MUTATING or c.target is None:
            return False
        tgt = strip(c.target)
        if tgt is None or tgt.kind not in ("name", "member", "subscript"):
            return False
        if tgt.kind == "member" and not (strip(tgt.target) is not None and strip(tgt.target).kind == "name"):
            return False
        if tgt.kind == "subscript":
            self.access(tgt, "read")
        vid = fx.value_for_expr(s, tgt)
        if tgt.kind == "name":
            v = fx.lookup(tgt.name, tgt.start)
            fx.add_ref(v, {"kind": "source_of", "site": s.id, "_pos": tgt.start})
        d = {"value": vid, "name": c.name, "spelled": ff.etext(c), "anchor": ff.anchor(c.tok, c.name), "lvl": "P1"}
        pos = None
        afe = False
        args = []
        for lab, a in e0.args:
            a0 = strip(a)
            if lab in ("at", "before") or (c.name == "swapAt"):
                nf = fx.index_nf(a0, self.ivset, s, self.derived)
                if pos is None:
                    pos = nf
                args.append({"kind": "index", "index": nf, **({"label": lab} if lab else {})})
            else:
                rd = self.reads(a0)
                if "element" in rd:
                    afe = True
                if a0 is not None and a0.kind == "name" and lab in ("contentsOf",):
                    args.append({"kind": "value", "value": fx.value_for_expr(s, a0), "label": lab})
                self.scan(a0, "read", ctx_use="passed", callee=c.name)
        d["position"] = pos
        d["args_from_elements"] = afe
        if args:
            d["args"] = args
        L["calls"].append(d)
        return True

    def assignment(self, st, conditional, cond_reads):
        fx, ff, L = self.fx, self.ff, self.L
        tgt = st.child_by_field_name("target")
        res = st.child_by_field_name("result")
        op = None
        for c in st.children:
            if not c.is_named and ff.text(c).endswith("="):
                op = ff.text(c)
        te = strip(ff.b.build(tgt)) if tgt is not None else None
        re_ = ff.b.build(res) if res is not None else None
        if te is None:
            return
        if te.kind == "subscript":
            self.access(te, "write" if op == "=" else "readwrite")
            self.scan(re_, "read", ctx_use="operand")
            return
        if te.kind == "tuple":
            for el in te.elems:
                el0 = strip(el)
                if el0 is not None and el0.kind == "subscript":
                    self.access(el0, "write")
            self.scan(re_, "read", ctx_use="operand")
            return
        if te.kind == "name":
            nm = te.name
            if nm == "_":
                self.scan(re_, "read", ctx_use="discarded")
                return
            v = fx.lookup(nm, st.start_byte)
            if v is not None:
                v.assigns.append(st.start_byte)
            if nm in self.ivset:
                # induction update: already in `updates`; still scan the rhs for accesses
                self.scan(re_, "read", ctx_use="operand")
                return
            eff = self.effect_for(nm, op, re_, conditional, v)
            L["effects"].append(eff)
            if v is not None and "element" in cond_reads and op == "=" and v.decl == "local" \
                    and strip(re_) is not None and strip(re_).kind == "literal":
                # a flag set only when an element-dependent condition holds: later tests of it read the element
                v.element_of = "loop-element"
            self.scan(re_, "read", ctx_use="operand")
            return
        if te.kind == "member":
            # p.x = …  /  self.total += …
            base = strip(te.target)
            eff = {"kind": "assign" if op == "=" else "update", "var": ff.etext(te),
                   "rhs": self.rhs_class(re_)}
            if op != "=":
                eff["op"] = op[:-1]
            if conditional:
                eff["conditional"] = True
            if base is not None and base.kind == "subscript":
                self.access(base, "readwrite")
                eff = None
            elif base is not None and base.kind == "name" and (base.name in self.elems):
                L["accesses"].append({"value": self.elem_source(), "mode": "readwrite", "syntax": "element",
                                      "lvl": "P1"}) if self.elem_source() else None
                eff = None
            if eff is not None:
                L["effects"].append(eff)
            self.scan(re_, "read", ctx_use="operand")
            return
        self.scan(re_, "read", ctx_use="operand")

    def elem_source(self):
        it = self.L.get("iterates")
        if it and not it.startswith("stage:"):
            return it
        return None

    def effect_for(self, nm, op, rhs, conditional, v):
        fx = self.fx
        r = strip(rhs)
        had = nm in self.assigned_in_body
        self.assigned_in_body = set(self.assigned_in_body) - {nm}
        try:
            return self._effect_for(nm, op, r, conditional, v)
        finally:
            if had:
                self.assigned_in_body = set(self.assigned_in_body) | {nm}

    def _effect_for(self, nm, op, r, conditional, v):
        fx = self.fx
        eff = None
        if op and op != "=":
            eff = {"kind": "update", "var": nm, "op": op[:-1], "rhs": self.rhs_class(r)}
        elif r is not None and r.kind == "binary" and strip(r.lhs) is not None and strip(r.lhs).kind == "name" \
                and strip(r.lhs).name == nm:
            eff = {"kind": "update", "var": nm, "op": r.op, "rhs": self.rhs_class(r.rhs)}
        elif r is not None and r.kind == "binary" and strip(r.rhs) is not None and strip(r.rhs).kind == "name" \
                and strip(r.rhs).name == nm and r.op in ("+", "*", "&&", "||", "&", "|", "^"):
            eff = {"kind": "update", "var": nm, "op": r.op, "rhs": self.rhs_class(r.lhs)}
        elif r is not None and r.kind == "call" and strip(r.callee) is not None and strip(r.callee).kind == "name" \
                and strip(r.callee).name in ("max", "min") and any(strip(a) is not None and strip(a).kind == "name"
                                                                   and strip(a).name == nm for _, a in r.args):
            others = [a for _, a in r.args if not (strip(a).kind == "name" and strip(a).name == nm)]
            eff = {"kind": "update", "var": nm, "op": strip(r.callee).name,
                   "rhs": self.rhs_class(others[0]) if others else "other"}
        elif r is not None and any(x.kind == "name" and x.name == nm for x in r.walk()):
            eff = {"kind": "update", "var": nm, "op": "other", "rhs": self.rhs_class(r)}
        else:
            rc = self.rhs_class(r)
            if r is not None and r.kind == "name" and r.name in self.ivset:
                rc = "position"
            elif rc == "index":
                rc = "other"
            elif rc == "elements":
                rc = "other"
            eff = {"kind": "assign", "var": nm, "rhs": rc}
        if conditional:
            eff["conditional"] = True
        if v is not None:
            ts = fx.var_types(v, None)
            if ts and ts[0].get("canonical"):
                # IR spec v1 update: `var_type` as a {value, lvl} box, so P1 keeps the effect itself
                eff["var_type"] = {"value": ts[0]["canonical"], "lvl": "P2"}
        return eff

    # ------------------------------------------------------------------ accesses and nested candidates
    def access(self, e, mode):
        fx, ff, L, s = self.fx, self.ff, self.L, self.site
        tgt = strip(e.target)
        if tgt is None:
            return
        if tgt.kind == "subscript":
            self.access(tgt, "read")
        if tgt.kind not in ("name", "member", "subscript"):
            self.scan(tgt, "read", ctx_use="operand")
        vid = fx.value_for_expr(s, tgt)
        if tgt.kind == "name":
            v = fx.lookup(tgt.name, tgt.start)
            fx.add_ref(v, {"kind": "source_of", "site": s.id, "_pos": tgt.start})
        idx = {"unknown": True}
        if e.args:
            a0 = strip(e.args[0][1])
            if a0 is not None and a0.kind == "range":
                idx = {"unknown": True}
            elif a0 is not None and a0.kind == "name" and (a0.name in self.elems or self.is_elem_local(a0.name)):
                # `for idx in idxs { a[idx] }`: the index is an element of another source (R-UNIT-3a), as a[idx[i]]
                idx = {"indirect": True}
            else:
                idx = fx.index_nf(a0, self.ivset | self.counters, s, self.derived)
            for _, a in e.args:
                self.scan_index(a)
        L["accesses"].append({"value": vid, "index": idx, "mode": mode, "syntax": "subscript",
                              "anchor": ff.anchor(e.tok, "["), "element_ref": "none", "lvl": "P1"})
        if idx.get("terms") is not None and (idx["terms"] or "const" in idx):
            # R-STATUS-1.2(c): subscripted by an integer position (a literal or an integer induction variable)
            fx.note_seq_use(fx.var_of_expr(tgt), "int_subscript", e.tok, "[")

    def scan_index(self, a):
        """Nested candidates inside index expressions (size queries, other chains)."""
        a0 = strip(a)
        if a0 is None:
            return
        if a0.kind == "subscript":
            self.access(a0, "read")
            return
        if a0.kind == "call" and a0.callee is not None and strip(a0.callee).kind == "member" \
                and strip(a0.callee).name == "index":
            for _, x in a0.args:
                self.scan_index(x)
            return
        if a0.kind == "member" and a0.name in ("count", "endIndex", "startIndex") and a0.target is not None \
                and strip(a0.target).kind == "name":
            # size of a source inside an index expression: absorbed facts (ir.md 7.4 base "end")
            return
        if a0.kind == "name":
            return
        split = self.fx.chain_split(a0)
        if split is not None:
            self.fx.emit_chain(a0, split, self.fx_ctx("index_expr", site=self.site.id))
            return
        for c in a0.children():
            self.scan_index(c)

    def fx_ctx(self, use, **kw):
        from .syntax import Ctx
        return Ctx(use, **kw)

    def scan(self, e, mode, ctx_use="operand", var=None, callee=None, cond=False):
        """Walk an expression of the body: subscripts become accesses, mutating calls become calls,
        other candidate chains become separate sites (listed in `body_sites`)."""
        fx = self.fx
        e0 = strip(e)
        if e0 is None:
            return None
        k = e0.kind
        if k == "literal":
            if e0.extra.get("interp"):
                fx.visit_interp(e0)
            return None
        if k == "subscript" and strip(e0.target) is not None and strip(e0.target).kind in ("name", "member", "subscript"):
            self.access(e0, mode)
            return None
        if k == "call" and self.mutating_call(e0, False):
            return None
        split = fx.chain_split(e0)
        if split is not None:
            root, stages = split
            # leading subscripts through the loop's indices are accesses; the rest is a chain on the element
            lead = 0
            r = strip(root)
            if r is not None and r.kind in ("name", "member"):
                while lead < len(stages) and stages[lead]["syntax"] == "subscript":
                    lead += 1
            if lead:
                sub = stages[lead - 1]["expr"]
                self.access(sub, "read")
                if lead == len(stages):
                    return None
                split = (sub, stages[lead:])
            ctx = self.make_ctx(ctx_use, var, callee)
            if stages[-1]["name"] in ("count", "endIndex") and stages[-1]["syntax"] == "property" and cond:
                # size query in a loop condition: part of the bound
                rr = strip(split[0])
                if rr is not None and rr.kind == "name":
                    v = fx.lookup(rr.name, rr.start)
                    fx.add_ref(v, {"kind": "source_of", "site": self.site.id, "_pos": rr.start})
                return None
            s = fx.emit_chain(e0, split, ctx)
            return s
        if k == "closure":
            ids = fx.closure(e0)
            self.L["body_sites"].extend(ids)
            return None
        if k == "call":
            c = strip(e0.callee)
            if c is not None and c.kind == "member" and c.target is not None:
                self.scan(c.target, "read", "operand")
            for _, a in e0.args:
                self.scan(a, "read", "passed", callee=(c.name if c is not None and c.kind in ("name", "member") else "?"))
            for cl in e0.trailing:
                ids = fx.closure(cl)
                self.L["body_sites"].extend(ids)
            return None
        if k == "name":
            v = fx.lookup(e0.name, e0.start)
            if v is not None:
                u = fx.use_of_ctx(self.make_ctx(ctx_use, var, callee))
                if u is not None:
                    u["_pos"] = e0.start
                    fx.add_ref(v, u)
            return None
        if k == "binary":
            sub_use = "compared_order" if e0.op in ("<", ">", "<=", ">=") else (
                "condition" if e0.op in ("&&", "||") else "operand")
            self.scan(e0.lhs, "read", sub_use, cond=cond)
            self.scan(e0.rhs, "read", sub_use, cond=cond)
            return None
        for c in e0.children():
            self.scan(c, "read", "operand", cond=cond)
        return None

    def make_ctx(self, use, var=None, callee=None):
        from .syntax import Ctx
        if use == "bound" and var is not None:
            return Ctx("bound", var=var)
        if use == "passed":
            return Ctx("passed", callee={"name": callee or "?"})
        if use in ("discarded", "returned", "condition", "operand", "stored", "compared_order"):
            return Ctx(use)
        return Ctx("unknown")
