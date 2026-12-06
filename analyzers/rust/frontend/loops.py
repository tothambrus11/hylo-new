"""Loop and recursion facts (ir.md sections 7 and 10), as methods of walker.FileWalker.

Everything here is read off the syntax tree of one function (P1): loop shape, induction
variables normalised relative to the sources they index, accesses, calls on sources, exits
and the remaining body statements classified by shape. Accumulator types are P2 (declared
or literal) or P3/F (compiler) in their own `lvl` objects.
"""
import re

from . import rtypes
from .scope import pattern_idents, resolve
from .ts import field, macro_name, named_children, text, unparen, walk

LOOP_TYPES = ("for_expression", "while_expression", "loop_expression")
SOURCE_CALLS = {"push", "push_back", "push_front", "push_str", "insert", "remove", "swap_remove", "pop", "pop_back",
                "pop_front", "truncate", "clear", "extend", "extend_from_slice", "append", "retain", "retain_mut",
                "swap", "len", "is_empty", "drain", "resize", "split_off", "sort", "sort_unstable", "reverse", "dedup",
                "fill", "contains", "first", "last", "get", "get_mut"}


def _loop_site(self, n, ctx):
    """Site fact for an outermost loop (nested loops inside)."""
    kw = n.children[0] if n.children else n
    # a labelled loop starts with the label; the anchor is the keyword
    for c in n.children:
        if c.type in ("for", "while", "loop"):
            kw = c
            break
    site = self.new_site("loop", kw, ctx, text(kw))
    if not hasattr(self, "_loop_fact_id"):
        self._loop_fact_id = {}
        self._loop_ivars = {}
    self._loop_fact_id[n.id] = site["id"]
    _body_nodes.macro_args = self.macro_args
    lp = self._loop_node(site, n, ctx, outer=True, enclosing_ivars={})
    site["loop"] = lp
    self._emit(site, n)
    # nested loop ids map to the outer fact
    for x in walk(n):
        if x.type in LOOP_TYPES:
            self._loop_fact_id[x.id] = site["id"]


def _kw(n):
    for c in n.children:
        if c.type in ("for", "while", "loop"):
            return c
    return n


def _loop_node(self, site, n, ctx, outer, enclosing_ivars):
    t = n.type
    lp = {"lvl": "P1"}
    body = field(n, "body")
    ivars = {}            # name -> ivar dict
    midpoints = {}
    elem_names = set()
    counter_names = set()
    if not outer:
        lp["anchor"] = self.a(_kw(n))
    if t == "for_expression":
        pat = field(n, "pattern")
        val = field(n, "value")
        rng = _range_header(val)
        idents = pattern_idents(pat)
        if rng is not None and len(idents) == 1 and pat.type in ("identifier", "mut_pattern"):
            lp["syntax"] = "for_in"
            iv = self._range_ivar(site, text(idents[0][0]), rng, body, ctx, enclosing_ivars)
            ivars[iv["name"]] = iv
            # the range expression itself and its bound queries belong to the loop header
            self.consumed.add(val.id)
            # baseline proxy: does Clippy's needless_range_loop fire on this index loop (P3/F)?
            cl = self.clippy
            if cl is not None and self.path in cl["files"] and not (ctx.macro and ctx.macro.get("role") == "body"):
                r0, c0 = val.start_point
                fires = (self.path, r0 + 1, c0) in cl["hits"] or any(
                    (self.path, x.start_point[0] + 1, x.start_point[1]) in cl["hits"] for x in walk(val)
                    if x.type == "range_expression")
                lp["x_needless_range_loop"] = {"fires": bool(fires), "tool": cl.get("tool") or "clippy",
                                               "lvl": self.olvl}
            ivars.update(self._extra_cursors(site, n, body, ctx, set(enclosing_ivars) | set(ivars), ivars))
        else:
            lp["syntax"] = "for_in"
            u = unparen(val)
            if u is not None and u.type in ("call_expression", "index_expression") and \
                    self._header_is_chain(u):
                stages, base = self._stages(site, u, ctx)
                lp["header"] = {"stages": stages, "lvl": "P1"}
                lp["iterates"] = "stage:%d" % (len(stages) - 1)
                self.consumed.add(u.id)
                for x in walk(u):
                    if x.type in ("call_expression", "index_expression"):
                        self.consumed.add(x.id)
                # enumerate counter: first name of a tuple pattern when the last stage is enumerate
                if stages and stages[-1]["name"] == "enumerate" and pat.type == "tuple_pattern":
                    cs = named_children(pat)
                    if cs:
                        counter_names.update(text(i[0]) for i in pattern_idents(cs[0]))
            else:
                lp["iterates"] = self.vid(site, val, ctx)
                self.consumed.add(val.id)
            binding = "value"
            if pat.type in ("reference_pattern", "tuple_pattern", "tuple_struct_pattern", "struct_pattern",
                            "slice_pattern"):
                binding = "destructure"
            elif pat.type == "ref_pattern":
                binding = "mut_ref" if b"mut" in pat.text else "ref"
            lp["element"] = {"names": [text(i[0]) for i in idents], "binding": binding}
            elem_names.update(text(i[0]) for i in idents)
            elem_names -= counter_names
        ivars.update(self._extra_cursors(site, n, body, ctx, set(enclosing_ivars) | set(ivars), ivars))
        for nm, iv in ivars.items():
            if not iv.get("_from_range") and "updates" not in iv:
                pass
    elif t == "while_expression":
        cond = field(n, "condition")
        if cond is not None and cond.type == "let_condition":
            lp["syntax"] = "while_let"
            lp["condition_reads"] = ["traversal"]
            val = unparen(field(cond, "value"))
            pat = field(cond, "pattern")
            elem_names.update(text(i[0]) for i in pattern_idents(pat))
            cur = _next_receiver(val)
            if cur is not None:
                iv = {"name": text(cur), "kind": "iterator", "lvl": "P1", "init": {"kind": "var"},
                      "bound": {"kind": "none"}, "updates": [{"delta": 1}]}
                d = resolve(ctx.fn.decls, text(cur), cur.start_byte)
                if d is not None and d.init is not None:
                    base = _iter_base(unparen(d.init))
                    if base is not None:
                        of = self.vid(site, base, ctx)
                        iv["of"] = of
                        iv["init"] = {"kind": "start", "of": of, "offset": 0}
                        iv["bound"] = {"kind": "end", "of": of, "offset": 0}
                        self.vid(site, cur, ctx)
                ivars[iv["name"]] = iv
            if val is not None:
                self.consumed.add(val.id)
                # `while let Some(x) = stack.pop()`: a worklist loop; the popped container is a cursor of
                # kind `state` (ir.md §15 answer to Rust R12), the call spelled in x_condition_call
                if val.type == "call_expression":
                    f, _ = self._method_parts(val)
                    if f is not None and f.type == "field_expression" and text(field(f, "field")) != "next":
                        recv = unparen(field(f, "value"))
                        vv = self.vid(site, recv, ctx)
                        ivars[text(recv)] = {"name": text(recv), "kind": "state", "of": vv, "lvl": "P1",
                                             "init": {"kind": "var"}, "bound": {"kind": "none"},
                                             "updates": [{"delta": "data"}],
                                             "x_condition_call": text(field(f, "field"))}
        else:
            lp["syntax"] = "while"
            ivars.update(self._while_ivars(site, n, cond, body, ctx, enclosing_ivars))
    else:
        lp["syntax"] = "loop"
        ivars.update(self._while_ivars(site, n, None, body, ctx, enclosing_ivars))
    # midpoints derived in the body (`let mid = lo + (hi - lo) / 2`)
    names_all = set(ivars) | set(enclosing_ivars)
    for x in walk(body) if body is not None else []:
        if x.type == "let_declaration":
            pat = field(x, "pattern")
            v = unparen(field(x, "value"))
            if pat is not None and pat.type == "identifier" and v is not None:
                mp = _midpoint(v, names_all)
                if mp:
                    midpoints[text(pat)] = mp
    # updates in the body for while/loop induction variables
    for nm, iv in ivars.items():
        if iv.get("_from_range"):
            continue
        if iv["kind"] in ("iterator", "state"):
            continue
        iv["updates"] = self._updates(nm, body, midpoints, n) or [{"delta": "data"}]
    all_ivars = dict(enclosing_ivars)
    all_ivars.update(ivars)
    if not hasattr(self, "_own_ivars"):
        self._own_ivars = {}
    self._own_ivars[n.id] = set(ivars)
    # nested loops first (their induction variables decide which loop owns an access)
    nested = []
    for x in _direct_loops(body):
        nested.append(self._loop_node(site, x, ctx, False, all_ivars))
    if nested:
        lp["loops"] = nested
    taint = set(elem_names)
    self._body_scan(site, lp, n, body, ctx, all_ivars, ivars, midpoints, taint, counter_names, outer)
    if ivars:
        lp["induction"] = [{k: v for k, v in iv.items() if not k.startswith("_")} for iv in ivars.values()]
        for nm, mp in midpoints.items():
            if all(x in all_ivars for x in mp):
                lp["induction"].append({"name": nm, "kind": "integer", "lvl": "P1",
                                        "derived": {"kind": "midpoint", "of": mp}})
    if not hasattr(self, "_loops_by_pos"):
        self._loops_by_pos = []
    self._loops_by_pos.append((n.start_byte, frozenset(ivars), ctx.fn.fid, site["id"]))
    self._loop_ivars[site["id"]] = {"names": set(self._loop_ivars.get(site["id"], {}).get("names", set())) | set(ivars),
                                    "fn": ctx.fn.fid}
    return lp


