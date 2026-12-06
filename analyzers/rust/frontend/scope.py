"""Functions, local declarations and lexical name binding inside one file (P1: the syntax tree
shows which `let`, parameter or pattern a name refers to; no type or path resolution)."""
from .ts import field, named_children, text, walk

FN_TYPES = {"function_item"}
SCOPE_ENDERS = {"block", "closure_expression", "for_expression", "match_arm", "if_expression", "while_expression"}


class Decl:
    __slots__ = ("name", "id", "kind", "node", "type_node", "init", "start", "end", "mutable", "pattern", "index",
                 "tuple_index")

    def __init__(self, name, kind, node, start, end, type_node=None, init=None, mutable=False, pattern=None,
                 tuple_index=None):
        self.name, self.kind, self.node, self.start, self.end = name, kind, node, start, end
        self.type_node, self.init, self.mutable, self.pattern = type_node, init, mutable, pattern
        self.tuple_index = tuple_index
        self.id = None
        self.index = 0


def pattern_idents(p, out=None, tuple_path=()):
    """(identifier node, mutable, tuple position path) for every binding in a pattern."""
    if out is None:
        out = []
    if p is None:
        return out
    t = p.type
    if t == "identifier":
        nm = text(p)
        if nm and (nm[0].islower() or nm[0] == "_") and nm != "_":
            out.append((p, False, tuple_path))
    elif t == "mut_pattern":
        cs = [c for c in named_children(p) if c.type != "mutable_specifier"]
        for c in cs:
            before = len(out)
            pattern_idents(c, out, tuple_path)
            for k in range(before, len(out)):
                out[k] = (out[k][0], True, out[k][2])
    elif t == "ref_pattern" or t == "reference_pattern":
        for c in named_children(p):
            if c.type != "mutable_specifier":
                pattern_idents(c, out, tuple_path)
    elif t == "tuple_pattern":
        for i, c in enumerate(named_children(p)):
            pattern_idents(c, out, tuple_path + (i,))
    elif t in ("tuple_struct_pattern",):
        cs = named_children(p)[1:]
        for i, c in enumerate(cs):
            pattern_idents(c, out, tuple_path + (i,))
    elif t in ("struct_pattern", "slice_pattern", "or_pattern", "captured_pattern", "field_pattern",
               "remaining_field_pattern"):
        for c in named_children(p):
            if c.type in ("type_identifier", "scoped_type_identifier", "field_identifier"):
                if c.type == "field_identifier" and t == "field_pattern" and len(named_children(p)) == 1:
                    out.append((c, False, tuple_path))
                continue
            pattern_idents(c, out, tuple_path)
    elif t == "shorthand_field_identifier":
        out.append((p, False, tuple_path))
    return out


class FnInfo:
    def __init__(self, node, fid, name, kind, qualified=None, impl=None, macro_name=None):
        self.node, self.fid, self.name, self.kind = node, fid, name, kind
        self.qualified = qualified or name
        self.impl = impl                    # impl_item node or None
        self.macro_name = macro_name
        self.generic_params = []            # [{name, constraint, kind}]
        self.generic_names = set()
        self.decls = []
        self.assigns = {}                   # decl id -> [assignment nodes]
        self.body = field(node, "body") if node is not None else None
        self.attrs = []
        self.params = []


def _block_end(n):
    p = n.parent
    while p is not None and p.type not in ("block", "source_file", "declaration_list"):
        p = p.parent
    return p.end_byte if p is not None else n.end_byte


