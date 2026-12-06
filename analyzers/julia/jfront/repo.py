"""Run the syntax front end over a checkout: file discovery, include graph, submodules, level filter.

Reads the checkout only; writes nothing inside it; runs no project code; needs no network.
"""
import json
import os
import re
import time

from .syntax import analyse_file, FRONT_END
from .table import JTable

LEVELS = ["P0", "P1", "P2", "P3", "F"]
RANK = {l: i for i, l in enumerate(LEVELS)}
SKIP_DIRS = {".git", ".svn", ".hg", "node_modules", ".julia"}


def find_files(repo):
    out = []
    for dp, dns, fns in os.walk(repo, followlinks=False):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS and not os.path.islink(os.path.join(dp, d)))
        for fn in sorted(fns):
            if fn.endswith(".jl"):
                full = os.path.join(dp, fn)
                if os.path.islink(full):
                    continue
                out.append(os.path.relpath(full, repo).replace(os.sep, "/"))
    return out


def submodule_paths(repo):
    p = os.path.join(repo, ".gitmodules")
    if not os.path.exists(p):
        return []
    out = []
    with open(p, errors="replace") as f:
        for line in f:
            m = re.match(r"\s*path\s*=\s*(.+?)\s*$", line)
            if m:
                out.append(m.group(1).strip("/"))
    return out


INCLUDE_RE = re.compile(rb'^\s*include\(\s*"([^"]+)"\s*\)', re.M)


def include_graph(repo, files):
    """included path -> [including paths], from lexical `include("...")` lines (relative to the includer)."""
    fset = set(files)
    inc = {}
    for f in files:
        try:
            data = open(os.path.join(repo, f), "rb").read()
        except OSError:
            continue
        for m in INCLUDE_RE.finditer(data):
            target = os.path.normpath(os.path.join(os.path.dirname(f), m.group(1).decode("utf-8", "replace"))).replace(os.sep, "/")
            if target in fset:
                inc.setdefault(target, []).append(f)
    return inc


_P0 = None


def p0_rescue(repo, rel, fa, file_no):
    """Fallback for tree-sitter error regions (README, "parser"): the shared lexical front end's facts
    whose anchor lies on a line inside an ERROR/MISSING node of the tree, re-labelled for this file.
    They carry only P0 information (anchor, construct, stage names, loop keyword)."""
    global _P0
    regions = []
    for e in fa.src.error_nodes():
        regions.append((e.start_point[0] + 1, e.end_point[0] + 1))
    if not regions:
        return []
    try:
        if _P0 is None:
            import sys
            common = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "common")
            if common not in sys.path:
                sys.path.insert(0, os.path.abspath(common))
            from p0.frontend import FrontEnd
            _P0 = FrontEnd("julia")
        from p0.frontend import FileScan
        sites = FileScan(_P0, os.path.join(repo, rel), rel).scan()
    except Exception:
        return []
    taken = {(s.fact["anchor"]["line"], s.fact["anchor"]["col"]) for s in fa.sites if "anchor" in s.fact}
    out = []
    for i, x in enumerate(sites):
        a = x.get("anchor") or {}
        ln = a.get("line", 0)
        if not any(lo <= ln <= hi for lo, hi in regions) or (ln, a.get("col")) in taken:
            continue
        x = dict(x)
        x["id"] = f"j{file_no}-r{i}"
        x["x_fallback"] = "p0-lexical: anchor inside a tree-sitter error region"
        out.append(x)
    return out


def level_filter(obj, inherited, level):
    """The engine's level filter (ir.md section 3), applied when writing a single-level facts file."""
    if isinstance(obj, dict):
        lv = obj.get("lvl", inherited)
        if lv is not None and RANK[lv] > RANK[level]:
            return None
        out = {}
        for k, v in obj.items():
            fv = level_filter(v, lv, level)
            if fv is None and isinstance(v, dict):
                continue
            out[k] = fv
        return out
    if isinstance(obj, list):
        res = []
        for x in obj:
            fx = level_filter(x, inherited, level)
            if fx is None and isinstance(x, dict):
                continue
            res.append(fx)
        return res
    return obj