def _direct_loops(body):
    """Loops nested in `body` that are not inside another nested loop or a closure."""
    out = []
    if body is None:
        return out
    stack = list(reversed(body.children))
    while stack:
        x = stack.pop()
        if x.type in LOOP_TYPES:
            out.append(x)
            continue
        if x.type in ("closure_expression", "function_item"):
            continue
        stack.extend(reversed(x.children))
    return out


def _range_header(val):
    """For `for i in R`: the range expression R (through parentheses, `.rev()`, `.step_by(k)`)."""
    u = unparen(val)
    mods = []
    while u is not None and u.type == "call_expression":
        f = field(u, "function")
        if f is None or f.type != "field_expression":
            return None
        m = text(field(f, "field"))
        if m not in ("rev", "step_by"):
            return None
        mods.append((m, named_children(field(u, "arguments"))))
        u = unparen(field(f, "value"))
    if u is not None and u.type == "range_expression":
        return (u, list(reversed(mods)))
    return None


def _range_ivar(self, site, name, rng, body, ctx, enclosing):
    r, mods = rng
    cs = [c for c in r.children if c.is_named]
    dots = None
    for c in r.children:
        if c.type in ("..", "..="):
            dots = c
    lo = next((c for c in cs if dots is not None and c.end_byte <= dots.start_byte), None)
    hi = next((c for c in cs if dots is not None and c.start_byte >= dots.end_byte), None)
    incl = dots is not None and dots.type == "..="
    names = set(enclosing) | {name}
    src = self._indexed_source(name, body, ctx)
    iv = {"name": name, "kind": "integer", "lvl": "P1", "_from_range": True}
    iv["range"] = self.vid(site, r, ctx)
    lo_pos = self._pos(site, lo, names, src, ctx, increasing=True, is_bound=False) if lo is not None else \
        {"kind": "const", "value": 0}
    hi_pos = self._pos(site, hi, names, src, ctx, increasing=True, is_bound=True, inclusive=incl) if hi is not None \
        else {"kind": "none"}
    step = 1
    rev = False
    for m, args in mods:
        if m == "step_by":
            a = unparen(args[0]) if args else None
            if a is not None and a.type == "integer_literal":
                step = int(re.sub(r"[^0-9]", "", text(a)) or 1)
            else:
                consts = self._local_consts(a, ctx) if a is not None else {}
                step = consts.get(text(a), "var") if a is not None and a.type == "identifier" else "var"
        elif m == "rev":
            rev = True
    if not rev:
        iv["init"] = lo_pos
        iv["bound"] = hi_pos
        iv["updates"] = [{"delta": step}]
    else:
        # descending from the last element of the range to its first
        init = dict(hi_pos)
        if init.get("kind") in ("end", "ivar", "const") and "offset" in init:
            init["offset"] = init.get("offset", 0) - 1
        elif init.get("kind") == "const":
            init["value"] = init.get("value", 0) - 1 if isinstance(init.get("value"), int) else init.get("value")
        bound = dict(lo_pos)
        bound["inclusive"] = True
        iv["init"] = init
        iv["bound"] = bound
        iv["updates"] = [{"delta": -step if isinstance(step, int) else "var"}]
    return iv


def _indexed_source(self, name, body, ctx):
    """Spelling of the first source subscripted with `name` in the body (for normalising 0)."""
    for x in walk(body) if body is not None else []:
        if x.type == "index_expression":
            cs = named_children(x)
            if len(cs) == 2 and any(y.type == "identifier" and text(y) == name for y in walk(cs[1])):
                return cs[0]
        if x.type == "call_expression":
            f, _ = self._method_parts(x)
            if f is not None and f.type == "field_expression" and text(field(f, "field")) in ("remove", "insert", "swap"):
                args = named_children(field(x, "arguments"))
                if args and any(y.type == "identifier" and text(y) == name for y in walk(args[0])):
                    return unparen(field(f, "value"))
    return None


def _pos(self, site, e, names, src_node, ctx, increasing=True, is_bound=False, inclusive=False):
    """Normalise a start/limit expression relative to a source (ir.md 7.1)."""
    e = unparen(e)
    lin = self.linear(e, names, {}, self._local_consts(e, ctx))
    add = 1 if inclusive else 0
    if lin is None:
        return {"kind": "var"}
    terms, const, base, of = lin
    if base == "end" and of and not of.startswith("var"):
        # X.len() (+/- k)
        node = _find_len_receiver(e)
        o = {"kind": "end", "of": self.vid(site, node, ctx) if node is not None else None, "offset": const + add}
        if terms:
            return {"kind": "var"}
        return o
    if terms:
        if len(terms) == 1:
            nm, coef = next(iter(terms.items()))
            if coef == 1:
                return {"kind": "ivar", "ivar": nm, "offset": const + add}
        return {"kind": "var"}
    if of and of.startswith("var:"):
        nm = of[4:]
        d = resolve(ctx.fn.decls, nm, e.start_byte)
        if d is not None and d.init is not None and d.kind == "local":
            init = unparen(d.init)
            ilin = self.linear(init, set(), {}) if init is not None else None
            if ilin is not None and ilin[2] == "end" and not ilin[0] and ilin[3] and not ilin[3].startswith("var"):
                node = _find_len_receiver(init)
                return {"kind": "end", "of": self.vid(site, node, ctx), "offset": ilin[1] + const + add, "via_local": nm}
            if init is not None and init.type == "binary_expression":
                ln = _find_len_receiver(init)
                if ln is not None:
                    return {"kind": "var", "name": nm, "from_size_of": self.vid(site, ln, ctx)}
        if d is not None and d.kind == "param":
            return {"kind": "var", "name": nm}
        return {"kind": "var", "name": nm}
    if of == "var":
        return {"kind": "var"}
    if src_node is not None and not is_bound:
        return {"kind": "start", "of": self.vid(site, src_node, ctx), "offset": const}
    if not is_bound:
        return {"kind": "const", "value": const}
    return {"kind": "const", "value": const + add}


