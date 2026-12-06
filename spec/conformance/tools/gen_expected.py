"""Expand idioms.py into ../expected.jsonl and ../catalogue.md, and check the expected
records against mechanical consequences of the codebook (self-check). Spec version 2.

Run from anywhere:  python3 -I spec/conformance/tools/gen_expected.py
Exit status 1 if a check fails.
"""
import copy, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from idioms import IDIOMS, DECLARED, L4  # noqa: E402

AXES = ["passes", "direction", "access", "size", "position", "stability", "mutation", "element", "order"]
BASE = {"passes": "single", "direction": "forward", "access": "sequential", "size": "none", "position": "none",
        "stability": "none", "mutation": [], "element": "value", "order": "none"}
VAL2AX = {"multi": "passes", "restartable": "passes", "reverse_only": "direction", "double_ended": "direction",
          "reverse_step": "direction", "transient": "element", "random": "access",
          "contiguous": "access", "finite": "size", "exact": "size", "infinite": "size", "equality": "position",
          "ordered": "position", "stable": "stability", "proxy": "element", "reference": "element",
          "sequenced": "order", "sorted": "order"}
MUT = ["swap", "assign", "append", "structural"]
ORDER = {"passes": ["single", "restartable", "multi"], "direction": ["forward", "reverse_only", "double_ended", "reverse_step"],
         "access": ["sequential", "random", "contiguous"], "size": ["none", "finite", "exact"],
         "position": ["none", "equality", "ordered"], "order": ["none", "sequenced", "sorted"]}


def delta(s, unknown=()):
    """codebook v1 Delta notation: at most one value per axis (two values on one axis is an error)."""
    v = copy.deepcopy(BASE)
    seen = set()
    for tok in (s or "").split():
        if tok in MUT:
            v["mutation"].append(tok)
        else:
            ax = VAL2AX[tok]
            if ax in seen:
                raise ValueError(f"Delta notation: two values on axis {ax} in {s!r}")
            seen.add(ax)
            v[ax] = tok
    for ax in unknown:
        v[ax] = ["unknown"] if ax == "mutation" else "unknown"
    return v


def ge(ax, a, b):
    return ORDER[ax].index(a) >= ORDER[ax].index(b)


REARRANGE = {"sort", "partition", "rotate", "reverse", "shuffle", "select", "heap"}
POSITIONAL_TERMINALS = {"index_read", "index_write", "nth", "back", "front", "size", "is_empty", "raw_view",
                        "swap_elements", "insert", "erase", "append"}


def req_min(req, stages, write_behind, exhaustive, semantic_exact):
    """codebook R-REQ-MIN (steps M1-M6; unchanged in v2)."""
    m = copy.deepcopy(req)
    ops = [s[0] for s in stages or []]
    rearr = any(st[0] in REARRANGE and st[1] == "in_place" for st in stages or [])
    raw = "raw_view" in ops
    # M1 access
    if not (m["access"] == "contiguous" and raw):
        m["access"] = "sequential"
    # M2 direction
    m["direction"] = "forward"
    # M3 size
    if raw and req["size"] == "exact":
        m["size"] = "exact"
    elif req["size"] == "finite":
        m["size"] = "finite"
    elif req["size"] == "exact":
        m["size"] = "finite" if (semantic_exact or exhaustive) else "none"
    # M4 passes
    if rearr or "swap" in req["mutation"] or req["position"] in ("equality", "ordered"):
        m["passes"] = "multi"
    elif write_behind:
        m["passes"] = req["passes"]
    else:
        m["passes"] = "single"
    # M5 mutation: a rearrangement needs only swap
    if rearr and "assign" in m["mutation"]:
        m["mutation"] = ["swap" if f == "assign" else f for f in m["mutation"]]
        m["mutation"] = list(dict.fromkeys(m["mutation"]))
    return m


def mut_summary(sources):
    best = "none"
    rank = ["none", "swap", "assign", "append", "structural"]
    for s in sources:
        for f in s["required"]["mutation"]:
            if f in rank and rank.index(f) > rank.index(best):
                best = f
    return best


def kind_family_of(kind):
    return {"call": "library", "pipeline": "library", "comprehension": "library", "broadcast": "library",
            "foreach_loop": "loop", "index_loop": "loop", "cursor_loop": "loop", "recursion": "recursion",
            "access": "access"}.get(kind)


