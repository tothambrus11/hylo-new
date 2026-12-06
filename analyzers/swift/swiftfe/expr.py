"""A small expression model built from the tree-sitter-swift concrete syntax tree.

Why: tree-sitter-swift 0.7.4 attaches a call suffix to a whole binary expression when the
suffix follows its right operand (``s.first! + f(x)`` parses as ``(s.first! + f)(x)``,
``a * x[i]`` as ``(a * x)[i]``).  The builder re-associates such suffixes onto the right-most
operand, so that every later step sees the expression Swift actually means.  It also records
optional chaining (``o?.map``), force unwraps, labels, trailing closures and byte positions of
the tokens that anchors need.  Only the syntax tree of one file is used (level P1).
"""

BINARY_KINDS = {
    "additive_expression", "multiplicative_expression", "comparison_expression", "equality_expression",
    "conjunction_expression", "disjunction_expression", "nil_coalescing_expression", "bitwise_operation",
    "infix_expression", "range_expression", "check_expression", "as_expression",
}
LITERAL_KINDS = {
    "integer_literal": "int", "hex_literal": "int", "bin_literal": "int", "oct_literal": "int",
    "real_literal": "float", "boolean_literal": "bool", "nil_literal": "nil",
    "line_string_literal": "string", "multi_line_string_literal": "string", "raw_string_literal": "string",
    "regex_literal": "regex", "special_literal": "other",
}


class Expr:
    __slots__ = ("kind", "node", "start", "end", "tok", "tok_text", "name", "target", "args", "trailing", "op",
                 "lhs", "rhs", "elems", "optional", "lit", "params", "body", "cond", "label", "callee", "extra")

    def __init__(self, kind, node=None, **kw):
        self.kind = kind
        self.node = node
        self.start = node.start_byte if node is not None else kw.get("start", 0)
        self.end = node.end_byte if node is not None else kw.get("end", 0)
        self.tok = self.start
        self.tok_text = None
        self.name = None
        self.target = None
        self.args = []          # list of (label, Expr)
        self.trailing = []      # trailing closures (Expr closure)
        self.op = None
        self.lhs = self.rhs = None
        self.elems = []
        self.optional = False
        self.lit = None
        self.params = []
        self.body = None        # tree-sitter node of a closure body (statements)
        self.cond = None
        self.label = None
        self.callee = None
        self.extra = {}
        for k, v in kw.items():
            if k not in ("start", "end"):
                setattr(self, k, v)

    def __repr__(self):
        return f"<{self.kind} {self.name or self.op or ''}@{self.start}>"

    def walk(self):
        yield self
        for c in self.children():
            if c is not None:
                yield from c.walk()

    def children(self):
        out = []
        for x in (self.target, self.lhs, self.rhs, self.cond, self.callee):
            if x is not None:
                out.append(x)
        out += [e for _, e in self.args]
        out += self.trailing
        out += self.elems
        return out