def _find_len_receiver(e):
    for x in walk(e):
        if x.type == "call_expression":
            f = field(x, "function")
            if f is not None and f.type == "field_expression" and text(field(f, "field")) == "len":
                return unparen(field(f, "value"))
    return None


def _midpoint(v, ivars):
    """`lo + (hi - lo) / 2`, `(lo + hi) / 2`, `lo + ((hi - lo) >> 1)` -> [lo, hi]."""
    s = re.sub(r"\s+", "", text(v))
    for a in ivars:
        for b in ivars:
            if a == b:
                continue
            pats = ["%s+(%s-%s)/2" % (a, b, a), "(%s+%s)/2" % (a, b), "%s+(%s-%s)>>1" % (a, b, a),
                    "%s+((%s-%s)>>1)" % (a, b, a), "(%s+%s)>>1" % (a, b)]
            if s in pats:
                return [a, b]
    return None


def _next_receiver(val):
    """`it.next()` -> the node `it`."""
    if val is None or val.type != "call_expression":
        return None
    f = field(val, "function")
    if f is None or f.type != "field_expression" or text(field(f, "field")) not in ("next", "next_back"):
        return None
    r = unparen(field(f, "value"))
    return r if r is not None and r.type == "identifier" else None


def _iter_base(init):
    """`v.iter()` / `v.iter_mut()` / `v.into_iter()` / `v.chars()` -> the node `v`."""
    if init is None or init.type != "call_expression":
        return None
    f = field(init, "function")
    if f is None or f.type != "field_expression":
        return None
    if text(field(f, "field")) in ("iter", "iter_mut", "into_iter", "chars", "bytes", "drain"):
        return unparen(field(f, "value"))
    return None


def _while_ivars(self, site, n, cond, body, ctx, enclosing):
    """Induction variables of a `while`/`loop`: compared in the condition (or in a break test)
    and updated in the body."""
    out = {}
    cmps = []
    if cond is not None:
        cmps = _comparisons(cond)
    elif body is not None:
        for x in walk(body):
            if x.type == "if_expression":
                cons = field(x, "consequence")
                if cons is not None and any(y.type == "break_expression" for y in walk(cons)):
                    cmps.extend(_comparisons(field(x, "condition")))
    updated = set()
    for x in walk(body) if body is not None else []:
        if x.type in ("compound_assignment_expr", "assignment_expression"):
            left = unparen(field(x, "left"))
            if left is not None and left.type == "identifier":
                updated.add(text(left))
    cand = []
    for left, op, right in cmps:
        for side, other, flip in ((left, right, False), (right, left, True)):
            s = unparen(side)
            lin = self.linear(s, set(updated), {})
            if lin is not None and len(lin[0]) == 1 and lin[2] == "start" and lin[3] is None:
                nm = next(iter(lin[0]))
                if nm in updated and nm not in [c[0] for c in cand]:
                    cand.append((nm, op if not flip else _flip(op), other, lin[1]))
                    # the other side, when it is itself a variable updated in the body, is a second
                    # induction variable without a test of its own (`lo < hi`, `i + 1 < j`)
                    lo = self.linear(unparen(other), set(updated), {})
                    if lo is not None and len(lo[0]) == 1 and lo[2] == "start" and lo[3] is None:
                        on = next(iter(lo[0]))
                        if on in updated and on not in [c[0] for c in cand]:
                            cand.append((on, None, None, 0))
                    break       # one induction variable per comparison (the other side is its bound)
    names = set(enclosing) | {c[0] for c in cand}
    for nm, op, other, off in cand:
        d = resolve(ctx.fn.decls, nm, n.start_byte)
        src = self._indexed_source(nm, body, ctx)
        iv = {"name": nm, "kind": "integer", "lvl": "P1"}
        init = None
        if d is not None and d.init is not None:
            ie = unparen(d.init)
            if d.tuple_index and ie is not None and ie.type == "tuple_expression":
                cs = named_children(ie)
                ie = cs[d.tuple_index[0]] if d.tuple_index[0] < len(cs) else None
            elif d.tuple_index:
                ie = None
            if ie is not None:
                init = self._pos(site, ie, names - {nm}, src, ctx)
        iv["init"] = init or {"kind": "var"}
        # bound: decreasing (op > / >=) or increasing (< / <=)
        if op in ("<", "<="):
            b = self._pos(site, other, names - {nm}, src, ctx, is_bound=True, inclusive=(op == "<="))
            if b.get("kind") in ("ivar", "end", "const") and "offset" in b:
                b["offset"] = b["offset"] - off
            elif b.get("kind") == "const" and isinstance(b.get("value"), int):
                b["value"] = b["value"] - off
            iv["bound"] = b
        elif op in (">", ">="):
            # the limit the variable must not go below, written as the lowest visited value
            b = self._pos(site, other, names - {nm}, src, ctx, is_bound=False)
            add = 1 if op == ">" else 0
            if b.get("kind") == "const" and isinstance(b.get("value"), int) and src is not None:
                b = {"kind": "start", "of": self.vid(site, src, ctx), "offset": b["value"] + add}
            elif "offset" in b:
                b["offset"] = b["offset"] + add - off
            elif b.get("kind") == "const" and isinstance(b.get("value"), int):
                b["value"] = b["value"] + add - off
            b["inclusive"] = True
            iv["bound"] = b
        elif op == "!=":
            iv["bound"] = self._pos(site, other, names - {nm}, src, ctx, is_bound=True)
        else:
            iv["bound"] = {"kind": "none"}
        out[nm] = iv
    out.update(self._extra_cursors(site, n, body, ctx, set(enclosing) | set(out), out))
    # a literal start relates to the source of a partner variable (`lo = 0` with `hi = a.len()`)
    for nm, iv in out.items():
        if iv.get("init", {}).get("kind") == "const" and isinstance(iv["init"].get("value"), int):
            partner = next((o for k, o in out.items() if k != nm and o.get("init", {}).get("of")), None)
            if partner is not None:
                iv["init"] = {"kind": "start", "of": partner["init"]["of"], "offset": iv["init"]["value"]}
    return out


