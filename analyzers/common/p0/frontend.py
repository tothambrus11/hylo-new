"""Reference P0 front end (token level, all four languages): emits site facts (analyzers/common/ir.md).

Purely lexical: a tokenizer that skips comments and strings, bracket nesting (counting, no parser),
and the names of spec/tables/<lang>.json. Everything a P0 front end cannot see is absent.

  python3 -m p0 --language cpp --repo DIR --out facts.jsonl
"""
import json
import os
import re

from engine.tables import Table

EXT = {"cpp": (".cpp", ".cc", ".cxx", ".c", ".h", ".hpp", ".hh", ".hxx", ".ipp", ".inl"), "rust": (".rs",), "swift": (".swift",),
       "julia": (".jl",)}
LOOP_KW = {"cpp": {"for", "while", "do"}, "rust": {"for", "while", "loop"}, "swift": {"for", "while", "repeat"},
           "julia": {"for", "while"}}
DEF_KW = {"rust": {"fn"}, "swift": {"func", "init"}, "julia": {"function", "macro"}, "cpp": set()}
KEYWORDS = {"if", "else", "return", "in", "for", "while", "do", "loop", "let", "var", "mut", "fn", "func", "function", "end",
            "match", "switch", "case", "where", "struct", "class", "enum", "impl", "mod", "use", "import", "using", "namespace",
            "template", "typename", "auto", "const", "static", "inline", "pub", "begin", "macro", "quote", "try", "catch",
            "guard", "repeat", "await", "async", "sizeof", "new", "delete", "break", "continue", "true", "false", "nothing"}
JULIA_BLOCK = {"function", "if", "for", "while", "begin", "let", "quote", "do", "try", "struct", "module", "macro", "baremodule"}
MACRO_ARG = {"cpp": {"assert", "static_assert", "EXPECT_TRUE", "ASSERT_TRUE"}, "rust": {"assert!", "assert_eq!", "debug_assert!", "vec!", "println!", "format!"},
             "swift": {"assert", "precondition"}, "julia": {"@assert", "@inbounds", "@views", "@view", "@threads", "Threads.@threads",
                                                           "GC.@preserve", "@time", "@test", "@."}}
SEQ_HINT_ARGS = True


class Tok:
    __slots__ = ("k", "t", "line", "col", "i", "pair")

    def __init__(self, k, t, line, col):
        self.k, self.t, self.line, self.col = k, t, line, col
        self.i = -1
        self.pair = None

    def __repr__(self):
        return f"{self.k}:{self.t}@{self.line}:{self.col}"


