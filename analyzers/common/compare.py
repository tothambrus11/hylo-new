#!/usr/bin/env python3
"""Shared comparator for traversal-site records (analyzers/README.md, Acceptance 2).

Two modes:

  conformance  compare an analyzer's or labeller's output on spec/conformance/<lang>/ with
               spec/conformance/expected.jsonl as spec/schema.md section 8 prescribes:
      python3 -I analyzers/common/compare.py conformance --lang cpp --records out.jsonl
              [--expected spec/conformance/expected.jsonl] [--corpus spec/conformance/cpp]
              [--json result.json] [--md conformance-section.md] [--title "P1 (tree-sitter)"]
              [--strict-unmarked]

  pairwise     compare two outputs for the same repository and commit (proxy vs full,
               analyzer vs labels, labeller vs labeller) with the matching rule of
               schema.md section 2.3:
      python3 -I analyzers/common/compare.py pairwise --ref R.jsonl --test T.jsonl
              [--json result.json] [--md result.md] [--bootstrap 1000] [--all-repos]

  synth-expected  write the expected records of one language as full records anchored on
               their SITE marker lines (smoke tests; see docs/validation.md):
      python3 -I analyzers/common/compare.py synth-expected --lang rust --out exp.jsonl

Partial records (labels in the compact format of pilot/labelling-guide.md, low-level
analyzers that omit optional fields) are accepted: a field that is absent is reported as
`absent`, a field whose value is `unknown` as `unknown`; agreement is reported over the
fields present and separately over the fields present and known.
Exit status: 0 (comparison done; the result is in the outputs), 2 on unreadable input.
"""
import argparse
import copy
import itertools
import json
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import validate as V  # noqa: E402
import metrics as M   # noqa: E402

REPO_ROOT = V.REPO_ROOT
CONF_DIR = os.path.join(REPO_ROOT, "spec", "conformance")
ABSENT = "(absent)"
UNKNOWN = V.UNKNOWN
AGREE, DISAGREE, UNK, ABS = "agree", "disagree", "unknown", "absent"


# ====================================================================== value normalisation
def vec_norm(v):
    """Capability vector -> tuple of per-axis values (mutation as a sorted tuple, ['unknown']
    as 'unknown'); None if absent."""
    if not isinstance(v, dict):
        return None
    out = []
    for ax in V.AXES:
        x = v.get(ax, ABSENT)
        if ax == "mutation" and isinstance(x, list):
            x = UNKNOWN if UNKNOWN in x else tuple(sorted(x, key=V.MUT_FLAGS.index if all(
                f in V.MUT_FLAGS for f in x) else str))
        out.append(x)
    return tuple(out)


def axis_str(ax, x):
    """Printable category of one axis value (confusion matrices)."""
    if x is None or x == ABSENT:
        return ABSENT
    if ax == "mutation":
        if isinstance(x, (list, tuple)):
            if UNKNOWN in x:
                return UNKNOWN
            return "[" + ",".join(sorted(x, key=lambda f: V.MUT_FLAGS.index(f) if f in V.MUT_FLAGS else 9)) + "]"
    return str(x)


def scalar_status(exp, act):
    """Status of an actual value against a reference value for one field."""
    if act is ABSENT or act == ABSENT:
        return ABS
    if act == exp:
        return AGREE
    if V.is_unknown_value(act) or act == (UNKNOWN,):
        return UNK
    return DISAGREE


def vector_status(e, a):
    """Whole-vector status: absent; agree when equal; disagree when a known axis differs;
    unknown when the only differences are unknown axes."""
    if a is None:
        return ABS
    if e == a:
        return AGREE
    unknown = False
    for x, y in zip(e or (None,) * 9, a):
        if x == y:
            continue
        if y == UNKNOWN or y == ABSENT:
            unknown = True
            continue
        return DISAGREE
    return UNK if unknown else AGREE


def list_status(e, a):
    if a is None:
        return ABS
    if tuple(e) == tuple(a):
        return AGREE
    if len(e) == len(a) and all(x == y or y == UNKNOWN for x, y in zip(e, a)):
        return UNK
    return DISAGREE


# ====================================================================== source pairing
def _source_score(e, a, fields):
    s = 0
    if e.get("role") == a.get("role"):
        s += 2
    if (e.get("structure") or {}).get("class") == (a.get("structure") or {}).get("class"):
        s += 2
    if e.get("expr") and a.get("expr") and re.sub(r"\s+", "", e["expr"]) == re.sub(r"\s+", "", a["expr"]):
        s += 5
    for f in fields:
        ve, va = vec_norm(e.get(f)), vec_norm(a.get(f))
        if ve and va:
            s += sum(1 for x, y in zip(ve, va) if x == y)
    return s


def pair_sources(exp, act, fields=("required", "required_min", "provided")):
    """Optimal one-to-one pairing of reference and test sources maximising agreement
    (exhaustive for up to 7 sources on the smaller side, greedy beyond; ties keep
    source-id order). Returns (pairs [(i, j)], unpaired_exp [i], unpaired_act [j])."""
    n, m = len(exp), len(act)
    if n == 0 or m == 0:
        return [], list(range(n)), list(range(m))
    S = [[_source_score(exp[i], act[j], fields) for j in range(m)] for i in range(n)]
    if min(n, m) <= 7 and max(n, m) <= 9:
        best, best_pairs = -1, None
        if n <= m:
            for perm in itertools.permutations(range(m), n):
                sc = sum(S[i][perm[i]] for i in range(n))
                if sc > best:
                    best, best_pairs = sc, [(i, perm[i]) for i in range(n)]
        else:
            for perm in itertools.permutations(range(n), m):
                sc = sum(S[perm[j]][j] for j in range(m))
                if sc > best:
                    best, best_pairs = sc, sorted((perm[j], j) for j in range(m))
        pairs = best_pairs
    else:
        cand = sorted(((S[i][j], -i, -j) for i in range(n) for j in range(m)), reverse=True)
        ui, uj, pairs = set(), set(), []
        for _, i, j in cand:
            i, j = -i, -j
            if i not in ui and j not in uj:
                pairs.append((i, j))
                ui.add(i)
                uj.add(j)
        pairs.sort()
    pi = {i for i, _ in pairs}
    pj = {j for _, j in pairs}
    return pairs, [i for i in range(n) if i not in pi], [j for j in range(m) if j not in pj]


# ====================================================================== conformance mode
CONF_SOURCE_VECTORS = ("required", "required_min")
CONF_SOURCE_OPTIONAL = ("inner_required", "declared")   # absent = not applicable