def _extra_cursors(self, site, n, body, ctx, names, existing):
    """Integer cursors other than the loop counter: locals declared before the loop, updated in the
    body and used to subscript a source (`j` in a converging pair, `w` in read/write compaction)."""
    out = {}
    updated = set()
    for x in walk(body) if body is not None else []:
        if x.type in ("compound_assignment_expr", "assignment_expression"):
            left = unparen(field(x, "left"))
            if left is not None and left.type == "identifier":
                updated.add(text(left))
    for nm in sorted(updated):
        if nm in existing or nm in names or nm in out:
            continue
        src = self._indexed_source(nm, body, ctx)
        if src is None:
            continue
        # only integer cursors (declared with an integer initialiser)
        d = resolve(ctx.fn.decls, nm, n.start_byte)
        if d is None or d.init is None:
            continue
        ie = unparen(d.init)
        if d.tuple_index and ie is not None and ie.type == "tuple_expression":
            cs = named_children(ie)
            ie = cs[d.tuple_index[0]] if d.tuple_index[0] < len(cs) else None
        if ie is None:
            continue
        if d.start >= n.start_byte:
            continue
        iv = {"name": nm, "kind": "integer", "lvl": "P1", "init": self._pos(site, ie, names, src, ctx),
              "bound": {"kind": "none"}}
        out[nm] = iv
    return out


def _flip(op):
    return {"<": ">", ">": "<", "<=": ">=", ">=": "<="}.get(op, op)


def _comparisons(cond):
    out = []
    if cond is None:
        return out
    c = unparen(cond)
    if c is None:
        return out
    if c.type == "binary_expression":
        op = text(c.child_by_field_name("operator"))
        if op in ("&&", "||"):
            return _comparisons(field(c, "left")) + _comparisons(field(c, "right"))
        if op in ("<", "<=", ">", ">=", "!="):
            return [(field(c, "left"), op, field(c, "right"))]
    return out


def _conditional(x, body):
    """Is node x under a condition (if/match/loop/&&) inside `body`?"""
    p = x.parent
    while p is not None and p.id != body.id:
        if p.type in ("if_expression", "match_arm", "while_expression", "for_expression", "loop_expression",
                      "else_clause", "let_condition"):
            return True
        p = p.parent
    return False


def _updates(self, nm, body, midpoints, loop):
    out = []
    if body is None:
        return out
    for x in walk(body):
        if x.type not in ("compound_assignment_expr", "assignment_expression"):
            continue
        left = unparen(field(x, "left"))
        if left is None or left.type != "identifier" or text(left) != nm:
            continue
        cond = _conditional(x, body)
        right = unparen(field(x, "right"))
        u = {}
        if x.type == "compound_assignment_expr":
            op = text(x.child_by_field_name("operator"))
            lin = self.linear(right, set(), {})
            if op in ("+=", "-=") and lin is not None and not lin[0] and lin[3] is None and lin[2] == "start":
                u["delta"] = lin[1] if op == "+=" else -lin[1]
            elif op in ("+=", "-=") and right is not None and right.type == "identifier":
                u["delta"] = "var"
            else:
                u["delta"] = "data"
        else:
            if right is not None and any(y.type == "identifier" and text(y) in midpoints for y in walk(right)):
                u["delta"] = "midpoint"
            elif right is not None and _midpoint(right, {nm} | {y for m in midpoints.values() for y in m}):
                u["delta"] = "midpoint"
            else:
                lin = self.linear(right, {nm}, {})
                if lin is not None and lin[0].get(nm) == 1 and len(lin[0]) == 1 and lin[3] is None:
                    u["delta"] = lin[1]
                elif right is not None and right.type == "call_expression":
                    u["delta"] = "call"
                else:
                    u["delta"] = "data"
        if cond:
            u["conditional"] = True
        out.append(u)
    return out


def _reads(self, e, ivars, taint, counter_names, site, ctx, srcs):
    """Classify what an expression reads: element reads, induction variables as numbers, consts."""
    info = {"elements": 0, "ivar_num": False, "other_var": False, "literal_only": True}
    if e is None:
        return info
    stack = [e]
    while stack:
        x = stack.pop()
        if x.type == "index_expression":
            cs = named_children(x)
            if len(cs) == 2 and any(y.type == "identifier" and text(y) in ivars for y in walk(cs[1])):
                info["elements"] += 1
                info["literal_only"] = False
                continue
            info["other_var"] = True
            info["literal_only"] = False
            stack.extend(cs)
            continue
        if x.type == "identifier":
            nm = text(x)
            info["literal_only"] = False
            if nm in taint:
                info["elements"] += 1
            elif nm in ivars or nm in counter_names:
                info["ivar_num"] = True
            else:
                info["other_var"] = True
            continue
        if x.type == "closure_expression":
            info["literal_only"] = False
            info["other_var"] = True
            continue
        if x.type in ("field_identifier", "type_identifier", "primitive_type"):
            continue
        stack.extend(c for c in x.children if c.is_named)
    return info


def _single_element(e, ivars, taint):
    e = unparen(e)
    while e is not None and e.type in ("type_cast_expression", "unary_expression", "reference_expression"):
        if e.type == "type_cast_expression":
            e = unparen(field(e, "value"))
        elif e.type == "unary_expression" and text(e).startswith("*"):
            e = unparen(named_children(e)[0])
        elif e.type == "reference_expression":
            e = unparen(named_children(e)[-1])
        else:
            return False
    if e is None:
        return False
    if e.type == "identifier" and text(e) in taint:
        return True
    if e.type == "index_expression":
        cs = named_children(e)
        return len(cs) == 2 and any(y.type == "identifier" and text(y) in ivars for y in walk(cs[1]))
    if e.type == "field_expression":
        return _single_element(field(e, "value"), ivars, taint)
    return False