def tokenize(src, lang):
    """-> (tokens, comments[(line, text)]).  Columns are 1-based UTF-8 byte columns."""
    toks, comments = [], []
    i, n = 0, len(src)
    line, line_start = 1, 0
    bcache = {}

    def bcol(pos):
        return len(src[line_start:pos].encode("utf-8")) + 1

    def adv_lines(a, b):
        nonlocal line, line_start
        k = src.count("\n", a, b)
        if k:
            line += k
            line_start = src.rfind("\n", a, b) + 1

    ident_re = re.compile(r"[A-Za-z_À-￿][A-Za-z0-9_À-￿]*[!]?" if lang in ("julia", "rust")
                          else r"[A-Za-z_À-￿][A-Za-z0-9_À-￿]*")
    while i < n:
        c = src[i]
        if c == "\n":
            line += 1
            line_start = i + 1
            i += 1
            continue
        if c in " \t\r\f\v":
            i += 1
            continue
        # comments
        if lang == "julia" and src.startswith("#=", i):
            depth, j = 1, i + 2
            while j < n and depth:
                if src.startswith("#=", j):
                    depth += 1
                    j += 2
                elif src.startswith("=#", j):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            comments.append((line, src[i + 2:j - 2]))
            adv_lines(i, j)
            i = j
            continue
        if (lang == "julia" and c == "#") or (lang != "julia" and src.startswith("//", i)):
            j = src.find("\n", i)
            j = n if j < 0 else j
            comments.append((line, src[i + (1 if lang == "julia" else 2):j]))
            i = j
            continue
        if lang != "julia" and src.startswith("/*", i):
            depth, j = 1, i + 2
            nested = lang in ("rust", "swift")
            while j < n and depth:
                if nested and src.startswith("/*", j):
                    depth += 1
                    j += 2
                elif src.startswith("*/", j):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            comments.append((line, src[i + 2:j - 2]))
            adv_lines(i, j)
            i = j
            continue
        # strings
        m = None
        if lang == "cpp":
            m = re.match(r'(?:u8|u|U|L)?R"([^(\s]*)\(', src[i:i + 40])
            if m:
                close = ")" + m.group(1) + '"'
                j = src.find(close, i + m.end())
                j = n if j < 0 else j + len(close)
                tk = Tok("str", "", line, bcol(i))
                toks.append(tk)
                adv_lines(i, j)
                i = j
                continue
        if lang == "rust":
            m = re.match(r'b?r(#*)"', src[i:i + 20])
            if m and (i == 0 or not (src[i - 1].isalnum() or src[i - 1] == "_")):
                close = '"' + m.group(1)
                j = src.find(close, i + m.end())
                j = n if j < 0 else j + len(close)
                toks.append(Tok("str", "", line, bcol(i)))
                adv_lines(i, j)
                i = j
                continue
        if lang in ("swift", "julia") and src.startswith('"""', i):
            j = src.find('"""', i + 3)
            j = n if j < 0 else j + 3
            toks.append(Tok("str", "", line, bcol(i)))
            adv_lines(i, j)
            i = j
            continue
        if c == '"' or (lang == "rust" and c == "b" and src.startswith('b"', i)):
            j = i + (2 if c == "b" else 1)
            depth = 0
            while j < n:
                ch = src[j]
                if ch == "\\":
                    if lang == "swift" and j + 1 < n and src[j + 1] == "(":
                        depth += 1
                        j += 2
                        continue
                    j += 2
                    continue
                if lang == "julia" and ch == "$" and j + 1 < n and src[j + 1] == "(":
                    depth += 1
                    j += 2
                    continue
                if depth and ch == "(":
                    depth += 1
                elif depth and ch == ")":
                    depth -= 1
                elif ch == '"' and not depth:
                    break
                j += 1
            toks.append(Tok("str", "", line, bcol(i)))
            adv_lines(i, j + 1)
            i = j + 1
            continue
        if c == "'":
            prev = toks[-1] if toks else None
            if lang == "julia" and prev and (prev.k in ("id", "num") or prev.t in (")", "]", "}", "'")):
                toks.append(Tok("op", "'", line, bcol(i)))
                i += 1
                continue
            m = re.match(r"'(\\.[^']*|[^'\\\n])'", src[i:i + 12])
            if m:
                toks.append(Tok("str", "", line, bcol(i)))
                i += m.end()
                continue
            if lang == "rust":          # lifetime
                m = re.match(r"'[A-Za-z_]\w*", src[i:])
                if m:
                    i += m.end()
                    continue
            toks.append(Tok("op", "'", line, bcol(i)))
            i += 1
            continue
        # identifiers, numbers, macros
        if lang == "julia" and c == "@":
            m = re.match(r"@[A-Za-z_.][\w.]*|@\.", src[i:])
            if m:
                toks.append(Tok("mac", m.group(0), line, bcol(i)))
                i += m.end()
                continue
        m = ident_re.match(src, i)
        if m:
            t = m.group(0)
            if lang == "rust" and t.endswith("!") and not src.startswith(("![", "!(", "!{"), m.end() - 1):
                t = t[:-1]
            if lang == "julia" and t.endswith("!") and src.startswith("!=", m.end() - 1):
                t = t[:-1]
            toks.append(Tok("id", t, line, bcol(i)))
            i += len(t)
            continue
        m = re.match(r"\d[\w.]*", src[i:])
        if m and not (lang == "julia" and src[i:i + m.end()].endswith(".")):
            toks.append(Tok("num", m.group(0), line, bcol(i)))
            i += m.end()
            continue
        for op in ("...", "..<", "::", "->", "=>", "|>", "..", ".=", ".+", ".-", ".*", "./", ".^", ".==", "==", "!=", "<=", ">=", "&&",
                   "||", "+=", "-=", "*=", "/=", "++", "--", "<<", "÷"):
            if src.startswith(op, i):
                toks.append(Tok("op", op, line, bcol(i)))
                i += len(op)
                break
        else:
            toks.append(Tok("op", c, line, bcol(i)))
            i += 1
    for k, t in enumerate(toks):
        t.i = k
    # bracket pairs
    stack = []
    for t in toks:
        if t.t in ("(", "[", "{"):
            stack.append(t)
        elif t.t in (")", "]", "}"):
            want = {")": "(", "]": "[", "}": "{"}[t.t]
            while stack and stack[-1].t != want:
                stack.pop()
            if stack:
                o = stack.pop()
                o.pair, t.pair = t.i, o.i
    return toks, comments


