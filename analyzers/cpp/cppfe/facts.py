"""Produce site-facts files (ir.md, IR 2) for a repository at one or more levels.

Per run: one `run` fact (`ir_version: "2"`, `repo_has_c_files`); one `file` fact for every file examined (every
file whose extension R-LANG-1 maps to a language or to c/objc/objcpp/cuda, plus `.h`), with `language`,
`analysed` and `reason`; for C++ files also `line_count`, `size_bytes`, `cpp_only_token`
(`.h`), `code_lines_rle` ([[first, count], ...]), and the informative `x_code_role`/`x_vendored`/`x_generated`
(the engine derives these itself, ir.md 16.4; the x_ copies let the eligibility screen and audits read them); one `function` fact per function-like definition (16.5); the `site` facts.

Robustness (D-023): files above 1 MiB (`size_cap`) and files flagged generated (`generated_excluded`) are not
analysed; a deadline for the whole run (`time_limit`: remaining files are recorded, not analysed); a per-file
alarm; a file whose extraction raises is recorded as `parse_failure`, never a crash.
"""
import json
import os
import re
import signal
import sys
import time

from . import NAME, VERSION
from . import filectx as FC
from . import preproc as PP
from .repo import submodule_paths, in_submodule, include_graph
from .syntax import Extractor, file_fact

MAX_FILE_BYTES = 2 ** 20          # 1 MiB (D-023 file-size cap)
PER_FILE_SECONDS = 120


class FileTimeout(BaseException):
    """Raised by the per-file alarm; a BaseException so that the extractor's per-site guards cannot swallow it."""


def _alarm(signum, frame):
    raise FileTimeout()


def read_file(repo, rel):
    with open(os.path.join(repo, rel), "rb") as f:
        return f.read()