def _body_scan(self, site, lp, loop, body, ctx, all_ivars, own_ivars, midpoints, taint, counter_names, outer):
    """accesses, calls, exits, effects of one loop body (outside nested loops and closures)."""
    accesses, calls, exits, effects, body_sites = [], [], [], [], []
    if body is None:
        return
    cond = field(loop, "condition")
    ivnames = set(all_ivars) | set(midpoints)
    for x in walk(body):
        if x.type in LOOP_TYPES:
            ivnames |= self._own_ivars.get(x.id, set())
    # element-derived temporaries: `let key = a[i];`, `let x = v[i] * 2;` (also reported as effects)
    let_effects = []
    for x in _body_nodes(body):
        if x.type == "let_declaration":
            v = field(x, "value")
            pat = field(x, "pattern")
            info = _reads(self, v, ivnames, taint, counter_names, site, ctx, None) if v is not None else None
            if info is not None and info["elements"]:
                taint.update(text(i[0]) for i in pattern_idents(pat))
            if v is not None and pat is not None and pat.type in ("identifier", "mut_pattern") and \
                    not _midpoint(unparen(v), set(all_ivars)):
                if _single_element(v, ivnames, taint):
                    rhs = "element"
                elif unparen(v) is not None and unparen(v).type == "identifier" and text(unparen(v)) in own_ivars:
                    rhs = "position"
                elif info["literal_only"]:
                    rhs = "const"
                elif info["elements"]:
                    rhs = "other"
                else:
                    rhs = "other"
                ids = pattern_idents(pat)
                if ids:                     # `let _ = ..` binds nothing (crashed whole files before)
                    let_effects.append({"kind": "assign", "var": text(ids[0][0]), "rhs": rhs, "lvl": "P1",
                                        "x_let": True})
    # condition accesses of while loops
    regions = [body]
    if cond is not None and cond.type != "let_condition":
        regions.insert(0, cond)
        info = _reads(self, cond, ivnames, taint, counter_names, site, ctx, None)
        if info["elements"]:
            lp["condition_reads"] = ["element"]
            exits.append({"kind": "condition", "depends": ["element"], "lvl": "P1"})
    for region in regions:
        for x in _body_nodes(region):
            t = x.type
            if t == "index_expression" and x.id not in self.consumed:
                cs = named_children(x)
                if len(cs) != 2:
                    continue
                idx = unparen(cs[1])
                involved = {text(y) for y in walk(cs[1]) if y.type == "identifier" and text(y) in ivnames}
                if involved and getattr(_owner_loop(self, x, loop, involved), 'id', None) != loop.id:
                    continue        # access attributed to the loop that owns the induction variable
                if not involved:
                    # a subscript without induction variables in the body: still listed (ir.md 7.2)
                    pass
                if (idx is not None and idx.type == "range_expression") or self._range_index(cs[1], ctx)[0] is not None:
                    # spec v2 R-UNIT-3a: only element accesses are absorbed into a loop; a range subscript in the
                    # body starts a body site of its own (emitted as a chain fact, listed in body_sites)
                    continue
                if False:
                    pass
                else:
                    ixn = unparen(cs[1])
                    subst = None
                    if ixn is not None and ixn.type == "identifier" and text(ixn) not in ivnames:
                        dd = resolve(ctx.fn.decls, text(ixn), ixn.start_byte)
                        if dd is not None and dd.kind == "local" and not dd.mutable and dd.init is not None and \
                                not ctx.fn.assigns.get(dd.id) and body.start_byte <= dd.node.start_byte < body.end_byte \
                                and not dd.tuple_index:
                            subst = dd          # R-UNIT-3b (F4): single-assignment body local, substituted
                        elif dd is not None and dd.kind == "loop_var" and loop.type == "for_expression" and \
                                field(loop, "pattern") is not None and \
                                field(loop, "pattern").start_byte <= dd.node.start_byte < field(loop, "pattern").end_byte \
                                and _range_header(field(loop, "value")) is None:
                            subst = "element"   # R-UNIT-3a (F4): the for-each element variable is a loop variable
                    if subst == "element":
                        nf = {"terms": [{"ivar": text(ixn), "coef": 1}], "const": 0, "x_element_var": True,
                              "k": "variable"}
                    elif subst is not None:
                        nf = self.index_nf(subst.init, ivnames, midpoints, ctx, source_txt=text(unparen(cs[0])))
                        nf["x_substituted"] = text(ixn)
                        nf["k"] = "variable"
                    else:
                        nf = self.index_nf(cs[1], ivnames, midpoints, ctx, source_txt=text(unparen(cs[0])))
                    if not nf.get("terms") and "midpoint" not in nf and "indirect" not in nf:
                        nf["k"] = self.index_kind(cs[1], ctx)[0]  # IR 2 §16.3: accesses not tied to an ivar
                mode = _access_mode(x)
                acc = {"value": self.vid(site, cs[0], ctx), "index": nf, "mode": mode, "syntax": "subscript",
                       "anchor": self.a(self._bracket(x), "["), "lvl": "P1"}
                if idx is not None and idx.type == "range_expression":
                    acc["x_slice"] = True
                if _ref_kept(x):
                    acc["element_ref"] = "kept"
                accesses.append(acc)
                self.consumed.add(x.id)
                # nested subscript `m[i][j]`: the inner `m[i]` is consumed too
                inner = unparen(cs[0])
                if inner is not None and inner.type == "index_expression":
                    pass
            elif t == "call_expression" and x.id not in self.consumed:
                f, _ = self._method_parts(x)
                if f is None or f.type != "field_expression":
                    if region is body and _is_statement_call(x):
                        nm = text(f) if f is not None else ""
                        eff = {"kind": "call", "callee": nm, "lvl": "P1",
                               "args_from_elements": _reads(self, field(x, "arguments"), ivnames, taint,
                                                            counter_names, site, ctx, None)["elements"] > 0}
                        if _conditional(x, body):
                            eff["conditional"] = True
                        if self.want("P2") and nm in self.fn_names:
                            eff["origin"] = "repo"
                            eff["lvl"] = "P2"
                        effects.append(eff)
                    continue
                name = text(field(f, "field"))
                recv = unparen(field(f, "value"))
                if not self._is_chain_top(x):
                    continue
                single = recv is not None and recv.type in ("identifier", "field_expression", "self", "index_expression")
                if region is not body and name in ("len", "is_empty"):
                    continue        # size query in the loop condition: part of the bound (induction)
                if single and name in SOURCE_CALLS:
                    args = named_children(field(x, "arguments"))
                    c = {"value": self.vid(site, recv, ctx), "name": name, "spelled": text(f), "position": None,
                         "anchor": self.a(field(f, "field")), "lvl": "P1"}
                    if region is body and _conditional(x, body):
                        c["conditional"] = True
                    if name in ("insert", "remove", "swap_remove", "swap", "split_off", "truncate") and args:
                        c["position"] = self.index_nf(args[0], ivnames, midpoints, ctx,
                                                      source_txt=text(recv))
                    if args:
                        info = _reads(self, field(x, "arguments"), ivnames, taint, counter_names, site, ctx, None)
                        c["args_from_elements"] = info["elements"] > 0
                        if any(a.type == "reference_expression" and _single_element(a, ivnames, taint) for a in args):
                            c["element_ref"] = "kept"
                        elif self.oracle is not None and name in ("push", "insert", "push_back", "push_front"):
                            for a in args:
                                ua = unparen(a)
                                if ua is not None and ua.type == "identifier" and text(ua) in taint:
                                    tt = self.oracle.expr_type(self.path, ua)
                                    if tt and tt.startswith("&"):
                                        c["element_ref"] = {"value": "kept", "lvl": self.olvl}
                    if name in ("swap",) and len(args) == 2:
                        c["args"] = [{"kind": "index", "index": self.index_nf(a, ivnames, midpoints, ctx,
                                                                              source_txt=text(recv)), "lvl": "P1"}
                                     for a in args]
                    # result assigned to an induction variable
                    par = x.parent
                    if par is not None and par.type == "assignment_expression":
                        left = unparen(field(par, "left"))
                        if left is not None and text(left) in own_ivars:
                            c["result_to_ivar"] = text(left)
                    calls.append(c)
                    self.consumed.add(x.id)
                elif region is body and _is_statement_call(x) and not (name in self_table_names(self)):
                    eff = {"kind": "call", "callee": text(f), "lvl": "P1",
                           "args_from_elements": _reads(self, x, ivnames, taint, counter_names, site, ctx,
                                                        None)["elements"] > 0}
                    if _conditional(x, body):
                        eff["conditional"] = True
                    effects.append(eff)
            elif t == "macro_invocation" and region is body and x.parent is not None and \
                    x.parent.type == "expression_statement":
                nm = macro_name(x)
                reg = self.macro_args.regions.get(x.start_byte)
                afe = False
                if reg:
                    afe = any(_reads(self, e, ivnames, taint, counter_names, site, ctx, None)["elements"] for e in reg[1])
                eff = {"kind": "call", "callee": nm + "!", "lvl": "P1", "args_from_elements": afe}
                if nm in ("println", "print", "eprintln", "eprint", "write", "writeln", "assert", "assert_eq",
                          "debug_assert", "panic"):
                    eff["origin"] = "std"
                    eff["lvl"] = "P2" if self.want("P2") else "P1"
                    if not self.want("P2"):
                        eff.pop("origin")
                if _conditional(x, body):
                    eff["conditional"] = True
                effects.append(eff)
            elif t in ("break_expression", "return_expression", "try_expression"):
                if t == "break_expression" and not _break_targets(x, loop):
                    continue
                kind = {"break_expression": "break", "return_expression": "return", "try_expression": "try"}[t]
                ex = {"kind": kind, "lvl": "P1"}
                conds = _guard_conditions(x, body)
                if conds:
                    dep = set()
                    for c in conds:
                        info = _reads(self, c, ivnames, taint, counter_names, site, ctx, None)
                        if info["elements"]:
                            dep.add("element")
                        if info["ivar_num"]:
                            dep.add("ivar")
                        if info["other_var"] or (not info["elements"] and not info["ivar_num"]):
                            dep.add("other")
                    ex["depends"] = sorted(dep)
                    ex["conditional"] = True
                else:
                    ex["conditional"] = t == "try_expression"
                    ex["depends"] = ["element"] if t == "try_expression" and _reads(
                        self, x, ivnames, taint, counter_names, site, ctx, None)["elements"] else []
                if t == "return_expression":
                    v = named_children(x)
                    if not v:
                        ex["returns"] = "none"
                    else:
                        e = unparen(v[0])
                        if _single_element(e, ivnames, taint):
                            ex["returns"] = "element"
                        elif e is not None and e.type == "identifier" and text(e) in own_ivars:
                            ex["returns"] = "position"
                        elif e is not None and (e.type.endswith("_literal") or e.type == "boolean_literal"):
                            ex["returns"] = "const"
                        else:
                            ex["returns"] = "other"
                exits.append(ex)
            elif t in ("compound_assignment_expr", "assignment_expression") and region is body:
                left = unparen(field(x, "left"))
                right = unparen(field(x, "right"))
                if left is None:
                    continue
                if left.type == "identifier" and text(left) in all_ivars:
                    continue
                if left.type == "unary_expression" and text(left).startswith("*") or (
                        left.type == "field_expression" and _root_ident(left) in taint and
                        _root_ident(left) not in self._local_names_in(body)):
                    # write through the for-each element binding
                    if lp.get("iterates") is not None:
                        accesses.append({"value": _iterated_vid(lp), "index": {"var": True},
                                         "mode": "write" if t == "assignment_expression" else "readwrite",
                                         "syntax": "element", "lvl": "P1"})
                    continue
                if left.type != "identifier":
                    continue
                var = text(left)
                d = resolve(ctx.fn.decls, var, left.start_byte)
                if d is not None and d.start >= body.start_byte and d.end <= body.end_byte:
                    # a temporary declared inside the body
                    if _reads(self, right, ivnames, taint, counter_names, site, ctx, None)["elements"]:
                        taint.add(var)
                    continue
                eff = self._effect(x, var, d, right, ivnames, own_ivars, taint, counter_names, site, ctx)
                if _conditional(x, body):
                    eff["conditional"] = True
                effects.append(eff)
    # subscripts inside nested loops whose induction variables belong to this loop (`m[i]` of `m[i][j]`,
    # `a[i]` in the inner loop of a pair loop): accesses of this loop (ir.md 7.2, R-UNIT-3)
    for nl in _direct_loops(body):
        stack = [nl]
        while stack:
            x = stack.pop()
            if x.type in ("closure_expression", "function_item"):
                continue
            if x.type == "index_expression" and x.id not in self.consumed:
                cs = named_children(x)
                if len(cs) == 2:
                    involved = {text(y) for y in walk(cs[1]) if y.type == "identifier" and text(y) in ivnames}
                    if involved and getattr(_owner_loop(self, x, loop, involved), 'id', None) == loop.id:
                        acc = {"value": self.vid(site, cs[0], ctx),
                               "index": self.index_nf(cs[1], ivnames, midpoints, ctx, source_txt=text(unparen(cs[0]))),
                               "mode": _access_mode(x), "syntax": "subscript", "anchor": self.a(self._bracket(x), "["),
                               "lvl": "P1", "x_in_nested_loop": True}
                        accesses.append(acc)
                        self.consumed.add(x.id)
            stack.extend(x.children)
    effects = let_effects + effects
    for c in calls:
        if c.get("anchor") is not None:
            pass
    lp["accesses"] = accesses
    if calls or "calls" in lp:
        lp["calls"] = lp.get("calls", []) + calls
    if exits:
        lp["exits"] = exits
    lp["effects"] = effects
    lp["_body"] = body