class FileScan:
    def __init__(self, fe, path, rel):
        self.fe, self.lang, self.rel = fe, fe.lang, rel
        with open(path, encoding="utf-8", errors="replace") as f:
            self.src = f.read()
        self.toks, self.comments = tokenize(self.src, self.lang)
        self.n = len(self.toks)
        self.sites = []
        self.fid = 0
        self._julia_ends()
        self.context_spans = self._context_spans()
        self.functions = self._functions()

    # ------------------------------------------------------------------ helpers
    def t(self, i):
        return self.toks[i] if 0 <= i < self.n else None

    def anchor(self, tok, text=None):
        return {"path": self.rel, "line": tok.line, "col": tok.col, "token": text or tok.t}

    def new_id(self, kind):
        self.fid += 1
        return f"p0:{self.rel}:{self.fid}"

    def _julia_ends(self):
        """Pair Julia block keywords with their `end` (an `end` inside brackets is lastindex, not a block end)."""
        self.jend = {}
        if self.lang != "julia":
            return
        stack, depth = [], 0
        for t in self.toks:
            if t.t in ("(", "[", "{"):
                depth += 1
            elif t.t in (")", "]", "}"):
                depth -= 1
            elif t.k == "id" and depth <= 0:
                if t.t in JULIA_BLOCK:
                    prev = self.t(t.i - 1)
                    if t.t == "for" and prev and prev.t in ("[", "("):
                        continue
                    stack.append(t.i)
                elif t.t == "end" and stack:
                    self.jend[stack.pop()] = t.i

    def _context_spans(self):
        """(start, end, attrs, macro) token spans for attributes, test bodies and macro definitions/arguments."""
        spans = []
        L = self.lang
        for t in self.toks:
            if L == "rust" and t.t == "#" and self.t(t.i + 1) and self.t(t.i + 1).t == "[":
                close = self.t(t.i + 1).pair
                if close is None:
                    continue
                attr = "".join(x.t for x in self.toks[t.i + 2:close])
                # the item after the attribute: its braces
                j = close + 1
                while j < self.n and self.toks[j].t not in ("{", ";"):
                    j += 1
                if j < self.n and self.toks[j].t == "{" and self.toks[j].pair:
                    spans.append((j, self.toks[j].pair, [attr], None))
            if L == "rust" and t.t == "macro_rules":
                j = t.i + 1
                while j < self.n and self.toks[j].t not in ("{", "("):
                    j += 1
                if j < self.n and self.toks[j].pair:
                    name = self.t(t.i + 2).t if self.t(t.i + 2) else "?"
                    spans.append((j, self.toks[j].pair, [], {"role": "body", "name": name + "!", "defined_in_repo": True}))
            if L == "julia" and t.t == "macro" and t.i in self.jend:
                name = self.t(t.i + 1).t if self.t(t.i + 1) else "?"
                spans.append((t.i, self.jend[t.i], [], {"role": "body", "name": "@" + name, "defined_in_repo": True}))
            if L == "cpp" and t.t in ("TEST", "TEST_F", "TEST_P", "TEST_CASE", "BOOST_AUTO_TEST_CASE") and \
                    self.t(t.i + 1) and self.t(t.i + 1).t == "(" and self.t(t.i + 1).pair:
                j = self.t(t.i + 1).pair + 1
                if self.t(j) and self.t(j).t == "{" and self.t(j).pair:
                    spans.append((j, self.t(j).pair, [t.t], None))
            # macro arguments
            name = t.t
            if t.k == "mac" or (t.k == "id" and (name in MACRO_ARG[L] or (L == "rust" and name + "!" in MACRO_ARG[L]))):
                nm = name if (t.k == "mac" or L != "rust") else name + "!"
                if L == "rust" and not (self.t(t.i + 1) and self.t(t.i + 1).t in ("!",)) and nm.endswith("!"):
                    # tokenizer keeps the "!" in macro names
                    pass
                if L == "julia" and t.k == "mac":
                    # until end of line (or the matching end of a block that follows)
                    j = t.i + 1
                    if self.t(j) and self.t(j).t in ("for", "begin", "function", "let", "while") and j in self.jend:
                        spans.append((j, self.jend[j], [], {"role": "argument", "name": name}))
                        continue
                    end = j
                    while end < self.n and self.toks[end].line == t.line:
                        end += 1
                    spans.append((t.i + 1, end - 1, [], {"role": "argument", "name": name}))
                    continue
                j = t.i + 1
                if self.t(j) and self.t(j).t == "!":
                    j += 1
                if self.t(j) and self.t(j).t in ("(", "[", "{") and self.t(j).pair:
                    spans.append((j, self.t(j).pair, [], {"role": "argument", "name": nm}))
        # C++ #define lines
        if L == "cpp":
            for ln, text in enumerate(self.src.split("\n"), 1):
                m = re.match(r"\s*#\s*define\s+(\w+)", text)
                if m:
                    toks = [x.i for x in self.toks if x.line == ln]
                    if toks:
                        spans.append((toks[0], toks[-1], [], {"role": "body", "name": m.group(1), "defined_in_repo": True}))
        return spans

    def context_of(self, i):
        attrs, mac = [], None
        for a, b, at, m in self.context_spans:
            if a <= i <= b:
                attrs += at
                if m and (mac is None or m["role"] == "body"):
                    mac = m
        d = {"lvl": "P0"}
        if attrs:
            d["enclosing_attrs"] = attrs
        if mac:
            d["macro"] = mac
        return d if len(d) > 1 else None

    def _functions(self):
        """(start, end, name) of function bodies, lexically."""
        out = []
        L = self.lang
        for t in self.toks:
            if t.k != "id":
                continue
            if t.t in DEF_KW.get(L, set()):
                nm = self.t(t.i + 1)
                if nm is None:
                    continue
                name = nm.t
                if L == "julia":
                    if t.i in self.jend:
                        out.append((t.i, self.jend[t.i], name))
                    continue
                j = t.i + 1
                while j < self.n and self.toks[j].t not in ("{", ";"):
                    j += 1
                if j < self.n and self.toks[j].t == "{" and self.toks[j].pair:
                    out.append((t.i, self.toks[j].pair, name))
            elif L == "cpp" and t.t not in KEYWORDS and t.t not in ("switch", "catch", "sizeof", "alignof", "decltype"):
                nx = self.t(t.i + 1)
                if nx and nx.t == "(" and nx.pair is not None:
                    j = nx.pair + 1
                    while self.t(j) and self.t(j).t in ("const", "noexcept", "override", "final", "->", "&", "&&") or \
                            (self.t(j) and self.t(j - 1) and self.t(j - 1).t == "->" and self.t(j).k == "id"):
                        j += 1
                    pv = self.t(t.i - 1)
                    if self.t(j) and self.t(j).t == "{" and self.t(j).pair and pv and pv.k == "id" and pv.t not in ("return", "else") \
                            or (self.t(j) and self.t(j).t == "{" and pv and pv.t in (">", "*", "&", "::")):
                        out.append((t.i, self.t(j).pair, t.t))
            if L == "julia" and t.t not in KEYWORDS:
                # short form f(x) = expr
                nx = self.t(t.i + 1)
                if nx and nx.t == "(" and nx.pair is not None and self.t(nx.pair + 1) and self.t(nx.pair + 1).t == "=" and \
                        (t.i == 0 or self.toks[t.i - 1].line < t.line):
                    end = nx.pair + 1
                    while end < self.n and self.toks[end].line == t.line:
                        end += 1
                    out.append((t.i, end - 1, t.t))
        return out

    def function_of(self, i):
        best = None
        for a, b, name in self.functions:
            if a <= i <= b and (best is None or a > best[0]):
                best = (a, b, name)
        return best

    def fn_fact(self, i):
        f = self.function_of(i)
        if not f:
            return None
        return {"id": f"{self.rel}:{f[2]}@{self.toks[f[0]].line}", "name": f[2], "kind": "function", "lvl": "P0"}

    # ------------------------------------------------------------------ loops
    def loop_extent(self, i):
        """(header_start, header_end, body_start, body_end) token indices of the loop at token i."""
        t = self.toks[i]
        L = self.lang
        if L == "julia":
            e = self.jend.get(i)
            if e is None:
                return None
            j = i + 1
            ln = t.line
            while j < e and self.toks[j].line == ln:
                j += 1
            return (i + 1, j - 1, j, e)
        if L == "cpp" and t.t in ("for", "while"):
            p = self.t(i + 1)
            if not p or p.t != "(" or p.pair is None:
                return None
            hs, he = i + 2, p.pair - 1
            b = self.t(p.pair + 1)
            if b and b.t == "{" and b.pair:
                return (hs, he, b.i, b.pair)
            j = p.pair + 1
            depth = 0
            while j < self.n:
                x = self.toks[j]
                if x.t in ("(", "[", "{"):
                    depth += 1
                elif x.t in (")", "]", "}"):
                    depth -= 1
                if depth <= 0 and x.t == ";":
                    break
                if depth < 0:
                    break
                j += 1
            return (hs, he, p.pair + 1, j)
        if t.t in ("do", "repeat", "loop"):
            b = self.t(i + 1)
            if b and b.t == "{" and b.pair:
                return (i + 1, i, b.i, b.pair)
            return None
        j = i + 1
        while j < self.n and self.toks[j].t != "{":
            if self.toks[j].t in ("(", "[") and self.toks[j].pair:
                j = self.toks[j].pair
            j += 1
        if j < self.n and self.toks[j].pair:
            return (i + 1, j - 1, j, self.toks[j].pair)
        return None

    def is_do_while_tail(self, i):
        prev = self.t(i - 1)
        if prev and prev.t == "}" and prev.pair is not None:
            before = self.t(prev.pair - 1)
            if before and before.t in ("do", "repeat"):
                return True
        return False

    def loop_fact(self, i, ext):
        t = self.toks[i]
        L = self.lang
        hs, he, bs, be = ext
        header = self.toks[hs:he + 1]
        syntax = "while"
        lp = {"lvl": "P0"}
        if t.t == "for":
            if L == "cpp":
                depth = 0
                rf = False
                for x in header:
                    if x.t in ("(", "[", "{"):
                        depth += 1
                    elif x.t in (")", "]", "}"):
                        depth -= 1
                    elif x.t == ":" and depth == 0:
                        rf = True
                syntax = "range_for" if rf else "c_for"
            elif L == "swift" and header and header[0].t == "await":
                syntax = "for_await"
            elif L == "julia":
                depth = 0
                syntax = "for_in"
                for x in header:
                    if x.t in ("(", "[", "{"):
                        depth += 1
                    elif x.t in (")", "]", "}"):
                        depth -= 1
                    elif x.t == "," and depth == 0:
                        syntax = "for_multi"
            else:
                syntax = "for_in"
        elif t.t in ("do", "repeat"):
            syntax = "do_while"
        elif t.t == "loop":
            syntax = "loop"
        elif t.t == "while" and header and header[0].t == "let":
            syntax = "while_let"
        lp["syntax"] = syntax
        return lp

    # ------------------------------------------------------------------ scanning
    def scan(self):
        L = self.lang
        names = self.fe.names
        loops = []
        consumed = set()
        # loops (outermost first; nested loops inside)
        loop_tok = []
        for t in self.toks:
            if t.k == "id" and t.t in LOOP_KW[L]:
                if L == "julia" and t.t == "for":
                    prev = self.t(t.i - 1)
                    if t.i not in self.jend:
                        continue          # a comprehension or generator clause
                if t.t == "while" and L in ("cpp", "swift") and self.is_do_while_tail(t.i):
                    continue
                ext = self.loop_extent(t.i)
                if ext is None:
                    continue
                loop_tok.append((t.i, ext))
        nodes = []
        for i, ext in loop_tok:
            parent = None
            for j, pext, node in reversed(nodes):
                if pext[2] <= i <= pext[3]:
                    parent = node
                    break
            lp = self.loop_fact(i, ext)
            node = {"i": i, "ext": ext, "loop": lp, "children": []}
            if parent:
                lp["anchor"] = self.anchor(self.toks[i])
                parent["loop"].setdefault("loops", []).append(lp)
            else:
                loops.append(node)
            nodes.append((i, ext, node))
        header_idents = {}
        for i, ext, node in nodes:
            hs, he, bs, be = ext
            ids = {x.t for x in self.toks[hs:he + 1] if x.k == "id" and x.t not in KEYWORDS}
            header_idents[i] = (ids, bs, be, hs, he)
        for node in loops:
            i = node["i"]
            ctx = self.context_of(i)
            self.emit(i, "loop", node["loop"], ctx=ctx)
        # recursion: calls of the enclosing function's own name
        for a, b, name in self.functions:
            for k in range(a + 2, b):
                x = self.toks[k]
                nx = self.t(k + 1)
                if x.k == "id" and x.t == name and nx and nx.t == "(" and self.toks[k - 1].t not in (".", "::", "fn", "func", "function"):
                    self.emit(k, "recursion", {"lvl": "P0"}, ctx=self.context_of(k))
                    consumed.add(k)
                    break
        # comprehensions and broadcasts (Julia)
        if L == "julia":
            self.scan_julia(consumed)
        # chains and subscripts
        stages = []
        for t in self.toks:
            if t.i in consumed:
                continue
            st = self.stage_at(t, names)
            if st:
                stages.append(st)
        # drop subscripts whose index mentions a loop header identifier, inside that loop's body (P0 heuristic:
        # they are accesses through the induction variable, R-UNIT-3, and not candidates of their own)
        kept = []
        for st in stages:
            if st["syntax"] == "subscript":
                o = self.toks[st["tok"]]
                inner = {x.t for x in self.toks[o.i + 1:(o.pair or o.i)] if x.k == "id"}
                drop = False
                for li, (ids, bs, be, hs, he) in header_idents.items():
                    if bs <= o.i <= be and inner & ids:
                        drop = True
                if drop:
                    continue
            kept.append(st)
        for grp in self.group(kept):
            self.emit_chain(grp, header_idents)
        return self.sites

    def scan_julia(self, consumed):
        for t in self.toks:
            if t.t in ("[", "(") and t.pair is not None:
                depth = 0
                found = None
                for k in range(t.i + 1, t.pair):
                    x = self.toks[k]
                    if x.t in ("(", "[", "{"):
                        depth += 1
                    elif x.t in (")", "]", "}"):
                        depth -= 1
                    elif depth == 0 and x.t == "for":
                        found = k
                        break
                if found is None:
                    continue
                prev = self.t(t.i - 1)
                if t.t == "(" and prev and prev.k == "id" and prev.t not in KEYWORDS:
                    continue      # generator as the sole argument of a call: a stage of that call (schema 2.2)
                if t.t == "[" and prev and (prev.k == "id" or prev.t in (")", "]")):
                    continue      # typed comprehension T[...] or indexing
                self.emit(t.i, "comprehension", {"bracket": t.t, "lvl": "P0"}, ctx=self.context_of(t.i))
        # broadcasts: per statement line, the outermost dotted operator
        prec = {".=": 0, ".||": 1, ".&&": 2, ".==": 3, ".<": 3, ".>": 3, ".+": 4, ".-": 4, ".*": 5, "./": 5, ".^": 6}
        bylines = {}
        for t in self.toks:
            if t.k == "op" and t.t in prec:
                bylines.setdefault(t.line, []).append((prec[t.t], t))
            elif t.t == "." and self.t(t.i + 1) and self.t(t.i + 1).t == "(" and self.t(t.i - 1) and self.t(t.i - 1).k == "id":
                bylines.setdefault(t.line, []).append((7, t))
            elif t.k == "mac" and t.t == "@.":
                bylines.setdefault(t.line, []).append((-1, t))
        for ln, ops in bylines.items():
            ops.sort(key=lambda x: (x[0], -x[1].col))
            tok = ops[0][1]
            self.emit(tok.i, "broadcast", {"lvl": "P0"}, ctx=self.context_of(tok.i), token="@." if tok.t == "@." else ".")

    def stage_at(self, t, names):
        L = self.lang
        prev, nx = self.t(t.i - 1), self.t(t.i + 1)
        if t.t == "[" and prev and (prev.k == "id" and prev.t not in KEYWORDS or prev.t in (")", "]")) and t.pair:
            if L == "rust" and prev.t in ("vec", "!"):
                return None
            if prev.t == "#" or (prev.k == "id" and prev.t[:1].isupper() and L in ("julia", "swift")):
                return None
            return {"tok": t.i, "name": "[", "syntax": "subscript", "end": t.pair, "start": t.i}
        if t.k not in ("id", "op", "mac"):
            return None
        name = t.t
        q = None
        if L == "julia" and prev and prev.t == "." and self.t(t.i - 2) and self.t(t.i - 2).k == "id":
            qn = self.t(t.i - 2).t + "." + name
            if qn in names:
                q, name = self.t(t.i - 2).t, t.t
        if L == "julia" and t.k == "mac" and t.t in ("@view", "@views"):
            return None
        if name not in names and not (q and f"{q}.{name}" in names):
            if L == "julia" and t.k == "op" and t.t in ("∈",):
                pass
            elif not (L == "cpp" and name in ("vector",) and nx and nx.t == "<"):
                return None
        if t.k == "op" and name not in ("∈",):
            return None
        if name in KEYWORDS and name not in ("in",):
            return None
        if L == "julia" and name == "in":
            if prev and prev.k == "id" and self._in_for_header(t.i):
                return None
            return {"tok": t.i, "name": "in", "syntax": "operator", "start": t.i, "end": t.i}
        # definitions are not candidates
        if prev and prev.t in DEF_KW.get(L, set()):
            return None
        if any(a == t.i for a, b, nm in self.functions):
            return None
        syntax = "call"
        if prev and prev.t in (".", "?."):
            syntax = "method" if not q else "call"
        elif prev and prev.t in ("|",) and L == "cpp":
            syntax = "pipe"
        elif prev and prev.t == "|>":
            syntax = "pipe"
        start = t.i
        # qualifier (C++ a::b::name, Julia Mod.name)
        qual = []
        k = t.i - 1
        while L == "cpp" and self.t(k) and self.t(k).t == "::" and self.t(k - 1) and self.t(k - 1).k == "id":
            qual.insert(0, self.t(k - 1).t)
            k -= 2
            start = k + 1
        if L == "cpp" and name == "vector" and nx and nx.t == "<":
            # constructor std::vector<T>(...): find the matching '>'
            depth, j = 0, t.i + 1
            while j < self.n:
                if self.toks[j].t == "<":
                    depth += 1
                elif self.toks[j].t == ">":
                    depth -= 1
                    if depth == 0:
                        break
                elif self.toks[j].t in (";", "{"):
                    return None
                j += 1
            if self.t(j + 1) and self.t(j + 1).t in ("(", "{") and self.t(j + 1).pair:
                return {"tok": t.i, "name": "vector", "syntax": "constructor", "qualifier": "::".join(qual) or None,
                        "start": start, "end": self.t(j + 1).pair}
            return None
        if q:
            qual = [q]
        if nx and nx.t == "(" and nx.pair is not None:
            end = nx.pair
            if L == "swift" and self.t(end + 1) and self.t(end + 1).t == "{" and self.t(end + 1).pair:
                end = self.t(end + 1).pair
            return {"tok": t.i, "name": name, "syntax": syntax, "qualifier": ".".join(qual) if L == "julia" else ("::".join(qual) or None),
                    "start": start, "end": end}
        if L == "swift" and nx and nx.t == "{" and nx.pair and syntax == "method":
            return {"tok": t.i, "name": name, "syntax": "method", "start": start, "end": nx.pair, "trailing": True}
        if L == "swift" and syntax == "method":
            return {"tok": t.i, "name": name, "syntax": "property", "start": start, "end": t.i}
        if L == "cpp" and syntax == "pipe":
            return {"tok": t.i, "name": name, "syntax": "pipe", "qualifier": "::".join(qual) or None, "start": start, "end": t.i}
        return None

    def _in_for_header(self, i):
        for k in range(i - 1, max(-1, i - 12), -1):
            x = self.toks[k]
            if x.t == "for":
                return True
            if x.line != self.toks[i].line:
                break
        return False

    def group(self, stages):
        """Union stages connected by direct data flow: x.f().g(), x | f | g, f(g(x)) (R-UNIT-1, lexically)."""
        parent = list(range(len(stages)))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        for a, sa in enumerate(stages):
            for b, sb in enumerate(stages):
                if a == b:
                    continue
                # nested: sa inside the argument list of sb
                if sb["start"] < sa["start"] and sa["end"] <= sb["end"] and sb["syntax"] != "subscript":
                    # only if sa is a whole argument (directly after '(' or ',') or starts the chain of one
                    first = self.t(sa["start"] - 1)
                    if first and first.t in ("(", ",") or self._chain_head_ok(sa, sb):
                        parent[find(a)] = find(b)
                # chained: sb starts right after sa ends (".", "|")
                nxt = self.t(sa["end"] + 1)
                if nxt and nxt.t in (".", "|", "|>") and sb["start"] in (sa["end"] + 2,) and sb["syntax"] in ("method", "pipe", "property"):
                    parent[find(a)] = find(b)
                if sb["syntax"] in ("method", "property", "pipe") and sb["start"] > sa["end"]:
                    # x.iter().map(...) with a non-candidate stage in between
                    j = sa["end"] + 1
                    ok = False
                    while j < sb["start"]:
                        x = self.toks[j]
                        if x.t in (".", "?.", "|"):
                            j += 1
                            continue
                        if x.k == "id" and self.t(j + 1) and self.t(j + 1).t == "(" and self.t(j + 1).pair is not None:
                            j = self.t(j + 1).pair + 1
                            continue
                        if x.k == "id" and self.t(j - 1) and self.t(j - 1).t == ".":
                            j += 1
                            continue
                        break
                    if j == sb["start"] and self.t(sb["start"] - 1).t in (".", "?.", "|") and sb["start"] - sa["end"] <= 8:
                        parent[find(a)] = find(b)
        groups = {}
        for a in range(len(stages)):
            groups.setdefault(find(a), []).append(stages[a])
        return [sorted(g, key=lambda s: (s["end"], -s["start"])) for g in groups.values()]

    def _chain_head_ok(self, sa, sb):
        first = self.t(sa["start"] - 1)
        if first and first.t in (".", "|"):
            # receiver expression starts after '(' or ',' within sb
            k = sa["start"] - 2
            while k > sb["start"] and self.toks[k].t not in ("(", ","):
                if self.toks[k].t in (")", "]") and self.toks[k].pair is not None:
                    k = self.toks[k].pair
                k -= 1
            return k > sb["start"] - 1 and self.toks[k].t in ("(", ",")
        return False

    def emit_chain(self, grp, header_idents):
        last = grp[-1]
        tok = self.toks[last["tok"]]
        stages = []
        for k, s in enumerate(grp):
            d = {"name": s["name"], "syntax": s["syntax"], "lvl": "P0",
                 "anchor": self.anchor(self.toks[s["tok"]])}
            if s.get("qualifier"):
                d["qualifier"] = s["qualifier"]
            if s.get("trailing"):
                d["trailing_closure"] = True
            if k > 0 and s["syntax"] in ("method", "pipe", "property"):
                d["receiver"] = f"stage:{k - 1}"
            stages.append(d)
        values = []
        first = grp[0]
        p = self.t(first["start"] - 1)
        if first["syntax"] in ("method", "property", "subscript") and first["syntax"] != "subscript" and p and p.t in (".", "?."):
            r = self.t(first["start"] - 2)
            if r and r.k == "id" and (self.t(r.i - 1) is None or self.t(r.i - 1).t not in (".", "::")):
                values.append({"vid": "v0", "expr": r.t, "lvl": "P0"})
                stages[0]["receiver"] = "v0"
        if first["syntax"] == "subscript":
            r = self.t(first["tok"] - 1)
            if r and r.k == "id":
                values.append({"vid": "v0", "expr": r.t, "lvl": "P0"})
                stages[0]["receiver"] = "v0"
        result = None
        for li, (ids, bs, be, hs, he) in header_idents.items():
            if hs <= tok.i <= he and grp[-1]["name"] in self.fe.size_names:
                result = {"use": "loop_bound", "in_loop_header": f"loop@{self.toks[li].line}", "lvl": "P0"}
        fid = self.emit(last["tok"], "chain", {"stages": stages, "lvl": "P0"}, ctx=self.context_of(tok.i), values=values or None,
                        result=result)
        return fid

    def emit(self, i, construct, body, ctx=None, values=None, result=None, token=None):
        t = self.toks[i]
        fid = self.new_id(construct)
        d = {"fact": "site", "id": fid, "lvl": "P0", "anchor": self.anchor(t, token), "construct": construct}
        fn = self.fn_fact(i)
        if fn:
            d["function"] = fn
        if ctx:
            d["context"] = ctx
        if values:
            d["values"] = values
        d[construct] = body
        if result:
            d["result"] = result
        self.sites.append(d)
        return fid

    def file_fact(self, included_by):
        heads = [txt.strip() for ln, txt in self.comments if ln <= 20]
        d = {"fact": "file", "path": self.rel, "language": self.lang, "lvl": "P0", "head_comments": heads}
        if included_by:
            d["included_by"] = sorted(included_by)
        return d


