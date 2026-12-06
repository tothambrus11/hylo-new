"""File-level facts for IR 2 (analyzers/common/ir.md §16.4, §16.5, §16.6 F7) and parse recovery.

- `scan_lexical(src)`: one lexical pass (no parser) giving the in-scope code lines (non-blank, not
  only comment; region frame §1.1), the comments that start within the first 20 lines
  (`head_comments`, R-CTX-GEN input), and the byte ranges of conditional-compilation branches
  (`#if` ... `#endif`, F7).  Swift block comments nest; string literals (single-line, multi-line
  `\"\"\"`, raw `#"..."#`) are skipped so that comment markers inside them do not count.
- `function_facts(...)`: one `function` fact per function-like definition (func, init, deinit,
  subscript, computed properties and their get/set/willSet/didSet/_modify/_read blocks, closures)
  with start/end positions, kind, parent and the outermost flag.  The ids are the ones that
  `syntax.py` puts into site facts' `function.id`.
- `recover_top_nodes(parser, src)`: tree-sitter-swift 0.7.4 sometimes swallows the rest of a file
  into one ERROR node after a construct it cannot parse (observed: `for n in 0... { }`).  The
  erroneous stretch is cut at top-level declaration starts and each piece is re-parsed alone, with
  every byte outside it blanked (newlines kept), so byte offsets, lines and columns are unchanged.
"""
import re

DECL_START = re.compile(rb"^(?:@\w|(?:public|private|fileprivate|internal|open|final|static|class|struct|enum|"
                        rb"extension|protocol|actor|func|let|var|import|typealias|indirect|nonisolated|"
                        rb"@MainActor|precedencegroup|infix|prefix|postfix|macro)\b)", re.M)
FUNC_TYPES = {"function_declaration", "init_declaration", "deinit_declaration", "subscript_declaration"}
ACCESSOR_BLOCKS = {"computed_getter": "get", "computed_setter": "set", "computed_modify": "_modify",
                   "willset_clause": "willSet", "didset_clause": "didSet"}


# ============================================================================ lexical pass
def scan_lexical(src):
    """-> dict(code_lines=[[a, b], ...], head_comments=[...], cond_regions=[(start, end), ...],
    line_count=int)."""
    n = len(src)
    code = set()          # 1-based line numbers with code
    comments = []         # (start byte, text) of comments starting in the first 20 lines
    i = 0
    line = 1
    cond_stack = []       # start bytes of open #if
    regions = []
    at_line_start = True

    def mark(a_line):
        code.add(a_line)

    while i < n:
        c = src[i]
        if c == 10:       # \n
            line += 1
            i += 1
            at_line_start = True
            continue
        if c in (32, 9, 13, 12, 11):
            i += 1
            continue
        if c == 47 and i + 1 < n and src[i + 1] == 47:          # // comment
            j = src.find(b"\n", i)
            j = n if j < 0 else j
            if line <= 20:
                comments.append((i, src[i:j].decode("utf-8", "replace")))
            i = j
            continue
        if c == 47 and i + 1 < n and src[i + 1] == 42:          # /* nested */
            start, start_line = i, line
            depth = 0
            while i < n:
                if src[i] == 47 and i + 1 < n and src[i + 1] == 42:
                    depth += 1
                    i += 2
                    continue
                if src[i] == 42 and i + 1 < n and src[i + 1] == 47:
                    depth -= 1
                    i += 2
                    if depth == 0:
                        break
                    continue
                if src[i] == 10:
                    line += 1
                i += 1
            if start_line <= 20:
                comments.append((start, src[start:i].decode("utf-8", "replace")))
            at_line_start = False
            continue
        # code token on this line
        mark(line)
        if c == 35 and at_line_start:                            # compiler directive
            m = re.match(rb"#(if|elseif|else|endif)\b", src[i:i + 8])
            if m:
                kw = m.group(1)
                if kw == b"if":
                    cond_stack.append(i)
                elif kw == b"endif" and cond_stack:
                    s0 = cond_stack.pop()
                    regions.append((s0, i + 6))
        at_line_start = False
        if c == 34 or (c == 35 and re.match(rb"#+\"", src[i:i + 8])):   # string literal
            hashes = 0
            j = i
            while j < n and src[j] == 35:
                hashes += 1
                j += 1
            if j >= n or src[j] != 34:
                i += 1
                continue
            multi = src[j:j + 3] == b'"""'
            close = (b'"""' if multi else b'"') + b"#" * hashes
            k = j + (3 if multi else 1)
            depth_interp = 0
            while k < n:
                ch = src[k]
                if ch == 10:
                    if not multi:
                        break
                    line += 1
                    mark(line)
                if ch == 92 and hashes == 0:      # backslash escape
                    k += 2
                    continue
                if src.startswith(close, k):
                    k += len(close)
                    break
                k += 1
            i = k
            continue
        i += 1
    # unterminated #if: up to the end of the file
    for s0 in cond_stack:
        regions.append((s0, n))
    lines = sorted(code)
    rle = []
    for x in lines:
        if rle and rle[-1][1] == x - 1:
            rle[-1][1] = x
        else:
            rle.append([x, x])
    comments.sort()
    return {"code_lines": rle, "head_comments": [t for _, t in comments], "cond_regions": regions,
            "line_count": src.count(b"\n") + (0 if src.endswith(b"\n") or not src else 1)}


