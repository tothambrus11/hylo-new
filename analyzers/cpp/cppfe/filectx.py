"""Per-file facts that need no parser (spec v2): language by R-LANG, in-scope code lines, and the
file-level context decided by the codebook's path and head-comment rules (R-CTX-ROLE, R-CTX-VENDOR,
R-CTX-GEN, v2 wording).

These are the facts the region frame (main-study/region-frame.md section 2) and the eligibility
screen (pilot/run-protocol.md section 2, E7/E4/E12) need. Everything here is lexical (level P0).
"""
import os
import re

# ---------------------------------------------------------------- R-LANG-1 (codebook section 0.3)
LANG_EXT = {}
for _e in (".cpp", ".cc", ".cxx", ".c++", ".cp", ".hpp", ".hh", ".hxx", ".h++", ".ipp", ".tpp", ".inl", ".ixx",
           ".cppm", ".ino"):
    LANG_EXT[_e] = "cpp"
LANG_EXT.update({".c": "c", ".m": "objc", ".mm": "objcpp", ".cu": "other", ".cuh": "other", ".rs": "rust",
                 ".swift": "swift", ".jl": "julia"})
# extensions the walk has to look at at all (everything else is `other` without being read)
CANDIDATE_EXT = set(LANG_EXT) | {".h"}

# R-LANG-2: C++-only tokens outside comments and string literals
_CXX_WORDS = re.compile(rb"\b(?:namespace|template|class|typename|constexpr|nullptr)\b|"
                        rb"\b(?:public|private|protected)\s*:(?!:)|::")
STD_CXX_HEADERS = {
    "algorithm", "any", "array", "atomic", "barrier", "bit", "bitset", "cassert", "cctype", "cerrno", "cfenv",
    "cfloat", "charconv", "chrono", "cinttypes", "climits", "clocale", "cmath", "codecvt", "compare", "complex",
    "concepts", "condition_variable", "coroutine", "csetjmp", "csignal", "cstdarg", "cstddef", "cstdint", "cstdio",
    "cstdlib", "cstring", "ctime", "cuchar", "cwchar", "cwctype", "deque", "exception", "execution", "expected",
    "filesystem", "flat_map", "flat_set", "format", "forward_list", "fstream", "functional", "future", "generator",
    "initializer_list", "iomanip", "ios", "iosfwd", "iostream", "istream", "iterator", "latch", "limits", "list",
    "locale", "map", "mdspan", "memory", "memory_resource", "mutex", "new", "numbers", "numeric", "optional",
    "ostream", "print", "queue", "random", "ranges", "ratio", "regex", "scoped_allocator", "semaphore", "set",
    "shared_mutex", "source_location", "span", "spanstream", "sstream", "stack", "stacktrace", "stdexcept",
    "stdfloat", "stop_token", "streambuf", "string", "string_view", "strstream", "syncstream", "system_error",
    "thread", "tuple", "type_traits", "typeindex", "typeinfo", "unordered_map", "unordered_set", "utility",
    "valarray", "variant", "vector", "version"}
_STD_INCLUDE = re.compile(rb"^[ \t]*#[ \t]*include[ \t]*<([A-Za-z_]+)>", re.M)