def collect_decls(fn, root):
    """Declarations in a function body (and its parameters)."""
    decls = []
    params = field(fn.node, "parameters") if fn.node is not None and fn.node.type == "function_item" else None
    body_end = root.end_byte if root is not None else 0
    if params is not None:
        for prm in named_children(params):
            if prm.type == "self_parameter":
                d = Decl("self", "param", prm, prm.start_byte, body_end, type_node=None)
                decls.append(d)
                fn.params.append(d)
            elif prm.type == "parameter":
                pat = field(prm, "pattern")
                ty = field(prm, "type")
                for idn, mut, tp in pattern_idents(pat):
                    d = Decl(text(idn), "param", idn, prm.start_byte, body_end, type_node=ty, mutable=mut, pattern=pat,
                             tuple_index=tp)
                    decls.append(d)
                    fn.params.append(d)
    if root is None:
        return decls
    for n in walk(root):
        t = n.type
        if t == "let_declaration":
            pat = field(n, "pattern")
            ty = field(n, "type")
            val = field(n, "value")
            for idn, mut, tp in pattern_idents(pat):
                decls.append(Decl(text(idn), "local", idn, n.end_byte, _block_end(n), type_node=ty, init=val,
                                  mutable=mut, pattern=pat, tuple_index=tp))
        elif t == "for_expression":
            pat = field(n, "pattern")
            body = field(n, "body")
            for idn, mut, tp in pattern_idents(pat):
                decls.append(Decl(text(idn), "loop_var", idn, body.start_byte if body else n.start_byte, n.end_byte,
                                  init=field(n, "value"), mutable=mut, pattern=pat, tuple_index=tp))
        elif t == "closure_expression":
            ps = field(n, "parameters")
            body = field(n, "body")
            for prm in named_children(ps) if ps is not None else []:
                pat = field(prm, "pattern") if prm.type == "parameter" else prm
                ty = field(prm, "type") if prm.type == "parameter" else None
                for idn, mut, tp in pattern_idents(pat):
                    decls.append(Decl(text(idn), "closure_param", idn, ps.end_byte, n.end_byte, type_node=ty,
                                      mutable=mut, pattern=pat, tuple_index=tp))
        elif t == "let_condition":
            pat = field(n, "pattern")
            val = field(n, "value")
            # scope: the consequence of the enclosing if / body of while (approximated by the parent)
            par = n.parent
            while par is not None and par.type not in ("if_expression", "while_expression"):
                par = par.parent
            if par is None:
                continue
            target = field(par, "consequence") or field(par, "body")
            if target is None:
                continue
            some = pat is not None and pat.type == "tuple_struct_pattern" and named_children(pat) and \
                text(named_children(pat)[0]) in ("Some", "Ok") and len(named_children(pat)) == 2
            for idn, mut, tp in pattern_idents(pat):
                # `if let Some(i) = e`: i is the value inside e's result (no tuple position)
                decls.append(Decl(text(idn), "local", idn, target.start_byte, target.end_byte, init=val, mutable=mut,
                                  pattern=pat, tuple_index=(() if some and tp == (0,) else tp)))
        elif t == "match_arm":
            pat = field(n, "pattern")
            if pat is not None and pat.type == "match_pattern":
                inner = named_children(pat)
                pat = inner[0] if inner else None
            for idn, mut, tp in pattern_idents(pat):
                decls.append(Decl(text(idn), "local", idn, idn.end_byte, n.end_byte, mutable=mut, pattern=pat,
                                  tuple_index=tp))
    counts = {}
    for d in decls:
        k = counts.get(d.name, 0)
        counts[d.name] = k + 1
        d.index = k
        d.id = "%s#%s" % (fn.fid, d.name) + ("~%d" % k if k else "")
    return decls


def resolve(decls, name, pos):
    best = None
    for d in decls:
        if d.name == name and d.start <= pos < d.end:
            if best is None or d.start >= best.start:
                best = d
    return best


def collect_assigns(fn, root, decls):
    out = {}
    if root is None:
        return out
    for n in walk(root):
        if n.type in ("assignment_expression", "compound_assignment_expr"):
            left = field(n, "left")
            if left is not None and left.type == "identifier":
                d = resolve(decls, text(left), left.start_byte)
                if d is not None:
                    out.setdefault(d.id, []).append(n)
    return out