def expand_sources(srcs, stages, lang=None, iid=None, site=None):
    out = []
    site = site or {}
    for i, s in enumerate(srcs):
        e = {"id": f"s{i}", "role": s["role"], "structure": {"class": s["class"]}}
        if s["required"] is not None:
            e["required"] = delta(s["required"])
            ops = [st[0] for st in stages or []]
            exhaustive = (site.get("early") == "none" and site.get("fam") != "access" and not s.get("inf", False)
                          and site.get("mode") != "lazy_escape" and s["role"] != "sink"
                          and not (ops and ops[-1] in POSITIONAL_TERMINALS))
            semantic = s.get("sem_exact", False) or (ops and ops[-1] in ("size", "raw_view"))
            e["required_min"] = req_min(e["required"], stages, s.get("wb", False), exhaustive, semantic)
        if "inner" in s:
            e["inner_required"] = delta(s["inner"])
        if s.get("declared") == "DECL" and lang:
            native, d, unk = DECLARED[iid][lang]
            e["declared_native"] = native
            e["declared"] = delta(d, unk)
        out.append(e)
    return out


def build(idm, r, lang=None):
    """Expected record for one language (lang=None: the default/neutral record)."""
    r = copy.deepcopy(r)
    ov = r["overrides"].get(lang, {}) if lang else {}
    stages = ov.get("stages", r["stages"])
    srcs = copy.deepcopy(r["sources"])
    for k, v in ov.items():
        if k.startswith("sources.") and k.count(".") == 2:
            _, i, field = k.split(".")
            srcs[int(i)][field] = v
    if "sources-" in ov:
        srcs = [s for i, s in enumerate(srcs) if i not in ov["sources-"]]
    if "sources+" in ov:
        srcs = srcs + ov["sources+"]
    if r["record_type"] == "instantiation":
        return {"idiom": idm["id"], "record": r["sub"], "record_type": "instantiation",
                "sources": [{"id": "s0", "structure": {"class": srcs[0]["class"]}}]}
    ctx = {"code_role": "src", "macro": "none", "vendored": False, "generated": False}
    for k, v in r["ctx"].items():
        if k == "generic":
            ctx["generic"] = {"in_generic_definition": bool(v)}
        else:
            ctx[k] = v
    for k, v in ov.items():
        if k.startswith("ctx.") and k != "ctx.macro":
            ctx[k[4:]] = v
    if "ctx.macro" in ov:
        ctx["macro"] = ov["ctx.macro"]
    e = {"idiom": idm["id"], "record": r["sub"], "record_type": "site",
         "kind_family": r["fam"], "stages": [stage_obj(st) for st in stages]}
    status = ov.get("status", r.get("status"))
    if status:
        e["site_status"] = status
        if status == "undetermined":
            e["status_basis"] = ov.get("basis", r.get("basis"))
    kind = ov.get("kind", r["kind"])
    if kind is None and r["fam"] == "library":
        kind = "call" if len(stages) + len(r["uses"] or []) == 1 else "pipeline"
    if kind:
        e["kind"] = kind
    if r["uses"]:
        e["uses"] = [{"op": o, "form": f} for o, f in r["uses"]]
    mode = ov.get("mode", r["mode"])
    e["sources"] = expand_sources(srcs, stages, lang, idm["id"],
                                  site={"early": ov.get("early", r["early"]), "fam": r["fam"], "mode": mode})
    into = ov.get("into", r["into"]) if "into" in ov else r["into"]
    e["consumption"] = {"mode": mode, "into": into}
    e["early_exit"] = ov.get("early", r["early"])
    e["mutation"] = mut_summary(e["sources"])
    e["execution"] = r["execution"]
    e["escapes"] = r["escapes"]
    if r["escape_kinds"]:
        e["escape_kinds"] = r["escape_kinds"]
    e["idiom_field"] = ov.get("idiom", r["idiom"])
    if r["nest"]:
        e["nest_depth"] = r["nest"]
    if r["joint"]:
        e["joint"] = r["joint"]
    if r["retrav"]:
        e["retraversal_group"] = r["retrav"]
    e["context"] = ctx
    if r["fam"] == "access":
        e["access_class"] = access_class(e["stages"])
    if r.get("body"):
        e["_body"] = r["body"]
    return e


def stage_obj(st):
    """(op, form) or (op, form, args) -> stage object (v2: stage args for index kinds)."""
    d = {"op": st[0], "form": st[1]}
    if len(st) > 2 and st[2]:
        d["args"] = dict(st[2])
    return d


