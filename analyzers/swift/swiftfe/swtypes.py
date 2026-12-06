"""Swift type spellings: canonical form and element type (used at P2 for declared types and at
P3/F for demangled compiler types).  Purely textual; no name resolution."""
import re

MODULE_PREFIXES = ("Swift.", "Foundation.", "_Concurrency.", "Swift._")
ELEMENT_OF = {
    "Array": 0, "ContiguousArray": 0, "ArraySlice": 0, "Set": 0, "Range": 0, "ClosedRange": 0,
    "CountableRange": 0, "PartialRangeFrom": 0, "StrideTo": 0, "StrideThrough": 0, "AsyncStream": 0,
    "AsyncThrowingStream": 0, "Slice": None, "UnsafeBufferPointer": 0, "UnsafeMutableBufferPointer": 0,
    "Deque": 0, "OrderedSet": 0, "Heap": 0, "InlineArray": 1, "EmptyCollection": 0, "CollectionOfOne": 0,
    "Repeated": 0, "UnfoldSequence": 0, "UnfoldFirstSequence": 0,
}


def split_args(s):
    """'A, B<C, D>, E' -> ['A', 'B<C, D>', 'E'] (balanced on <>, [], ())."""
    out, depth, cur = [], 0, ""
    for i, ch in enumerate(s):
        if ch in "<[(":
            depth += 1
        elif ch in ">])" and not (ch == ">" and i > 0 and s[i - 1] == "-"):   # `->` is not a bracket
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def _strip_modules(t):
    for p in MODULE_PREFIXES:
        t = re.sub(r"(?<![\w.])" + re.escape(p), "", t)
    return t


def canonical(spelled):
    """Desugar a Swift type spelling: [T] -> Array<T>, [K: V] -> Dictionary<K, V>, T? -> Optional<T>,
    strip inout/borrowing/consuming/any-attributes and the Swift module prefix."""
    if spelled is None:
        return None
    t = spelled.strip()
    t = re.sub(r"^(inout|borrowing|consuming|__owned|__shared)\s+", "", t)
    t = re.sub(r"^@\w+(\([^)]*\))?\s+", "", t)
    t = _strip_modules(t)
    return _canon(t)


def _canon(t):
    t = t.strip()
    if not t:
        return t
    if t.endswith("?") or t.endswith("!"):
        return f"Optional<{_canon(t[:-1])}>"
    if t.startswith("[") and t.endswith("]") and _balanced_outer(t, "[", "]"):
        inner = t[1:-1]
        parts = _split_top(inner, ":")
        if len(parts) == 2:
            return f"Dictionary<{_canon(parts[0])}, {_canon(parts[1])}>"
        return f"Array<{_canon(inner)}>"
    if t.startswith("(") and t.endswith(")") and _balanced_outer(t, "(", ")"):
        inner = t[1:-1]
        if "," not in inner and "->" not in t:
            return _canon(inner)
        return t
    m = re.match(r"^([\w.]+)<(.*)>$", t)
    if m and _balanced_outer(t[len(m.group(1)):], "<", ">"):
        args = ", ".join(_canon(a) for a in split_args(m.group(2)))
        return f"{m.group(1)}<{args}>"
    return t


def _balanced_outer(t, o, c):
    depth = 0
    for i, ch in enumerate(t):
        if ch == o:
            depth += 1
        elif ch == c and not (ch == ">" and i > 0 and t[i - 1] == "-"):
            depth -= 1
            if depth == 0 and i != len(t) - 1:
                return False
    return depth == 0


def _split_top(s, sep):
    out, depth, cur = [], 0, ""
    for i, ch in enumerate(s):
        if ch in "<[(":
            depth += 1
        elif ch in ">])" and not (ch == ">" and i > 0 and s[i - 1] == "-"):   # `->` is not a bracket
            depth -= 1
        if ch == sep and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [x.strip() for x in out]


def element(canon):
    """Element type of a canonical container type, when the spelling shows it."""
    if not canon:
        return None
    if canon in ("String", "Substring"):
        return "Character"
    if canon.endswith("UTF8View"):
        return "UInt8"
    m = re.match(r"^([\w.]+)<(.*)>$", canon)
    if not m:
        return None
    base = m.group(1).split(".")[-1]
    args = split_args(m.group(2))
    if base == "Dictionary" and len(args) == 2:
        return f"(key: {args[0]}, value: {args[1]})"
    if base == "OrderedDictionary" and len(args) == 2:
        return f"(key: {args[0]}, value: {args[1]})"
    idx = ELEMENT_OF.get(base)
    if idx is not None and idx < len(args):
        return args[idx]
    return None


INT_TYPES = {"Int", "Int8", "Int16", "Int32", "Int64", "UInt", "UInt8", "UInt16", "UInt32", "UInt64"}
FLOAT_TYPES = {"Double", "Float", "Float16", "Float80", "CGFloat"}