def rle_first_count(ranges):
    """[[first, last], ...] -> ir.md 16.4 `code_lines_rle` = [[first, count], ...]."""
    return [[a, b - a + 1] for a, b in ranges]


def in_regions(byte, regions):
    return any(a <= byte < b for a, b in regions)


# ============================================================================ parse recovery
class TopNode:
    """Stand-in for a source_file node whose children come from several trees."""
    type = "source_file"

    def __init__(self, children):
        self.children = children


def recover_top_nodes(parser, src, tree):
    """-> (top-level nodes, trees kept alive, number of top-level pieces that still have errors)."""
    root = tree.root_node
    if not root.has_error:
        return root.children, [tree], 0
    kids = list(root.children)
    if root.type == "ERROR" and not kids:
        kids = [root]
    out = []
    trees = [tree]
    bad_ranges = []
    for c in kids:
        if c.has_error or c.type == "ERROR" or c.is_missing:
            if bad_ranges and c.start_byte <= bad_ranges[-1][1] + 1:
                bad_ranges[-1][1] = max(bad_ranges[-1][1], c.end_byte)
            else:
                bad_ranges.append([c.start_byte, c.end_byte])
        else:
            out.append(c)
    still_bad = 0
    for a, b in bad_ranges:
        # start the stretch at its line start
        a = src.rfind(b"\n", 0, a) + 1
        cuts = [a] + [a + m.start() for m in DECL_START.finditer(src[a:b]) if m.start() > 0] + [b]
        # do not cut between attributes/modifiers lines and the declaration they belong to: merge
        # pieces that consist only of attribute lines with the next one
        pieces = []
        for x, y in zip(cuts, cuts[1:]):
            if y <= x:
                continue
            if pieces and re.fullmatch(rb"(\s*@[\w.]+(\([^)]*\))?\s*)+", src[pieces[-1][0]:pieces[-1][1]]):
                pieces[-1][1] = y
            else:
                pieces.append([x, y])
        for x, y in pieces:
            blank = bytearray(src)
            for k in range(len(blank)):
                if (k < x or k >= y) and blank[k] != 10:
                    blank[k] = 32
            t2 = parser.parse(bytes(blank))
            trees.append(t2)
            r2 = t2.root_node
            if r2.has_error:
                still_bad += 1
            for c in r2.children:
                if c.start_byte >= x and c.end_byte <= y:
                    out.append(c)
    out.sort(key=lambda c: c.start_byte)
    return out, trees, still_bad


# ============================================================================ function facts
def _first_token_pos(ff, node):
    """Start of the signature: the declaration's first token, attributes excluded."""
    for ch in node.children:
        if ch.type == "modifiers":
            for m in ch.children:
                if m.type != "attribute" and m.type not in ("comment", "multiline_comment"):
                    return m.start_byte
            continue
        if ch.type in ("attribute", "comment", "multiline_comment"):
            continue
        return ch.start_byte
    return node.start_byte