LANG_EXT = {".cpp": "cpp", ".cc": "cpp", ".cxx": "cpp", ".c++": "cpp", ".cp": "cpp", ".hpp": "cpp", ".hh": "cpp",
            ".hxx": "cpp", ".h++": "cpp", ".ipp": "cpp", ".tpp": "cpp", ".inl": "cpp", ".ixx": "cpp", ".cppm": "cpp",
            ".ino": "cpp", ".h": "h", ".c": "c", ".m": "objc", ".mm": "objcpp", ".cu": "other", ".cuh": "other",
            ".rs": "rust", ".swift": "swift", ".jl": "julia"}
SIZE_CAP = 1_000_000            # D-023 file-size cap (bytes)
DATA_LIKE_MIN = 256_000         # files at least this large are tested for being data rather than code
UNIT_TIME_LIMIT = 300           # seconds, P1 and P2 together (one pass writes both levels)
FILE_TIME_LIMIT = 120           # seconds for one file


def language_files(repo):
    """Every regular file of the checkout whose extension R-LANG-1 names (any language), with its language as the
    front end sees it (`.h` -> 'h': R-LANG-2 is the engine's; reported as `other` with a note)."""
    out = []
    for dp, dns, fns in os.walk(repo, followlinks=False):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS and not os.path.islink(os.path.join(dp, d)))
        for fn in sorted(fns):
            ext = os.path.splitext(fn)[1].lower()
            if ext in LANG_EXT:
                full = os.path.join(dp, fn)
                if os.path.islink(full) or not os.path.isfile(full):
                    continue
                out.append((os.path.relpath(full, repo).replace(os.sep, "/"), LANG_EXT[ext]))
    return out


_GEN = None


def is_generated(path, head_comments):
    """R-CTX-GEN as the shared engine implements it (imported, so that the skip follows the engine's rule)."""
    global _GEN
    if _GEN is None:
        try:
            import sys
            common = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "common"))
            if common not in sys.path:
                sys.path.insert(0, common)
            from engine import context as _ctx

            def _g(p, hc):
                class _R:
                    def use(self, *a, **k):
                        pass
                return bool(_ctx.generated(p, {"path": p, "head_comments": hc}, set(), _R()))
            _GEN = _g
        except Exception:      # noqa: BLE001 - fall back to the codebook's header rule
            gre = re.compile(r"generated", re.I)
            gco = re.compile(r"do not edit|automatically|@generated", re.I)
            _GEN = lambda p, hc: any(gre.search(c) and gco.search(c) for c in hc)  # noqa: E731
    try:
        return _GEN(path, head_comments)
    except Exception:          # noqa: BLE001
        return False


HEAD_COMMENT_RE = re.compile(rb"#=.*?=#|#[^\n]*", re.S)


def lexical_head_comments(data):
    """Comments starting within the first 20 lines (lexical; used before parsing to decide a skip)."""
    head = b"\n".join(data.split(b"\n")[:20])
    return [m.group(0).decode("utf-8", "replace") for m in HEAD_COMMENT_RE.finditer(head)]


def is_data_like(data):
    """A large file that is data rather than code: at least 80 % of its non-blank bytes are digits, number
    punctuation or brackets (literal tables such as the pilot's 6.7 MB coefficient file)."""
    if len(data) < DATA_LIKE_MIN:
        return False
    sample = data[:200_000]
    nonblank = sum(1 for b in sample if b not in b" \t\r\n")
    if not nonblank:
        return False
    numeric = sum(1 for b in sample if b in b"0123456789.,;:+-eE[](){}_xX")
    return numeric / nonblank >= 0.8


class _FileTimeout(Exception):
    pass


def _alarm(signum, frame):
    raise _FileTimeout()


def count_lines(data):
    return data.count(b"\n") + (0 if data.endswith(b"\n") or not data else 1)


