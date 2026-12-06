"""tree-sitter helpers and the position-preserving re-parse of macro arguments.

tree-sitter-rust leaves the arguments of a macro invocation (`assert!(…)`, `vec![…]`) and
the transcribers of `macro_rules!` as token trees. To see expressions in them we re-parse
them in a buffer that has the same length and the same line breaks as the file, so every
node of the re-parsed tree has the byte position of the original token (schema §2.2,
R-ANCHOR-5: macro sites anchor at their spelling location). Everything outside the
re-parsed regions is blanked; a region that does not parse as expressions is dropped
(counted in `stats`).
"""
import tree_sitter as ts
import tree_sitter_rust as tsr

LANG = ts.Language(tsr.language())
_PARSER = ts.Parser(LANG)

VERSIONS = {"tree-sitter": getattr(ts, "__version__", "0.27.0"), "tree-sitter-rust": "0.24.2"}


def parse(src):
    return _PARSER.parse(src)


def text(n):
    return n.text.decode("utf-8", "replace") if n is not None else ""


def field(n, name):
    return n.child_by_field_name(name) if n is not None else None


def named_children(n):
    return [c for c in n.children if c.is_named] if n is not None else []


def unparen(n):
    while n is not None and n.type == "parenthesized_expression":
        cs = named_children(n)
        n = cs[0] if cs else None
    return n


def anchor(path, n, tok=None):
    """Anchor object (schema §2.1): 1-based line, 1-based byte column."""
    r, c = n.start_point
    return {"path": path, "line": r + 1, "col": c + 1, "token": tok if tok is not None else text(n)}


def walk(n):
    stack = [n]
    while stack:
        x = stack.pop()
        yield x
        stack.extend(reversed(x.children))


def has_error(n):
    return n.has_error or n.type == "ERROR"


# Macros whose token trees are not expressions (patterns, items, DSLs); not re-parsed.
def place_prefix(buf, tokens, limit):
    """Write the wrapper tokens (`fn`, `__rsf`, `(`, `)`, `{`) into the blank part of `buf` before byte
    `limit` without overwriting a line break (defect F-MACROLINE: the wrapper used to overwrite the
    first line break of files whose first line is shorter than the wrapper, which moved every re-parsed
    node one line up). Each token goes into the next run of blank, non-newline bytes long enough to hold
    it with a separating blank. Returns False when the tokens do not fit before `limit`."""
    i = 0
    for tok in tokens:
        while True:
            if i + len(tok) > limit:
                return False
            seg = buf[i:i + len(tok)]
            if 10 in seg:
                i += seg.index(10) + 1
                continue
            break
        buf[i:i + len(tok)] = tok
        i += len(tok) + 1
    return True


WRAP_F = [b"fn", b"__rsf", b"(", b")", b"{"]
WRAP_M = [b"fn", b"__rsm", b"(", b")", b"{"]


NOT_EXPR_MACROS = {"matches", "macro_rules", "quote", "quote_spanned", "html", "view", "rsx", "thread_local",
                   "lazy_static", "include", "include_str", "include_bytes", "concat", "stringify", "env",
                   "option_env", "cfg", "compile_error", "module_path", "file", "line", "column", "bitflags",
                   "cfg_if", "pin_mut", "select", "join", "try_join", "asm", "global_asm", "json"}


class MacroArgs:
    """Re-parse every macro invocation in `tree` whose token tree may hold expressions.

    `regions[start_byte_of_invocation] = (delimiter, [expression nodes])`.
    """

    def __init__(self, src, tree, depth=0, stats=None):
        self.regions = {}
        self.stats = stats if stats is not None else {}
        self.stats.setdefault("macro_regions", 0)
        self.stats.setdefault("macro_regions_failed", 0)
        self.trees = []
        invs = []
        for n in walk(tree.root_node):
            if n.type == "macro_invocation" and not _inside_macro_definition(n):
                invs.append(n)
        # outermost invocations only; nested ones are found in the re-parsed trees
        invs = [n for n in invs if not _has_ancestor(n, "macro_invocation", tree)]
        self._reparse(src, invs, depth)

    def _reparse(self, src, invs, depth):
        if not invs or depth > 4:
            return
        buf = bytearray(b" " * len(src))
        for i, b in enumerate(src):
            if b == 10:
                buf[i] = 10
        placed = []
        for n in invs:
            name = macro_name(n)
            tt = _token_tree(n)
            if tt is None or name.split("::")[-1] in NOT_EXPR_MACROS:
                continue
            s, e = tt.start_byte, tt.end_byte
            if s - n.start_byte < 2:
                continue
            delim = src[s:s + 1]
            buf[s:e] = src[s:e]
            buf[n.start_byte] = ord(";")
            if delim == b"(":
                buf[s - 1] = ord("m")
            placed.append((n, tt, delim))
        if not placed:
            return
        if not place_prefix(buf, WRAP_F, min(n.start_byte for n, _, _ in placed)):
            self.stats["macro_regions_failed"] += len(placed)
            return
        buf += b"\n;}\n"
        tree = parse(bytes(buf))
        self.trees.append(tree)
        root = tree.root_node
        for n, tt, delim in placed:
            self.stats["macro_regions"] += 1
            node = root.descendant_for_byte_range(tt.start_byte, tt.end_byte)
            # climb to the node that spans exactly the token tree (or the call `m(...)`)
            while node is not None and not (node.start_byte <= tt.start_byte and node.end_byte >= tt.end_byte):
                node = node.parent
            exprs = None
            if node is not None:
                if delim == b"(":
                    call = node
                    while call is not None and call.type != "call_expression":
                        call = call.parent
                    if call is not None and call.start_byte == tt.start_byte - 1:
                        args = field(call, "arguments")
                        if args is not None and not has_error(args):
                            exprs = named_children(args)
                elif delim == b"[":
                    arr = node
                    while arr is not None and arr.type != "array_expression":
                        arr = arr.parent
                    if arr is not None and arr.start_byte == tt.start_byte and not has_error(arr):
                        exprs = [arr]
                elif delim == b"{":
                    blk = node
                    while blk is not None and blk.type != "block":
                        blk = blk.parent
                    if blk is not None and blk.start_byte == tt.start_byte and not has_error(blk):
                        exprs = [blk]
            if exprs is None:
                self.stats["macro_regions_failed"] += 1
                continue
            exprs = [x for x in exprs if x.type not in ("line_comment", "block_comment")]
            self.regions[n.start_byte] = (delim.decode(), exprs, macro_name(n))
        # nested invocations inside the re-parsed regions
        nested = []
        for n, tt, delim in placed:
            if n.start_byte not in self.regions:
                continue
            for x in self.regions[n.start_byte][1]:
                for y in walk(x):
                    if y.type == "macro_invocation" and y is not x and not _has_ancestor_within(y, "macro_invocation", x):
                        nested.append(y)
        if nested:
            sub = MacroArgs.__new__(MacroArgs)
            sub.regions, sub.stats, sub.trees = {}, self.stats, []
            sub._reparse(bytes(buf), nested, depth + 1)
            self.regions.update(sub.regions)
            self.trees.extend(sub.trees)