def self_table_names(self):
    from .walker import TABLE_NAMES
    return TABLE_NAMES


def _local_names_in(self, body):
    names = set()
    for x in walk(body):
        if x.type == "let_declaration":
            names.update(text(i[0]) for i in pattern_idents(field(x, "pattern")))
    return names


def _iterated_vid(lp):
    it = lp.get("iterates")
    if isinstance(it, str) and it.startswith("stage:"):
        st = lp["header"]["stages"]
        r = st[0].get("receiver")
        return r if isinstance(r, str) and not r.startswith("stage:") else it
    return it


def _root_ident(n):
    while n is not None and n.type in ("field_expression", "index_expression", "unary_expression"):
        if n.type == "field_expression":
            n = unparen(field(n, "value"))
        else:
            cs = named_children(n)
            n = unparen(cs[0]) if cs else None
    return text(n) if n is not None and n.type == "identifier" else None


def _effect(self, x, var, d, right, ivnames, own_ivars, taint, counter_names, site, ctx):
    t = x.type
    info = _reads(self, right, ivnames, taint, counter_names, site, ctx, None)

    def rhs_class(e, inf):
        if _single_element(e, ivnames, taint):
            return "element"
        if inf["ivar_num"]:
            return "index"
        if inf["elements"]:
            return "elements"
        if inf["literal_only"]:
            return "const"
        return "other"

    eff = {"lvl": "P1"}
    if t == "compound_assignment_expr":
        op = text(x.child_by_field_name("operator"))[:-1]
        eff.update({"kind": "update", "var": var, "op": op, "rhs": rhs_class(right, info)})
    else:
        mentions_self = right is not None and any(y.type == "identifier" and text(y) == var for y in walk(right))
        if mentions_self:
            op, rest = "other", right
            r = unparen(right)
            if r is not None and r.type == "binary_expression":
                bop = text(r.child_by_field_name("operator"))
                l, rr = unparen(field(r, "left")), unparen(field(r, "right"))
                if l is not None and l.type == "identifier" and text(l) == var and bop in ("+", "*", "&", "|", "^",
                                                                                            "&&", "||", "-"):
                    op, rest = bop, rr
                elif rr is not None and rr.type == "identifier" and text(rr) == var and bop in ("+", "*", "&", "|",
                                                                                                 "^", "&&", "||"):
                    op, rest = bop, l
            elif r is not None and r.type == "call_expression":
                f, _ = self._method_parts(r)
                args = named_children(field(r, "arguments"))
                if f is not None and f.type == "field_expression" and text(field(f, "field")) in ("max", "min") and \
                        text(unparen(field(f, "value"))) == var and len(args) == 1:
                    op, rest = text(field(f, "field")), args[0]
                elif f is not None and text(f).split("::")[-1] in ("max", "min") and len(args) == 2:
                    if text(unparen(args[0])) == var:
                        op, rest = text(f).split("::")[-1], args[1]
                    elif text(unparen(args[1])) == var:
                        op, rest = text(f).split("::")[-1], args[0]
            rinfo = _reads(self, rest, ivnames, taint, counter_names, site, ctx, None)
            eff.update({"kind": "update", "var": var, "op": op,
                        "rhs": rhs_class(rest, rinfo) if op != "other" else rhs_class(right, info)})
            if op == "other":
                eff["rhs"] = "elements" if info["elements"] else ("index" if info["ivar_num"] else "other")
        else:
            r = unparen(right)
            if _single_element(r, ivnames, taint):
                rhs = "element"
            elif r is not None and r.type == "identifier" and text(r) in own_ivars:
                rhs = "position"
            elif info["literal_only"]:
                rhs = "const"
            else:
                rhs = "other"
            eff.update({"kind": "assign", "var": var, "rhs": rhs})
    if self.is_meta(left_node_of(x), ctx):
        eff["var"] = "$" + var[1:]
    vt = self._var_type(d, ctx)
    if vt:
        eff["var_type"] = {"value": vt[0], "lvl": vt[1]}
    return eff


