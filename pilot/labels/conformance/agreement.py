#!/usr/bin/env python3
"""Three-way agreement on the conformance corpus: labeller L1, labeller L2 and the
spec author's expected records (E), for C++ and Julia.

Coordinator's ad-hoc analysis, written before the shared comparator existed. It
aligns records by source line, then compares field by field. Raw agreement and
Cohen's kappa are reported per field and pair. Sources of a site are aligned after
sorting by (role, class); when two raters give a different number of sources the
per-axis comparison for that site is skipped and counted under "sources_n".

Usage: python3 -I agreement.py <repo-root>
"""
import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
CONF = ROOT / "spec" / "conformance"
LAB = ROOT / "pilot" / "labels" / "conformance"
AXES = ["passes", "direction", "access", "size", "position", "stability",
        "mutation", "element", "order"]
MARK = re.compile(r"\bSITE((?: I\d+\.[a-z])+)")
NOMARK = re.compile(r"\bNOSITE (I\d+)")


CORPUS = Path("/home/user/research-work/labelling/corpus")
REN = re.compile(r"idiom_(I[0-9]+)_[A-Za-z0-9_]+")
ANYMARK = re.compile(r"(NO)?SITE (I[0-9]+)(\.[a-z])?( I[0-9]+\.[a-z])*")


def line_map(orig_lines, corpus_lines):
    """Original line number -> line number in the blind copy given to labellers.

    The blind copy renamed functions, replaced markers and dropped a header line, so
    lines are matched by content after applying the same renaming to the original.
    """
    import difflib
    norm = [ANYMARK.sub(lambda m: "CAND " + m.group(2), REN.sub(r"idiom_\1", t))
            for t in orig_lines]
    sm = difflib.SequenceMatcher(None, norm, corpus_lines, autojunk=False)
    out = {}
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            out[a + k + 1] = b + k + 1
    return out


def marker_lines(lang):
    """(idiom, record) -> (file, line in the blind copy); and the set of trap lines."""
    sites, traps = {}, set()
    base = CONF / lang
    for p in sorted(base.rglob("*")):
        if not p.is_file() or p.name == "check.jl":
            continue
        rel = f"{lang}/{p.relative_to(base).as_posix()}"
        orig = p.read_text(errors="replace").splitlines()
        cp = CORPUS / lang / p.relative_to(base)
        lm = line_map(orig, cp.read_text(errors="replace").splitlines()) if cp.exists() else {}
        for n, text in enumerate(orig, 1):
            if "HELPER-SITE" in text:
                continue
            ln = lm.get(n, n)
            m = MARK.search(text)
            if m:
                for tok in m.group(1).split():
                    idiom, rec = tok.split(".")
                    sites[(idiom, rec)] = (rel, ln)
            m = NOMARK.search(text)
            if m:
                traps.add((rel, ln))
    return sites, traps


def deep_merge(base, over):
    out = dict(base)
    for k, v in over.items():
        out[k] = v
    return out


def norm_vec(v):
    if not isinstance(v, dict):
        return None
    out = {}
    for a in AXES:
        x = v.get(a, "unknown")
        out[a] = ",".join(sorted(x)) if isinstance(x, list) else str(x)
    return out


def norm_sources(srcs, cls_key):
    out = []
    for s in srcs or []:
        cls = s.get("class") if cls_key == "class" else (s.get("structure") or {}).get("class")
        out.append({"role": s.get("role"), "class": cls,
                    "required": norm_vec(s.get("required")),
                    "required_min": norm_vec(s.get("required_min"))})
    out.sort(key=lambda s: (str(s["role"]), str(s["class"])))
    return out


def load_expected(lang):
    sites, traps = marker_lines(lang)
    recs = collections.defaultdict(list)
    for line in (CONF / "expected.jsonl").read_text().splitlines():
        e = json.loads(line)
        if lang not in e.get("languages", []):
            continue
        if e.get("record_type") != "site":
            continue
        e = deep_merge(e, (e.get("lang_overrides") or {}).get(lang, {}))
        loc = sites.get((e["idiom"], e["record"]))
        if loc is None:
            continue
        recs[loc].append({
            "is_site": True,
            "kind": e.get("kind"), "kind_family": e.get("kind_family"),
            "ops": tuple(s.get("op") for s in e.get("stages", [])),
            "sources": norm_sources(e.get("sources"), "structure"),
            "consumption": (e.get("consumption") or {}).get("mode"),
            "early_exit": e.get("early_exit"), "mutation": e.get("mutation"),
            "escapes": e.get("escapes"),
        })
    for loc in traps:
        recs[loc].append({"is_site": False})
    return recs