def run_repo(repo, out_path, level, max_file_bytes=SIZE_CAP, time_limit=UNIT_TIME_LIMIT, extra_outputs=None):
    """Write the facts file for `repo` at `level` (P1 or P2); `extra_outputs` = {level: path} writes the same pass
    filtered to other levels (P1 and P2 from one parse). Returns statistics.

    Robustness (D-023): files above the size cap, files the engine's R-CTX-GEN rule marks generated and large
    data-like files are not analysed and are recorded; a unit time limit (and a per-file limit) stops the pass
    and records the remaining files as `time_limit`; a file whose analysis fails falls back to the shared lexical
    front end (P0 facts, `x_fallback`) and is recorded."""
    import signal
    table = JTable()
    project_name = read_project_name(repo)
    allf = language_files(repo)
    files = [f for f, lang in allf if lang == "julia"]
    subs = submodule_paths(repo)
    inc = include_graph(repo, files)
    stats = {"files_seen": len(files), "files_analysed": 0, "files_failed": 0, "files_with_parse_errors": 0,
             "error_nodes": 0, "sites": 0, "failures": [], "parse_error_files": [], "skipped": [],
             "files_other_language": len(allf) - len(files), "time_limit_hit": False, "fallback_files": []}
    t0 = time.time()
    deadline = t0 + time_limit if time_limit else None
    outs = {level: open(out_path, "w")}
    for lv2, p in (extra_outputs or {}).items():
        outs[lv2] = open(p, "w")
    use_alarm = hasattr(signal, "SIGALRM")
    if use_alarm:
        old = signal.signal(signal.SIGALRM, _alarm)

    def emit(fact):
        for lv2, fh in outs.items():
            ff = level_filter(fact, fact.get("lvl", "P0"), lv2)
            if ff is None:
                continue
            fh.write(json.dumps(ff, ensure_ascii=False) + "\n")

    try:
        for lv2, fh in outs.items():
            fh.write(json.dumps({"fact": "run", "ir_version": "2", "front_end": FRONT_END, "language": "julia",
                                 "level": lv2, "repo_has_c_files": any(l == "c" for _, l in allf)}) + "\n")
        for f, lang in allf:
            if lang == "julia":
                continue
            full = os.path.join(repo, f)
            emit({"fact": "file", "path": f, "language": lang if lang in ("cpp", "rust", "swift", "c", "objc", "objcpp")
                  else "other", "lvl": "P0", "analysed": False, "not_analysed_reason": "outside_population",
                  "size_bytes": os.path.getsize(full), "is_submodule": any(f == s or f.startswith(s + "/") for s in subs),
                  **({"x_note": "a .h file: R-LANG-2 decides its language"} if lang == "h" else {})})
        for k, f in enumerate(files):
            full = os.path.join(repo, f)
            is_sub = any(f == s or f.startswith(s + "/") for s in subs)
            base = {"fact": "file", "path": f, "language": "julia", "lvl": "P0", "is_submodule": is_sub}
            if inc.get(f):
                base["included_by"] = sorted(inc[f])
            try:
                size = os.path.getsize(full)
            except OSError as e:
                stats["files_failed"] += 1
                stats["failures"].append({"path": f, "error": f"{type(e).__name__}: {e}"[:300]})
                continue
            if deadline is not None and time.time() > deadline:
                stats["time_limit_hit"] = True
                stats["skipped"].append({"path": f, "reason": "time_limit"})
                emit(dict(base, size_bytes=size, analysed=False, not_analysed_reason="time_limit"))
                continue
            if size > max_file_bytes:
                data = open(full, "rb").read(65536)
                stats["skipped"].append({"path": f, "reason": "size_cap", "size_bytes": size})
                emit(dict(base, size_bytes=size, analysed=False, not_analysed_reason="size_cap",
                          head_comments=lexical_head_comments(data)))
                continue
            data = open(full, "rb").read()
            hc = lexical_head_comments(data)
            if is_generated(f, hc):
                stats["skipped"].append({"path": f, "reason": "generated", "size_bytes": size})
                emit(dict(base, size_bytes=size, line_count=count_lines(data), analysed=False,
                          not_analysed_reason="generated_excluded", head_comments=hc))
                continue
            if is_data_like(data):
                stats["skipped"].append({"path": f, "reason": "data_like", "size_bytes": size})
                emit(dict(base, size_bytes=size, line_count=count_lines(data), analysed=False,
                          not_analysed_reason="generated_excluded", head_comments=hc, x_data_like=True))
                continue
            try:
                if use_alarm:
                    left = FILE_TIME_LIMIT if deadline is None else max(1, min(FILE_TIME_LIMIT, int(deadline - time.time()) + 1))
                    signal.alarm(left)
                try:
                    facts, fa = analyse_file(f, data, table, k, is_sub, inc.get(f, []), project_name)
                finally:
                    if use_alarm:
                        signal.alarm(0)
            except _FileTimeout:
                stats["skipped"].append({"path": f, "reason": "time_limit", "size_bytes": size})
                emit(dict(base, size_bytes=size, line_count=count_lines(data), analysed=False,
                          not_analysed_reason="time_limit", head_comments=hc))
                continue
            except Exception as e:  # noqa: BLE001 - failures are data: fall back to the lexical front end
                stats["files_failed"] += 1
                stats["failures"].append({"path": f, "error": f"{type(e).__name__}: {e}"[:300]})
                rescued = p0_whole_file(repo, f, k)
                stats["fallback_files"].append({"path": f, "sites": len(rescued) if rescued is not None else None})
                if rescued is None:
                    emit(dict(base, size_bytes=size, line_count=count_lines(data), analysed=False,
                              not_analysed_reason="parse_failure", head_comments=hc))
                    continue
                emit(dict(base, size_bytes=size, line_count=count_lines(data), analysed=True, head_comments=hc,
                          x_fallback="p0-lexical: the syntax front end failed on this file"))
                for x in rescued:
                    stats["sites"] += 1
                    emit(x)
                continue
            stats["files_analysed"] += 1
            for err in fa.stats.get("site_errors", []):
                stats.setdefault("site_errors", []).append(dict(err, path=f))
            if fa.stats["error_nodes"]:
                rescued = p0_rescue(repo, f, fa, k)
                facts.extend(rescued)
                stats["rescued_sites"] = stats.get("rescued_sites", 0) + len(rescued)
                stats["files_with_parse_errors"] += 1
                stats["error_nodes"] += fa.stats["error_nodes"]
                stats["parse_error_files"].append({"path": f, "error_nodes": fa.stats["error_nodes"],
                                                   "lines": sorted({e.start_point[0] + 1 for e in fa.src.error_nodes()})[:20]})
            for fact in facts:
                if fact.get("fact") == "site":
                    stats["sites"] += 1
                emit(fact)
    finally:
        if use_alarm:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, old)
        for fh in outs.values():
            fh.close()
    stats["seconds"] = round(time.time() - t0, 3)
    return stats