def strip_comments_strings(data: bytes, keep_strings=False, comment_spans=None):
    """C/C++ text with comments (and, unless keep_strings, string and character literals) replaced by
    spaces; newlines are kept so that line numbers do not move. Raw strings R"d(...)d" are handled."""
    out = bytearray(data)
    i, n = 0, len(data)
    while i < n:
        c = data[i]
        if c == 0x2F and i + 1 < n and data[i + 1] == 0x2F:          # // comment (with line splices)
            j = i
            while j < n and data[j] != 0x0A:
                if data[j] == 0x5C and j + 1 < n and data[j + 1] == 0x0A:
                    j += 2
                    continue
                j += 1
            if comment_spans is not None:
                comment_spans.append((i, j))
            for k in range(i, j):
                if out[k] != 0x0A:
                    out[k] = 0x20
            i = j
        elif c == 0x2F and i + 1 < n and data[i + 1] == 0x2A:        # /* comment */
            j = data.find(b"*/", i + 2)
            j = n if j < 0 else j + 2
            if comment_spans is not None:
                comment_spans.append((i, j))
            for k in range(i, j):
                if out[k] != 0x0A:
                    out[k] = 0x20
            i = j
        elif c == 0x52 and i + 1 < n and data[i + 1] == 0x22 and (i == 0 or not _ident(data[i - 1])):  # R"d( )d"
            m = re.match(rb'R"([^()\\ \t\n]{0,16})\(', data[i:i + 20])
            if not m:
                i += 1
                continue
            end = b")" + m.group(1) + b'"'
            j = data.find(end, i + m.end())
            j = n if j < 0 else j + len(end)
            if not keep_strings:
                for k in range(i, j):
                    if out[k] != 0x0A:
                        out[k] = 0x20
            i = j
        elif c in (0x22, 0x27):                                      # "..." or '...'
            if c == 0x27 and i > 0 and _hexdigit(data[i - 1]) and i + 1 < n and _hexdigit(data[i + 1]):
                i += 1                                               # digit separator 1'000
                continue
            j = i + 1
            while j < n and data[j] != c and data[j] != 0x0A:
                j += 2 if data[j] == 0x5C else 1
            j = min(j + 1, n)
            if not keep_strings:
                for k in range(i + 1, max(i + 1, j - 1)):
                    if out[k] != 0x0A:
                        out[k] = 0x20
            i = j
        else:
            i += 1
    return bytes(out)


def _ident(b):
    return b == 0x5F or 0x30 <= b <= 0x39 or 0x41 <= b <= 0x5A or 0x61 <= b <= 0x7A


def _hexdigit(b):
    return 0x30 <= b <= 0x39 or 0x41 <= b <= 0x46 or 0x61 <= b <= 0x66


def has_cxx_token(data: bytes, stripped: bytes = None):
    s = stripped if stripped is not None else strip_comments_strings(data)
    if _CXX_WORDS.search(s):
        return True
    for m in _STD_INCLUDE.finditer(s):
        if m.group(1).decode() in STD_CXX_HEADERS:
            return True
    return False


def ext_of(rel):
    base = rel.rsplit("/", 1)[-1]
    if "." not in base:
        return ""
    return "." + base.rsplit(".", 1)[-1].lower()


def language_of(rel, data=None, repo_has_c=False, stripped=None):
    """(language, basis) by R-LANG-1/2. `data` is needed only for `.h` files."""
    e = ext_of(rel)
    if e == ".h":
        if data is not None and has_cxx_token(data, stripped):
            return "cpp", "header_rule"
        return ("c" if repo_has_c else "cpp"), "header_rule"
    if e == ".swift" and rel.lower().endswith(".swiftinterface"):
        return "other", "extension"
    return LANG_EXT.get(e, "other"), "extension"


def repo_has_c_files(paths):
    return any(ext_of(p) == ".c" for p in paths)


# ---------------------------------------------------------------- code lines
def code_lines(data: bytes, stripped: bytes = None):
    """1-based numbers of lines that hold code (non-blank after comments are removed)."""
    s = stripped if stripped is not None else strip_comments_strings(data, keep_strings=True)
    return [i + 1 for i, line in enumerate(s.split(b"\n")) if line.strip()]


def nonblank_lines(data: bytes):
    return sum(1 for line in data.split(b"\n") if line.strip())


def rle(lines):
    """[[start, end], ...] inclusive runs of consecutive line numbers."""
    out = []
    for x in lines:
        if out and out[-1][1] == x - 1:
            out[-1][1] = x
        else:
            out.append([x, x])
    return out


# ---------------------------------------------------------------- R-CTX-ROLE / VENDOR / GEN (v2)
TEST_SEG = {"test", "tests", "testing", "spec", "__tests__", "unittest", "unittests"}
TEST_FILE = [re.compile(p, re.I) for p in (r".*_test\.[^/]*$", r".*_tests\.[^/]*$", r"^test_.*\.[^/]*$",
                                            r".*tests\.swift$", r".*_unittest\.[^/]*$")]
BENCH_SEG = {"bench", "benches", "benchmark", "benchmarks"}
EX_SEG = {"example", "examples", "samples", "sample", "demo", "demos", "tutorial", "tutorials"}
DOC_SEG = {"docs", "doc"}
VENDOR_SEG = {"vendor", "third_party", "third-party", "thirdparty", "external", "extern", "deps", "node_modules",
              "pods", "carthage", "contrib", "3rdparty", "extlibs"}
