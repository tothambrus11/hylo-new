"""Expand idioms.py into ../expected.jsonl and ../catalogue.md, and check the expected
records against mechanical consequences of the codebook (self-check).

Run from anywhere:  python3 -I spec/conformance/tools/gen_expected.py
Exit status 1 if a check fails.
"""
import copy, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from idioms import IDIOMS, DECLARED_I94, L4  # noqa: E402

AXES = ["passes", "direction", "access", "size", "position", "stability", "mutation", "element", "order"]
BASE = {"passes": "single", "direction": "forward", "access": "sequential", "size": "none", "position": "none",
        "stability": "none", "mutation": [], "element": "value", "order": "none"}
VAL2AX = {"multi": "passes", "reverse_consume": "direction", "reverse_step": "direction", "random": "access",
          "contiguous": "access", "finite": "size", "exact": "size", "infinite": "size", "equality": "position",
          "ordered": "position", "stable": "stability", "proxy": "element", "reference": "element",
          "sequenced": "order", "sorted": "order", "sorted_unique": "order"}
MUT = ["swap", "assign", "append", "structural"]
ORDER = {"passes": ["single", "multi"], "direction": ["forward", "reverse_consume", "reverse_step"],
         "access": ["sequential", "random", "contiguous"], "size": ["none", "finite", "exact"],
         "position": ["none", "equality", "ordered"], "order": ["none", "sequenced", "sorted", "sorted_unique"]}


def delta(s, unknown=()):
    v = copy.deepcopy(BASE)
    for tok in (s or "").split():
        if tok in MUT:
            v["mutation"].append(tok)
        else:
            v[VAL2AX[tok]] = tok
    for ax in unknown:
        v[ax] = ["unknown"] if ax == "mutation" else "unknown"
    return v


def ge(ax, a, b):
    return ORDER[ax].index(a) >= ORDER[ax].index(b)


def req_min(req, stages, write_behind):
    """codebook R-REQ-MIN"""
    m = copy.deepcopy(req)
    ops = [s[0] for s in stages or []]
    if not (m["access"] == "contiguous" and "raw_view" in ops):
        m["access"] = "sequential"
    m["direction"] = "forward"
    if m["size"] == "exact":
        m["size"] = "finite"
    keep_multi = ("swap" in m["mutation"]) or write_behind or m["position"] in ("equality", "ordered")
    m["passes"] = "multi" if (keep_multi and req["passes"] == "multi") or ("swap" in m["mutation"]) else "single"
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


