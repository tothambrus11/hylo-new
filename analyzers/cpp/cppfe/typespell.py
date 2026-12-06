"""Type spelling helpers: canonical form (ir.md section 5.4) and element type.

`canonical` is "the resolved type written in the language's usual spelling without
references, const, ... ". For declared types (P2) it is derived from the spelling plus the
file's own aliases and using-directives; for compiler types (P3/F) from Clang's canonical
spelling with library-internal noise removed (inline namespaces, default template arguments).
"""
import re

CV_RE = re.compile(r"\b(const|volatile|constexpr|mutable|static|inline|thread_local|extern|register|typename)\b")
SINGLE_ELEMENT = {"vector", "deque", "list", "forward_list", "set", "multiset", "unordered_set", "unordered_multiset",
                  "array", "span", "valarray", "basic_string", "basic_string_view", "initializer_list", "priority_queue",
                  "stack", "queue", "istream_iterator", "istream_view", "basic_istream_view", "iota_view", "SmallVector",
                  "optional"}
MAP_LIKE = {"map", "multimap", "unordered_map", "unordered_multimap"}
DEFAULT_ARGS = re.compile(r"^(std::allocator<.*>|std::char_traits<.*>|std::less<.*>|std::hash<.*>|std::equal_to<.*>|"
                          r"std::default_delete<.*>|std::dynamic_extent|18446744073709551615UL|18446744073709551615|"
                          r"std::deque<.*>|std::vector<.*>|std::pmr::polymorphic_allocator<.*>)$")


def split_template(s):
    """'std::vector<int, A<b>>' -> ('std::vector', ['int', 'A<b>']); no template -> (s, None)."""
    s = s.strip()
    i = s.find("<")
    if i < 0 or not s.endswith(">"):
        return s, None
    head, inner = s[:i].strip(), s[i + 1:-1]
    args, depth, cur = [], 0, ""
    for ch in inner:
        if ch in "<([{":
            depth += 1
        elif ch in ">)]}":
            depth -= 1
        if ch == "," and depth == 0:
            args.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        args.append(cur.strip())
    return head, args


def join_template(head, args):
    if args is None:
        return head
    inner = ", ".join(args)
    if inner.endswith(">"):
        inner += " "
    return f"{head}<{inner}>".replace("> >", ">>")


def squash(s):
    s = re.sub(r"\s+", " ", s.strip())
    s = re.sub(r"\s*([<>,*&\[\]()])\s*", r"\1", s)
    s = s.replace(",", ", ")
    return s


def _top_level(s, fn):
    """Apply fn to the parts of s outside template brackets."""
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch == "<":
            if depth == 0:
                out.append(fn(cur))
                cur = ""
            depth += 1
            cur += ch
            continue
        if ch == ">":
            depth -= 1
            cur += ch
            if depth == 0:
                out.append(cur)
                cur = ""
            continue
        cur += ch
    out.append(fn(cur) if depth == 0 else cur)
    return "".join(out)


def strip_cv_ref(s):
    """Remove top-level references, cv-qualifiers and storage specifiers; keep pointer stars and template args."""
    s = squash(s)
    s = re.sub(r"(&&|&)$", "", s).strip()

    def f(part):
        part = re.sub(r"\*\s*const\b", "*", part)
        return CV_RE.sub("", part)
    s = _top_level(s, f)
    s = re.sub(r"^(class|struct|enum|union)\s+", "", s.strip())
    return squash(s)


def clean_compiler_spelling(s):
    """Clang canonical spelling -> usual spelling (no inline namespaces, no default args)."""
    s = s.replace("std::__cxx11::", "std::").replace("std::__1::", "std::").replace("__gnu_cxx::", "__gnu_cxx::")
    s = strip_cv_ref(s)
    return _drop_defaults(s)


def _drop_defaults(s):
    head, args = split_template(s)
    if args is None:
        return s
    args = [_drop_defaults(strip_cv_keep_const(a)) for a in args]
    base = head.split("::")[-1]
    while len(args) > 1 and DEFAULT_ARGS.match(args[-1]):
        args.pop()
    if base == "span" and len(args) == 2 and args[1] in ("18446744073709551615UL", "18446744073709551615", "std::dynamic_extent"):
        args = args[:1]
    out = join_template(head, args)
    if out in ("std::basic_string<char>",):
        return "std::string"
    if out in ("std::basic_string_view<char>",):
        return "std::string_view"
    if out == "std::basic_string<wchar_t>":
        return "std::wstring"
    return out


def strip_cv_keep_const(a):
    # template arguments keep their own const (std::span<const int>) but lose refs/space noise
    return squash(a)


def element_of(canonical):
    """Element type of a container type spelling, when the spelling shows it."""
    if not canonical:
        return None
    c = canonical.strip()
    m = re.match(r"^(.*?)\[[^\]]*\]$", c)
    if m:
        return m.group(1).strip()
    if c in ("std::string", "std::string_view", "char*", "string", "string_view"):
        return "char"
    if c in ("std::wstring",):
        return "wchar_t"
    if c.endswith("*") and not c.endswith("**"):
        return re.sub(r"^const\s+", "", c[:-1].strip())
    head, args = split_template(c)
    if not args:
        return None
    base = head.split("::")[-1]
    if base == "__normal_iterator" and args:
        return element_of(args[0])
    if base == "subrange" and args:
        it = args[0]
        m = re.match(r"^(.*)::(const_)?iterator$", it)
        if m:
            return element_of(m.group(1))
        return element_of(it)
    if base in SINGLE_ELEMENT:
        a0 = args[0]
        a0 = re.sub(r"^const\s+", "", a0)
        return a0
    if base in MAP_LIKE and len(args) >= 2:
        return f"std::pair<const {args[0]}, {args[1]}>"
    return None


def is_pointer(canonical):
    return bool(canonical) and canonical.rstrip().endswith("*")


FUNDAMENTAL = {"int", "unsigned", "unsigned int", "signed", "signed int", "short", "unsigned short", "long",
               "unsigned long", "long long", "unsigned long long", "char", "signed char", "unsigned char", "wchar_t",
               "char8_t", "char16_t", "char32_t", "bool", "float", "double", "long double", "void", "std::size_t",
               "size_t", "ssize_t", "ptrdiff_t", "int8_t", "int16_t", "int32_t", "int64_t", "uint8_t", "uint16_t",
               "uint32_t", "uint64_t", "intptr_t", "uintptr_t", "std::int8_t", "std::int16_t", "std::int32_t",
               "std::int64_t", "std::uint8_t", "std::uint16_t", "std::uint32_t", "std::uint64_t", "byte"}