VERSIONED_DIR = re.compile(r"^[A-Za-z][A-Za-z0-9_.+]*[-_]v?[0-9]+([._][0-9]+)+$")
GEN_NAMES = [re.compile(p, re.I) for p in (r".*\.pb\.(cc|h)$", r".*_pb2\..*", r".*\.g\..*", r".*_generated\..*",
                                            r".*\.generated\.swift$")]
GEN_DIRS = {"build", "target", ".build", "out"}
GEN_RE = re.compile(r"generated", re.I)
GEN_CO = re.compile(r"do not edit|automatically|@generated", re.I)
GEN_BY = re.compile(r"generated\s+by\s+(?:the\s+)?[A-Za-z_][\w.+-]*", re.I)


def code_role(rel):
    segs = rel.split("/")
    dirs, name = [s.lower() for s in segs[:-1]], segs[-1]
    if any(d in TEST_SEG for d in dirs) or any(p.match(name) for p in TEST_FILE):
        return "test"
    if any(d in BENCH_SEG for d in dirs):
        return "bench"
    if any(d in EX_SEG or d.endswith(".playground") for d in dirs):
        return "example"
    if name in ("build.rs", "Package.swift", "CMakeLists.txt") or rel.endswith("deps/build.jl"):
        return "build"
    if any(d in DOC_SEG for d in dirs):
        return "doc"
    return "src"


def vendored(rel, is_submodule=False):
    segs = rel.split("/")[:-1]
    low = [s.lower() for s in segs]
    if is_submodule:
        return True
    if ".build/checkouts" in rel.lower():
        return True
    if rel.endswith("deps/build.jl"):
        return False
    return any(s in VENDOR_SEG for s in low) or any(VERSIONED_DIR.match(s) for s in segs)


def generated(rel, head_comments):
    for c in head_comments or []:
        if (GEN_RE.search(c) and GEN_CO.search(c)) or GEN_BY.search(c):
            return True
    name = rel.rsplit("/", 1)[-1]
    if any(p.match(name) for p in GEN_NAMES):
        return True
    dirs = [s.lower() for s in rel.split("/")[:-1]]
    if any(d in GEN_DIRS or d.startswith("cmake-build-") for d in dirs):
        return True
    return False


_COMMENT_RE = re.compile(rb"//[^\n]*|/\*.*?\*/", re.S)


def head_comments_lexical(data: bytes, nlines=20):
    """Text of every comment that starts within the first `nlines` lines (lexical; used when no tree)."""
    limit = _nth_newline(data, nlines)
    spans = []
    strip_comments_strings(data[: limit + 65536], comment_spans=spans)
    return [data[i:j].decode("utf-8", "replace") for i, j in spans if i < limit]


def _nth_newline(data, n):
    pos = -1
    for _ in range(n):
        pos = data.find(b"\n", pos + 1)
        if pos < 0:
            return len(data)
    return pos + 1


def file_context(rel, data, repo_has_c, is_submodule=False, head_comments=None):
    """All lexical per-file facts in one dict (used by the file fact and by the eligibility screen)."""
    stripped_s = strip_comments_strings(data, keep_strings=False)
    lang, basis = language_of(rel, data, repo_has_c, stripped_s)
    hc = head_comments if head_comments is not None else head_comments_lexical(data)
    cl = code_lines(data, strip_comments_strings(data, keep_strings=True))
    return {"language": lang, "language_basis": basis, "code_lines": cl, "nonblank_lines": nonblank_lines(data),
            "code_role": code_role(rel), "vendored": vendored(rel, is_submodule), "generated": generated(rel, hc),
            "head_comments": hc}


def list_candidate_files(repo, skip_dirs=(".git", ".hg", ".svn")):
    """Every file whose extension R-LANG-1 can map to one of the four languages or to c/objc/objcpp/cuda,
    plus `.h`, as repository-relative '/' paths (symlinked directories are not followed)."""
    out = []
    for dirpath, dirnames, filenames in os.walk(repo, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in skip_dirs)
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, repo).replace(os.sep, "/")
            if ext_of(rel) in CANDIDATE_EXT and os.path.isfile(full) and not os.path.islink(full):
                out.append(rel)
    return sorted(out)
