"""Concrete syntax trees of Julia files (tree-sitter-julia) and small helpers over them.

P1 uses tree-sitter for every language (analyzers/README.md); this module is the only place
that touches the parser, so that a fallback parser could be slotted in behind the same helpers.
"""
import tree_sitter_julia as _tsj
from tree_sitter import Language, Parser

LANGUAGE = Language(_tsj.language())
_PARSER = Parser(LANGUAGE)

GRAMMAR = {"tree-sitter": "0.27.0", "tree-sitter-julia": "0.23.1"}


class Source:
    """One parsed file: bytes, tree, and position helpers (1-based lines, 1-based byte columns)."""

    def __init__(self, path, data):
        self.path = path
        self.data = data
        self.tree = _PARSER.parse(data)
        self.root = self.tree.root_node

    def text(self, n):
        return self.data[n.start_byte:n.end_byte].decode("utf-8", "replace")

    def line(self, n):
        return n.start_point[0] + 1

    def col(self, n):
        # tree-sitter columns are byte offsets within the line (0-based)
        return n.start_point[1] + 1

    def anchor(self, n, token=None):
        return {"path": self.path, "line": self.line(n), "col": self.col(n), "token": token if token is not None else self.text(n)}

    def error_nodes(self):
        out = []
        stack = [self.root]
        while stack:
            n = stack.pop()
            if n.type == "ERROR" or n.is_missing:
                out.append(n)
                continue
            if n.has_error:
                stack.extend(n.children)
        return out


def named(n):
    return [c for c in n.children if c.is_named and c.type not in ("line_comment", "block_comment")]


def child_of_type(n, *types):
    for c in n.children:
        if c.type in types:
            return c
    return None


def children_of_type(n, *types):
    return [c for c in n.children if c.type in types]


def walk(n):
    stack = [n]
    while stack:
        x = stack.pop()
        yield x
        stack.extend(reversed(x.children))


def ancestors(n):
    p = n.parent
    while p is not None:
        yield p
        p = p.parent


def op_text(src, n):
    """Text of the operator child of a binary/compound/assignment node (or None)."""
    for c in n.children:
        if c.type == "operator" or (not c.is_named and c.type in ("=", ".=", "in", "∈", "|>", "->")):
            return src.text(c), c
    return None, None


def operator_child(n):
    for c in n.children:
        if c.type == "operator":
            return c
    return None


def strip_parens(n):
    while n is not None and n.type == "parenthesized_expression":
        nn = named(n)
        if len(nn) != 1:
            break
        n = nn[0]
    return n


def call_args(src, call):
    """(positional args, keyword args as (name, node), do-block node or None) of a call_expression
    or broadcast_call_expression."""
    al = child_of_type(call, "argument_list")
    pos, kw, do = [], [], child_of_type(call, "do_clause")
    if al is None:
        return pos, kw, do
    if child_of_type(al, "for_clause") is not None:
        # a bare generator argument `f(x for x in v)`: the generator is the argument
        pos_gen = True
    else:
        pos_gen = False
    after_semicolon = False
    for c in al.children:
        if c.type == ";":
            after_semicolon = True
            continue
        if not c.is_named or c.type in ("line_comment", "block_comment"):
            continue
        if c.type == "named_argument":
            nm = named(c)
            kw.append((src.text(nm[0]) if nm else "", nm[-1] if len(nm) > 1 else None))
        elif after_semicolon and c.type == "identifier":
            kw.append((src.text(c), c))
        elif not pos_gen:
            pos.append(c)
    return pos, kw, do


def callee_parts(src, call):
    """(name, spelled, qualifier, name_node) of the function position of a call."""
    f = call.children[0] if call.children else None
    if f is None:
        return None, None, None, None
    if f.type == "identifier":
        return src.text(f), src.text(f), None, f
    if f.type == "field_expression":
        nm = named(f)
        last = nm[-1] if nm else None
        if last is not None and last.type == "identifier":
            qual = src.text(f)[: last.start_byte - f.start_byte].rstrip(".")
            return src.text(last), src.text(f), qual, last
    if f.type == "operator":
        return src.text(f), src.text(f), None, f
    if f.type == "parametrized_type_expression":
        head = named(f)[0] if named(f) else None
        if head is not None:
            return src.text(head), src.text(f), None, head
    return None, src.text(f), None, f


def macro_name(src, mc):
    """'@view', 'Threads.@threads', '@.', ... for a macrocall_expression, and the '@' token node."""
    mi = child_of_type(mc, "macro_identifier")
    if mi is None:
        return None, None
    prefix = src.data[mc.start_byte:mi.start_byte].decode("utf-8", "replace")
    return (prefix + src.text(mi)).strip(), mi


def macro_args(mc):
    mal = child_of_type(mc, "macro_argument_list")
    if mal is None:
        # @foo(a, b) form
        al = child_of_type(mc, "argument_list")
        return named(al) if al is not None else []
    return named(mal)