INDEX_OPS = {"index_read", "index_write", "front", "back", "swap_elements", "insert", "erase", "nth"}


def access_class(stages):
    """codebook v2 R-ACCESS: access class from the canonical op and the index kind."""
    op = stages[-1]["op"]
    k = stages[-1].get("args", {}).get("k")
    if op in ("size", "is_empty"):
        return "size_query"
    if op == "raw_view":
        return "raw_view"
    if op in ("append", "insert", "erase", "resize"):
        return "structural"
    if op == "slice":
        return "slice"
    if op in ("front", "back"):
        return "const_index"
    if op in ("index_read", "index_write", "swap_elements", "nth"):
        if k is None:
            raise ValueError(f"index stage {op} without args.k")
        return "const_index" if k in ("literal", "constant") else "computed_index"
    raise ValueError(f"no access class for op {op}")


def diff_override(base, other):
    """fields of other that differ from base (shallow, per top-level key and per source)."""
    d = {}
    for k in other:
        if k in ("idiom", "record"):
            continue
        if other.get(k) != base.get(k):
            d[k] = other[k]
    return d


ORDER_FREE_IDIOMS = {"fold", "count", "any_all", "min_max", "map"}


def check(idm, e, lang):
    """Mechanical consequences of the codebook. Returns list of messages."""
    errs = []
    if e["record_type"] != "site":
        return errs
    fam = e["kind_family"]
    ops = [s["op"] for s in e["stages"]] + [u["op"] for u in e.get("uses", [])]
    for s in e["sources"]:
        q = s["required"]
        tag = f"{idm['id']}.{e['record']}[{lang or '*'}] {s['id']}"
        positional = e["stages"][-1]["op"] in ("index_read", "nth", "back", "front", "size", "is_empty")
        exhaustive = (e["early_exit"] == "none" and e["consumption"]["mode"] not in ("lazy_escape",)
                      and fam != "access" and s["role"] != "sink" and "joint" not in e and not positional)
        infinite_ok = s["structure"]["class"] == "integer_range" or src_flag(idm, e, s, "inf")  # provided infinite
        if exhaustive and not infinite_ok and not src_flag(idm, e, s, "pattern") \
                and not src_flag(idm, e, s, "positional") and not ge("size", q["size"], "finite"):
            errs.append(f"{tag}: R-SIZE-1 exhaustive but size {q['size']}")
        if q["direction"] in ("reverse_only", "double_ended") and not ge("size", q["size"], "finite"):
            errs.append(f"{tag}: R-SIZE-2 reverse direction needs finite")
        raw = e["stages"][-1]["op"] == "raw_view"
        if e["consumption"]["mode"] == "position" and not raw and not src_flag(idm, e, s, "pattern") \
                and not (q["passes"] == "multi" and q["position"] != "none"):
            errs.append(f"{tag}: R-RESULT position result needs multi+equality")
        if fam == "access" and s["role"] != "sink" and q["order"] != "none":
            errs.append(f"{tag}: R-ORDER O3 access site with order {q['order']}")
        if e.get("retraversal_group") and q["passes"] == "single":
            errs.append(f"{tag}: R-PASS-2 retraversal needs restartable")
        if e["consumption"]["mode"] == "multi_use" and q["passes"] == "single":
            errs.append(f"{tag}: R-PASS-2 multi_use needs restartable")
        if ("binary_search" in ops or e.get("idiom_field") == "binary_search" or "merge" in ops) and q["order"] != "sorted" \
                and s["role"] != "sink":
            errs.append(f"{tag}: R-ORDER-4 sorted")
        if fam == "loop" and q["order"] == "none" and s["role"] != "sink":
            if e.get("idiom_field") not in ORDER_FREE_IDIOMS and "structural" not in q["mutation"] \
                    and q["passes"] == "single" and e.get("_body") != "order_free_inner_loop" \
                    and not src_flag(idm, e, s, "positional"):
                errs.append(f"{tag}: R-ORDER-3 loop with order none but idiom {e.get('idiom_field')}")
        if "swap" in q["mutation"] and s["required_min"]["passes"] != "multi":
            errs.append(f"{tag}: R-REQ-MIN swap needs multi")
        if s["role"] == "sink" and q["order"] != "none":
            errs.append(f"{tag}: sink order")
        if q["access"] == "random" and q["position"] == "ordered":
            errs.append(f"{tag}: R-POS-2 ordered redundant with random")
        if e["execution"] == "parallel" and not (q["passes"] == "multi" and q["access"] == "random"):
            errs.append(f"{tag}: R-PAR")
    if e["escapes"] != bool(e.get("escape_kinds")):
        errs.append(f"{idm['id']}.{e['record']}: escapes vs escape_kinds")
    if e["escapes"] and e["consumption"]["mode"] not in ("lazy_escape", "position", "multi_use") \
            and fam not in ("loop", "recursion"):
        errs.append(f"{idm['id']}.{e['record']}: R-SCOPE escaping mode")
    if e["stages"][-1]["op"] == "raw_view" and e["consumption"]["mode"] != "position":
        errs.append(f"{idm['id']}.{e['record']}: R-RESULT (v2) raw_view consumption must be position")
    if fam == "access":
        if e["early_exit"] != "none":
            errs.append(f"{idm['id']}.{e['record']}: R-EXIT access site early_exit {e['early_exit']}")
        if len(e["stages"]) != 1:
            errs.append(f"{idm['id']}.{e['record']}: R-ACCESS access site with {len(e['stages'])} stages")
    for st in e["stages"]:
        if st["op"] in INDEX_OPS - {"nth"} and fam == "access" and st["op"] not in ("insert", "erase") \
                and "k" not in st.get("args", {}) and st["op"] not in ("front", "back"):
            errs.append(f"{idm['id']}.{e['record']}: R-ACCESS index stage {st['op']} without args.k")
    if e.get("site_status") == "undetermined" and not e.get("status_basis"):
        errs.append(f"{idm['id']}.{e['record']}: R-STATUS-3 undetermined without status_basis")
    if fam == "loop" and e["consumption"]["mode"] != "loop":
        errs.append(f"{idm['id']}.{e['record']}: loop consumption")
    if any(s["form"] == "in_place" for s in e["stages"]) and e["mutation"] == "none":
        errs.append(f"{idm['id']}.{e['record']}: in_place stage without mutation")
    if "joint" in e:
        for s in e["sources"]:
            if s["role"] != "sink" and s["required"]["size"] != "none":
                errs.append(f"{idm['id']}.{e['record']}: R-ZIP-FIN joint any but size {s['required']['size']}")
    return errs