def _var_type(self, d, ctx):
    """Spelled or resolved accumulator type with the level it needed."""
    if d is None:
        return None
    best = None
    if self.want("P2"):
        if d.type_node is not None and not d.tuple_index:
            best = (rtypes.clean(text(d.type_node)), "P2")
        elif d.init is not None:
            ie = unparen(d.init)
            if d.tuple_index and ie is not None and ie.type == "tuple_expression":
                cs = named_children(ie)
                ie = cs[d.tuple_index[0]] if d.tuple_index[0] < len(cs) else None
            if ie is not None and ie.type in ("integer_literal", "float_literal", "boolean_literal"):
                lt = rtypes.literal_type(text(ie))
                if lt:
                    best = (lt, "P2")
            elif ie is not None and ie.type == "type_cast_expression":
                best = (text(field(ie, "type")), "P2")
    if self.oracle is not None:
        t = self.oracle.local_type(self.path, d.node)
        if t and "{type error}" not in t:
            best = (rtypes.strip_refs(t), self.olvl)
    return best


def _body_nodes(region):
    """Nodes of a loop body or condition outside nested loops and closures (macro arguments included)."""
    stack = list(reversed(region.children)) if region.type == "block" else [region]
    self_macro = getattr(_body_nodes, "macro_args", None)
    while stack:
        x = stack.pop()
        if x.type in LOOP_TYPES or x.type in ("closure_expression", "function_item"):
            continue
        yield x
        if x.type == "macro_invocation" and self_macro is not None:
            reg = self_macro.regions.get(x.start_byte)
            if reg:
                stack.extend(reversed(reg[1]))
            continue
        stack.extend(reversed(x.children))


def _owner_loop(self, x, top, involved):
    """Innermost loop between subscript x and loop `top` (inclusive) that owns one of `involved`;
    when none owns them (a cursor of a sibling nested loop, `a[j] = key` after the inner loop),
    the innermost loop that contains x."""
    p = x.parent
    innermost = None
    while p is not None:
        if p.type in LOOP_TYPES:
            body = field(p, "body")
            inside = body is not None and body.start_byte <= x.start_byte < body.end_byte or \
                (field(p, "condition") is not None and field(p, "condition").start_byte <= x.start_byte <
                 field(p, "condition").end_byte)
            if inside and innermost is None:
                innermost = p
            own = self._own_ivars.get(p.id, set())
            if own & involved:
                return p
            if p.id == top.id:
                return innermost
        if p.type in ("closure_expression", "function_item"):
            return innermost
        p = p.parent
    return innermost


def _access_mode(x):
    n, p = x, x.parent
    while p is not None and p.type in ("parenthesized_expression",):
        n, p = p, p.parent
    if p is not None and p.type == "assignment_expression" and field(p, "left") is not None and \
            field(p, "left").id == n.id:
        return "write"
    if p is not None and p.type == "compound_assignment_expr" and field(p, "left") is not None and \
            field(p, "left").id == n.id:
        return "readwrite"
    if p is not None and p.type == "reference_expression" and b"mut" in p.text[:5]:
        return "readwrite"
    if p is not None and p.type == "field_expression":
        q = p.parent
        if q is not None and q.type in ("assignment_expression", "compound_assignment_expr") and \
                field(q, "left") is not None and field(q, "left").id == p.id:
            return "write" if q.type == "assignment_expression" else "readwrite"
    return "read"


def _ref_kept(x):
    p = x.parent
    if p is None or p.type != "reference_expression":
        return False
    q = p.parent
    if q is not None and q.type == "arguments":
        call = q.parent
        f = field(call, "function") if call is not None else None
        if f is not None and f.type == "field_expression" and text(field(f, "field")) in ("push", "insert", "push_back",
                                                                                         "push_front", "extend"):
            return True
    if q is not None and q.type == "return_expression":
        return True
    return False


def _is_statement_call(x):
    p = x.parent
    while p is not None and p.type in ("try_expression", "await_expression"):
        p = p.parent
    return p is not None and p.type == "expression_statement"


def _break_targets(x, loop):
    """Does this break leave `loop` (unlabelled break of the innermost loop, or a label of it)?"""
    lab = None
    for c in x.children:
        if c.type in ("label", "loop_label"):
            lab = text(c)
    p = x.parent
    while p is not None:
        if p.type in ("closure_expression", "function_item"):
            return False
        if p.type in LOOP_TYPES:
            if lab is None:
                return p.id == loop.id
            plab = None
            for c in p.children:
                if c.type in ("label", "loop_label"):
                    plab = text(c)
            if plab == lab:
                return p.id == loop.id
        p = p.parent
    return False


def _guard_conditions(x, body):
    out = []
    p, prev = x.parent, x
    while p is not None and p.id != body.id:
        if p.type == "if_expression":
            c = field(p, "condition")
            if c is not None and c.id != prev.id:
                out.append(c)
        elif p.type == "match_arm":
            mp = p.parent.parent if p.parent is not None else None
            if mp is not None and mp.type == "match_expression":
                v = field(mp, "value")
                if v is not None:
                    out.append(v)
        elif p.type == "binary_expression" and text(p.child_by_field_name("operator")) in ("&&", "||"):
            out.append(field(p, "left"))
        prev, p = p, p.parent
    return out