def expected_rows(path=None):
    path = path or os.path.join(CONF_DIR, "expected.jsonl")
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def expected_for_lang(rows, lang):
    """Expected records for one language after applying its lang_overrides (schema.md 8).
    Overrides replace top-level keys wholesale (as written by tools/gen_expected.py)."""
    out = []
    for r in rows:
        if lang not in r.get("languages", []):
            continue
        e = {k: copy.deepcopy(v) for k, v in r.items() if k not in ("lang_overrides", "languages")}
        for k, v in (r.get("lang_overrides") or {}).get(lang, {}).items():
            e[k] = copy.deepcopy(v)
        out.append(e)
    return out


def scan_markers(corpus, lang):
    """SITE / HELPER-SITE / NOSITE markers (the regular expressions of
    spec/conformance/tools/check_markers.py) and idiom function definition lines."""
    exts = V.LANG_EXT.get(lang, ())
    site, helper, nosite, funcs = {}, set(), {}, defaultdict(list)
    for dp, _, fs in os.walk(corpus):
        for f in sorted(fs):
            if not f.endswith(exts) or f == "check.jl":
                continue
            path = os.path.join(dp, f)
            rel = os.path.relpath(path, corpus).replace(os.sep, "/")
            with open(path, encoding="utf-8", errors="replace") as fh:
                for ln, line in enumerate(fh, 1):
                    if "HELPER-SITE" in line:
                        helper.add((rel, ln))
                    m2 = re.search(r"NOSITE (I\d+)", line)
                    if m2:
                        nosite[(rel, ln)] = m2.group(1)
                    m = re.search(r"\bSITE ((?:I\d+\.[a-z](?:\s+|$))+)", line)
                    if m and "NOSITE" not in line and "HELPER-SITE" not in line:
                        site[(rel, ln)] = m.group(1).split()
                    fm = re.search(r"idiom_(I\d+)_", line)
                    if fm:
                        funcs[rel].append((ln, fm.group(1)))
    return site, helper, nosite, funcs


def _norm_path(p, lang, strip_prefix):
    p = (p or "").replace("\\", "/")
    for pre in [strip_prefix] if strip_prefix else []:
        if pre and p.startswith(pre):
            p = p[len(pre):]
    auto = f"spec/conformance/{lang}/"
    if auto in p:
        p = p[p.index(auto) + len(auto):]
    return p.lstrip("/")


def _record_line_key(rec, lang, strip_prefix):
    if rec.get("record_type") == "instantiation":
        a = rec.get("instantiated_at") or rec.get("site_anchor") or {}
    else:
        a = rec.get("anchor") or {}
    return (_norm_path(a.get("path"), lang, strip_prefix), a.get("line")), a.get("col") or 0


def _get(d, *path, default=ABSENT):
    for k in path:
        if not isinstance(d, dict) or k not in d:
            return default
        d = d[k]
    return d


def conformance_fields(e, a):
    """Field statuses for one expected record e and one actual record a (schema.md 8 items
    1-4). Returns list of (field, status, expected_value, actual_value)."""
    out = []

    def add(f, st, ev, av):
        out.append((f, st, ev, av))

    add("record_type", scalar_status(e["record_type"], a.get("record_type", ABSENT)), e["record_type"],
        a.get("record_type", ABSENT))
    if e["record_type"] == "instantiation":
        es = [(_get(s, "structure", "class"),) for s in e.get("sources", [])]
        as_ = [(_get(s, "structure", "class"),) for s in a.get("sources", [])] if "sources" in a else None
        add("sources", ABS if as_ is None else AGREE if sorted(es, key=str) == sorted(as_, key=str) else DISAGREE,
            es, as_)
        if as_ is not None:
            pairs, ue, _ = pair_sources(e.get("sources", []), a.get("sources", []), ())
            for i, j in pairs:
                ev, av = _get(e["sources"][i], "structure", "class"), _get(a["sources"][j], "structure", "class")
                add("sources.class", scalar_status(ev, av), ev, av)
            for i in ue:
                add("sources.class", ABS, _get(e["sources"][i], "structure", "class"), ABSENT)
        return out
    if e.get("kind_family") is not None:
        add("kind_family", scalar_status(e["kind_family"], a.get("kind_family", ABSENT)), e["kind_family"],
            a.get("kind_family", ABSENT))
    if "kind" in e:
        add("kind", scalar_status(e["kind"], a.get("kind", ABSENT)), e["kind"], a.get("kind", ABSENT))
    eops = [s["op"] for s in e["stages"]]
    aops = [s.get("op", ABSENT) for s in a["stages"]] if "stages" in a else None
    add("stages.ops", list_status(eops, aops), eops, aops)
    # form of terminal and in-place stages (schema.md 8 item 2)
    if aops is None:
        add("stages.forms", ABS, None, None)
    elif len(aops) != len(eops):
        add("stages.forms", DISAGREE, [s["form"] for s in e["stages"]], [s.get("form") for s in a["stages"]])
    else:
        ef = [s["form"] for s in e["stages"]]
        af = [s.get("form", ABSENT) for s in a["stages"]]
        idx = [i for i in range(len(ef)) if ef[i] in ("terminal", "in_place") or af[i] in ("terminal", "in_place")]
        add("stages.forms", list_status([ef[i] for i in idx], [af[i] for i in idx]), ef, af)
    eu = [(u["op"], u["form"]) for u in e.get("uses", [])]
    au = [(u.get("op"), u.get("form")) for u in a.get("uses", [])]
    add("uses", AGREE if eu == au else DISAGREE, eu, au)
    # sources: multiset comparison (item 3), then per-source fields over the best pairing
    es = e.get("sources", [])
    as_ = a.get("sources") if "sources" in a else None

    def stuple(s):
        return (s.get("role", ABSENT), _get(s, "structure", "class"),
                vec_norm(s.get("required")), vec_norm(s.get("required_min")),
                vec_norm(s.get("inner_required")), vec_norm(s.get("declared")))
    if as_ is None:
        add("sources", ABS, None, None)
    else:
        ok = sorted(map(stuple, es), key=str) == sorted(map(stuple, as_), key=str)
        add("sources", AGREE if ok else DISAGREE, len(es), len(as_))
        add("sources.count", AGREE if len(es) == len(as_) else DISAGREE, len(es), len(as_))
        pairs, ue, _ = pair_sources(es, as_, CONF_SOURCE_VECTORS)
        for i, j in pairs:
            se, sa = es[i], as_[j]
            add("sources.role", scalar_status(se["role"], sa.get("role", ABSENT)), se["role"], sa.get("role", ABSENT))
            ec, ac = _get(se, "structure", "class"), _get(sa, "structure", "class")
            add("sources.class", scalar_status(ec, ac), ec, ac)
            for vf in CONF_SOURCE_VECTORS:
                ve, va = vec_norm(se.get(vf)), vec_norm(sa.get(vf))
                if ve is None:
                    continue
                add(f"sources.{vf}", vector_status(ve, va), ve, va)
                for k, ax in enumerate(V.AXES):
                    add(f"sources.{vf}.{ax}", ABS if va is None else scalar_status(ve[k], va[k]), ve[k],
                        None if va is None else va[k])
            for vf in CONF_SOURCE_OPTIONAL:
                ve, va = vec_norm(se.get(vf)), vec_norm(sa.get(vf))
                if ve is None and va is None:
                    continue
                if ve is None:
                    add(f"sources.{vf}", DISAGREE, None, va)
                elif va is None:
                    add(f"sources.{vf}", DISAGREE, ve, None)
                else:
                    add(f"sources.{vf}", vector_status(ve, va), ve, va)
        for i in ue:
            for f in ["sources.role", "sources.class"] + [f"sources.{vf}" for vf in CONF_SOURCE_VECTORS]:
                add(f, ABS, "(unpaired expected source)", None)
    # item 4
    ec = e["consumption"]
    ac = a.get("consumption")
    add("consumption.mode", ABS if ac is None else scalar_status(ec["mode"], ac.get("mode", ABSENT)), ec["mode"],
        None if ac is None else ac.get("mode"))
    add("consumption.into", ABS if ac is None else scalar_status(ec.get("into"), ac.get("into")), ec.get("into"),
        None if ac is None else ac.get("into"))
    for f in ("early_exit", "mutation", "execution", "escapes"):
        add(f, scalar_status(e[f], a.get(f, ABSENT)), e[f], a.get(f, ABSENT))
    ek, ak = sorted(e.get("escape_kinds", [])), sorted(a.get("escape_kinds", []))
    add("escape_kinds", AGREE if ek == ak else DISAGREE, ek, ak)
    add("idiom", scalar_status(e.get("idiom_field"), a.get("idiom")), e.get("idiom_field"), a.get("idiom"))
    add("nest_depth", scalar_status(e.get("nest_depth", 1), a.get("nest_depth", 1)), e.get("nest_depth", 1),
        a.get("nest_depth", 1))
    add("joint", AGREE if e.get("joint") == a.get("joint") else DISAGREE, e.get("joint"), a.get("joint"))
    erg, arg = bool(e.get("retraversal_group")), bool(a.get("retraversal_group"))
    add("retraversal_group", AGREE if erg == arg else DISAGREE, erg, arg)
    for k, v in e.get("context", {}).items():
        actx = a.get("context")
        if k == "generic":
            ev = v.get("in_generic_definition")
            av = ABSENT if actx is None else _get(actx, "generic", "in_generic_definition", default=False)
            add("context.generic", scalar_status(ev, av), ev, av)
        else:
            av = ABSENT if actx is None else actx.get(k, ABSENT)
            add(f"context.{k}", scalar_status(v, av), v, av)
    return out