def src_flag(idm, e, s, flag):
    """flags of the compact source spec (inf, pattern, positional) looked up by source id."""
    for r in idm["records"]:
        if r["sub"] == e["record"]:
            i = int(s["id"][1:])
            srcs = r["sources"]
            ov = r["overrides"].get(e.get("_lang"), {}) if e.get("_lang") else {}
            if "sources+" in ov or "sources-" in ov:
                return False
            return i < len(srcs) and bool(srcs[i].get(flag))
    return False


def full_record(e, lang):
    """Wrap an expected record into a complete record and validate it against the schema."""
    unk = {ax: (["unknown"] if ax == "mutation" else "unknown") for ax in AXES}
    if e["record_type"] == "instantiation":
        return {"schema_version": "2", "record_type": "instantiation",
                "site_anchor": {"path": "x", "line": 1, "col": 1}, "repo": "r", "commit": "0" * 40,
                "language": lang, "analyzer": {"name": "expected", "version": "0", "level": "L"},
                "type_args": ["T"], "sources": [dict(e["sources"][0], provided=unk)], "resolution": {}}
    rec = {k: v for k, v in e.items() if k not in ("idiom", "record", "idiom_field", "_body", "_lang")}
    rec.update({"schema_version": "2", "anchor": {"path": "x", "line": 1, "col": 1}, "repo": "r",
                "commit": "0" * 40, "language": lang,
                "analyzer": {"name": "expected", "version": "0", "level": "L"},
                "kind": e.get("kind", "unknown"), "kind_family": e["kind_family"] or "unknown",
                "idiom": e["idiom_field"], "resolution": {}})
    for s in rec["sources"]:
        s["provided"] = unk
    return rec