def _pos(ff, byte):
    line, col = ff.pos_of(byte)
    return {"line": line, "col": col}


def _end_pos(ff, node):
    return _pos(ff, max(node.start_byte, node.end_byte - 1))


def function_facts(ff, top_nodes):
    """Walk the top-level nodes of a file; -> list of `function` facts (ir.md §16.5)."""
    out = []

    def type_name(c):
        nm = c.child_by_field_name("name")
        name = ff.text(nm) if nm is not None else "?"
        return re.sub(r"<.*", "", name)

    def fn_name(c):
        if c.type == "init_declaration":
            return "init"
        if c.type == "deinit_declaration":
            return "deinit"
        if c.type == "subscript_declaration":
            return "subscript"
        nm = c.child_by_field_name("name")
        return ff.text(nm) if nm is not None else "?"

    def emit(fid, kind, name, qual, node, start_byte, parent, ptype):
        d = {"fact": "function", "id": fid, "path": ff.path, "kind": kind, "name": name, "qualified": qual,
             "start": _pos(ff, start_byte), "end": _end_pos(ff, node), "parent": parent,
             "outermost": parent is None, "lvl": "P1"}
        if ptype:
            d["parent_type"] = ptype
        out.append(d)

    def walk(node, tname, parent_fn, in_type_body):
        for c in node.children:
            t = c.type
            if t == "class_declaration":
                body = c.child_by_field_name("body")
                if body is not None:
                    walk(body, type_name(c), parent_fn, True)
                continue
            if t in ("class_body", "enum_class_body", "protocol_body"):
                walk(c, tname, parent_fn, True)
                continue
            if t in FUNC_TYPES:
                name = fn_name(c)
                qual = f"{tname}.{name}" if tname else name
                fid = f"{ff.path}:{qual}#{c.start_point[0] + 1}"
                if t == "subscript_declaration":
                    kind = "accessor"
                elif tname:
                    kind = "method"
                else:
                    kind = "function"
                has_body = any(ch.type in ("function_body", "computed_property") for ch in c.children) or \
                    c.child_by_field_name("body") is not None
                if not has_body:
                    continue
                emit(fid, kind, name, qual, c, _first_token_pos(ff, c), parent_fn, tname)
                walk(c, tname, fid, False)
                continue
            if t == "property_declaration":
                comp = [ch for ch in c.children if ch.type in ("computed_property", "willset_didset_block")]
                if comp:
                    names = ff.pdecl_names(c)
                    pn = names[0][0] if names else "?"
                    qual = f"{tname}.{pn}" if tname else pn
                    fid = f"{ff.path}:{qual}#{c.start_point[0] + 1}"
                    emit(fid, "accessor", pn, qual, c, _first_token_pos(ff, c), parent_fn, tname)
                    for blk in comp:
                        for acc in blk.children:
                            if acc.type in ACCESSOR_BLOCKS:
                                an = ACCESSOR_BLOCKS[acc.type]
                                aid = f"{fid}.{an}@{acc.start_point[0] + 1}:{acc.start_point[1] + 1}"
                                emit(aid, "accessor", an, f"{qual}.{an}", acc, acc.start_byte, fid, tname)
                                walk(acc, tname, aid, False)
                            elif acc.is_named:
                                walk(acc, tname, fid, False)
                    # initialiser of a stored property with observers
                    for i, ch in enumerate(c.children):
                        if c.field_name_for_child(i) == "value":
                            walk_expr(ch, tname, parent_fn)
                    continue
                walk_expr(c, tname, parent_fn)
                continue
            if t == "lambda_literal":
                cid = closure_id(ff, c)
                emit(cid, "closure", "<closure>", "<closure>", c, c.start_byte, parent_fn, None)
                walk(c, tname, cid, False)
                continue
            if c.child_count:
                walk(c, tname, parent_fn, False)

    def walk_expr(node, tname, parent_fn):
        walk(node, tname, parent_fn, False)

    walk(top_nodes, None, None, False)
    return out


def closure_id(ff, node):
    line, col = ff.pos_of(node.start_byte)
    return f"{ff.path}:<closure>@{line}:{col}"