def load_labels(who, lang):
    recs = collections.defaultdict(list)
    for line in (LAB / who / f"{lang}.jsonl").read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        loc = (r["file"], int(r["line"]))
        if not r.get("is_site"):
            recs[loc].append({"is_site": False})
            continue
        recs[loc].append({
            "is_site": True,
            "kind": r.get("kind"), "kind_family": r.get("kind_family"),
            "ops": tuple(r.get("ops") or []),
            "sources": norm_sources(r.get("sources"), "class"),
            "consumption": (r.get("consumption") or {}).get("mode"),
            "early_exit": r.get("early_exit"), "mutation": r.get("mutation"),
            "escapes": r.get("escapes"),
        })
    return recs


def kappa(pairs):
    n = len(pairs)
    if n == 0:
        return None
    po = sum(1 for a, b in pairs if a == b) / n
    ca = collections.Counter(a for a, _ in pairs)
    cb = collections.Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def compare(A, B):
    """Returns field -> list of (a, b) value pairs, and disagreement details."""
    pairs = collections.defaultdict(list)
    detail = collections.defaultdict(list)
    for loc in sorted(set(A) | set(B)):
        ra = sorted(A.get(loc, []), key=lambda r: (not r["is_site"], r.get("ops", ())))
        rb = sorted(B.get(loc, []), key=lambda r: (not r["is_site"], r.get("ops", ())))
        na = sum(1 for r in ra if r["is_site"])
        nb = sum(1 for r in rb if r["is_site"])
        pairs["n_sites_on_line"].append((na, nb))
        if na != nb:
            detail["n_sites_on_line"].append((loc, na, nb))
        for x, y in zip([r for r in ra if r["is_site"]], [r for r in rb if r["is_site"]]):
            for f in ["kind_family", "kind", "ops", "consumption", "early_exit",
                      "mutation", "escapes"]:
                if x.get(f) is None or y.get(f) is None:
                    continue
                pairs[f].append((str(x[f]), str(y[f])))
                if x[f] != y[f] and str(x[f]) != str(y[f]):
                    detail[f].append((loc, x[f], y[f]))
            pairs["sources_n"].append((len(x["sources"]), len(y["sources"])))
            if len(x["sources"]) != len(y["sources"]):
                detail["sources_n"].append((loc, len(x["sources"]), len(y["sources"])))
                continue
            whole = True
            for sx, sy in zip(x["sources"], y["sources"]):
                pairs["src.role"].append((str(sx["role"]), str(sy["role"])))
                pairs["src.class"].append((str(sx["class"]), str(sy["class"])))
                for vec in ["required", "required_min"]:
                    if sx[vec] is None or sy[vec] is None:
                        continue
                    for a in AXES:
                        pairs[f"{vec}.{a}"].append((sx[vec][a], sy[vec][a]))
                        if sx[vec][a] != sy[vec][a]:
                            detail[f"{vec}.{a}"].append((loc, sx[vec][a], sy[vec][a]))
                            if vec == "required":
                                whole = False
            pairs["required.ALL_AXES"].append(("same", "same" if whole else "differ"))
    return pairs, detail


def main():
    order = ["n_sites_on_line", "kind_family", "kind", "ops", "sources_n", "src.role",
             "src.class", "consumption", "early_exit", "mutation", "escapes",
             "required.ALL_AXES"] + [f"required.{a}" for a in AXES] + \
            [f"required_min.{a}" for a in AXES]
    details_out = {}
    for lang in ["cpp", "julia"]:
        raters = {"E": load_expected(lang), "L1": load_labels("L1", lang),
                  "L2": load_labels("L2", lang)}
        print(f"\n## {lang}\n")
        print("| Field | L1 vs L2 n | agree | kappa | L1 vs E agree | kappa | L2 vs E agree | kappa |")
        print("|---|---|---|---|---|---|---|---|")
        res = {}
        for a, b in [("L1", "L2"), ("L1", "E"), ("L2", "E")]:
            res[(a, b)] = compare(raters[a], raters[b])
            details_out[f"{lang}:{a}-{b}"] = {
                f: [[list(loc), str(x), str(y)] for loc, x, y in v]
                for f, v in res[(a, b)][1].items()}
        for f in order:
            row = [f]
            for i, key in enumerate([("L1", "L2"), ("L1", "E"), ("L2", "E")]):
                p = res[key][0].get(f, [])
                n = len(p)
                ag = sum(1 for x, y in p if x == y) / n if n else float("nan")
                k = kappa(p)
                if i == 0:
                    row.append(str(n))
                row.append(f"{ag:.3f}" if n else "n/a")
                row.append("n/a" if k is None else f"{k:.2f}")
            print("| " + " | ".join(row) + " |")
    (LAB / "agreement-details.json").write_text(json.dumps(details_out, indent=1))


if __name__ == "__main__":
    main()