class Builder:
    def __init__(self, src):
        self.src = src

    def text(self, n):
        return self.src[n.start_byte:n.end_byte].decode("utf-8", "replace")

    def build(self, n):
        if n is None:
            return None
        try:
            return self._build(n)
        except RecursionError:
            return Expr("other", n)

    # ------------------------------------------------------------------ helpers
    def _named(self, n):
        return [c for c in n.children if c.is_named and c.type not in ("comment", "multiline_comment")]

    def _op_token(self, n):
        """First anonymous child between lhs and rhs: the operator token."""
        for c in n.children:
            if not c.is_named:
                return c
        for c in n.children:
            if c.type in ("custom_operator", "bang", "as_operator"):
                return c
        return None

    def _reassoc(self, callee_node, make_outer):
        """``(lhs OP rhs) SUFFIX`` -> ``lhs OP (rhs SUFFIX)`` for mis-parsed call suffixes."""
        inner = self.build(callee_node)
        if inner is not None and inner.kind == "binary" and inner.rhs is not None:
            inner.rhs = self._reassoc_expr(inner.rhs, make_outer)
            inner.end = max(inner.end, inner.rhs.end)
            return inner
        if inner is not None and inner.kind in ("prefix", "try", "await") and inner.target is not None \
                and inner.op not in ("&",) and inner.kind != "prefix":
            inner.target = self._reassoc_expr(inner.target, make_outer)
            return inner
        return make_outer(inner)

    def _reassoc_prefix(self, callee_node, make_outer):
        """``(!a.f)(x)`` -> ``!(a.f(x))``: tree-sitter-swift 0.7.4 attaches a call or subscript suffix to
        a whole prefix expression (``!out.contains(n)``, ``-a.count(x)``); in Swift, postfix
        expressions bind tighter than prefix operators."""
        inner = self.build(callee_node)
        if inner is not None and inner.kind == "prefix" and inner.op not in ("&", ".") and inner.target is not None:
            inner.target = self._reassoc_expr(inner.target, make_outer)
            inner.end = max(inner.end, inner.target.end)
            return inner
        return make_outer(inner)

    def _reassoc_expr(self, e, make_outer):
        if e.kind == "binary" and e.rhs is not None:
            e.rhs = self._reassoc_expr(e.rhs, make_outer)
            e.end = max(e.end, e.rhs.end)
            return e
        return make_outer(e)

    def _args(self, value_arguments):
        out = []
        for va in value_arguments.children:
            if va.type != "value_argument":
                continue
            label = None
            val = None
            for i, c in enumerate(va.children):
                f = va.field_name_for_child(i)
                if f == "name" and c.type == "value_argument_label":
                    label = self.text(c)
                elif f == "value" or (c.is_named and c.type not in ("value_argument_label", "comment")):
                    if val is None:
                        val = c
            if val is not None:
                e = self.build(val)
                vt = self.text(val).strip()
                if e.kind == "other" and vt and all(ch in "+-*/%<>=!&|^~." for ch in vt):
                    e = Expr("opref", val, name=vt)
            else:
                # an operator passed as a function: `reduce(0, +)`
                t = self.text(va).strip()
                if label and t.startswith(label):
                    t = t[len(label):].lstrip(" :")
                e = Expr("opref", va, name=t)
            out.append((label, e))
        return out

    # ------------------------------------------------------------------ main
    def _build(self, n):
        t = n.type
        if t in ("simple_identifier", "self_expression", "super_expression"):
            return Expr("name", n, name=self.text(n))
        if t in LITERAL_KINDS:
            e = Expr("literal", n, lit=LITERAL_KINDS[t], name=self.text(n))
            if LITERAL_KINDS[t] == "string":
                # interpolated segments are expressions of their own (`"\(a.joined())"`)
                interp = [c for c in n.children if c.type == "interpolated_expression"]
                if interp:
                    e.extra["interp"] = interp
            return e
        if t == "navigation_expression":
            tgt = n.child_by_field_name("target")
            suf = n.child_by_field_name("suffix")
            optional = any((not c.is_named) and self.text(c) == "?" for c in n.children) or \
                (tgt is not None and self.text(tgt).endswith("?"))
            name_node = suf.child_by_field_name("suffix") if suf is not None else None
            tex = self.build(tgt) if tgt is not None else None
            if tex is not None and tex.kind == "postfix" and tex.op == "?":
                optional = True
                tex = tex.target
            pre = None
            if tex is not None and tex.kind == "prefix" and tex.op not in ("&", ".") and tex.target is not None \
                    and tgt is not None and tgt.type == "prefix_expression":
                pre, tex = tex, tex.target
            e = Expr("member", n, target=tex, optional=optional)
            if name_node is not None:
                e.name = self.text(name_node)
                e.tok = name_node.start_byte
            else:
                e.name = self.text(suf).lstrip(".") if suf is not None else "?"
                e.tok = suf.start_byte + 1 if suf is not None else n.start_byte
            if pre is not None:
                e.start = tex.start
                pre.target = e
                pre.end = e.end
                return pre
            return e
        if t in ("call_expression", "constructor_expression"):
            kids = self._named(n)
            if len(kids) < 2:
                return Expr("other", n)
            callee_node, suffix = kids[0], kids[-1]
            if suffix.type not in ("call_suffix", "constructor_suffix"):
                return Expr("other", n)
            return self._call(n, callee_node, suffix)
        if t in BINARY_KINDS:
            lhs = n.child_by_field_name("lhs") or n.child_by_field_name("start") or n.child_by_field_name("expr")
            rhs = n.child_by_field_name("rhs") or n.child_by_field_name("end") or n.child_by_field_name("type")
            opn = n.child_by_field_name("op") or self._op_token(n)
            if t == "range_expression":
                kids = self._named(n)
                lhs = n.child_by_field_name("start") or (kids[0] if kids else None)
                rhs = n.child_by_field_name("end") or (kids[-1] if len(kids) > 1 else None)
                op = self.text(opn) if opn is not None else "..<"
                e = Expr("range", n, lhs=self.build(lhs), rhs=self.build(rhs), op=op)
                e.tok = opn.start_byte if opn is not None else n.start_byte
                return e
            if lhs is None or rhs is None:
                kids = self._named(n)
                if len(kids) >= 2:
                    lhs, rhs = kids[0], kids[-1]
            op = self.text(opn).strip() if opn is not None else "?"
            e = Expr("binary", n, lhs=self.build(lhs), rhs=self.build(rhs), op=op)
            if opn is not None:
                e.tok = opn.start_byte
            if t in ("as_expression", "check_expression"):
                tn = n.child_by_field_name("name") or n.child_by_field_name("type")
                e = Expr("cast", n, target=self.build(n.child_by_field_name("expr") or lhs), op=op,
                         name=self.text(tn) if tn is not None else None)
                return e
            return rebalance(e)
        if t == "open_end_range_expression":
            s = n.child_by_field_name("start") or (self._named(n) or [None])[0]
            e = Expr("range", n, lhs=self.build(s), rhs=None, op="...")
            return e
        if t == "open_start_range_expression":
            en = n.child_by_field_name("end") or (self._named(n) or [None])[-1]
            op = "..<" if "..<" in self.text(n) else "..."
            return Expr("range", n, lhs=None, rhs=self.build(en), op=op)
        if t == "fully_open_range":
            return Expr("range", n, op="...")
        if t == "postfix_expression":
            tgt = n.child_by_field_name("target")
            opn = n.child_by_field_name("operation")
            op = self.text(opn) if opn is not None else self.text(n)[-1:]
            return Expr("postfix", n, target=self.build(tgt), op=op)
        if t == "prefix_expression":
            opn = n.child_by_field_name("operation")
            tgt = n.child_by_field_name("target")
            op = self.text(opn) if opn is not None else ""
            if tgt is None:
                kids = self._named(n)
                tgt = kids[-1] if kids else None
            if op == "." and tgt is not None:   # implicit member `.foo`
                return Expr("member", n, target=None, name=self.text(tgt), tok=tgt.start_byte)
            return Expr("prefix", n, target=self.build(tgt), op=op)
        if t in ("try_expression", "await_expression", "unsafe_expression", "consume_expression"):
            kids = [c for c in self._named(n) if c.type not in ("try_operator",)]
            inner = n.child_by_field_name("expr") or (kids[-1] if kids else None)
            return Expr("try" if t == "try_expression" else "await", n, target=self.build(inner))
        if t == "tuple_expression":
            vals = [c for i, c in enumerate(n.children) if n.field_name_for_child(i) == "value"]
            if len(vals) == 1 and not any(n.field_name_for_child(i) == "name" for i in range(len(n.children))):
                inner = self.build(vals[0])
                e = Expr("paren", n, target=inner)
                return e
            return Expr("tuple", n, elems=[self.build(v) for v in vals])
        if t == "array_literal":
            return Expr("array", n, elems=[self.build(c) for i, c in enumerate(n.children)
                                           if n.field_name_for_child(i) == "element"])
        if t == "dictionary_literal":
            return Expr("dict", n, elems=[self.build(c) for c in self._named(n)])
        if t == "lambda_literal":
            return self._closure(n)
        if t == "ternary_expression":
            c = n.child_by_field_name("condition")
            a = n.child_by_field_name("if_true")
            b = n.child_by_field_name("if_false")
            e = Expr("ternary", n, cond=self.build(c), lhs=self.build(a), rhs=self.build(b))
            return e
        if t == "directly_assignable_expression":
            kids = self._named(n)
            if len(kids) == 1:
                return self.build(kids[0])
            if len(kids) >= 2 and kids[-1].type == "navigation_suffix":
                tex = self.build(kids[0])
                nn = kids[-1].child_by_field_name("suffix")
                e = Expr("member", n, target=tex, name=self.text(nn) if nn else "?")
                e.tok = nn.start_byte if nn else n.start_byte
                return e
            return Expr("other", n)
        if t == "key_path_expression":
            return Expr("keypath", n, name=self.text(n))
        if t == "macro_invocation":
            return Expr("macro", n, name=self.text(n).split("(")[0])
        if t == "user_type" or t == "array_type" or t == "dictionary_type":
            return Expr("type", n, name=self.text(n))
        return Expr("other", n)

    def _call(self, n, callee_node, suffix):
        vargs = None
        lambdas = []
        bracket = False
        for c in suffix.children:
            if c.type == "value_arguments":
                vargs = c
                first = c.children[0] if c.children else None
                bracket = first is not None and self.text(first) == "["
            elif c.type == "lambda_literal":
                lambdas.append(c)
            elif c.type == "annotated_lambda":
                for cc in c.children:
                    if cc.type == "lambda_literal":
                        lambdas.append(cc)
        args = self._args(vargs) if vargs is not None else []
        trailing = [self._closure(l) for l in lambdas]
        tok = vargs.start_byte if vargs is not None else (lambdas[0].start_byte if lambdas else suffix.start_byte)

        def make_outer(inner):
            if bracket:
                e = Expr("subscript", None, start=inner.start if inner else n.start_byte, end=n.end_byte,
                         target=inner, args=args)
                e.node = n
                e.tok = tok
                return e
            e = Expr("call", None, start=inner.start if inner else n.start_byte, end=n.end_byte, callee=inner,
                     args=args, trailing=trailing)
            e.node = n
            e.tok = tok
            return e

        if callee_node.type in BINARY_KINDS and callee_node.type not in ("range_expression",):
            return self._reassoc(callee_node, make_outer)
        if callee_node.type == "prefix_expression":
            return self._reassoc_prefix(callee_node, make_outer)
        if callee_node.type in ("array_literal", "dictionary_literal") and not bracket:
            # `[Int](x)`, `[String: Any]()`: a type spelled with sugar, called as a constructor
            inner = Expr("type", callee_node, name=self.text(callee_node))
            return make_outer(inner)
        return make_outer(self.build(callee_node))

    def _closure(self, n):
        params = []
        body = None
        for c in n.children:
            if c.type == "lambda_function_type":
                for p in c.children:
                    if p.type == "lambda_function_type_parameters":
                        for q in p.children:
                            if q.type == "lambda_parameter":
                                nm = q.child_by_field_name("name")
                                params.append(self.text(nm) if nm is not None else self.text(q).split(":")[0].strip())
                    elif p.type == "lambda_parameter":
                        nm = p.child_by_field_name("name")
                        params.append(self.text(nm) if nm is not None else self.text(p).split(":")[0].strip())
                    elif p.type == "simple_identifier":
                        params.append(self.text(p))
            elif c.type == "statements":
                body = c
        e = Expr("closure", n, params=params, body=body)
        if not params:
            txt = self.text(n)
            import re
            sh = sorted({int(m) for m in re.findall(r"\$(\d+)", txt)})
            if sh:
                e.extra["shorthand"] = max(sh) + 1
        return e