def main():
    import jsonschema
    schema = json.load(open(os.path.join(HERE, "..", "..", "record.schema.json")))
    validator = jsonschema.Draft202012Validator(schema)
    lines, errs, n_records = [], [], 0
    for idm in IDIOMS:
        for r in idm["records"]:
            base = build(idm, r, None)
            out = {k: v for k, v in base.items() if k not in ("_body", "_lang")}
            ovs = {}
            for lang in L4:
                if idm["natural"][lang].startswith("n:"):
                    continue
                e = build(idm, r, lang)
                e["_lang"] = lang
                errs += check(idm, e, lang)
                del e["_lang"]
                for err in validator.iter_errors(full_record(copy.deepcopy(e), lang)):
                    errs.append(f"{idm['id']}.{r['sub']}[{lang}] schema: {err.message[:200]}")
                d = {k: v for k, v in diff_override(base, e).items() if k not in ("_body", "_lang")}
                if d:
                    ovs[lang] = d
            errs += check(idm, base, None)
            if ovs:
                out["lang_overrides"] = ovs
            out["languages"] = [l for l in L4 if not idm["natural"][l].startswith("n:")]
            lines.append(json.dumps(out, sort_keys=False))
            n_records += 1
        if not idm["records"]:
            lines.append(json.dumps({"idiom": idm["id"], "record": None, "record_type": "none",
                                     "languages": [l for l in L4 if not idm["natural"][l].startswith("n:")],
                                     "note": "no site expected"}))
    open(os.path.join(HERE, "..", "expected.jsonl"), "w").write("\n".join(lines) + "\n")
    write_catalogue()
    print(f"{len(IDIOMS)} idioms, {n_records} expected records")
    for e in errs:
        print("CHECK:", e)
    return 1 if errs else 0


def fmt_delta(s):
    return "Δ{" + ", ".join((s or "").split()) + "}"


def acc_counts():
    c = {}
    for idm in IDIOMS:
        for r in idm["records"]:
            if r["record_type"] != "site" or r["fam"] != "access":
                continue
            for lang in L4:
                if idm["natural"][lang].startswith("n:"):
                    continue
                e = build(idm, r, lang)
                c[e["access_class"]] = c.get(e["access_class"], 0) + 1
    return c