def macro_name(n):
    m = field(n, "macro")
    return text(m) if m is not None else ""


def _token_tree(n):
    for c in n.children:
        if c.type == "token_tree":
            return c
    return None


def _has_ancestor(n, typ, tree=None):
    p = n.parent
    while p is not None:
        if p.type == typ:
            return True
        p = p.parent
    return False


def _has_ancestor_within(n, typ, top):
    p = n.parent
    while p is not None and p.id != top.id:
        if p.type == typ:
            return True
        p = p.parent
    return False


def _inside_macro_definition(n):
    p = n.parent
    while p is not None:
        if p.type == "macro_definition":
            return True
        p = p.parent
    return False


def macro_rule_bodies(src, tree, stats=None):
    """Re-parse the transcriber of every `macro_rules!` rule as a block.

    Metavariables `$x` become `_x` (same length), repetition markers `$(` / `)*` / `)+` / `),*`
    become spaces, so positions are preserved. Returns a list of
    (macro_name, rule_body_block_node, metavariable_names).
    """
    out = []
    defs = [n for n in walk(tree.root_node) if n.type == "macro_definition"]
    if not defs:
        return out
    stats = stats if stats is not None else {}
    for d in defs:
        name = text(field(d, "name"))
        for rule in [c for c in d.children if c.type == "macro_rule"]:
            right = field(rule, "right")
            if right is None:
                continue
            s, e = right.start_byte, right.end_byte
            body = bytearray(src[s:e])
            metas = set()
            i = 0
            while i < len(body):
                if body[i] == ord("$"):
                    if i + 1 < len(body) and body[i + 1] == ord("("):
                        body[i] = ord(" ")
                        body[i + 1] = ord(" ")
                        # find the matching ')' and blank the repetition operator after it
                        depth, j = 1, i + 2
                        while j < len(body) and depth:
                            if body[j] == ord("("):
                                depth += 1
                            elif body[j] == ord(")"):
                                depth -= 1
                            j += 1
                        if depth == 0:
                            body[j - 1] = ord(" ")
                            k = j
                            while k < len(body) and body[k] in b",;*+?" and k - j < 2:
                                body[k] = ord(" ")
                                k += 1
                    else:
                        j = i + 1
                        while j < len(body) and (chr(body[j]).isalnum() or body[j] == ord("_")):
                            j += 1
                        metas.add(body[i + 1:j].decode("utf-8", "replace"))
                        body[i] = ord("_")
                i += 1
            if not body or body[0] not in b"({[":
                continue
            buf = bytearray(b" " * len(src))
            for k, b in enumerate(src):
                if b == 10:
                    buf[k] = 10
            if not place_prefix(buf, WRAP_M, s):
                continue
            buf[s:e] = body
            buf[s] = ord("{")
            buf[e - 1] = ord("}")
            buf += b"\n}\n"
            t = parse(bytes(buf))
            blk = t.root_node.descendant_for_byte_range(s, e)
            while blk is not None and not (blk.type == "block" and blk.start_byte == s):
                blk = blk.parent
            stats["macro_bodies"] = stats.get("macro_bodies", 0) + 1
            if blk is None or has_error(blk):
                stats["macro_bodies_failed"] = stats.get("macro_bodies_failed", 0) + 1
                continue
            out.append((name, blk, metas, t))
    return out
