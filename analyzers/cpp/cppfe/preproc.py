"""Lexical preprocessor structure (level P1: no macro expansion, no name resolution).

* conditional regions (`#if`/`#ifdef`/`#ifndef` ... `#elif`/`#else` ... `#endif`), with the include guard recognised,
  for `context.conditional` (F7) and for recovering statements split across branches (F-PREPROC);
* parse variants that keep the byte offsets of the file: only the first branch of every conditional group, or only
  the second (the `#else`/first `#elif` branch where one exists);
* bare macro invocations at file scope without a semicolon (`CDT_ENSURE_PRECISE_MATH_FOR_CONSTRUCTIONS` before
  `namespace CDT {`), which make tree-sitter swallow the rest of the file into one function definition.
"""
import re

_DIR = re.compile(rb"^[ \t]*#[ \t]*(if|ifdef|ifndef|elif|elifdef|elifndef|else|endif)\b(.*)$")
_BARE_MACRO = re.compile(rb"^[ \t]*([A-Z_][A-Z0-9_]{3,})[ \t]*(\([^;{}]*\))?[ \t]*(//[^\n]*)?$")
_DECL_START = re.compile(rb"^[ \t]*(namespace|class|struct|template|typedef|using|extern|static|inline|enum|union|"
                         rb"void|int|bool|char|unsigned|const|constexpr|auto|std::|[A-Za-z_][\w:<>]*[ \t]+[A-Za-z_*&])")


def _lines(data):
    """[(start_byte, end_byte_excl_newline)] per physical line."""
    out, pos = [], 0
    for line in data.split(b"\n"):
        out.append((pos, pos + len(line)))
        pos += len(line) + 1
    return out


def groups(data):
    """Conditional groups: [{"branches": [(first_line, last_line)], "directives": [line...], "guard": bool}],
    lines 1-based; a branch's lines are the lines strictly between its directive and the next one."""
    lines = data.split(b"\n")
    stack, out = [], []
    i = 0
    n = len(lines)
    while i < n:
        ln = lines[i]
        j = i
        while ln.endswith(b"\\") and j + 1 < n:      # continued directive
            j += 1
            ln = ln[:-1] + lines[j]
        m = _DIR.match(ln)
        if m:
            kw = m.group(1)
            if kw in (b"if", b"ifdef", b"ifndef"):
                stack.append({"directives": [i + 1], "kinds": [kw.decode()], "cond": [m.group(2).strip()], "end": None})
            elif stack and kw in (b"elif", b"elifdef", b"elifndef", b"else"):
                stack[-1]["directives"].append(i + 1)
                stack[-1]["kinds"].append(kw.decode())
                stack[-1]["cond"].append(m.group(2).strip())
            elif stack and kw == b"endif":
                g = stack.pop()
                g["directives"].append(i + 1)
                d = g["directives"]
                g["branches"] = [(d[k] + 1, d[k + 1] - 1) for k in range(len(d) - 1)]
                g["depth"] = len(stack)
                out.append(g)
        i = j + 1
    # include guard: the outermost #ifndef X / #define X spanning the file, with nothing but comments outside
    for g in out:
        g["guard"] = False
        if g["depth"] == 0 and g["kinds"] == ["ifndef"] and len(g["branches"]) == 1:
            name = g["cond"][0].split()[0] if g["cond"][0].split() else b""
            first = g["branches"][0][0]
            nxt = lines[first - 1] if first - 1 < n else b""
            if name and re.match(rb"^[ \t]*#[ \t]*define[ \t]+" + re.escape(name) + rb"\b", nxt):
                before = b"\n".join(lines[:g["directives"][0] - 1])
                after = b"\n".join(lines[g["directives"][-1]:])
                if not _code_outside_comments(before) and not _code_outside_comments(after):
                    g["guard"] = True
    return out


def _code_outside_comments(b):
    t = re.sub(rb"/\*.*?\*/", b"", b, flags=re.S)
    t = re.sub(rb"//[^\n]*", b"", t)
    return bool(t.strip())


def conditional_lines(gs):
    """Set of line numbers inside a branch of conditional compilation (include guards excluded)."""
    out = set()
    for g in gs:
        if g["guard"]:
            continue
        for a, b in g["branches"]:
            out.update(range(a, b + 1))
    return out


def blank(data, ranges):
    """Replace every byte of the given 1-based inclusive line ranges by a space (newlines kept)."""
    if not ranges:
        return data
    buf = bytearray(data)
    lines = _lines(data)
    for a, b in ranges:
        for ln in range(a, b + 1):
            if 1 <= ln <= len(lines):
                s, e = lines[ln - 1]
                for k in range(s, e):
                    buf[k] = 0x20
    return bytes(buf)


MAX_BRANCH_LINES = 300      # only short groups are split into variants (statements split across branches)


def variant(data, gs, which):
    """`first`: keep the first branch of every group (blank the others); `second`: keep the second branch where
    a group has one (blank the first and the rest), else the first. Include guards are left alone."""
    ranges, dirs_blank = [], []
    for g in gs:
        if g["guard"] or len(g["branches"]) < 2 or any(b - a > MAX_BRANCH_LINES for a, b in g["branches"]):
            continue
        keep = 0 if which == "first" else 1
        for k, br in enumerate(g["branches"]):
            if k != keep and br[0] <= br[1]:
                ranges.append(br)
        directives = [(d, d) for d in g["directives"]]
        # the group's directive lines go too, so that the kept branch reads as plain code
        dirs_blank.extend(directives)
    return blank(data, ranges + dirs_blank), ranges


def neutralize_bare_macros(data):
    """Blank file-scope lines that hold only an upper-case macro invocation without `;` when the next code line
    starts a declaration (tree-sitter would otherwise read `MACRO namespace X {` as a function definition)."""
    lines = data.split(b"\n")
    ranges = []
    depth = 0
    for i, ln in enumerate(lines):
        if depth == 0 and _BARE_MACRO.match(ln) and not ln.lstrip().startswith(b"#"):
            j = i + 1
            while j < len(lines) and (not lines[j].strip() or lines[j].lstrip().startswith((b"//", b"/*", b"*"))):
                j += 1
            if j < len(lines) and _DECL_START.match(lines[j]) and not lines[j].lstrip().startswith(b"#"):
                ranges.append((i + 1, i + 1))
        s = re.sub(rb'"(\\.|[^"\\])*"|\'(\\.|[^\'\\])*\'|//.*$', b"", ln)
        depth += s.count(b"{") - s.count(b"}")
        if depth < 0:
            depth = 0
    return blank(data, ranges), ranges