def read_project_name(repo):
    """Package names of every Project.toml/JuliaProject.toml in the checkout (repository metadata, not source files:
    lets `using Pkg.Sub: f` be recognised as an import from the repository itself, and other imported modules as
    dependencies). An empty tuple when the checkout has no named project (then imports are not classified)."""
    names = []
    for dp, dns, fns in os.walk(repo):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            if fn in ("Project.toml", "JuliaProject.toml"):
                try:
                    with open(os.path.join(dp, fn), errors="replace") as f:
                        m = re.search(r'(?m)^name\s*=\s*"([^"]+)"', f.read())
                    if m:
                        names.append(m.group(1))
                except OSError:
                    pass
    return tuple(sorted(set(names))) or None


def p0_whole_file(repo, rel, file_no):
    """The shared lexical front end's facts for a whole file (fallback when the syntax front end fails)."""
    global _P0
    try:
        if _P0 is None:
            import sys
            common = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "common")
            if common not in sys.path:
                sys.path.insert(0, os.path.abspath(common))
            from p0.frontend import FrontEnd
            _P0 = FrontEnd("julia")
        from p0.frontend import FileScan
        sites = FileScan(_P0, os.path.join(repo, rel), rel).scan()
    except Exception:          # noqa: BLE001
        return None
    out = []
    for i, x in enumerate(sites):
        x = dict(x)
        x["id"] = f"j{file_no}-r{i}"
        x["x_fallback"] = "p0-lexical: the syntax front end failed on this file"
        out.append(x)
    return out
