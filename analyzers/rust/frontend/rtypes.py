"""Type spellings: canonical form and element type of a Rust type as written or as printed by rustc.

`canonical` follows ir.md section 5.4: no references, `mut` or lifetimes, except that a slice
reference `&[T]` and `&str` stay as they are (they are their own structures); module paths are
dropped (`std::vec::Vec<i32>` -> `Vec<i32>`) so that the spec tables match on the type name.
These are spelling normalisations only; no type is inferred here.
"""
import re

_LIFETIME = re.compile(r"'[A-Za-z_][A-Za-z0-9_]*\s*|'_\s*")
_PATH = re.compile(r"\b(?:[A-Za-z_][A-Za-z0-9_]*::)+(?=[A-Za-z_<])")
_DYNPRINT = re.compile(r"\{closure@[^}]*\}")


def split_args(s):
    """Split a comma-separated generic argument list at depth 0."""
    out, depth, cur = [], 0, []
    for ch in s:
        if ch in "<([{":
            depth += 1
        elif ch in ">)]}":
            depth -= 1
        if ch == "," and depth == 0:
            out.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    if "".join(cur).strip():
        out.append("".join(cur).strip())
    return out


def clean(t):
    """Remove lifetimes, `dyn` spacing artefacts, closure spellings and module paths."""
    if t is None:
        return None
    t = _DYNPRINT.sub("{closure}", t)
    t = _LIFETIME.sub("", t)
    t = t.replace("&mut ", "&mut ").strip()
    # `<Foo as Trait>::Assoc` qualified paths keep their shape but lose module prefixes
    t = _PATH.sub("", t)
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"\s*([<>\[\](),;])\s*", r"\1", t)
    t = t.replace(",", ", ").replace(";", "; ")
    t = re.sub(r"&\s+", "&", t)
    t = t.replace("&mut", "&mut ").replace("&mut  ", "&mut ")
    return t.strip()


def strip_refs(t):
    """Canonical type: drop leading `&`, `&mut`, `mut`, `*const`, `*mut` unless the referent is a slice or str."""
    t = clean(t)
    if t is None:
        return None
    while True:
        m = re.match(r"^(&mut |&|mut )(.*)$", t)
        if not m:
            break
        rest = m.group(2).strip()
        if rest.startswith("[") and not re.match(r"^\[.*;\s*[^\]]+\]$", rest):
            # &[T] / &mut [T] are slice views; keep one `&` (the table distinguishes &mut [T])
            return ("&mut " if m.group(1) == "&mut " else "&") + rest
        if rest == "str":
            return "&str"
        t = rest
    return t


def head_and_args(t):
    """`Vec<i32>` -> ("Vec", ["i32"]); `[i32; 3]` -> ("[;]", ["i32", "3"]); `&[i32]` -> ("&[]", ["i32"])."""
    t = t.strip()
    m = re.match(r"^(&mut |&)?\[(.*)\]$", t)
    if m:
        inner = m.group(2)
        parts = split_args(inner.replace(";", ","))
        if len(parts) == 2 and ";" in inner:
            return "[;]", parts
        return ("&[]" if m.group(1) else "[]"), parts
    if t.startswith("(") and t.endswith(")"):
        return "()", split_args(t[1:-1])
    m = re.match(r"^([A-Za-z_][A-Za-z0-9_:]*)\s*<(.*)>$", t)
    if m:
        return m.group(1).split("::")[-1], split_args(m.group(2))
    return t.split("::")[-1], []


# Containers whose element (Iterator::Item of `into_iter` on a borrow, by value for the
# element type) is a type argument: name -> how to compute the element spelling.
_ELEM_FIRST = {"Vec", "VecDeque", "LinkedList", "HashSet", "BTreeSet", "BinaryHeap", "SmallVec", "IndexSet",
               "Box", "Rc", "Arc", "Range", "RangeInclusive", "RangeFrom", "Iter", "IterMut", "IntoIter",
               "Option"}
_ELEM_PAIR = {"HashMap", "BTreeMap", "IndexMap"}


def element_of(canonical):
    """Element type spelled, when the type spelling shows it; None otherwise."""
    if not canonical:
        return None
    h, args = head_and_args(canonical)
    if h in ("[;]", "&[]", "[]") and args:
        return args[0]
    if h in ("String", "&str", "str"):
        return "char"
    if h in _ELEM_PAIR and len(args) >= 2:
        return "(%s, %s)" % (args[0], args[1])
    if h == "SmallVec" and args:
        inner = head_and_args(args[0])
        if inner[0] == "[;]" and inner[1]:
            return inner[1][0]
    if h in _ELEM_FIRST and args:
        if h in ("Box", "Rc", "Arc"):
            return element_of(args[0])
        return args[0]
    return None


def type_fact(spelled, via, lvl, generic_param=None, canonical=None):
    can = canonical if canonical is not None else strip_refs(spelled)
    f = {"spelled": spelled, "canonical": can, "via": via, "lvl": lvl}
    el = element_of(can)
    if el:
        f["element"] = el
    if generic_param:
        f["generic_param"] = generic_param
    return {k: v for k, v in f.items() if v is not None}


INT_TYPES = {"i8", "i16", "i32", "i64", "i128", "isize", "u8", "u16", "u32", "u64", "u128", "usize"}
FLOAT_TYPES = {"f32", "f64"}


def literal_type(text):
    """Type spelling of a literal as written: suffix if present, else rustc's `{integer}`/`{float}`."""
    t = text.replace("_", "")
    m = re.search(r"(i8|i16|i32|i64|i128|isize|u8|u16|u32|u64|u128|usize|f32|f64)$", t)
    if m and not t.startswith("0x") or (m and t.startswith("0x") and m.group(1)[0] in "iu"):
        return m.group(1)
    if re.match(r"^[0-9][0-9]*\.[0-9]*([eE][+-]?[0-9]+)?$", t) or re.match(r"^[0-9]+[eE][+-]?[0-9]+$", t):
        return "{float}"
    if re.match(r"^(0x[0-9a-fA-F]+|0o[0-7]+|0b[01]+|[0-9]+)$", t):
        return "{integer}"
    if t in ("true", "false"):
        return "bool"
    if t.startswith('"') or t.startswith('r"') or t.startswith("r#"):
        return "&str"
    if t.startswith("'"):
        return "char"
    return None