def _recursion(self, fn, ctx):
    """Structural recursion (R-REC): the function calls itself with an argument derived from a
    parameter (`&s[1..]`, halves from `split_at`)."""
    body = fn.body
    params = [d for d in fn.params if d.name != "self"]
    if not params:
        return
    calls = []
    for x in walk(body):
        if x.type != "call_expression":
            continue
        f = field(x, "function")
        if f is None:
            continue
        nm = None
        if f.type == "identifier":
            nm = text(f)
        elif f.type == "scoped_identifier" and text(field(f, "path")) in ("Self", "self"):
            nm = text(field(f, "name"))
        elif f.type == "field_expression" and unparen(field(f, "value")) is not None and \
                unparen(field(f, "value")).type == "self":
            nm = text(field(f, "field"))
        if nm != fn.name:
            continue
        calls.append(x)
    if not calls:
        return
    found = []
    param = None
    for c in calls:
        for a in named_children(field(c, "arguments")):
            der = self._derivation(a, params, ctx)
            if der is not None:
                d, deriv = der
                if param is None or param is d:
                    param = d
                    found.append((c, deriv))
                break
    if not found:
        return
    first = min(calls, key=lambda c: c.start_byte)
    f = field(first, "function")
    name_node = f if f.type == "identifier" else (field(f, "name") if f.type == "scoped_identifier" else field(f, "field"))
    site = self.new_site("recursion", name_node, ctx)
    pv = self.vid(site, param.node, ctx)
    # the param value node: give the binding of the parameter
    v = site["values"][-1] if site["values"] else None
    if v is not None and "binding" not in v:
        v["binding"] = {"name": param.name, "id": param.id, "decl": "param", "lvl": "P1"}
        tys = self._decl_types(param, ctx)
        if tys:
            v["types"] = tys
    rec = {"param": pv, "lvl": "P1", "calls": []}
    for c, deriv in sorted(found, key=lambda t: t[0].start_byte):
        fnode = field(c, "function")
        nn = fnode if fnode.type == "identifier" else (field(fnode, "name") if fnode.type == "scoped_identifier"
                                                      else field(fnode, "field"))
        rec["calls"].append({"anchor": self.a(nn), "derivation": deriv, "copies": False})
    # base case
    base = None
    for x in walk(body):
        if x.type == "if_expression":
            cs = re.sub(r"\s+", "", text(field(x, "condition")))
            p = param.name
            if cs in ("%s.is_empty()" % p, "%s.len()==0" % p, "0==%s.len()" % p):
                base = "empty"
            elif cs in ("%s.len()==1" % p, "%s.len()<=1" % p, "%s.len()<2" % p):
                base = "size_le_1"
            if base:
                break
        if x.type == "match_expression":
            v = re.sub(r"\s+", "", text(field(x, "value")))
            if v in (param.name, "%s.split_first()" % param.name):
                base = "empty" if "[]" in text(x) or "None" in text(x) else None
                if base:
                    break
    rec["base_case"] = base or "other"
    # combine: the expression around the recursive calls
    top = found[0][0]
    p = top.parent
    while p is not None and p.type in ("parenthesized_expression",):
        p = p.parent
    comb = {"kind": "other"}
    if p is not None and p.type == "binary_expression":
        comb = {"kind": "binop", "op": text(p.child_by_field_name("operator"))}
    elif p is not None and p.type == "field_expression":
        q = p.parent
        if q is not None and q.type == "call_expression" and text(field(p, "field")) in ("max", "min"):
            comb = {"kind": "binop", "op": text(field(p, "field"))}
    elif p is not None and p.type == "arguments":
        call = p.parent
        fnn = field(call, "function") if call is not None else None
        if fnn is not None and text(fnn).split("::")[-1] in ("max", "min"):
            comb = {"kind": "binop", "op": text(fnn).split("::")[-1]}
    rec["combine"] = {"shape": comb, "lvl": "P1"}
    site["recursion"] = rec
    r = self._result(site, top, ctx)
    # the value of the recursion is the function's result when the combining expression is returned
    site["result"] = {"use": "returned", "lvl": "P1"} if self._expr_returned(top, ctx) else r
    site["_node"] = top
    self.facts.append(site)
    self.fact_by_id[site["id"]] = site


def _expr_returned(self, n, ctx):
    p = n
    while p is not None and p.type not in ("block", "return_expression", "function_item"):
        p = p.parent
    if p is None:
        return False
    if p.type == "return_expression":
        return True
    q = n
    while q.parent is not None and q.parent.id != p.id:
        q = q.parent
    return self._is_tail(q, p) and self._returns_from_fn(p, ctx)


def _derivation(self, a, params, ctx):
    """Derivation of a recursive-call argument from a parameter, or None."""
    u = unparen(a)
    while u is not None and u.type == "reference_expression":
        u = unparen(named_children(u)[-1])
    if u is None:
        return None
    if u.type == "index_expression":
        cs = named_children(u)
        if len(cs) == 2 and unparen(cs[1]) is not None and unparen(cs[1]).type == "range_expression":
            base = unparen(cs[0])
            d = next((p for p in params if base is not None and base.type == "identifier" and text(base) == p.name), None)
            if d is None:
                return None
            rng = unparen(cs[1])
            spec_lo = spec_hi = None
            dots = None
            for c in rng.children:
                if c.type in ("..", "..="):
                    dots = c
            for c in rng.children:
                if not c.is_named:
                    continue
                if dots is not None and c.end_byte <= dots.start_byte:
                    spec_lo = c
                elif dots is not None and c.start_byte >= dots.end_byte:
                    spec_hi = c
            if spec_lo is not None and spec_hi is None:
                if spec_lo.type == "integer_literal":
                    return d, {"kind": "drop_front", "k": int(re.sub(r"[^0-9]", "", text(spec_lo)) or 0)}
                if _is_half(spec_lo, d.name, self):
                    return d, {"kind": "split_second", "at": "midpoint"}
                return d, {"kind": "split_second", "at": "var"}
            if spec_hi is not None and spec_lo is None:
                lin = self.linear(spec_hi, set(), {})
                if lin is not None and lin[2] == "end" and not lin[0]:
                    return d, {"kind": "drop_back", "k": -lin[1]}
                if _is_half(spec_hi, d.name, self):
                    return d, {"kind": "split_first", "at": "midpoint"}
                return d, {"kind": "split_first", "at": "var"}
            return d, {"kind": "other"}
        return None
    if u.type == "identifier":
        # a local from `let (l, r) = s.split_at(mid)` or `let (h, t) = s.split_first()`
        dd = resolve(ctx.fn.decls, text(u), u.start_byte)
        if dd is None or dd.init is None or dd.kind != "local":
            return None
        init = unparen(dd.init)
        if init is None or init.type != "call_expression":
            return None
        f, _ = self._method_parts(init)
        if f is None or f.type != "field_expression":
            return None
        m = text(field(f, "field"))
        base = unparen(field(f, "value"))
        d = next((p for p in params if base is not None and base.type == "identifier" and text(base) == p.name), None)
        if d is None:
            return None
        idx = dd.tuple_index[0] if dd.tuple_index else None
        if m == "split_at":
            args = named_children(field(init, "arguments"))
            at = "midpoint" if args and _is_half(args[0], d.name, self) else "var"
            return d, {"kind": "split_first" if idx == 0 else "split_second", "at": at}
        if m == "split_first" and idx == 1:
            return d, {"kind": "drop_front", "k": 1}
        if m == "split_last" and idx == 1:
            return d, {"kind": "drop_back", "k": 1}
        return None
    return None


def _is_half(e, pname, self):
    s = re.sub(r"\s+", "", text(e))
    if s in ("%s.len()/2" % pname, "%s.len()>>1" % pname):
        return True
    if unparen(e) is not None and unparen(e).type == "identifier":
        return True if False else False
    return False


def _header_is_chain(self, u):
    if u.type == "index_expression":
        cs = named_children(u)
        return len(cs) == 2 and unparen(cs[1]) is not None and unparen(cs[1]).type == "range_expression"
    if u.type == "call_expression":
        f, _ = self._method_parts(u)
        if f is not None and f.type == "field_expression":
            return True
        if f is not None and f.type in ("scoped_identifier", "identifier"):
            last = text(field(f, "name")) if f.type == "scoped_identifier" else text(f)
            from .walker import FREE_SEQ_FNS
            return last in FREE_SEQ_FNS
    return False


def left_node_of(x):
    return unparen(field(x, "left"))