def extract(repo, level, sem=None, files=None, only=None, log=None, max_file_bytes=MAX_FILE_BYTES, time_budget=None,
            levels=None, deadline=None, per_file_seconds=PER_FILE_SECONDS):
    """Return (facts list, stats) for `level`; with `levels` (several syntax levels in one pass) return
    ({level: facts}, stats). `sem` is the semantic oracle for P3/F. `only`: set of relative paths to analyse
    (F: files reached by a translation unit); the others are recorded as `not_in_build`."""
    t0 = time.time()
    lvls = list(levels) if levels else [level]
    if deadline is None and time_budget is not None:
        deadline = t0 + time_budget
    cands = FC.list_candidate_files(repo)
    has_c = FC.repo_has_c_files(cands)
    subs = submodule_paths(repo)
    cache = {}

    def rd(rel):
        if rel not in cache:
            try:
                st = os.stat(os.path.join(repo, rel))
                cache[rel] = read_file(repo, rel) if st.st_size <= max(max_file_bytes, 8 * 2 ** 20) else None
            except OSError:
                cache[rel] = None
        return cache[rel]

    langs = {}
    for rel in cands:
        if rel.lower().endswith(".h"):
            data = rd(rel)
            langs[rel] = FC.language_of(rel, data if data is not None else b"", has_c)
        else:
            langs[rel] = FC.language_of(rel)
    cpp_files = [r for r in cands if langs[r][0] == "cpp"]
    included_by, _ = include_graph(repo, cpp_files, lambda r: rd(r) or b"")
    out = {}
    for L in lvls:
        out[L] = [{"fact": "run", "ir_version": "2", "front_end": {"name": f"{NAME}-{L.lower()}", "version": VERSION},
                   "language": "cpp", "level": L, "repo_has_c_files": has_c}]
    stats = {"files_seen": len(cpp_files), "files_examined": len(cands), "files_analysed": 0, "files_failed": 0,
             "files_skipped": 0, "files_not_analysed": {}, "sites": 0, "site_errors": 0, "errors": [],
             "budget_exhausted": False, "functions": 0}
    use_alarm = hasattr(signal, "setitimer") and per_file_seconds and _main_thread()
    if use_alarm:
        old = signal.signal(signal.SIGALRM, _alarm)
    try:
        for fno, rel in enumerate(cands):
            lang, basis = langs[rel]
            data = rd(rel) if lang == "cpp" else None
            ff_extra = {}
            reason = None
            if lang != "cpp":
                reason = "outside_population"
            elif data is None:
                reason = "size_cap" if os.path.exists(os.path.join(repo, rel)) else "parse_failure"
            if lang != "cpp":
                ff = {"fact": "file", "path": rel, "language": lang, "lvl": "P0", "analysed": False,
                      "reason": reason}
                for L in lvls:
                    out[L].append(ff)
                continue
            size = os.path.getsize(os.path.join(repo, rel))
            late = deadline is not None and time.time() > deadline
            if data is not None and not late:
                ff = file_fact(rel, data, included_by.get(rel), in_submodule(rel, subs))
            elif data is not None:
                # past the deadline: lexical file fact only (no parse), so that the remaining files are recorded fast
                ff = {"fact": "file", "path": rel, "language": "cpp", "lvl": "P0",
                      "head_comments": FC.head_comments_lexical(data), "is_submodule": in_submodule(rel, subs),
                      "included_by": sorted(included_by.get(rel, [])), "sibling_templates": []}
            else:
                ff = {"fact": "file", "path": rel, "language": "cpp", "lvl": "P0", "head_comments": [],
                      "is_submodule": in_submodule(rel, subs), "included_by": sorted(included_by.get(rel, [])),
                      "sibling_templates": []}
            ff["size_bytes"] = size
            if data is not None:
                ctx = FC.file_context(rel, data, has_c, ff["is_submodule"], ff.get("head_comments"))
                ff["line_count"] = data.count(b"\n") + (0 if data.endswith(b"\n") or not data else 1)
                ff["code_lines_rle"] = [[a, b - a + 1] for a, b in FC.rle(ctx["code_lines"])]
                if rel.lower().endswith(".h"):
                    tok = cpp_only_token(data)
                    ff["cpp_only_token"] = {"value": tok is not None, **({"token": tok} if tok else {})}
                ff["x_code_role"] = ctx["code_role"]
                ff["x_vendored"] = ctx["vendored"]
                ff["x_generated"] = ctx["generated"]
                ff["x_language_basis"] = basis
            if sem is not None:
                br = sem.build_role(rel) if hasattr(sem, "build_role") else None
                if br:
                    ff["build_role"] = {"value": br, "lvl": level}
                if hasattr(sem, "compiled"):
                    # whether the level actually analysed the file with the compiler: reached by a translation
                    # unit that parsed without a fatal error (P3: guessed flags; F: the project's commands)
                    ff["x_compiled"] = {"value": bool(sem.compiled.get(rel)), "lvl": level}
                    ff["x_reached_by_unit"] = rel in getattr(sem, "covered", set())
            if reason is None and size > max_file_bytes:
                reason = "size_cap"
            if reason is None and ff.get("x_generated"):
                reason = "generated_excluded"
            if reason is None and only is not None and rel not in only:
                reason = "not_in_build"
            if reason is None and deadline is not None and time.time() > deadline:
                reason = "time_limit"
                stats["budget_exhausted"] = True
            per_level = {}
            if reason is None:
                try:
                    if use_alarm:
                        lim = per_file_seconds if deadline is None else max(1.0, min(per_file_seconds,
                                                                                    deadline - time.time()))
                        signal.setitimer(signal.ITIMER_REAL, lim)
                    for L in lvls:
                        per_level[L] = extract_file(rel, data, L, sem if L in ("P3", "F") else None, stats)
                except FileTimeout:
                    reason = "time_limit"
                    stats["errors"].append(f"{rel}: per-file limit of {per_file_seconds} s")
                except RecursionError as e:
                    reason = "parse_failure"
                    stats["errors"].append(f"{rel}: {type(e).__name__}")
                except Exception as e:      # a file that cannot be processed is data, not a crash
                    reason = "parse_failure"
                    stats["errors"].append(f"{rel}: {type(e).__name__}: {e}")
                finally:
                    if use_alarm:
                        signal.setitimer(signal.ITIMER_REAL, 0)
            if reason is not None:
                ff["analysed"] = False
                ff["reason"] = reason
                stats["files_not_analysed"][reason] = stats["files_not_analysed"].get(reason, 0) + 1
                if reason == "parse_failure":
                    stats["files_failed"] += 1
                else:
                    stats["files_skipped"] += 1
                for L in lvls:
                    out[L].append(dict(ff))
                continue
            ff["analysed"] = True
            stats["files_analysed"] += 1
            for L in lvls:
                site_facts, func_facts, n_err = per_level[L]
                site_facts = _prefix_ids(site_facts, f"f{fno}.")
                out[L].append(dict(ff))
                out[L].extend(func_facts)
                out[L].extend(site_facts)
                if L == lvls[0]:
                    stats["sites"] += len(site_facts)
                    stats["functions"] += len(func_facts)
                    stats["site_errors"] += n_err
    finally:
        if use_alarm:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, old)
    stats["seconds"] = round(time.time() - t0, 3)
    if levels:
        return out, stats
    return out[level], stats