def expand_sources(srcs, stages, lang=None, iid=None):
    out = []
    for i, s in enumerate(srcs):
        e = {"id": f"s{i}", "role": s["role"], "structure": {"class": s["class"]}}
        if s["required"] is not None:
            e["required"] = delta(s["required"])
            e["required_min"] = req_min(e["required"], stages, s.get("wb", False))
        if "inner" in s:
            e["inner_required"] = delta(s["inner"])
        if s.get("declared") == "DECL" and lang:
            native, d, unk = DECLARED_I94[lang]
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
            ctx["generic"] = {"in_generic_definition": True}
        else:
            ctx[k] = v
    if "ctx.macro" in ov:
        ctx["macro"] = ov["ctx.macro"]
    e = {"idiom": idm["id"], "record": r["sub"], "record_type": "site",
         "kind_family": r["fam"], "stages": [{"op": o, "form": f} for o, f in stages]}
    if r["kind"]:
        e["kind"] = r["kind"]
    if r["uses"]:
        e["uses"] = [{"op": o, "form": f} for o, f in r["uses"]]
    e["sources"] = expand_sources(srcs, stages, lang, idm["id"])
    mode = ov.get("mode", r["mode"])
    into = ov.get("into", r["into"]) if "into" in ov else r["into"]
    e["consumption"] = {"mode": mode, "into": into}
    e["early_exit"] = r["early"]
    e["mutation"] = mut_summary(e["sources"])
    e["execution"] = r["execution"]
    e["escapes"] = r["escapes"]
    if r["escape_kinds"]:
        e["escape_kinds"] = r["escape_kinds"]
    e["idiom_field"] = r["idiom"]
    if r["nest"]:
        e["nest_depth"] = r["nest"]
    if r["joint"]:
        e["joint"] = r["joint"]
    if r["retrav"]:
        e["retraversal_group"] = r["retrav"]
    e["context"] = ctx
    return e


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
        infinite_ok = s["structure"]["class"] == "integer_range"  # provided infinite in this corpus
        if exhaustive and not infinite_ok and not ge("size", q["size"], "finite"):
            errs.append(f"{tag}: R-SIZE-1 exhaustive but size {q['size']}")
        if q["direction"] == "reverse_consume" and not ge("size", q["size"], "finite"):
            errs.append(f"{tag}: R-SIZE-2 reverse_consume needs finite")
        if e["consumption"]["mode"] == "position" and not (q["passes"] == "multi" and q["position"] != "none"):
            errs.append(f"{tag}: R-RESULT position result needs multi+equality")
        if e.get("retraversal_group") and q["passes"] != "multi":
            errs.append(f"{tag}: R-PASS-2 retraversal needs multi")
        if ("binary_search" in ops or e.get("idiom_field") == "binary_search" or "merge" in ops) and q["order"] != "sorted" \
                and s["role"] != "sink":
            errs.append(f"{tag}: R-ORDER-4 sorted")
        if fam == "loop" and q["order"] == "none" and s["role"] != "sink":
            if e.get("idiom_field") not in ORDER_FREE_IDIOMS and "structural" not in q["mutation"] \
                    and q["passes"] != "multi":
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
    if e["escapes"] and e["consumption"]["mode"] not in ("lazy_escape", "position"):
        errs.append(f"{idm['id']}.{e['record']}: R-SCOPE escaping mode")
    if fam == "loop" and e["consumption"]["mode"] != "loop":
        errs.append(f"{idm['id']}.{e['record']}: loop consumption")
    if any(s["form"] == "in_place" for s in e["stages"]) and e["mutation"] == "none":
        errs.append(f"{idm['id']}.{e['record']}: in_place stage without mutation")
    if "joint" in e:
        for s in e["sources"]:
            if s["role"] != "sink" and s["required"]["size"] != "none":
                errs.append(f"{idm['id']}.{e['record']}: R-ZIP-FIN joint any but size {s['required']['size']}")
    return errs


def full_record(e, lang):
    """Wrap an expected record into a complete record and validate it against the schema."""
    unk = {ax: (["unknown"] if ax == "mutation" else "unknown") for ax in AXES}
    if e["record_type"] == "instantiation":
        return {"schema_version": "0", "record_type": "instantiation",
                "site_anchor": {"path": "x", "line": 1, "col": 1}, "repo": "r", "commit": "0" * 40,
                "language": lang, "analyzer": {"name": "expected", "version": "0", "level": "L"},
                "type_args": ["T"], "sources": [dict(e["sources"][0], provided=unk)], "resolution": {}}
    rec = {k: v for k, v in e.items() if k not in ("idiom", "record", "idiom_field")}
    rec.update({"schema_version": "0", "anchor": {"path": "x", "line": 1, "col": 1}, "repo": "r",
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
            out = dict(base)
            ovs = {}
            for lang in L4:
                if idm["natural"][lang].startswith("n:"):
                    continue
                e = build(idm, r, lang)
                errs += check(idm, e, lang)
                for err in validator.iter_errors(full_record(copy.deepcopy(e), lang)):
                    errs.append(f"{idm['id']}.{r['sub']}[{lang}] schema: {err.message[:200]}")
                d = diff_override(base, e)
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
            ops = ",".join(f"{o}({f})" for o, f in r["stages"])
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
    L += ["", "## No natural form, per language", ""]
    for l in L4:
        ids = [f"{i['id']}" for i in IDIOMS if i["natural"][l].startswith("n:")]
        L.append(f"- **{l}** ({len(ids)}): {', '.join(ids)}")
    open(os.path.join(HERE, "..", "catalogue.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