class FrontEnd:
    NAME, VERSION = "p0-lexical", "1"

    def __init__(self, lang):
        self.lang = lang
        self.table = Table(lang)
        names = set()
        for e in self.table.t["operations"]:
            for nm in e["names"]:
                if nm.startswith("$"):
                    continue
                names.add(nm)
        for c in self.table.t["collisions"]:
            names.update(c["names"])
        names.discard("[")
        self.names = names
        self.size_names = {nm for e in self.table.t["operations"] if e.get("canon14") for nm in e["names"]}

    def run(self, repo, out):
        files = []
        for dp, dns, fns in os.walk(repo):
            dns[:] = sorted(d for d in dns if not d.startswith("."))
            for f in sorted(fns):
                if f.endswith(EXT[self.lang]) and not (self.lang == "julia" and f == "check.jl" and False):
                    files.append(os.path.join(dp, f))
        incl = {}
        if self.lang == "cpp":
            for p in files:
                rel = os.path.relpath(p, repo).replace(os.sep, "/")
                with open(p, encoding="utf-8", errors="replace") as fh:
                    for line in fh:
                        m = re.match(r'\s*#\s*include\s*"([^"]+)"', line)
                        if m:
                            tgt = os.path.normpath(os.path.join(os.path.dirname(rel), m.group(1))).replace(os.sep, "/")
                            incl.setdefault(tgt, set()).add(rel)
        n_sites = 0
        with open(out, "w") as fo:
            fo.write(json.dumps({"fact": "run", "ir_version": "1", "front_end": {"name": self.NAME, "version": self.VERSION},
                                 "language": self.lang, "level": "P0"}) + "\n")
            for p in files:
                rel = os.path.relpath(p, repo).replace(os.sep, "/")
                fs = FileScan(self, p, rel)
                sites = fs.scan()
                fo.write(json.dumps(fs.file_fact(incl.get(rel)), ensure_ascii=False) + "\n")
                for s in sites:
                    fo.write(json.dumps(s, ensure_ascii=False) + "\n")
                n_sites += len(sites)
        return len(files), n_sites