def _assign_on_line(exps, acts):
    """Pairs expected and actual records sharing a marker line; maximises agreeing fields
    (ties: column order follows record-letter order). Returns (pairs, unmatched exps,
    unmatched acts)."""
    acts = sorted(acts, key=lambda x: (x[1], x[2]))   # (record, col, ordinal)
    exps = sorted(exps, key=lambda e: e["record"] or "")
    n, m = len(exps), len(acts)
    score = [[sum(1 for _, st, _, _ in conformance_fields(exps[i], acts[j][0]) if st == AGREE)
              for j in range(m)] for i in range(n)]
    best, bp = -1, []
    k = min(n, m)
    for ei in itertools.permutations(range(n), k) if n >= m else [tuple(range(n))]:
        for aj in itertools.permutations(range(m), k) if m > n else [tuple(range(m))]:
            sc = sum(score[ei[t]][aj[t]] for t in range(k))
            if sc > best:
                best, bp = sc, list(zip(ei, aj))
    pe = {i for i, _ in bp}
    pa = {j for _, j in bp}
    return ([(exps[i], acts[j][0]) for i, j in bp], [exps[i] for i in range(n) if i not in pe],
            [acts[j][0] for j in range(m) if j not in pa])


def conformance(records, rows, lang, corpus=None, strip_prefix=None, strict_unmarked=False):
    corpus = corpus or os.path.join(CONF_DIR, lang)
    site_m, helper, nosite, funcs = scan_markers(corpus, lang)
    exp = expected_for_lang(rows, lang)
    by_tok = {f"{e['idiom']}.{e['record']}": e for e in exp if e["record_type"] != "none"}
    traps = sorted({e["idiom"] for e in exp if e["record_type"] == "none"})
    line_of = {}
    for key, toks in site_m.items():
        for t in toks:
            line_of[t] = key
    exp_by_line = defaultdict(list)
    no_marker = []
    for t, e in by_tok.items():
        if t in line_of:
            exp_by_line[line_of[t]].append(e)
        else:
            no_marker.append(t)
    act_by_line = defaultdict(list)
    for rec in records:
        if rec.get("record_type") not in ("site", "instantiation"):
            continue
        key, col = _record_line_key(rec, lang, strip_prefix)
        ordn = (rec.get("anchor") or {}).get("ordinal", 0) or 0
        act_by_line[key].append((rec, col, ordn))
    idioms = defaultdict(lambda: {"records": [], "pass": True, "failures": []})
    field_obs = []          # (field, status, idiom)
    counts = {"expected_records": len(by_tok), "expected_sites": sum(1 for e in by_tok.values()
                                                                       if e["record_type"] == "site"),
              "expected_instantiations": sum(1 for e in by_tok.values() if e["record_type"] == "instantiation"),
              "traps": len(traps), "found": 0, "missing": 0, "extra_on_site_lines": 0,
              "nosite_violations": 0, "helper_ignored": 0, "unmarked": 0, "markerless_expected": len(no_marker)}
    details = []
    for t in no_marker:
        e = by_tok[t]
        idioms[e["idiom"]]["pass"] = False
        idioms[e["idiom"]]["failures"].append(f"{t}: no SITE marker in corpus")
    for key, exps in exp_by_line.items():
        acts = act_by_line.get(key, [])
        pairs, ue, ua = _assign_on_line(exps, acts)
        for e, a in pairs:
            counts["found"] += 1
            fs = conformance_fields(e, a)
            bad = [f for f, st, _, _ in fs if st != AGREE]
            for f, st, ev, av in fs:
                field_obs.append((f, st, e["idiom"]))
            tok = f"{e['idiom']}.{e['record']}"
            idioms[e["idiom"]]["records"].append(tok)
            if bad:
                idioms[e["idiom"]]["pass"] = False
                idioms[e["idiom"]]["failures"].append(f"{tok}: " + ", ".join(sorted(set(bad))))
            details.append({"record": tok, "line": f"{key[0]}:{key[1]}",
                            "fields": [{"field": f, "status": st, "expected": ev, "actual": av}
                                       for f, st, ev, av in fs if st != AGREE]})
        for e in ue:
            counts["missing"] += 1
            tok = f"{e['idiom']}.{e['record']}"
            idioms[e["idiom"]]["records"].append(tok)
            idioms[e["idiom"]]["pass"] = False
            idioms[e["idiom"]]["failures"].append(f"{tok}: no record at {key[0]}:{key[1]}")
        for a in ua:
            counts["extra_on_site_lines"] += 1
            idm = exps[0]["idiom"]
            idioms[idm]["pass"] = False
            idioms[idm]["failures"].append(f"extra {a.get('record_type')} record at {key[0]}:{key[1]}")
    for t in traps:
        idioms[t]["records"].append(f"{t} (trap)")
    for key, idm in nosite.items():
        for a in act_by_line.get(key, []):
            counts["nosite_violations"] += 1
            idioms[idm]["pass"] = False
            idioms[idm]["failures"].append(f"record on NOSITE line {key[0]}:{key[1]}")
    unmarked = []
    for key, acts in act_by_line.items():
        if key in exp_by_line or key in nosite:
            continue
        if key in helper:
            counts["helper_ignored"] += len(acts)
            continue
        if key in site_m:   # marker line whose idiom is not expected for this language
            pass
        for a, col, _ in acts:
            counts["unmarked"] += 1
            idm = None
            for ln, i in funcs.get(key[0], []):
                if key[1] is not None and ln <= key[1]:
                    idm = i
            unmarked.append({"line": f"{key[0]}:{key[1]}", "col": col, "kind": a.get("kind"),
                             "attributed_idiom": idm})
            if strict_unmarked and idm:
                idioms[idm]["pass"] = False
                idioms[idm]["failures"].append(f"unmarked record at {key[0]}:{key[1]}")
    # per-field statistics
    fields = {}
    order = []
    for f, st, _ in field_obs:
        if f not in fields:
            fields[f] = {"expected": 0, AGREE: 0, DISAGREE: 0, UNK: 0, ABS: 0}
            order.append(f)
        fields[f]["expected"] += 1
        fields[f][st] += 1
    for f, s in fields.items():
        present = s["expected"] - s[ABS]
        known = present - s[UNK]
        s["present"] = present
        s["agreement_present"] = s[AGREE] / present if present else None
        s["agreement_known"] = s[AGREE] / known if known else None
        s["unknown_share"] = s[UNK] / s["expected"] if s["expected"] else None
        s["absent_share"] = s[ABS] / s["expected"] if s["expected"] else None
    idl = {k: {"pass": v["pass"], "records": v["records"], "failures": v["failures"]}
           for k, v in sorted(idioms.items(), key=lambda kv: int(kv[0][1:]))}
    n_pass = sum(1 for v in idl.values() if v["pass"])
    meta = {}
    for r in records:
        if isinstance(r.get("analyzer"), dict):
            meta = r["analyzer"]
            break
    return {"mode": "conformance", "language": lang, "analyzer": meta, "counts": counts,
            "idioms_total": len(idl), "idioms_passed": n_pass, "field_order": order, "fields": fields,
            "idioms": idl, "unmarked": unmarked, "details": details}


