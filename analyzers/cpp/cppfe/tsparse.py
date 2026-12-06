"""tree-sitter setup and small node helpers."""
import tree_sitter as ts
import tree_sitter_cpp as tscpp

_LANG = ts.Language(tscpp.language())


def parser():
    return ts.Parser(_LANG)


def parse(src: bytes):
    return parser().parse(src)


def ts_versions():
    import importlib.metadata as md
    out = {}
    for p in ("tree-sitter", "tree-sitter-cpp"):
        try:
            out[p] = md.version(p)
        except Exception:
            out[p] = "unknown"
    return out


class Src:
    """Source bytes with node text helpers."""

    def __init__(self, data: bytes):
        self.data = data

    def text(self, n):
        if n is None:
            return ""
        return self.data[n.start_byte:n.end_byte].decode("utf-8", "replace")


def children(n):
    return [c for c in n.children if c.is_named]


def field(n, name):
    return n.child_by_field_name(name) if n is not None else None


def strip_parens(n):
    while n is not None and n.type in ("parenthesized_expression",) and n.named_child_count == 1:
        n = n.named_children[0]
    return n


def ancestors(n):
    p = n.parent
    while p is not None:
        yield p
        p = p.parent


def walk(n):
    stack = [n]
    while stack:
        x = stack.pop()
        yield x
        stack.extend(reversed(x.children))


def contains(outer, inner):
    return outer.start_byte <= inner.start_byte and inner.end_byte <= outer.end_byte