PREC = {"<<": 160, ">>": 160, "*": 150, "/": 150, "%": 150, "&*": 150, "&": 150,
        "+": 140, "-": 140, "&+": 140, "&-": 140, "|": 140, "^": 140,
        "..<": 135, "...": 135, "??": 131,
        "<": 130, "<=": 130, ">": 130, ">=": 130, "==": 130, "!=": 130, "===": 130, "!==": 130, "~=": 130,
        "&&": 120, "||": 110}
RIGHT_ASSOC = {"??"}


def _flatten(e, out):
    if e is not None and e.kind == "binary" and e.op in PREC and e.lhs is not None and e.rhs is not None:
        _flatten(e.lhs, out)
        out.append(e)          # operator node (op, tok)
        _flatten(e.rhs, out)
    elif e is not None and e.kind == "range" and e.op in PREC and e.lhs is not None and e.rhs is not None:
        _flatten(e.lhs, out)
        out.append(e)
        _flatten(e.rhs, out)
    else:
        out.append(e)


def rebalance(e):
    """Re-parse a chain of binary operators with Swift's precedence groups (tree-sitter-swift 0.7.4
    parses `j > 0 && a[j - 1] > key` as `j > (0 && …)`)."""
    if e is None or e.op not in PREC:
        return e
    seq = []
    _flatten(e, seq)
    if len(seq) < 5:
        return e
    operands = seq[0::2]
    ops = seq[1::2]
    pos = [0]

    def parse(min_prec):
        lhs = operands[pos[0]]
        while pos[0] < len(ops):
            opn = ops[pos[0]]
            p = PREC.get(opn.op, 0)
            if p < min_prec:
                break
            pos[0] += 1
            nxt = p + (0 if opn.op in RIGHT_ASSOC else 1)
            rhs = parse(nxt)
            node = Expr(opn.kind, None, start=lhs.start if lhs is not None else opn.start,
                        end=rhs.end if rhs is not None else opn.end, lhs=lhs, rhs=rhs, op=opn.op)
            node.node = opn.node
            node.tok = opn.tok
            lhs = node
        return lhs
    try:
        out = parse(0)
    except (IndexError, RecursionError):
        return e
    if pos[0] != len(ops):
        return e
    return out


def strip(e):
    """Remove wrappers that do not change the value's identity for our purposes."""
    while e is not None and e.kind in ("paren", "try", "await") and e.target is not None:
        e = e.target
    return e