def _main_thread():
    import threading
    return threading.current_thread() is threading.main_thread()


_CPP_TOKEN = re.compile(rb"\b(namespace|template|class|typename|constexpr|nullptr)\b|\b(public|private|protected)\s*:(?!:)|::")


def cpp_only_token(data):
    s = FC.strip_comments_strings(data)
    m = _CPP_TOKEN.search(s)
    if m:
        return re.sub(rb"\s+", b"", m.group(0)).decode()
    for m in FC._STD_INCLUDE.finditer(s):
        if m.group(1).decode() in FC.STD_CXX_HEADERS:
            return f"#include <{m.group(1).decode()}>"
    return None


def extract_file(rel, data, level, sem, stats):
    """Site and function facts of one file at one level, with the parse-recovery variants of preproc.py:
    bare file-scope macro lines are blanked; when the tree has errors and the file has `#if/#else` groups, the
    first-branch variant is parsed if it has fewer errors, and the sites that exist only in the second branches
    (F-PREPROC) are added from the second-branch variant. Byte offsets never change."""
    gs = PP.groups(data)
    cond = PP.conditional_lines(gs)
    text, _ = PP.neutralize_bare_macros(data)
    ex = Extractor(rel, text, level, sem)
    ex.cond_lines = cond
    main_text = text
    if ex.root.has_error and any(len(g["branches"]) > 1 and not g["guard"] for g in gs):
        va, blanked = PP.variant(text, gs, "first")
        exa = Extractor(rel, va, level, sem)
        if _errors(exa.root) < _errors(ex.root):
            ex, main_text = exa, va
            ex.cond_lines = cond
    sites = ex.run()
    funcs = ex.function_facts()
    n_err = ex.stats["site_errors"]
    for e in ex.errors[:20]:
        stats["errors"].append(f"{rel}: {e}")
    multi = [g for g in gs if len(g["branches"]) > 1 and not g["guard"]]
    if multi and (Extractor_has_error(ex) or main_text is not text):
        vb, blanked_b = PP.variant(text, gs, "second")
        second = set()
        for g in multi:
            a, b = g["branches"][1]
            second.update(range(a, b + 1))
        exb = Extractor(rel, vb, level, sem)
        exb.cond_lines = cond
        try:
            bsites = exb.run()
        except Exception as e:
            bsites = []
            stats["errors"].append(f"{rel}: second-branch variant: {type(e).__name__}: {e}")
        have = {(s["anchor"]["line"], s["anchor"]["col"]) for s in sites}
        extra = [s for s in bsites if s["anchor"]["line"] in second and (s["anchor"]["line"], s["anchor"]["col"]) not in have]
        if extra:
            extra = _prefix_ids(extra, "b")
            sites = sorted(sites + extra, key=lambda x: (x["anchor"]["line"], x["anchor"]["col"]))
    return sites, funcs, n_err


def Extractor_has_error(ex):
    return ex.root.has_error


def _errors(root):
    n = 0
    stack = [root]
    while stack:
        x = stack.pop()
        if x.type == "ERROR" or x.is_missing:
            n += 1
        if x.has_error:
            stack.extend(x.children)
    return n


def _prefix_ids(facts, prefix):
    s = json.dumps(facts)
    s = re.sub(r'"(id|site|compared_with|in_loop_header)": "((?:b)?(?:M[A-Za-z0-9_]+_)?[LCR]\d+)"',
               lambda m: f'"{m.group(1)}": "{prefix}{m.group(2)}"', s)
    s = re.sub(r'"body_sites": \[([^\]]*)\]',
               lambda m: '"body_sites": [' + ", ".join(
                   f'"{prefix}{x.strip().strip(chr(34))}"' for x in m.group(1).split(",") if x.strip()) + "]", s)
    s = re.sub(r'"stage": "((?:b)?(?:M[A-Za-z0-9_]+_)?[LCR]\d+)"', lambda m: f'"stage": "{prefix}{m.group(1)}"', s)
    return json.loads(s)


def write(facts, path):
    with open(path, "w") as f:
        for x in facts:
            f.write(json.dumps(x, separators=(",", ":")) + "\n")


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="C++ site facts (P1/P2 syntax front end)")
    ap.add_argument("--level", choices=["P1", "P2"], required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    facts, stats = extract(a.repo, a.level)
    write(facts, a.out)
    json.dump({k: v for k, v in stats.items() if k != "errors"}, sys.stderr)
    return 0