def write_catalogue():
    L = ["# Conformance catalogue (generated by `tools/gen_expected.py` from `tools/idioms.py`; do not edit by hand)", "",
         "Each idiom is described neutrally; its expected records are in `expected.jsonl` "
         "(one line per record, keyed by `idiom` and `record`). Implementations: "
         "`cpp/idioms.cpp`, `rust/idioms.rs`, `swift/idioms.swift`, `julia/idioms.jl` (plus the files "
         "for context idioms listed below); each function is named `idiom_<ID>_<name>` and each site "
         "carries a marker comment `SITE <ID>.<record>` on the line of its anchor token.", "",
         "Naturalness: **y** natural, **a** awkward but implemented, **–** no natural form (not implemented, "
         "not compared; reason given). Required vectors use the codebook's Δ notation.", "",
         "| Id | Name | C++ | Rust | Swift | Julia | Records (op sequence → required per source) | Covers |",
         "|---|---|---|---|---|---|---|---|"]
    for idm in IDIOMS:
        cells = []
        for l in L4:
            v = idm["natural"][l]
            cells.append("y" if v == "y" else ("a" if v.startswith("a:") else "–"))
        recs = []
        for r in idm["records"]:
            if r["record_type"] == "instantiation":
                recs.append(f"{r['sub']}: instantiation record (F only)")
                continue
            ops = ",".join(f"{st[0]}({st[1]})" for st in r["stages"])
            reqs = "; ".join(f"{s['role']} {s['class']} {fmt_delta(s['required'])}" for s in r["sources"])
            ov = f" [overrides: {', '.join(r['overrides'])}]" if r["overrides"] else ""
            recs.append(f"{r['sub']}: {ops} → {reqs}{ov}")
        if not idm["records"]:
            recs = ["no record (trap)"]
        L.append(f"| {idm['id']} | `{idm['name']}` | " + " | ".join(cells) + " | " + "<br>".join(recs) +
                 f" | {idm['covers']} |")
    L += ["", "## Descriptions and missing forms", ""]
    for idm in IDIOMS:
        miss = "; ".join(f"{l}: {idm['natural'][l][2:]}" for l in L4 if idm["natural"][l] != "y")
        L.append(f"- **{idm['id']} {idm['name']}.** {idm['desc']}" + (f" *Not natural / awkward:* {miss}." if miss else ""))
    cov = {ax: {} for ax in AXES}
    kinds = {}
    for idm in IDIOMS:
        for r in idm["records"]:
            if r["record_type"] != "site":
                continue
            for lang in L4:
                if idm["natural"][lang].startswith("n:"):
                    continue
                k = build(idm, r, lang).get("kind", "(not prescribed)")
                kinds[k] = kinds.get(k, 0) + 1
            for s in r["sources"]:
                v = delta(s["required"])
                for ax in AXES:
                    vals = v[ax] if ax == "mutation" else [v[ax]]
                    for x in (vals or ["[]"]):
                        cov[ax][x] = cov[ax].get(x, 0) + 1
    L += ["", "## Coverage of required values (number of expected source vectors with each value)", ""]
    for ax in AXES:
        L.append(f"- **{ax}**: " + ", ".join(f"{k} {n}" for k, n in sorted(cov[ax].items())))
    L += ["", "Expected site kinds, counted per (record, language): " + ", ".join(f"{k} {n}" for k, n in sorted(kinds.items())) + ".",
          "Provided-only values are exercised by the source types of the implementations: `infinite` "
          "(I27, I30), `proxy` (I71 `std::vector<bool>`, C++ `views::zip` in I27/I28), `sorted` + distinct "
          "(I74 Rust `BTreeSet`, I89), order `none` (I87, I88), `stable` (I61 `std::list`). Not covered: "
          "provided `transient` (no idiom uses a lending iterator) and `restartable` provided sources "
          "(Swift `StrideTo` appears only in I50 as an index range).",
          "Version 2 adds 88 idioms numbered I111-I207 (the numbers I152, I190, I193, I194, I199 and I203-I206 are "
          "unused: they were drafted and withdrawn before freezing because another idiom covers the rule or the form "
          "needs a third-party library). Rules changed or added in v2 without an idiom, and why: R-STATUS-3 bases "
          "`external_type`/`external_value`/`external_macro` and the third-party table rows (the corpus is "
          "standard-library only); R-LANG-1 `.ino` (the comparator does not scan `.ino` files yet, change K-3); "
          "R-UNIT-3g re-sliced cursors and R-CANON-18 `findall` (rule text and the gaps table only); "
          "R-ANCHOR-7's implicit-constructor extension; R-PAR `@distributed` (needs worker processes); R-EXCL-2 "
          "publishers (Apple-only frameworks). New structure classes are exercised by I112 (`raw_buffer`), I154 (`float_range`) and I155 "
          "(`sparse_array`); a provided-infinite loop source by I144; `site_status: undetermined` by I157 and I158; "
          "every access site carries `access_class` and its index stages `args.k` (codebook R-ACCESS). Counts of "
          "access classes over (record, language) pairs: " + ", ".join(f"{k} {n}" for k, n in sorted(acc_counts().items())) + ".", ""]
    L += ["## Checks", "",
          "- `python3 -I tools/gen_expected.py` regenerates this file and `expected.jsonl`, validates every "
          "expected record (wrapped into a full record) against `../record.schema.json`, and applies the "
          "mechanical consequences of the codebook (R-SIZE-1/2, R-RESULT, R-PASS-2, R-ORDER-3/4, R-REQ-MIN, "
          "R-SCOPE, R-ZIP-FIN, R-PAR; v2 adds: raw_view consumption `position`, access sites with one stage, "
          "`early_exit: none`, order `none` and an `access_class`, index stages with `args.k`, `undetermined` with a "
          "`status_basis`, escaping loops keep `loop`, provided-infinite sources exempt from R-SIZE-1).",
          "- C: `clang -std=c11 -Wall -fsyntax-only cpp/csrc/util.c` (the C source that makes `cpp/csrc/util.h` a C header, I180).",
          "- `python3 -I tools/check_markers.py` checks that every expected record has exactly one `SITE` "
          "marker per natural language and every marker has an expected record.",
          "- C++: `clang++ -std=c++23 -Wall -Wextra -fsyntax-only` on every `.cpp` (clang 18.1.3, libstdc++ 13).",
          "- Rust: `rustc --edition 2021 --crate-type lib --emit=metadata` on every `.rs`, and "
          "`rustc --test` on `idioms.rs` (rustc 1.97.0).",
          "- Swift: `swiftc -typecheck -swift-version 6` on every `.swift` (Swift 6.3.2, Linux, standard library only).",
          "- Julia: `julia --startup-file=no julia/check.jl` loads all files and calls every idiom once (Julia 1.13.4), "
          "except I144, which loops forever by design.",
          ""]
    L += ["", "## No natural form, per language", ""]
    for l in L4:
        ids = [f"{i['id']}" for i in IDIOMS if i["natural"][l].startswith("n:")]
        L.append(f"- **{l}** ({len(ids)}): {', '.join(ids)}")
    open(os.path.join(HERE, "..", "catalogue.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