def _pct(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def conformance_markdown(res, title=None):
    c = res["counts"]
    a = res["analyzer"]
    L = [f"## {title or ''} {a.get('name', '?')} {a.get('version', '')}, level {a.get('level', '?')}: "
         f"language `{res['language']}`".replace("##  ", "## "), "",
         "- Generated by `analyzers/common/compare.py conformance` against `spec/conformance/expected.jsonl` "
         "(schema.md section 8).",
         f"- Idioms passed: **{res['idioms_passed']} / {res['idioms_total']}** "
         f"({_pct(res['idioms_passed'] / res['idioms_total'] if res['idioms_total'] else None)}).",
         f"- Expected records: {c['expected_records']} ({c['expected_sites']} site, "
         f"{c['expected_instantiations']} instantiation); traps: {c['traps']}.",
         f"- Found on their SITE line: {c['found']}; missing: {c['missing']}; extra records on SITE lines: "
         f"{c['extra_on_site_lines']}; records on NOSITE lines: {c['nosite_violations']}; "
         f"HELPER-SITE records ignored: {c['helper_ignored']}; records on unmarked lines: {c['unmarked']}.",
         "", "### Per-field agreement (over matched records)", "",
         "Agreement (present) = agree / records where the field is present (`unknown` counts as a "
         "category of its own, so it lowers this figure). Agreement (known) excludes `unknown` values. "
         "Unknown and absent shares are over all matched records where the expected record defines the field.",
         "", "| Field | n | agree | disagree | unknown | absent | agreement (present) | agreement (known) | "
         "unknown share | absent share |", "|---|---|---|---|---|---|---|---|---|---|"]
    for f in res["field_order"]:
        s = res["fields"][f]
        L.append(f"| `{f}` | {s['expected']} | {s[AGREE]} | {s[DISAGREE]} | {s[UNK]} | {s[ABS]} | "
                 f"{_pct(s['agreement_present'])} | {_pct(s['agreement_known'])} | {_pct(s['unknown_share'])} | "
                 f"{_pct(s['absent_share'])} |")
    L += ["", "### Idioms", "", "| Idiom | Result | Failing fields / reasons |", "|---|---|---|"]
    for k, v in res["idioms"].items():
        L.append(f"| {k} | {'pass' if v['pass'] else 'FAIL'} | {'; '.join(v['failures']).replace('|', '/')} |")
    if res["unmarked"]:
        L += ["", f"### Records on unmarked lines ({len(res['unmarked'])})", "",
              "Not counted against an idiom unless `--strict-unmarked` is given; `attributed_idiom` is the "
              "nearest preceding `idiom_<ID>_` definition.", ""]
        for u in res["unmarked"][:200]:
            L.append(f"- `{u['line']}` col {u['col']} kind {u['kind']} (idiom {u['attributed_idiom']})")
    return "\n".join(L) + "\n"


def synth_expected(rows, lang, corpus=None):
    """Expected records as full schema-valid records anchored on their SITE marker lines (col =
    position of the first non-blank character, plus the record's index on shared lines).
    provided is `unknown` throughout (it is not part of the expected records)."""
    corpus = corpus or os.path.join(CONF_DIR, lang)
    site_m, _, _, _ = scan_markers(corpus, lang)
    line_of = {}
    for key, toks in site_m.items():
        for i, t in enumerate(toks):
            line_of[t] = (key, i)
    unk = {ax: ([UNKNOWN] if ax == "mutation" else UNKNOWN) for ax in V.AXES}
    out = []
    site_anchor_of = {}
    exps = expected_for_lang(rows, lang)
    for e in exps:
        if e["record_type"] != "site":
            continue
        (path, line), i = line_of[f"{e['idiom']}.{e['record']}"]
        anchor = {"path": path, "line": line, "col": 1 + 10 * i, "token": "x", "ordinal": 0}
        site_anchor_of[e["idiom"]] = anchor
        rec = {k: copy.deepcopy(v) for k, v in e.items() if k not in ("idiom", "record", "idiom_field", "note")}
        rec.update({"schema_version": "1", "anchor": anchor, "repo": f"conformance/{lang}", "commit": "0" * 40,
                    "language": lang, "analyzer": {"name": "expected", "version": "0", "level": "L"},
                    "kind": e.get("kind", UNKNOWN),
                    "kind_family": e.get("kind_family") or V.KIND_FAMILY.get(e.get("kind"), UNKNOWN),
                    "idiom": e.get("idiom_field"), "resolution": {}})
        if rec["context"].get("macro") == "body":
            rec["context"]["macro_name"] = "M"
        res = {}
        for k in ("kind", "consumption", "escapes", "early_exit", "mutation", "execution", "context", "op"):
            res[k] = "L"
        if rec["kind"] == UNKNOWN:
            res["kind"] = UNKNOWN
        rec["resolution"] = res
        for s in rec["sources"]:
            s["provided"] = copy.deepcopy(s["declared"]) if "declared" in s else dict(unk)
            if s["structure"]["class"] == "string":
                s["structure"]["element_unit"] = UNKNOWN
            s["resolution"] = {"provided": UNKNOWN if V.vector_all_unknown(s["provided"]) else "L",
                               "structure": UNKNOWN if s["structure"]["class"] == UNKNOWN else "L", "required": "L"}
        out.append(rec)
    for e in exps:
        if e["record_type"] != "instantiation":
            continue
        (path, line), i = line_of[f"{e['idiom']}.{e['record']}"]
        out.append({"schema_version": "1", "record_type": "instantiation",
                    "site_anchor": site_anchor_of.get(e["idiom"], {"path": path, "line": line, "col": 1}),
                    "instantiated_at": {"path": path, "line": line, "col": 1 + 10 * i},
                    "repo": f"conformance/{lang}", "commit": "0" * 40, "language": lang,
                    "analyzer": {"name": "expected", "version": "0", "level": "F"}, "type_args": ["T"],
                    "sources": [dict(copy.deepcopy(s), provided=dict(unk)) for s in e["sources"]],
                    "resolution": {}})
    return out


# ====================================================================== pairwise mode
def _primary(rec):
    ctx = rec.get("context") or {}
    return ctx.get("code_role", "src") == "src" and not ctx.get("vendored") and not ctx.get("generated")


def match_records(R, T):
    """schema.md 2.3 rules 1-2 on site records of one repository and commit. Returns
    (exact [(r, t)], near [(r, t, |dcol|)], unmatched_r, unmatched_t, dup_r, dup_t)."""
    tmap = defaultdict(list)
    dup_t = 0
    for t in T:
        k = V.anchor_key(t.get("anchor") or {})
        if tmap[k]:
            dup_t += 1
        tmap[k].append(t)
    seen_r = set()
    dup_r = 0
    exact, ur = [], []
    for r in R:
        k = V.anchor_key(r.get("anchor") or {})
        if k in seen_r:
            dup_r += 1
        seen_r.add(k)
        if tmap.get(k):
            exact.append((r, tmap[k].pop(0)))
        else:
            ur.append(r)
    ut = [t for lst in tmap.values() for t in lst]
    # near matches: same path, line and kind_family; greedy by increasing |col_r - col_t|
    groups = defaultdict(lambda: ([], []))
    for r in ur:
        a = r.get("anchor") or {}
        groups[(a.get("path"), a.get("line"), r.get("kind_family"))][0].append(r)
    for t in ut:
        a = t.get("anchor") or {}
        groups[(a.get("path"), a.get("line"), t.get("kind_family"))][1].append(t)
    near, used_r, used_t = [], set(), set()
    for key in sorted(groups, key=str):
        rs, ts = groups[key]
        cand = sorted(((abs((r["anchor"].get("col") or 0) - (t["anchor"].get("col") or 0)),
                        r["anchor"].get("col") or 0, t["anchor"].get("col") or 0, i, j)
                       for i, r in enumerate(rs) for j, t in enumerate(ts)))
        ui, uj = set(), set()
        for d, _, _, i, j in cand:
            if i in ui or j in uj:
                continue
            ui.add(i)
            uj.add(j)
            near.append((rs[i], ts[j], d))
            used_r.add(id(rs[i]))
            used_t.add(id(ts[j]))
    ur2 = [r for r in ur if id(r) not in used_r]
    ut2 = [t for t in ut if id(t) not in used_t]
    return exact, near, ur2, ut2, dup_r, dup_t


def _ratio(a, b):
    return a / b if b else None


def detection(R, T):
    exact, near, ur, ut, dr, dt = match_records(R, T)
    fams = sorted({r.get("kind_family") for r in R} | {t.get("kind_family") for t in T}, key=str)
    per_fam = {}
    for f in fams:
        nT = sum(1 for t in T if t.get("kind_family") == f)
        nR = sum(1 for r in R if r.get("kind_family") == f)
        mt = sum(1 for _, t in exact if t.get("kind_family") == f)
        mr = sum(1 for r, _ in exact if r.get("kind_family") == f)
        per_fam[str(f)] = {"ref": nR, "test": nT, "exact_test_side": mt, "exact_ref_side": mr,
                           "precision": _ratio(mt, nT), "recall": _ratio(mr, nR),
                           "near": sum(1 for r, _, _ in near if r.get("kind_family") == f)}
    return {"ref": len(R), "test": len(T), "exact": len(exact), "near": len(near),
            "precision": _ratio(len(exact), len(T)), "recall": _ratio(len(exact), len(R)),
            "near_rate_of_ref": _ratio(len(near), len(R)), "unmatched_ref": len(ur), "unmatched_test": len(ut),
            "duplicate_anchors_ref": dr, "duplicate_anchors_test": dt, "per_kind_family": per_fam}, exact, near


def site_fields(r):
    """Flat field -> category map of a site record for pairwise agreement."""
    ctx = r.get("context") or {}
    cons = r.get("consumption") or {}
    st = r.get("stages")
    d = {"kind": r.get("kind", ABSENT), "kind_family": r.get("kind_family", ABSENT),
         "stages.ops": "/".join(str(s.get("op")) for s in st) if st is not None else ABSENT,
         "stages.forms": "/".join(str(s.get("form")) for s in st) if st is not None else ABSENT,
         "terminal_op": str(st[-1].get("op")) if st else ABSENT,
         "uses": "/".join(f"{u.get('op')}:{u.get('form')}" for u in r.get("uses", [])) or "-",
         "consumption.mode": cons.get("mode", ABSENT) if "consumption" in r else ABSENT,
         "consumption.into": str(cons.get("into")) if "consumption" in r else ABSENT,
         "early_exit": r.get("early_exit", ABSENT), "mutation": r.get("mutation", ABSENT),
         "execution": r.get("execution", ABSENT), "escapes": str(r.get("escapes", ABSENT)),
         "escape_kinds": ",".join(sorted(r.get("escape_kinds", []))) or "-", "idiom": str(r.get("idiom")),
         "nest_depth": str(r.get("nest_depth", 1)), "joint": json.dumps(r.get("joint")),
         "retraversal_group": str(bool(r.get("retraversal_group"))),
         "needed_class": V.needed_class(r) if st is not None and "sources" in r else ABSENT,
         "sources.count": str(len(r["sources"])) if "sources" in r else ABSENT}
    for k in ("code_role", "macro", "vendored", "generated", "header", "text_op"):
        d[f"context.{k}"] = str(ctx.get(k, ABSENT)) if "context" in r else ABSENT
    g = ctx.get("generic") or {}
    d["context.generic.in_generic_definition"] = str(g.get("in_generic_definition", False))
    d["context.generic.dynamic"] = str(g.get("dynamic", False))
    return {k: (v if v is not None else "None") for k, v in d.items()}


PAIR_VECTORS = ("provided", "required", "used", "required_min", "inner_required", "declared")


def source_fields(s):
    d = {"role": s.get("role", ABSENT), "structure.class": _get(s, "structure", "class"),
         "structure.element_unit": str(_get(s, "structure", "element_unit")),
         "access_pattern": s.get("access_pattern", ABSENT)}
    for vf in PAIR_VECTORS:
        v = s.get(vf)
        for ax in V.AXES:
            d[f"{vf}.{ax}"] = ABSENT if not isinstance(v, dict) else axis_str(ax, v.get(ax, ABSENT))
    p, q = s.get("provided"), s.get("required")
    for ax in V.AXES:
        if isinstance(p, dict) and isinstance(q, dict):
            r = V.satisfies(ax, p.get(ax), q.get(ax))
            d[f"satisfied.{ax}"] = "undecidable" if r is None else str(r)
        else:
            d[f"satisfied.{ax}"] = ABSENT
    return d


def field_observations(exact):
    """[(field, ref value, test value, repo)] over exact matches; sources paired optimally."""
    obs = []
    for r, t in exact:
        repo = r.get("repo")
        fr, ft = site_fields(r), site_fields(t)
        for k in fr:
            obs.append((k, fr[k], ft[k], repo))
        rs, ts = r.get("sources") or [], t.get("sources") or []
        pairs, ur, ut = pair_sources(rs, ts, ("required", "provided"))
        for i, j in pairs:
            a, b = source_fields(rs[i]), source_fields(ts[j])
            for k in a:
                obs.append((f"sources.{k}", a[k], b[k], repo))
        for i in ur:
            for k, v in source_fields(rs[i]).items():
                obs.append((f"sources.{k}", v, "(no source)", repo))
        for j in ut:
            for k, v in source_fields(ts[j]).items():
                obs.append((f"sources.{k}", "(no source)", v, repo))
    return obs


def field_pairs(A, B, field):
    """(pairs, clusters) of one field over exact matches of two record sets (all repos)."""
    pairs, cl = [], []
    for (repo, commit), (Rs, Ts) in _group(A, B).items():
        _, exact, _ = detection(Rs, Ts)
        for k, a, b, rp in field_observations(exact):
            if k == field and a != ABSENT and b != ABSENT:
                pairs.append((a, b))
                cl.append(rp)
    return pairs, cl


def _group(R, T):
    g = defaultdict(lambda: ([], []))
    for r in R:
        if r.get("record_type") == "site":
            g[(r.get("repo"), r.get("commit"))][0].append(r)
    for t in T:
        if t.get("record_type") == "site":
            g[(t.get("repo"), t.get("commit"))][1].append(t)
    return g


def pairwise(R, T, all_repos=False, B=0, seed=20261206, field_scope="all"):
    groups = _group(R, T)
    repos_r = {k[0] for k, v in groups.items() if v[0]}
    repos_t = {k[0] for k, v in groups.items() if v[1]}
    commit_conflicts = []
    commits = defaultdict(set)
    for (repo, commit) in groups:
        commits[repo].add(commit)
    for repo, cs in commits.items():
        if len(cs) > 1:
            commit_conflicts.append({"repo": repo, "commits": sorted(map(str, cs))})
    keys = [k for k, (rs, ts) in groups.items() if (rs and ts) or all_repos]
    keys = [k for k in keys if len(commits[k[0]]) == 1]
    res = {"mode": "pairwise", "analyzer_ref": _meta(R), "analyzer_test": _meta(T),
           "repos_compared": len(keys), "repos_only_ref": sorted(map(str, repos_r - repos_t)),
           "repos_only_test": sorted(map(str, repos_t - repos_r)), "commit_conflicts": commit_conflicts,
           "scopes": {}}
    all_exact = []
    for scope in ("all", "primary"):
        per_repo = {}
        for k in sorted(keys, key=str):
            rs, ts = groups[k]
            if scope == "primary":
                rs, ts = [r for r in rs if _primary(r)], [t for t in ts if _primary(t)]
            det, exact, near = detection(rs, ts)
            per_repo[str(k[0])] = {"precision": det["precision"], "recall": det["recall"], "ref": det["ref"],
                                   "test": det["test"], "exact": det["exact"], "near": det["near"]}
            if scope == field_scope:
                all_exact += exact
        # pooled: matching is within repository, so sum per-repository counts
        tot = {"ref": 0, "test": 0, "exact": 0, "near": 0}
        fam = defaultdict(lambda: defaultdict(int))
        for k in sorted(keys, key=str):
            rs, ts = groups[k]
            if scope == "primary":
                rs, ts = [r for r in rs if _primary(r)], [t for t in ts if _primary(t)]
            det, _, _ = detection(rs, ts)
            for x in tot:
                tot[x] += det[x]
            for f, s in det["per_kind_family"].items():
                for x in ("ref", "test", "exact_test_side", "exact_ref_side", "near"):
                    fam[f][x] += s[x]
        pf = {f: dict(s, precision=_ratio(s["exact_test_side"], s["test"]), recall=_ratio(s["exact_ref_side"], s["ref"]))
              for f, s in fam.items()}
        precs = [v["precision"] for v in per_repo.values() if v["precision"] is not None]
        recs = [v["recall"] for v in per_repo.values() if v["recall"] is not None]
        res["scopes"][scope] = {"pooled": dict(tot, precision=_ratio(tot["exact"], tot["test"]),
                                               recall=_ratio(tot["exact"], tot["ref"]),
                                               near_rate_of_ref=_ratio(tot["near"], tot["ref"])),
                                "per_kind_family": pf, "per_repo": per_repo,
                                "mean_over_repos": {"precision": sum(precs) / len(precs) if precs else None,
                                                    "recall": sum(recs) / len(recs) if recs else None}}
        if B and per_repo:
            items = []
            for k in sorted(keys, key=str):
                rs, ts = groups[k]
                if scope == "primary":
                    rs, ts = [r for r in rs if _primary(r)], [t for t in ts if _primary(t)]
                d, _, _ = detection(rs, ts)
                items.append((d["exact"], d["test"], d["ref"]))

            def stat(idx):
                e = sum(items[i][0] for i in idx)
                return {"precision": _ratio(e, sum(items[i][1] for i in idx)) or float("nan"),
                        "recall": _ratio(e, sum(items[i][2] for i in idx)) or float("nan")}
            boot = M.cluster_bootstrap(len(items), stat, None, None, B, seed)
            res["scopes"][scope]["pooled"]["precision_ci"] = list(M.percentile_ci(boot["precision"]))
            res["scopes"][scope]["pooled"]["recall_ci"] = list(M.percentile_ci(boot["recall"]))
    # field agreement over exact matches
    obs = field_observations(all_exact)
    fields = {}
    order = []
    for k, a, b, repo in obs:
        if k not in fields:
            fields[k] = []
            order.append(k)
        fields[k].append((a, b, repo))
    out_f = {}
    for k in order:
        lst = fields[k]
        both = [(a, b, rp) for a, b, rp in lst if a not in (ABSENT, "(no source)") and b not in (ABSENT, "(no source)")]
        conf = defaultdict(lambda: defaultdict(int))
        for a, b, _ in lst:
            conf[a][b] += 1
        entry = {"n": len(lst), "n_both_present": len(both),
                 "ref_unknown_share": _ratio(sum(1 for a, _, _ in lst if a == UNKNOWN), len(lst)),
                 "test_unknown_share": _ratio(sum(1 for _, b, _ in lst if b == UNKNOWN), len(lst)),
                 "confusion": {a: dict(v) for a, v in conf.items()}}
        if both:
            ag = M.agreement([(a, b) for a, b, _ in both], clusters=[rp for _, _, rp in both],
                             B=B if (B and (k == "needed_class" or k.startswith("sources.required."))) else 0,
                             seed=seed)
            entry.update({"raw": ag["overall"]["raw"], "kappa": ag["overall"]["kappa"], "ac1": ag["overall"]["ac1"]})
            entry["raw_known"] = _ratio(sum(1 for a, b, _ in both if a == b and a != UNKNOWN),
                                        sum(1 for a, b, _ in both if a != UNKNOWN and b != UNKNOWN))
        out_f[k] = entry
    res["field_scope"] = field_scope
    res["exact_matches_for_fields"] = len(all_exact)
    res["field_order"] = order
    res["fields"] = out_f
    # instantiation records (schema.md 2.3 rule 5)
    def ikey(x):
        return V.anchor_key(x.get("site_anchor") or {}) + (tuple(x.get("type_args") or []),)
    IR = {ikey(x): x for x in R if x.get("record_type") == "instantiation"}
    IT = {ikey(x): x for x in T if x.get("record_type") == "instantiation"}
    both = set(IR) & set(IT)
    agree = sum(1 for k in both if sorted(_get(s, "structure", "class") for s in IR[k].get("sources", [])) ==
                sorted(_get(s, "structure", "class") for s in IT[k].get("sources", [])))
    res["instantiations"] = {"ref": len(IR), "test": len(IT), "matched": len(both), "structure_agree": agree}
    return res


def _meta(recs):
    for r in recs:
        if isinstance(r.get("analyzer"), dict):
            return r["analyzer"]
    return {}


def _f(x):
    return "n/a" if x is None or (isinstance(x, float) and x != x) else f"{x:.3f}"


def pairwise_markdown(res, max_conf_fields=None):
    L = [f"## Pairwise comparison: test `{res['analyzer_test'].get('name')}` ({res['analyzer_test'].get('level')}) "
         f"against reference `{res['analyzer_ref'].get('name')}` ({res['analyzer_ref'].get('level')})", "",
         f"Repositories compared: {res['repos_compared']}; only in reference: {len(res['repos_only_ref'])}; "
         f"only in test: {len(res['repos_only_test'])}; commit conflicts: {len(res['commit_conflicts'])}.", "",
         "### Detection (schema.md 2.3)", "",
         "`primary` drops records whose own context is not `src`, or is vendored or generated.", "",
         "| Scope | Family | ref | test | exact | near | precision | recall |", "|---|---|---|---|---|---|---|---|"]
    for sc, s in res["scopes"].items():
        p = s["pooled"]
        ci = ""
        if "precision_ci" in p:
            ci = f" [{_f(p['precision_ci'][0])}, {_f(p['precision_ci'][1])}]"
        L.append(f"| {sc} | (all) | {p['ref']} | {p['test']} | {p['exact']} | {p['near']} | {_f(p['precision'])}{ci} | "
                 f"{_f(p['recall'])} |")
        for f, x in sorted(s["per_kind_family"].items()):
            L.append(f"| {sc} | {f} | {x['ref']} | {x['test']} | {x['exact_ref_side']} | {x['near']} | "
                     f"{_f(x['precision'])} | {_f(x['recall'])} |")
    L += ["", f"### Field agreement over {res['exact_matches_for_fields']} exact matches (scope `{res['field_scope']}`)",
          "", "| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |",
          "|---|---|---|---|---|---|---|---|---|"]
    for k in res["field_order"]:
        e = res["fields"][k]
        raw = e.get("raw", {}).get("est") if isinstance(e.get("raw"), dict) else None
        kap = e.get("kappa", {}).get("est") if isinstance(e.get("kappa"), dict) else None
        ac1 = e.get("ac1", {}).get("est") if isinstance(e.get("ac1"), dict) else None
        L.append(f"| `{k}` | {e['n']} | {e['n_both_present']} | {_f(raw)} | {_f(e.get('raw_known'))} | {_f(kap)} | "
                 f"{_f(ac1)} | {_f(e['ref_unknown_share'])} | {_f(e['test_unknown_share'])} |")
    L += ["", "### Confusion matrices (rows: reference, columns: test)", ""]
    want = [k for k in res["field_order"] if k == "needed_class" or k.startswith("sources.required.") or
            k.startswith("sources.provided.") or k.startswith("sources.satisfied.")]
    for k in want[:max_conf_fields] if max_conf_fields else want:
        conf = res["fields"][k]["confusion"]
        cols = sorted({b for row in conf.values() for b in row} | set(conf), key=str)
        rows = sorted(conf, key=str)
        L += [f"**`{k}`**", "", "| ref \\ test | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
        for a in rows:
            L.append(f"| {a} | " + " | ".join(str(conf[a].get(b, 0)) for b in cols) + " |")
        L.append("")
    return "\n".join(L) + "\n"


# ====================================================================== input loading
def from_legacy_label(o, labeller="L?", lang=None, repo=None):
    """Convert one line of the ad-hoc label format used in pilot/labels/conformance/L1, L2
    (keys is_site, file, line, anchor_col, ops, forms, sources[].class, confidence, note)
    into a compact record. Non-sites (is_site false) return None."""
    if not o.get("is_site"):
        return None
    lang = lang or (o.get("file", "").split("/")[0] if "/" in o.get("file", "") else None)
    ctx = dict(o.get("context") or {})
    gen = ctx.pop("in_generic_definition", None)
    if gen is not None:
        ctx["generic"] = {"in_generic_definition": gen}
    ctx.setdefault("macro", "none")
    rec = {"schema_version": "0", "record_type": "site",
           "anchor": {"path": o["file"], "line": o["line"], "col": o.get("anchor_col") or 1,
                      "token": o.get("anchor_token", ""), "ordinal": 0},
           "repo": repo or f"conformance/{lang}", "commit": "0" * 40, "language": lang,
           "analyzer": {"name": labeller, "version": "legacy-label", "level": "L"},
           "kind": o.get("kind", UNKNOWN), "kind_family": o.get("kind_family", UNKNOWN),
           "stages": [{"op": op, "form": f} for op, f in zip(o.get("ops", []), o.get("forms", []))],
           "sources": [], "context": ctx}
    for i, s in enumerate(o.get("sources", [])):
        src = {"id": f"s{i}", "role": s.get("role", UNKNOWN), "structure": {"class": s.get("class", UNKNOWN)}}
        for vf in ("required", "required_min", "inner_required", "declared", "provided"):
            if vf in s:
                src[vf] = s[vf]
        rec["sources"].append(src)
    for k in ("consumption", "early_exit", "mutation", "execution", "escapes", "nest_depth", "rules"):
        if k in o:
            rec[k] = o[k]
    if o.get("escape_kinds"):
        rec["escape_kinds"] = o["escape_kinds"]
    if "idiom_field" in o:
        rec["idiom"] = o["idiom_field"]
    if o.get("confidence") in ("high", "medium", "low"):
        rec["confidence"] = o["confidence"]          # schema v1 field
    rec["notes"] = f"conf={o.get('confidence', '?')}; " + (o.get("note") or "")
    return rec


def load_any(path, labeller=None):
    """Records file in the record schema, the compact label format (a subset of it), or the
    legacy label format (converted)."""
    out = []
    lab = labeller or os.path.basename(os.path.dirname(os.path.abspath(path)))
    for r in V.load_records(path):
        if "is_site" in r and "record_type" not in r:
            c = from_legacy_label(r, lab)
            if c is not None:
                out.append(c)
        else:
            out.append(r)
    return out


# ====================================================================== command line
def _dump(obj, path):
    txt = json.dumps(obj, indent=1, default=str).replace("NaN", "null")
    if path:
        with open(path, "w", encoding="utf-8") as f:
            f.write(txt + "\n")
    else:
        print(txt)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="mode", required=True)
    c = sub.add_parser("conformance")
    c.add_argument("--lang", required=True, choices=sorted(V.LANG_EXT))
    c.add_argument("--records", required=True)
    c.add_argument("--expected", default=os.path.join(CONF_DIR, "expected.jsonl"))
    c.add_argument("--corpus", help="default spec/conformance/<lang>")
    c.add_argument("--strip-prefix", help="prefix to remove from anchor paths")
    c.add_argument("--strict-unmarked", action="store_true")
    c.add_argument("--json")
    c.add_argument("--md")
    c.add_argument("--title")
    p = sub.add_parser("pairwise")
    p.add_argument("--ref", required=True)
    p.add_argument("--test", required=True)
    p.add_argument("--all-repos", action="store_true", help="also count repositories present on one side only")
    p.add_argument("--field-scope", choices=["all", "primary"], default="all")
    p.add_argument("--bootstrap", type=int, default=0)
    p.add_argument("--seed", type=int, default=20261206)
    p.add_argument("--json")
    p.add_argument("--md")
    s = sub.add_parser("synth-expected")
    s.add_argument("--lang", required=True, choices=sorted(V.LANG_EXT))
    s.add_argument("--expected", default=os.path.join(CONF_DIR, "expected.jsonl"))
    s.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        if a.mode == "conformance":
            res = conformance(load_any(a.records), expected_rows(a.expected), a.lang, a.corpus, a.strip_prefix,
                              a.strict_unmarked)
            _dump(res, a.json) if a.json else None
            md = conformance_markdown(res, a.title)
            if a.md:
                with open(a.md, "w", encoding="utf-8") as f:
                    f.write(md)
            print(f"{a.lang}: idioms passed {res['idioms_passed']}/{res['idioms_total']}; found "
                  f"{res['counts']['found']}/{res['counts']['expected_records']} records", file=sys.stderr)
            if not a.json and not a.md:
                print(md)
        elif a.mode == "pairwise":
            res = pairwise(load_any(a.ref), load_any(a.test), a.all_repos, a.bootstrap, a.seed,
                           a.field_scope)
            _dump(res, a.json) if a.json else None
            md = pairwise_markdown(res)
            if a.md:
                with open(a.md, "w", encoding="utf-8") as f:
                    f.write(md)
            if not a.json and not a.md:
                print(md)
            p = res["scopes"]["all"]["pooled"]
            print(f"precision {_f(p['precision'])} recall {_f(p['recall'])} exact {p['exact']} near {p['near']}",
                  file=sys.stderr)
        else:
            recs = synth_expected(expected_rows(a.expected), a.lang)
            with open(a.out, "w", encoding="utf-8") as f:
                for r in recs:
                    f.write(json.dumps(r) + "\n")
            print(f"wrote {len(recs)} records", file=sys.stderr)
    except OSError as e:
        print(f"cannot read input: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
