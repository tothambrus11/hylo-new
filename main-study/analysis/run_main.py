#!/usr/bin/env python3
"""Pre-registered analysis of one language (preregistration.md sections 2, 3, 4, 7 and 9).

  python3 -I main-study/analysis/run_main.py --lang rust [--labels-root main-study/labels]
          [--reference main-study/labels/_adjudication/<lang>/reference] [--covariates FILE]
          [--out-dir main-study/results/<lang>] [--units main-study/units-final.csv]
          [--units-md main-study/units-final.md] [--label-error FILE]
          [--supplementary-root main-study/labels-supplementary] [--B 2000] [--K 200]
          [--allow-incomplete-for-testing]

Inputs: the region manifests of sample_regions.py (<labels-root>/_manifests/<lang>/), the labels
of every batch (<labels-root>/<lang>/<batch>/{labels,answers}.jsonl), copy 1 of every region;
for a doubled region the adjudicated reference (apply_adjudication.py) replaces copy 1. Units,
weights and strata from units-final.csv; the stratum sizes with unreachable units read as
eligible non-respondents from the tables of units-final.md (column "Nhat if unreachable were
eligible"). Stopping rule (section 9): the script refuses to run (exit 3, nothing written) while
any drawn region has no answer from its labeller(s) or a doubled region has no adjudicated
reference, unless --allow-incomplete-for-testing is given.

Outputs: <out-dir>/results.json (everything, with provenance: seed, input hashes, code hash) and
<out-dir>/results.md. Estimates are never pooled across languages. See README.md beside this file
for the mapping from pre-registered quantities to functions and tables, and for every assumption.
"""
import argparse
import datetime
import hashlib
import json
import math
import os
import platform
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
MS = os.path.dirname(HERE)
ROOT = os.path.dirname(MS)
for _p in (os.path.join(ROOT, "analyzers", "common"), os.path.join(MS, "tools"), MS):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import toolkit as K  # noqa: E402
from analysis import estimators as E  # noqa: E402
V = K.V

MAIN_SEED = K.MAIN_SEED
BOOT_SEED = f"{MAIN_SEED}|bootstrap"            # sampling-plan.md 9
LABEL_ERROR_SEED = f"{MAIN_SEED}|label-error"
ABOVE = ("multipass", "bidirectional", "random")
CLASSES = ("single", "multipass", "bidirectional", "random", "unknown")
CLASS_RANK = {"single": 0, "multipass": 1, "bidirectional": 2, "random": 3}
CORE_AXES = ("passes", "direction", "access", "size", "position")
MUTATION_VALUES = ("none", "swap", "assign", "append", "structural", "unknown")
NODE_HASH = ("linked_list", "hash_map", "hash_set", "sorted_map", "sorted_set", "insertion_ordered_map",
             "insertion_ordered_set")
RANDOM_ACCESS = ("random", "contiguous")
TEST_ROLES = ("test", "bench", "example")
SCOPES = {"src": ("src",), "test": ("test",), "combined": ("src", "test")}
REARRANGE = ("sort", "partition", "rotate", "reverse", "shuffle")
STRUCTURE_CLASSES = ("contiguous_growable", "fixed_array", "slice_view", "string", "bit_array", "linked_list",
                     "deque", "hash_map", "hash_set", "sorted_map", "sorted_set", "insertion_ordered_map",
                     "insertion_ordered_set", "heap", "integer_range", "float_range", "sparse_array", "raw_buffer",
                     "multidim_array", "generator", "io", "lazy_adaptor", "tuple_heterogeneous", "user_defined",
                     "unknown")
ACCESS_CLASSES = ("const_index", "computed_index", "slice", "size_query", "raw_view", "structural", "unknown")
MIN_REPOS, MIN_SITES = 10, 30                   # preregistration 7.2
SUPP_STRATA = ("H2|all", "U|unknown", "CHK|c-labelled")


class Incomplete(Exception):
    pass


# ---------------------------------------------------------------------------- tables
def class_vectors(lang, tables_dir=None):
    """Table-provided vector of each structure class in a language: the axis-wise minimum over the
    rows of spec/tables/<lang>.json (+ additions) with that class (what every tabled type of the
    class guarantees); an axis is `unknown` when a row leaves it unknown or outside the order.
    Classes without a row (user_defined, unknown, ...) have no table vector."""
    td = tables_dir or os.path.join(ROOT, "spec", "tables")
    rows = []
    for name in (f"{lang}.json", f"{lang}.additions.json"):
        p = os.path.join(td, name)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                rows += json.load(f).get("types", [])
    by = defaultdict(list)
    for t in rows:
        if isinstance(t.get("provided"), dict) and t.get("class"):
            by[t["class"]].append(t["provided"])
    out = {}
    for cls, provs in by.items():
        vec = {}
        for ax, order in V.ORDERS.items():
            vals = [p.get(ax, "unknown") for p in provs]
            vec[ax] = "unknown" if any(v not in order for v in vals) else order[min(order.index(v) for v in vals)]
        out[cls] = vec
    return out


def vector_class(vec):
    """Needed-class mapping (schema 4.5) applied to one capability vector."""
    return V.needed_class({"sources": [{"role": "input", "required": vec}]})


# ---------------------------------------------------------------------------- record features
def site_axis(srcs, ax):
    """Strongest value of a core axis over the given sources; `unknown` when an unknown value
    could raise it (the needed-class convention of schema 4.5)."""
    order = V.ORDERS[ax]
    if not srcs:
        return "unknown"
    best, unk = -1, False
    for s in srcs:
        req = s.get("required")
        v = req.get(ax, "unknown") if isinstance(req, dict) else "unknown"
        if v in order:
            best = max(best, order.index(v))
        else:
            unk = True
    if best < 0 or (unk and best < len(order) - 1):
        return "unknown"
    return order[best]


def _rank(ax, v):
    order = V.ORDERS[ax]
    return order.index(v) if v in order else -1


def _strictly_above(ax, hi, lo):
    """hi strictly stronger than lo on an axis (mutation: hi satisfies lo and not conversely)."""
    if ax == "mutation":
        return V.satisfies(ax, hi, lo) is True and V.satisfies(ax, lo, hi) is False
    a, b = _rank(ax, hi), _rank(ax, lo)
    return a >= 0 and b >= 0 and a > b


UNBOUNDED_EXPR = re.compile(r"(\.\.\.?\s*\)?\s*$)|(\biota\s*\(\s*[^,()]*\)\s*$)|countfrom|\brepeat(ed)?\b|"
                            r"\bcycle\b|stride\(\s*from:[^)]*\)\s*$", re.I)


def features(rec, tv):
    """Derived fields of one label used by the estimands (sections 2, 3 and 4)."""
    fam = rec.get("kind_family") or V.KIND_FAMILY.get(rec.get("kind"))
    ctx = rec.get("context") or {}
    role = ctx.get("code_role") or "unknown"
    scope = "src" if role == "src" else ("test" if role in TEST_ROLES else "other")
    srcs = [s for s in rec.get("sources") or [] if isinstance(s, dict)]
    nonsink = [s for s in srcs if s.get("role") != "sink"] or srcs     # as validate.needed_class
    first = nonsink[0] if nonsink else {}
    st = first.get("structure") if isinstance(first.get("structure"), dict) else {}
    cls1 = st.get("class") or "unknown"
    classes = [((s.get("structure") or {}).get("class") if isinstance(s.get("structure"), dict) else None) or "unknown"
               for s in nonsink]
    tvec = tv.get(cls1)
    prov_cls = vector_class(tvec) if tvec else None
    needed = V.needed_class(rec)
    axes = {ax: site_axis(nonsink, ax) for ax in CORE_AXES}
    req1 = first.get("required") if isinstance(first.get("required"), dict) else {}
    stages = [s for s in rec.get("stages") or [] if isinstance(s, dict)]
    ops = [s.get("op") for s in stages]
    cons = (rec.get("consumption") or {}).get("mode") if isinstance(rec.get("consumption"), dict) else None
    escapes = rec.get("escapes") is True
    kinds = rec.get("escape_kinds") if isinstance(rec.get("escape_kinds"), list) else []
    generic = bool(((ctx.get("generic") or {}) if isinstance(ctx.get("generic"), dict) else {}).get("in_generic_definition"))
    has_decl = any(isinstance(s.get("declared"), dict) for s in nonsink)
    decl_above = any(_strictly_above(ax, s["declared"].get(ax), (s.get("required") or {}).get(ax))
                     for s in nonsink if isinstance(s.get("declared"), dict) and isinstance(s.get("required"), dict)
                     for ax in V.ORDERS.keys() | {"mutation"})
    prov1 = first.get("provided") if isinstance(first.get("provided"), dict) else {}
    expr = str(first.get("expr") or "")
    infinite = (cls1 == "generator" or prov1.get("size") == "infinite"
                or (cls1 == "integer_range" and bool(UNBOUNDED_EXPR.search(expr))))
    idx = [s for s in stages if s.get("op") in ("index_read", "index_write")]
    rear = [k for k, o in enumerate(ops) if o in REARRANGE]
    return {
        "status": V.site_status(rec), "family": fam, "kind": rec.get("kind"), "scope": scope, "role": role,
        "trav": fam in V.TRAVERSAL_FAMILIES, "access": fam == "access",
        "needed": needed, "axes": axes, "mutation": rec.get("mutation") or "unknown",
        "cls1": cls1, "classes": classes, "t_access": (tvec or {}).get("access"), "prov_cls": prov_cls,
        "req1": req1, "ops": ops, "sort": "sort" in ops,
        "filter": "filter" in ops, "lazy_src": "lazy_adaptor" in classes, "consumption": cons,
        "escapes": escapes, "escape_kinds": kinds, "generic": generic,
        "retrav": bool(rec.get("retraversal_group")) or bool(rec.get("retraversal_with")) or cons == "multi_use",
        "has_declared": has_decl, "declared_above": decl_above, "infinite": infinite,
        "map_then_filter": any(a == "map" and b == "filter" for a, b in zip(ops, ops[1:])),
        "take_on_input": "take" in ops and any(c in ("io", "generator") for c in classes),
        "rearr_proxy": bool(rear) and ("bit_array" in classes or ("zip" in ops and ops.index("zip") < rear[-1])),
        "swap_elements": "swap_elements" in ops,
        "escape_iter": escapes and bool(set(kinds) & {"returned", "stored"}) and cons in ("lazy_escape", "position"),
        "access_class": rec.get("access_class") or "unknown",
        "index_k": ((idx[0].get("args") or {}).get("k") or "unknown") if idx else None,
    }


# ---------------------------------------------------------------------------- estimand specs
def spec(eid, label, status, den, cats, counts=False, family="trav"):
    return {"id": eid, "label": label, "status": status, "den": den, "cats": cats, "counts": counts,
            "family": family}


def T(f):
    return f["trav"]


def confirmatory_specs():
    out = [spec("P1", "share of traversal sites with needed class above single", "confirmatory", T,
                [("above_single", lambda f: f["needed"] in ABOVE)]),
           spec("P2", "distribution of needed class", "confirmatory", T,
                [(c, (lambda f, c=c: f["needed"] == c)) for c in CLASSES])]
    for ax in CORE_AXES:
        out.append(spec(f"P3.{ax}", f"distribution of the site value of required.{ax}", "confirmatory", T,
                        [(v, (lambda f, v=v, ax=ax: f["axes"][ax] == v)) for v in V.ORDERS[ax] + ["unknown"]]))
    out.append(spec("P3.mutation", "distribution of the site field mutation", "confirmatory", T,
                    [(v, (lambda f, v=v: (f["mutation"] if f["mutation"] in MUTATION_VALUES else "unknown") == v))
                     for v in MUTATION_VALUES]))
    out.append(spec("P4", "index loops on a random-access source class: share with needed class single (U6)",
                    "confirmatory", lambda f: f["trav"] and f["kind"] == "index_loop" and f["t_access"] in RANDOM_ACCESS,
                    [("single", lambda f: f["needed"] == "single")]))
    out.append(spec("P5", "distribution of the first non-sink source's structure.class (U1)", "confirmatory", T,
                    [(c, (lambda f, c=c: (f["cls1"] if f["cls1"] in STRUCTURE_CLASSES else "unknown") == c))
                     for c in STRUCTURE_CLASSES]))
    out.append(spec("P6a", "sites on a class with a table-provided vector: share whose provided class is above "
                    "the needed class", "confirmatory",
                    lambda f: f["trav"] and f["prov_cls"] in CLASS_RANK and f["needed"] in CLASS_RANK,
                    [("provided_above_needed", lambda f: CLASS_RANK[f["prov_cls"]] > CLASS_RANK[f["needed"]])]))
    out.append(spec("P6b", "sites on node-based or hash classes: share needing position >= equality, passes >= "
                    "restartable or direction reverse_step (U2)", "confirmatory",
                    lambda f: f["trav"] and f["cls1"] in NODE_HASH,
                    [("needs_more", lambda f: f["req1"].get("position") in ("equality", "ordered")
                      or f["req1"].get("passes") in ("restartable", "multi")
                      or f["req1"].get("direction") == "reverse_step")], counts=True))
    return out


P13 = lambda s: s["id"] == "P1" or s["id"] == "P2" or s["id"].startswith("P3")  # noqa: E731


def section4_specs(feats_all):
    """Rows of the table of section 4 marked yes or partial, as estimand specs."""
    def by_class_specs():
        rev = [f for f in feats_all if f["trav"] and f["axes"]["direction"] in ("reverse_only", "double_ended", "reverse_step")]
        out = []
        for c in sorted({f["cls1"] for f in rev}):
            out.append(spec(f"U9.class={c}", f"U9 by source class {c}", "secondary",
                            lambda f, c=c: f["trav"] and f["cls1"] == c and f["axes"]["direction"] in
                            ("reverse_only", "double_ended", "reverse_step"),
                            [(v, (lambda f, v=v: f["axes"]["direction"] == v)) for v in
                             ("reverse_only", "double_ended", "reverse_step")], counts=True))
        return out
    rows = [
        {"q": "U1", "text": "source distribution (Flux Q9)", "status": "confirmatory", "from_labels": "yes",
         "see": "P5", "specs": []},
        {"q": "U2", "text": "needed capability on non-random-access sources (Flux Q9)", "status": "confirmatory",
         "from_labels": "yes", "see": "P6b (counts with weights)", "specs": []},
        {"q": "U3", "text": "multipass need, by how obtained", "status": "secondary",
         "from_labels": "yes for the share; partial for the split", "specs": [
             spec("U3", "site passes restartable or multi; split restartable / multi", "secondary", T,
                  [("restartable_or_multi", lambda f: f["axes"]["passes"] in ("restartable", "multi")),
                   ("restartable", lambda f: f["axes"]["passes"] == "restartable"),
                   ("multi", lambda f: f["axes"]["passes"] == "multi")]),
             spec("U3.obtained", "among sites with passes restartable: re-traversal evidence (retraversal_group, "
                  "retraversal_with non-empty or consumption multi_use)", "secondary",
                  lambda f: f["trav"] and f["axes"]["passes"] == "restartable",
                  [("retraversal", lambda f: f["retrav"])])]},
        {"q": "U6", "text": "index loops needing only a forward pass", "status": "confirmatory", "from_labels": "yes",
         "see": "P4", "specs": []},
        {"q": "U7", "text": "use of position order", "status": "secondary", "from_labels": "partial", "specs": [
            spec("U7", "site position ordered", "secondary", T, [("ordered", lambda f: f["axes"]["position"] == "ordered")]),
            spec("U7.generic", "site position ordered, in generic definitions", "secondary",
                 lambda f: f["trav"] and f["generic"], [("ordered", lambda f: f["axes"]["position"] == "ordered")]),
            spec("U7.nongeneric", "site position ordered, outside generic definitions", "secondary",
                 lambda f: f["trav"] and not f["generic"], [("ordered", lambda f: f["axes"]["position"] == "ordered")])]},
        {"q": "U9", "text": "reverse traversals by kind (Flux Q1, Q7)", "status": "secondary", "from_labels": "yes",
         "specs": [spec("U9", "among sites with direction above forward: distribution of direction", "secondary",
                        lambda f: f["trav"] and f["axes"]["direction"] in ("reverse_only", "double_ended", "reverse_step"),
                        [(v, (lambda f, v=v: f["axes"]["direction"] == v)) for v in
                         ("reverse_only", "double_ended", "reverse_step")], counts=True)] + by_class_specs()},
        {"q": "U10", "text": "backward stepping on non-random-access sources (Flux Q1)", "status": "secondary",
         "from_labels": "yes", "specs": [
             spec("U10", "reverse_step on a source class without table-provided random access", "secondary", T,
                  [("reverse_step_non_random", lambda f: f["axes"]["direction"] == "reverse_step"
                    and f["t_access"] not in RANDOM_ACCESS)], counts=True),
             spec("U10.unused", "among reverse_step sites: required access sequential on a class providing random "
                  "access", "secondary", lambda f: f["trav"] and f["axes"]["direction"] == "reverse_step",
                  [("random_provided_unused", lambda f: f["axes"]["access"] == "sequential"
                    and f["t_access"] in RANDOM_ACCESS)], counts=True)]},
        {"q": "U13", "text": "re-traversal of filters and lazy pipelines (Flux Q4, Q11)", "status": "secondary",
         "from_labels": "yes", "specs": [
             spec("U13", "sites with a filter stage or a lazy_adaptor source", "secondary",
                  lambda f: f["trav"] and (f["filter"] or f["lazy_src"]),
                  [("restartable_or_multi_use", lambda f: f["axes"]["passes"] == "restartable" or f["consumption"] == "multi_use"),
                   ("escapes", lambda f: f["escapes"])]),
             spec("U13.escape_kinds", "escaping filter / lazy sites: escape kinds", "secondary",
                  lambda f: f["trav"] and (f["filter"] or f["lazy_src"]) and f["escapes"],
                  [(k, (lambda f, k=k: k in f["escape_kinds"])) for k in ("returned", "stored", "passed_unknown", "captured")])]},
        {"q": "U14", "text": "repeated begin/startIndex evaluation", "status": "not answered", "from_labels": "no",
         "reason": "not a record field; labels do not count indirect begin calls", "specs": []},
        {"q": "U28", "text": "over-constrained generic code", "status": "secondary", "from_labels": "partial", "specs": [
            spec("U28.carries_declared", "generic sites: share whose labels carry `declared`", "secondary",
                 lambda f: f["trav"] and f["generic"], [("has_declared", lambda f: f["has_declared"])]),
            spec("U28", "generic sites carrying `declared`: declared above required on some axis", "secondary",
                 lambda f: f["trav"] and f["generic"] and f["has_declared"],
                 [("declared_above_required", lambda f: f["declared_above"])])]},
        {"q": "Flux Q2, Q13 (U22)", "text": "infinite sources with positions or multipass", "status": "secondary",
         "from_labels": "partial", "specs": [
             spec("Q2", "generator or unbounded integer_range source with position >= equality or passes >= "
                  "restartable", "secondary", T,
                  [("infinite_with_position_or_multipass", lambda f: f["infinite"] and (
                      f["axes"]["position"] in ("equality", "ordered") or f["axes"]["passes"] in ("restartable", "multi")))],
                  counts=True)]},
        {"q": "Flux Q3 (U12)", "text": "out-of-range offsets", "status": "not answered", "from_labels": "no",
         "reason": "clamping and optional-result control flow are not record fields", "specs": []},
        {"q": "Flux Q6, Q16 (U17)", "text": "mutation through filter", "status": "exploratory", "from_labels": "partial",
         "specs": [spec("Q6", "sites with a filter stage: mutation assign or swap (upper bound)", "exploratory",
                        lambda f: f["trav"] and f["filter"],
                        [("assign_or_swap", lambda f: f["mutation"] in ("assign", "swap"))], counts=True)]},
        {"q": "Flux Q8 (U7, U8)", "text": "ordered positions, slices", "status": "exploratory", "from_labels": "partial",
         "see": "U7", "specs": [spec("Q8.slices", "slice access sites: share on a slice_view source (slices of slices)",
                                     "exploratory", lambda f: f["access"] and f["access_class"] == "slice",
                                     [("on_slice_view", lambda f: f["cls1"] == "slice_view")], counts=True,
                                     family="access")]},
        {"q": "Flux Q10 (U18, U19)", "text": "transform | filter, take(n) on input sources", "status": "exploratory",
         "from_labels": "yes for the counts", "specs": [
             spec("Q10", "map immediately followed by filter; take stage on an io or generator source", "exploratory", T,
                  [("map_then_filter", lambda f: f["map_then_filter"]), ("take_on_input", lambda f: f["take_on_input"])],
                  counts=True)]},
        {"q": "Flux Q12 (U20, U21)", "text": "permutable / proxy elements", "status": "exploratory",
         "from_labels": "partial", "specs": [
             spec("Q12", "rearrangement sites on bit_array or fed by zip; swap_elements sites (traversal and access "
                  "sites)", "exploratory", lambda f: f["trav"] or f["access"],
                  [("rearrange_proxy", lambda f: f["rearr_proxy"]), ("swap_elements", lambda f: f["swap_elements"])],
                  counts=True, family="trav+access")]},
        {"q": "Flux Q15 (U23)", "text": "moved or stored iterators", "status": "exploratory", "from_labels": "partial",
         "specs": [spec("Q15", "escapes with kind returned or stored and consumption lazy_escape or position",
                        "exploratory", T, [("escaping_iterator", lambda f: f["escape_iter"])], counts=True)]},
        {"q": "Flux Q17 (U24)", "text": "mixing library models", "status": "not answered", "from_labels": "no",
         "reason": "no reliable field (stages[].native is free text)", "specs": []},
        {"q": "Flux Q5 (U16)", "text": "caches shared across threads", "status": "not answered", "from_labels": "no",
         "reason": "not recorded", "specs": []},
    ]
    return rows


def access_specs():
    return [spec("ACC", "access sites by access_class", "secondary", lambda f: f["access"],
                 [(c, (lambda f, c=c: (f["access_class"] if f["access_class"] in ACCESS_CLASSES else "unknown") == c))
                  for c in ACCESS_CLASSES], family="access"),
            spec("ACC.index_kind", "index reads and writes by index kind (args.k)", "secondary",
                 lambda f: f["access"] and f["index_k"] is not None,
                 [(k, (lambda f, k=k: f["index_k"] == k)) for k in ("literal", "constant", "variable", "absent", "unknown")],
                 family="access")]


def sort_specs():
    out = []
    for s in confirmatory_specs():
        if P13(s):
            out.append(spec("SORT." + s["id"], s["label"] + ", sort sites only (D-006)", "secondary",
                            lambda f, d=s["den"]: d(f) and f["sort"], s["cats"]))
            out.append(spec("NOSORT." + s["id"], s["label"] + ", sort sites excluded (D-006)", "secondary",
                            lambda f, d=s["den"]: d(f) and not f["sort"], s["cats"]))
    return out


# ---------------------------------------------------------------------------- inputs
def fnum(x, default=None):
    try:
        return float(str(x).replace(",", ""))
    except (TypeError, ValueError):
        return default


def parse_units_md(path):
    """Stratum tables of units-final.md: {language: {stratum: {"Nhat", "Nhat_alt", "realised", "role"}}}."""
    out = {}
    if not path or not os.path.exists(path):
        return out
    lang, cols = None, None
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"^## (\w+)\s*$", line)
            if m:
                lang, cols = m.group(1), None
                continue
            if not lang or not line.startswith("|"):
                continue
            cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
            if cells and cells[0] == "stratum":
                cols = cells
                continue
            if not cols or set(cells[0]) <= set("-"):
                continue
            row = dict(zip(cols, cells))
            alt = next((k for k in cols if k.startswith("Nhat if unreachable")), None)
            out.setdefault(lang, {})[row["stratum"]] = {
                "role": row.get("role"), "Nhat": fnum(row.get("Nhat_h (elig.)")),
                "Nhat_alt": fnum(row.get(alt)) if alt else None, "realised": fnum(row.get("realised n_h"))}
    return out


def load_units(units_csv, units_md, lang, covariates=None):
    """Units of a language with weights, strata, flags and the alternative weights of the
    unreachable-as-eligible reading (added here from units-final.md, not stored in the CSV)."""
    alt = parse_units_md(units_md).get(lang, {})
    cov = {}
    if covariates:
        for r in K.read_csv(covariates):
            k = r.get("unit_key") or r.get("repo")
            if k:
                cov[k] = {c: v for c, v in r.items() if c not in ("unit_key", "repo")}
    units = {}
    for r in K.read_csv(units_csv):
        if r.get("language") != lang:
            continue
        key = r["unit_key"]
        takeall = r.get("takeall") == "1"
        group = ("supplementary" if r.get("supplementary") == "1" else
                 "check" if r.get("check_stratum") == "1" else "primary")
        w = fnum(r.get("w_i")) or (1 / fnum(r.get("pi_i")))
        Nh = fnum(r.get("Nhat_h_elig")) or fnum(r.get("N_h"))
        nreal = fnum(r.get("n_h_realised"))
        census = takeall or bool(nreal and Nh and nreal >= Nh - 1e-9)
        a = alt.get(r.get("stratum"))
        if takeall or not a or not a.get("Nhat_alt") or not nreal:
            w_alt, Nh_alt = w, Nh
        else:
            Nh_alt = a["Nhat_alt"]
            w_alt = Nh_alt / nreal
        u = {"stratum": r.get("stratum"), "w": w, "w_alt": w_alt, "N_h": Nh, "N_h_alt": Nh_alt,
             "L": fnum(r.get("L_i"), 0.0), "D": fnum(r.get("D_i"), 0.0), "certainty": census, "group": group,
             "takeall": "1" if takeall else "0", "frame_domain": r.get("frame_domain", ""), "tier": r.get("tier", ""),
             "facts_partial": r.get("facts_partial") == "1", "pilot_overlap": r.get("pilot_overlap") == "1",
             "full_arm": r.get("full_arm", ""), "build_status": r.get("build_status", "")}
        u.update(cov.get(key, {}))
        units[key] = u
    return units, sorted({c for v in cov.values() for c in v})


def _dedupe(recs):
    seen, out, dup = set(), [], 0
    for r in recs:
        if not V.counted(r):
            continue
        k = V.anchor_key(r.get("anchor") or {})
        if k in seen:
            dup += 1
            continue
        seen.add(k)
        out.append(r)
    return out, dup


def load_regions(labels_root, lang, manifest_dir, reference_dir, tv):
    """Drawn regions with the labels that enter the estimates and a completeness report."""
    regions, tasks = K.load_manifest(manifest_dir)
    lbt = K.labels_by_task(labels_root, lang, regions, tasks)
    copies = defaultdict(dict)
    for t in tasks:
        copies[t["region_key"]][t["copy"]] = t
    ref_index, ref_ans = defaultdict(list), {}
    if reference_dir:
        for r in K.read_jsonl(os.path.join(reference_dir, "labels.jsonl")):
            ref_index[(r.get("repo"), (r.get("anchor") or {}).get("path"))].append(r)
        ref_ans = {a.get("region_key"): a for a in K.read_jsonl(os.path.join(reference_dir, "answers.jsonl"))}
    comp = {"regions": len(regions), "doubled": sum(1 for r in regions.values() if r["double"]),
            "reference_given": bool(reference_dir), "copy1_missing": [], "copy2_missing": [],
            "reference_missing": [], "skipped": [], "duplicate_labels": 0}
    out = []
    for rk, reg in sorted(regions.items()):
        t1 = copies[rk].get(1)
        recs, ans, _ = lbt[t1["task_id"]] if t1 else ([], None, None)
        copy1 = recs
        if ans is None:
            comp["copy1_missing"].append(rk)
        source = "copy1"
        if reg["double"]:
            t2 = copies[rk].get(2)
            if not t2 or lbt[t2["task_id"]][1] is None:
                comp["copy2_missing"].append(rk)
            if rk in ref_ans:
                recs = [r for r in ref_index[(reg["repo"], reg["path"])]
                        if K.in_ranges((r.get("anchor") or {}).get("line"), reg["ranges"])]
                ans = ref_ans[rk]
                source = "reference"
            else:
                comp["reference_missing"].append(rk)
        status = None if ans is None else (ans.get("status") or "labelled")
        if status == "skipped":
            comp["skipped"].append(rk)
        recs, dup = _dedupe(recs)
        comp["duplicate_labels"] += dup
        copy1, _ = _dedupe(copy1)
        x = [1.0, fnum(reg.get("p_trav"), 0.0), fnum(reg.get("p_above"), 0.0)]
        out.append({"region_key": rk, "repo": reg["repo"], "g": reg.get("draw_stratum") or "_",
                    "pi_given": reg["pi_r_given_i"], "pi": reg["pi_r_given_i"], "x": x, "double": reg["double"],
                    "source": source, "status": status, "records": recs, "copy1": copy1,
                    "feats": [features(r, tv) for r in recs], "batches": reg.get("batches")})
    return out, comp


def load_frame_totals(manifest_dir):
    out = {}
    p = os.path.join(manifest_dir, "frame_totals.csv")
    if os.path.exists(p):
        for r in K.read_csv(p):
            out[r["repo"]] = [fnum(r.get("regions"), 0.0), fnum(r.get("p_trav_total"), 0.0),
                              fnum(r.get("p_above_total"), 0.0)]
    return out


def is_complete(comp):
    return not (comp["copy1_missing"] or comp["copy2_missing"] or comp["reference_missing"])


def completeness_message(comp):
    return (f"{len(comp['copy1_missing'])} of {comp['regions']} drawn regions without an answer (copy 1), "
            f"{len(comp['copy2_missing'])} of {comp['doubled']} doubled regions without copy 2, "
            f"{len(comp['reference_missing'])} doubled regions without an adjudicated reference"
            + ("" if comp["reference_given"] else " (no --reference given)"))


def adjust_nonresponse(regs):
    """Regions without a usable answer (skipped, or unanswered under --allow-incomplete-for-testing)
    are region nonrespondents: within each (repository, draw stratum) cell the answered regions
    carry pi = pi_r|i x answered/drawn; a cell with no answered region is lost (reported)."""
    cell = defaultdict(list)
    for r in regs:
        cell[(r["repo"], r["g"])].append(r)
    used, lost = [], []
    for (repo, g), rr in sorted(cell.items()):
        ok = [r for r in rr if r["status"] not in (None, "skipped")]
        if not ok:
            lost.append({"repo": repo, "draw_stratum": g, "regions": len(rr)})
            continue
        for r in ok:
            r["pi"] = r["pi_given"] * len(ok) / len(rr)
            used.append(r)
    return used, lost


def estimator_repos(units, group=("primary",), weights="w"):
    out = {}
    for k, u in units.items():
        if u["group"] not in group:
            continue
        d = dict(u)
        if weights == "w_alt":
            d["w"], d["N_h"] = u["w_alt"], u["N_h_alt"]
        out[k] = d
    return out


# ---------------------------------------------------------------------------- estimation helpers
def rows_for(regs, den, num, scopes=("src",)):
    out = []
    for r in regs:
        y = n = yu = nu = 0
        for f in r["feats"]:
            if f["scope"] not in scopes or not den(f):
                continue
            hit = 1 if num(f) else 0
            if f["status"] == "site":
                n += 1
                y += hit
            else:
                nu += 1
                yu += hit
        out.append({"repo": r["repo"], "g": r["g"], "pi": r["pi"], "x": r["x"], "y": y, "n": n, "yu": yu, "nu": nu,
                    "double": r["source"] == "reference"})
    return out


def _f(x):
    return None if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))) else x


def estimate(repos, rows, weighting="repo", domain=None, totals=None):
    """Linearised estimate with interval, counts and the largest repository's weight share."""
    tot = totals if totals is not None else E.repo_totals(repos, rows)
    res = E.share(repos, rows, weighting, domain, totals=tot)
    ind = {i: (domain is None or domain(repos[i])) for i in repos}
    if weighting == "site":
        used = [i for i in repos if ind[i] and tot[i]["N"] > 0]
        wt = {i: repos[i]["w"] * tot[i]["N"] for i in used}
    else:
        used = [i for i in repos if ind[i] and tot[i]["N"] > 0 and E._aval(repos[i], weighting) > 0]
        wt = {i: repos[i]["w"] * E._aval(repos[i], weighting) for i in used}
    rset = set(used)
    n_sites = sum(r["n"] for r in rows if r["repo"] in rset)
    n_hits = sum(r["y"] for r in rows if r["repo"] in rset)
    est, se = res.get("est"), res.get("se")
    ok = est is not None and est == est and se is not None and se == se
    lo, hi = E.ci(res) if ok else (None, None)
    W = sum(wt.values())
    return {"est": _f(est), "se": _f(se), "lo": _f(lo), "hi": _f(hi), "var1": _f(res.get("var1")),
            "var2": _f(res.get("var2")), "n_repos": len(used), "n_sites": n_sites, "n_hits": n_hits,
            "max_weight_share": (max(wt.values()) / W) if W > 0 else None,
            "readable": len(used) >= MIN_REPOS and n_sites >= MIN_SITES,
            "singleton_strata": res.get("singles") or []}


def weighted_total(repos, rows):
    """Horvitz-Thompson estimate of the population number of sites with the property,
    sum_i w_i Yhat_i, with the stratified linearisation (fpc and second-stage term as share())."""
    tot = E.repo_totals(repos, rows)
    t = sum(repos[i]["w"] * tot[i]["Y"] for i in repos)
    z = {i: repos[i]["w"] * tot[i]["Y"] for i in repos}
    v1, _, fpc = E._strata_var(z, repos)
    v2 = 0.0
    for i in repos:
        if fpc[repos[i]["stratum"]][0] < 1.0 and tot[i]["N"] > 0:
            v2 += repos[i]["w"] * E._within_var_ratio(tot[i], 0.0) * tot[i]["N"] ** 2
    return {"total": t, "se": math.sqrt(v1 + v2)}


def boot_check(repos, rows, lin, B, seed=BOOT_SEED):
    """Rao-Wu bootstrap check and the switching rule of 7.1."""
    if B <= 0 or lin["n_repos"] == 0:
        return {"B": 0}
    if lin["se"] == 0 and lin["n_hits"] in (0, lin["n_sites"]):
        return {"B": B, "se": 0.0, "lo": lin["est"], "hi": lin["est"], "ratio": None, "switch": False,
                "note": "degenerate share (0 or 1 in every repository): bootstrap not run"}
    b = E.bootstrap(repos, rows, "repo", B=B, seed=seed)
    ratio = (b["se"] / lin["se"]) if lin["se"] else None
    switch = ratio is None and b["se"] > 0 or (ratio is not None and abs(ratio - 1) > 0.25)
    return {"B": b["B"], "se": b["se"], "lo": b["lo"], "hi": b["hi"], "ratio": ratio, "switch": bool(switch)}


def primary_interval(lin, boot):
    if boot.get("switch"):
        return boot["lo"], boot["hi"], "bootstrap percentile (bootstrap se differs from linearised by >25%)"
    return lin["lo"], lin["hi"], "linearised"


def greg_compare(repos, rows, Xtot, lin, B):
    """Model-assisted variant (share_greg) and the comparison rule of 7.1."""
    try:
        g = E.share_greg(repos, rows, Xtot, "repo")
    except (ValueError, ZeroDivisionError) as e:
        return {"error": str(e)}
    out = {"est": _f(g["est"]), "se": _f(g.get("se")), "beta_y": g.get("beta_y"), "beta_n": g.get("beta_n")}
    if g.get("se") == g.get("se") and g.get("se") is not None:
        lo, hi = E.ci(g)
        out.update(lo=lo, hi=hi)
    if lin["est"] is not None and lin["n_hits"] == 0:
        out.update(diff=lin["est"] - (g["est"] or 0.0), diff_se=0.0, B=0, differ=False,
                   note="no site with the property: bootstrap not run")
    elif B > 0 and lin["est"] is not None:
        def diff(rp, rg):
            try:
                return E.share(rp, rg, "repo")["est"] - E.share_greg(rp, rg, Xtot, "repo")["est"]
            except (ValueError, ZeroDivisionError):
                return float("nan")
        b = E.bootstrap(repos, rows, "repo", B=B, seed=BOOT_SEED, stat=diff)
        d = lin["est"] - (g["est"] if g["est"] == g["est"] else lin["est"])
        out.update(diff=d, diff_se=b["se"], B=b["B"],
                   differ=bool(b["se"] > 0 and abs(d) > 2 * b["se"]) or bool(b["se"] == 0 and abs(d) > 1e-12))
    return out


def pairs_for(regs, den, num, scopes=("src",)):
    """(copy-1 category, adjudicated category, repository) over the union of anchors of every
    doubled region with a reference, categories of estimators.CATS (double_label.error_pairs)."""
    def cat(rec):
        if rec is None:
            return "none"
        f = features(rec, {}) if "_f" not in rec else rec["_f"]
        if f["status"] != "site" or f["scope"] not in scopes or not den(f):
            return "none"
        return "y1" if num(f) else "y0"
    out = []
    for r in regs:
        if r["source"] != "reference":
            continue
        a = {V.anchor_key(x.get("anchor") or {}): x for x in r["copy1"]}
        b = {V.anchor_key(x.get("anchor") or {}): x for x in r["records"]}
        for k in sorted(set(a) | set(b), key=str):
            o, t = cat(a.get(k)), cat(b.get(k))
            if o == "none" and t == "none":
                continue
            out.append((o, t, r["repo"]))
    return out


def attach_features(regs, tv):
    for r in regs:
        for x in r["copy1"] + r["records"]:
            x["_f"] = features(x, tv)


def empty_and_imputed(repos, rows):
    """Repositories without any site of the estimand's population (7.1 last bullet), by stratum,
    and the sensitivity estimate imputing the stratum mean of phat_i for them."""
    tot = E.repo_totals(repos, rows)
    empty = sorted(i for i in repos if tot[i]["N"] <= 0)
    by = Counter(repos[i]["stratum"] for i in empty)
    n_by = Counter(r["stratum"] for r in repos.values())
    p = {i: tot[i]["Y"] / tot[i]["N"] for i in repos if tot[i]["N"] > 0}
    if not p:
        return {"empty": len(empty), "by_stratum": dict(by)}
    allm = sum(repos[i]["w"] * p[i] for i in p) / sum(repos[i]["w"] for i in p)
    mean = {}
    for h in n_by:
        ids = [i for i in p if repos[i]["stratum"] == h]
        mean[h] = (sum(repos[i]["w"] * p[i] for i in ids) / sum(repos[i]["w"] for i in ids)) if ids else allm
    tot2 = {i: dict(o) for i, o in tot.items()}
    for i in empty:
        tot2[i]["Y"], tot2[i]["N"] = mean[repos[i]["stratum"]], 1.0
    imp = estimate(repos, rows, "repo", totals=tot2)
    return {"empty": len(empty), "of": len(repos), "share_empty": len(empty) / len(repos) if repos else None,
            "by_stratum": {h: {"empty": by.get(h, 0), "repositories": n_by[h]} for h in sorted(n_by)},
            "imputed": imp,
            "note": "imputed values treated as observed in the linearised variance (understates it)"}


# ---------------------------------------------------------------------------- the analysis
class Analysis:
    def __init__(self, lang, units, regs, Xtot, B=2000, K=200, label_error=None, covariate_names=(), supp=None,
                 progress=None):
        self.lang, self.units, self.regs, self.Xtot, self.B, self.K = lang, units, regs, Xtot, B, K
        self.label_error = label_error
        self.covariate_names = list(covariate_names)
        self.supp = supp or {}
        self.repos = estimator_repos(units)
        known = set(self.repos)
        self.unknown_repo_regions = sorted({r["repo"] for r in regs if r["repo"] not in known})
        self.regs = [r for r in regs if r["repo"] in known]
        self.progress = progress or (lambda m: None)

    def run_spec(self, s, scopes=("src",), repos=None, regs=None, boot=False, greg=False, secondary=False,
                 bounds=False, label_err=False, empty=False, counts=None):
        repos = repos if repos is not None else self.repos
        regs = regs if regs is not None else self.regs
        out = {"id": s["id"], "label": s["label"], "status": s["status"], "scope": "+".join(scopes),
               "family": s["family"], "categories": {}}
        for cname, num in s["cats"]:
            rows = rows_for(regs, s["den"], num, scopes)
            lin = estimate(repos, rows, "repo")
            c = {"repo": lin}
            if boot:
                b = boot_check(repos, rows, lin, self.B) if lin["n_hits"] or lin["n_repos"] else {"B": 0}
                c["bootstrap"] = b
                lo, hi, src = primary_interval(lin, b)
                c["primary"] = {"est": lin["est"], "lo": lo, "hi": hi, "interval": src}
            if secondary:
                c["loc"] = estimate(repos, rows, "loc")
                c["dep"] = estimate(repos, rows, "dep")
                c["dep_takeall"] = estimate(repos, rows, "dep", domain=lambda r: r.get("takeall") == "1")
                c["site"] = estimate(repos, rows, "site")
            if greg:
                c["greg"] = greg_compare(repos, rows, self.Xtot, lin, self.B)
            if bounds:
                ub = E.undetermined_bounds(repos, rows, "repo")
                lo_, up_ = _f(ub["lower"]), _f(ub["upper"])
                c["undetermined"] = {"excluded": lin["est"], "included_as_labelled": _f(ub["included"]["est"]),
                                     "lower": lo_, "upper": up_,
                                     "width": (up_ - lo_) if lo_ is not None and up_ is not None else None,
                                     "undetermined_candidates": sum(r["nu"] for r in rows)}
            if label_err:
                c["label_error"] = self.label_error_for(s, cname, num, rows, scopes, repos)
            if empty:
                c["empty"] = empty_and_imputed(repos, rows)
            if counts if counts is not None else s["counts"]:
                wt = weighted_total(repos, rows)
                c["counts"] = {"sites": lin["n_hits"], "of_sites": sum(r["n"] for r in rows),
                               "repositories_with_one": len({r["repo"] for r in rows if r["y"] > 0}),
                               "weighted_total": wt["total"], "weighted_total_se": wt["se"]}
                c.setdefault("site", estimate(repos, rows, "site"))
            out["categories"][cname] = c
        return out

    def label_error_for(self, s, cname, num, rows, scopes, repos):
        if s["id"] == "P1" and self.label_error and self.label_error.get("pairs"):
            pairs = [tuple(p) for p in self.label_error["pairs"]]
            origin = "label_error.json (double_label.py; all code roles)"
        else:
            pairs = pairs_for(self.regs if repos is self.repos else [], s["den"], num, scopes)
            origin = "copy 1 against the adjudicated reference (this script)"
        pairs = [p for p in pairs if p[2] in repos]
        if not pairs:
            return {"note": "no doubled region with an adjudicated reference holds a site of this population"}
        try:
            r = E.label_error_sensitivity(repos, rows, pairs, "repo", K=self.K, seed=LABEL_ERROR_SEED)
        except (ZeroDivisionError, ValueError) as e:
            return {"error": str(e), "pairs": len(pairs)}
        lo, hi = r["est"] - E.Z95 * r["se"], r["est"] + E.Z95 * r["se"]
        return {"origin": origin, "pairs": len(pairs), "observed": _f(r["observed"]), "corrected": _f(r["est"]),
                "se": _f(r["se"]), "lo": _f(max(0.0, lo)), "hi": _f(min(1.0, hi)), "sens": r["sens"],
                "spec": r["spec"], "rn": r["rn"], "K": r["K"]}

    # -- blocks ----------------------------------------------------------------------------
    def confirmatory(self):
        out = []
        for s in confirmatory_specs():
            self.progress(f"confirmatory {s['id']}")
            out.append(self.run_spec(s, boot=True, greg=P13(s), secondary=True, bounds=True,
                                     label_err=P13(s), empty=s["id"] in ("P1", "P4")))
        return out

    def undetermined_report(self, conf):
        p1 = next(x for x in conf if x["id"] == "P1")["categories"]["above_single"]
        u = p1["undetermined"]
        rule = u["width"] is not None and u["width"] > 0.10
        allf = [f for r in self.regs for f in r["feats"]]
        def share(fs):
            n = len(fs)
            return {"candidates": n, "undetermined": sum(1 for f in fs if f["status"] == "undetermined"),
                    "share": (sum(1 for f in fs if f["status"] == "undetermined") / n) if n else None}
        rows = rows_for(self.regs, lambda f: True, lambda f: f["status"] == "undetermined", ("src", "test", "other"))
        rows = [dict(r, y=r["y"] + r["yu"], n=r["n"] + r["nu"]) for r in rows]
        trows = rows_for(self.regs, T, lambda f: False, ("src",))
        trows = [dict(r, y=r["yu"], n=r["n"] + r["nu"]) for r in trows]
        return {"P1_bounds": u, "P1_reported_as_interval": rule,
                "P1_report": ({"interval": [u["lower"], u["upper"]]} if rule else {"point": p1["repo"]["est"]}),
                "share_all_candidates": share(allf),
                "share_traversal_primary": share([f for f in allf if f["trav"] and f["scope"] == "src"]),
                "share_all_candidates_weighted_site": estimate(self.repos, rows, "site"),
                "share_traversal_primary_weighted_site": estimate(self.repos, trows, "site")}

    def scopes_block(self):
        out = []
        for sc in ("test", "combined"):
            for s in confirmatory_specs():
                out.append(self.run_spec(s, scopes=SCOPES[sc]))
        return out

    def sensitivity(self):
        out = {}
        variants = {
            "without_facts_partial": lambda i, u: not u["facts_partial"],
            "without_pilot_overlap": lambda i, u: not u["pilot_overlap"],
        }
        for name, keep in variants.items():
            rp = {i: u for i, u in self.repos.items() if keep(i, u)}
            dropped = len(self.repos) - len(rp)
            rg = [r for r in self.regs if r["repo"] in rp]
            out[name] = {"dropped_units": dropped,
                         "estimates": [self.run_spec(s, repos=rp, regs=rg) for s in confirmatory_specs()]}
        rp = estimator_repos(self.units, weights="w_alt")
        out["unreachable_as_eligible"] = {
            "note": "weights Nhat_h(alt)/r_h from the column 'Nhat if unreachable were eligible' of units-final.md",
            "estimates": [self.run_spec(s, repos=rp) for s in confirmatory_specs()]}
        return out

    def supplementary(self):
        if self.lang != "cpp":
            return {"note": "supplementary and check strata exist for C++ only"}
        if not self.supp:
            return {"note": "no supplementary labels found"}
        if self.supp.get("skipped"):
            return {"note": self.supp["skipped"]}
        out = {"completeness": self.supp.get("completeness_message"), "strata": {}}
        p1 = confirmatory_specs()[0]
        sregs = self.supp["regs"]
        for h in SUPP_STRATA:
            add = {k: dict(u) for k, u in self.units.items() if u["stratum"] == h}
            if not add:
                continue
            arg = [r for r in sregs if r["repo"] in add]
            own = self.run_spec(p1, repos=add, regs=arg)
            rp = dict(self.repos)
            rp.update(add)
            comb = self.run_spec(p1, repos=rp, regs=self.regs + arg)
            out["strata"][h] = {"units": len(add), "regions": len(arg), "own": own, "added_to_primary": comb}
        return out

    def domains(self):
        """7.6: domain estimates of P1 to P3 by covariate, contrasts, BH over all contrasts."""
        covs = ["frame_domain", "tier", "takeall"] + [c for c in self.covariate_names
                                                      if c not in ("frame_domain", "tier", "takeall")]
        rows, pv, idx = [], [], []
        for cov in covs:
            vals = {str(r.get(cov)) for r in self.repos.values()}
            if len(vals) < 2:
                continue
            for s in confirmatory_specs():
                if not P13(s):
                    continue
                for cname, num in s["cats"]:
                    rr = rows_for(self.regs, s["den"], num)
                    dc = E.domain_contrasts(self.repos, rr, cov, "repo", q=0.05, min_repos=MIN_REPOS)
                    for k, d in enumerate(dc):
                        lev = d["level"]
                        mirror = len(dc) == 2 and k == 1    # same contrast as level 0, sign reversed
                        rs = {i for i, r in self.repos.items() if str(r.get(cov)) == lev}
                        sites = sum(x["n"] for x in rr if x["repo"] in rs)
                        row = {"covariate": cov, "level": lev, "estimand": s["id"], "category": cname,
                               "est": _f(d["est"]), "se": _f(d.get("se")), "n_repos": d.get("n_used", 0),
                               "n_sites": sites, "rest": _f(d.get("rest")), "diff": _f(d.get("diff")),
                               "diff_se": _f(d.get("diff_se")), "p": _f(d.get("p")),
                               "tested": "p" in d and not mirror, "mirror_of_first_level": mirror,
                               "readable": d.get("n_used", 0) >= MIN_REPOS and sites >= MIN_SITES}
                        if row["tested"]:
                            pv.append(d["p"])
                            idx.append(len(rows))
                        rows.append(row)
        if pv:
            rej, adj = E.bh(pv, 0.05)
            for k, j in enumerate(idx):
                rows[j]["p_bh"] = adj[k]
                rows[j]["discovery"] = bool(rej[k])
        return {"covariates": covs, "contrasts_tested": len(pv), "q": 0.05, "rows": rows,
                "discoveries": sum(1 for r in rows if r.get("discovery"))}

    def build_status(self):
        vals = {str(r.get("build_status") or "") for r in self.repos.values()}
        if vals <= {""}:
            return {"available": False,
                    "note": "no build status in units-final.csv, the manifests or --covariates (column build_status)"}
        out = []
        for lev in sorted(vals):
            dom = (lambda r, lev=lev: str(r.get("build_status") or "") == lev)
            for s in confirmatory_specs():
                for cname, num in s["cats"]:
                    rows = rows_for(self.regs, s["den"], num)
                    e = estimate(self.repos, rows, "repo", domain=dom)
                    out.append({"level": lev, "estimand": s["id"], "category": cname, **e})
        return {"available": True, "rows": out}

    def section4(self):
        allf = [f for r in self.regs for f in r["feats"] if f["status"] == "site" and f["scope"] == "src"]
        out = []
        for row in section4_specs(allf):
            o = {k: v for k, v in row.items() if k != "specs"}
            o["estimates"] = [self.run_spec(s) for s in row["specs"]]
            out.append(o)
        return out

    def run(self):
        res = {}
        self.progress("confirmatory")
        res["confirmatory"] = self.confirmatory()
        res["undetermined"] = self.undetermined_report(res["confirmatory"])
        self.progress("scopes")
        res["scopes"] = self.scopes_block()
        self.progress("access and sort sites")
        res["access"] = [self.run_spec(s) for s in access_specs()]
        res["sort"] = [self.run_spec(s) for s in sort_specs()]
        res["sort_share"] = self.run_spec(spec("SORT.share", "share of traversal sites that are sort sites", "secondary",
                                               T, [("sort", lambda f: f["sort"])]))
        res["p1_known_class"] = self.run_spec(spec("P1.known", "P1 among sites with a known needed class",
                                                   "secondary", lambda f: f["trav"] and f["needed"] != "unknown",
                                                   [("above_single", lambda f: f["needed"] in ABOVE)]))
        self.progress("section 4")
        res["section4"] = self.section4()
        self.progress("sensitivity")
        res["sensitivity"] = self.sensitivity()
        res["supplementary"] = self.supplementary()
        self.progress("domains")
        res["domains"] = self.domains()
        res["build_status"] = self.build_status()
        res["duplicates"] = {"available": False,
                             "note": "cross-sample duplicate files are not flagged in the labels or manifests; "
                                     "the with/without-duplicates comparison of 7.2 is not computed"}
        res["design"] = self.design_summary()
        return res

    def design_summary(self):
        by = Counter(u["stratum"] for u in self.repos.values())
        return {"primary_units": len(self.repos), "strata": dict(sorted(by.items())),
                "takeall_units": sum(1 for u in self.repos.values() if u["takeall"] == "1"),
                "census_strata": sorted({u["stratum"] for u in self.repos.values() if u["certainty"]}),
                "regions_used": len(self.regs),
                "regions_from_reference": sum(1 for r in self.regs if r["source"] == "reference"),
                "regions_with_line_ranges": None,
                "sum_weights": sum(u["w"] for u in self.repos.values()),
                "regions_of_units_outside_primary": self.unknown_repo_regions}


# ---------------------------------------------------------------------------- provenance
def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def code_hash():
    files = [os.path.abspath(__file__), os.path.join(HERE, "estimators.py"), os.path.join(MS, "tools", "toolkit.py"),
             os.path.join(ROOT, "analyzers", "common", "validate.py")]
    h = hashlib.sha256()
    per = {}
    for p in files:
        d = sha256_file(p)
        per[os.path.relpath(p, ROOT)] = d
        h.update(d.encode())
    return h.hexdigest(), per


def input_files(labels_root, lang, manifest_dir, reference, extra):
    fs = [os.path.join(manifest_dir, n) for n in ("regions.csv", "tasks.csv", "frame_totals.csv", "draw.json")]
    d = os.path.join(labels_root, lang)
    if os.path.isdir(d):
        for b in sorted(os.listdir(d)):
            for n in ("tasks.jsonl", "labels.jsonl", "answers.jsonl"):
                fs.append(os.path.join(d, b, n))
    if reference:
        fs += [os.path.join(reference, n) for n in ("labels.jsonl", "answers.jsonl", "summary.json")]
    fs += [p for p in extra if p]
    return {os.path.relpath(os.path.abspath(p), ROOT) if os.path.abspath(p).startswith(ROOT) else p: sha256_file(p)
            for p in fs if os.path.isfile(p)}


# ---------------------------------------------------------------------------- markdown
def fm(x, d=3):
    if x is None:
        return "–"
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, float):
        return f"{x:.{d}f}"
    return str(x)


def ci_s(e):
    if not e or e.get("est") is None:
        return "–"
    return f"{fm(e['est'])} [{fm(e.get('lo'))}, {fm(e.get('hi'))}]"


def flag(e):
    return "" if e.get("readable") else " (not readable)"


def md_simple_table(blocks, title_cols=("estimand", "category")):
    L = ["| estimand | scope | category | per repository [95% CI] | repos | sites | max weight share | readable |",
         "|---|---|---|---|---|---|---|---|"]
    for b in blocks:
        for c, v in b["categories"].items():
            e = v["repo"]
            L.append(f"| {b['id']} | {b['scope']} | {c} | {ci_s(e)} | {e['n_repos']} | {e['n_sites']} | "
                     f"{fm(e['max_weight_share'])} | {fm(e['readable'])} |")
    return L


def write_markdown(path, lang, res):
    R = res["results"]
    L = [f"# Main-study results: {lang}", "",
         f"Generated by `main-study/analysis/run_main.py` (code hash `{res['provenance']['code_hash'][:16]}`, seed "
         f"`{res['provenance']['seed']}`, B = {res['provenance']['B']}). Estimates are for {lang} only and are never "
         "pooled across languages. Primary scope (`code_role = src`), traversal sites, undetermined candidates "
         "excluded, per-repository weighting unless stated. Cells with fewer than 10 contributing repositories or "
         "fewer than 30 sites are flagged as not readable.", ""]
    if res.get("incomplete"):
        L += ["> **INCOMPLETE DATA (testing only):** " + res["completeness_message"] + ". These figures are not "
              "results of the study.", ""]
    d = R["design"]
    L += ["## Design", "", f"- primary units: {d['primary_units']} ({d['takeall_units']} take-all); regions used: "
          f"{d['regions_used']} ({d['regions_from_reference']} from the adjudicated reference)",
          f"- census strata (no first-stage variance): {', '.join(d['census_strata']) or '–'}",
          f"- region nonresponse: {len(res['region_nonresponse']['lost_cells'])} (repository, draw stratum) cells "
          f"lost, {res['region_nonresponse']['skipped']} skipped regions", ""]
    L += ["## 1. Confirmatory estimands P1 to P6 (section 3)", "",
          "Primary interval: linearised 95% Wald interval clipped to [0, 1], replaced by the bootstrap percentile "
          "interval where the Rao-Wu bootstrap standard error differs from the linearised one by more than 25% (7.1).",
          "", "| estimand | category | estimate | 95% interval (primary) | interval | lin. SE | boot SE / lin. SE | "
          "repos | sites | largest repo weight share | readable |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for b in R["confirmatory"]:
        for c, v in b["categories"].items():
            e, p, bt = v["repo"], v["primary"], v.get("bootstrap", {})
            if e["n_hits"] == 0 and b["id"] == "P5":
                continue
            L.append(f"| {b['id']} | {c} | {fm(e['est'])} | [{fm(p['lo'])}, {fm(p['hi'])}] | "
                     f"{'bootstrap' if bt.get('switch') else 'linearised'} | {fm(e['se'])} | {fm(bt.get('ratio'), 2)} | "
                     f"{e['n_repos']} | {e['n_sites']} | {fm(e['max_weight_share'])} | {fm(e['readable'])} |")
    L += ["", "P5 rows with no site are omitted here (all classes are in results.json).", ""]
    u = R["undetermined"]
    L += ["### Undetermined candidates (7.4)", "",
          f"- P1 bounds: excluded {fm(u['P1_bounds']['excluded'])}, included as labelled "
          f"{fm(u['P1_bounds']['included_as_labelled'])}, worst case [{fm(u['P1_bounds']['lower'])}, "
          f"{fm(u['P1_bounds']['upper'])}] (width {fm(u['P1_bounds']['width'])}).",
          f"- Reporting rule: P1 is reported as "
          + (f"the interval of the bounds [{fm(u['P1_bounds']['lower'])}, {fm(u['P1_bounds']['upper'])}] (width > 0.10)"
             if u["P1_reported_as_interval"] else "a point estimate (bound width at most 0.10)") + ".",
          f"- Share of undetermined among all candidates: {fm(u['share_all_candidates']['share'])} "
          f"({u['share_all_candidates']['undetermined']} of {u['share_all_candidates']['candidates']}; weighted per "
          f"site {fm(u['share_all_candidates_weighted_site']['est'])}); among primary-scope traversal candidates "
          f"{fm(u['share_traversal_primary']['share'])}.", "",
          "| estimand | category | excluded | included as labelled | lower | upper | width |", "|---|---|---|---|---|---|---|"]
    for b in R["confirmatory"]:
        for c, v in b["categories"].items():
            x = v["undetermined"]
            if v["repo"]["n_sites"] == 0 and not x["undetermined_candidates"]:
                continue
            L.append(f"| {b['id']} | {c} | {fm(x['excluded'])} | {fm(x['included_as_labelled'])} | {fm(x['lower'])} | "
                     f"{fm(x['upper'])} | {fm(x['width'])} |")
    L += ["", "## 2. Secondary weightings (7.3)", "",
          "Per line of code: size-capped checkouts (section 0.5) are missing, so per-line figures are biased towards "
          "smaller repositories. Per dependents: D_i = 0 outside the registries; the take-all column is a census of "
          "the take-all libraries whose interval reflects only within-repository sampling.", "",
          "| estimand | category | per repository | per line | per dependents | per dependents, take-all only | "
          "pooled per site |", "|---|---|---|---|---|---|---|"]
    for b in R["confirmatory"]:
        for c, v in b["categories"].items():
            if v["repo"]["n_sites"] == 0:
                continue
            L.append(f"| {b['id']} | {c} | {ci_s(v['repo'])}{flag(v['repo'])} | {ci_s(v['loc'])}{flag(v['loc'])} | "
                     f"{ci_s(v['dep'])}{flag(v['dep'])} | {ci_s(v['dep_takeall'])}{flag(v['dep_takeall'])} | "
                     f"{ci_s(v['site'])}{flag(v['site'])} |")
    L += ["", "## 3. Model-assisted variant, P1 to P3 (7.1)", "",
          "Region-level regression on the proxy counts (intercept, P2 traversal records, P2 records above single); "
          "differences larger than twice the bootstrap standard error of the difference are flagged. The primary "
          "estimate stays primary.", "",
          "| estimand | category | design-based | model-assisted [95% CI] | difference | SE of difference | flagged |",
          "|---|---|---|---|---|---|---|"]
    for b in R["confirmatory"]:
        for c, v in b["categories"].items():
            g = v.get("greg")
            if not g or v["repo"]["n_sites"] == 0:
                continue
            if "error" in g:
                L.append(f"| {b['id']} | {c} | {fm(v['repo']['est'])} | not computable: {g['error']} | | | |")
                continue
            L.append(f"| {b['id']} | {c} | {fm(v['repo']['est'])} | {ci_s(g)} | {fm(g.get('diff'))} | "
                     f"{fm(g.get('diff_se'))} | {fm(g.get('differ'))} |")
    L += ["", "## 4. Label-error sensitivity, P1 to P3 (7.5)", "",
          "Matrix correction of single-labelled regions with a repository bootstrap of the error model and Rubin's "
          "rules. Reported beside the primary estimate; it does not replace it.", "",
          "| estimand | category | observed | corrected [95% CI] | sensitivity | specificity | site factor | pairs | source |",
          "|---|---|---|---|---|---|---|---|---|"]
    for b in R["confirmatory"]:
        for c, v in b["categories"].items():
            le = v.get("label_error")
            if not le or v["repo"]["n_sites"] == 0:
                continue
            if "corrected" not in le:
                L.append(f"| {b['id']} | {c} | {fm(v['repo']['est'])} | {le.get('note') or le.get('error')} | | | | | |")
                continue
            L.append(f"| {b['id']} | {c} | {fm(le['observed'])} | {fm(le['corrected'])} [{fm(le['lo'])}, {fm(le['hi'])}] | "
                     f"{fm(le['sens'])} | {fm(le['spec'])} | {fm(le['rn'])} | {le['pairs']} | {le['origin']} |")
    L += ["", "## 5. Repositories without a traversal site (7.1)", ""]
    for b in R["confirmatory"]:
        if b["id"] not in ("P1", "P4"):
            continue
        v = next(iter(b["categories"].values()))
        em = v["empty"]
        L += [f"- {b['id']}: {em['empty']} of {em.get('of', '–')} repositories hold no site of the population "
              f"(share {fm(em.get('share_empty'))}); estimate with the stratum mean imputed for them: "
              f"{ci_s(em.get('imputed'))}."]
        L += ["", "| stratum | without site | repositories |", "|---|---|---|"]
        for h, x in em.get("by_stratum", {}).items():
            if isinstance(x, dict):
                L.append(f"| {h} | {x['empty']} | {x['repositories']} |")
        L.append("")
    L += ["## 6. Test scope and combined scope (2, 7.2)", ""] + md_simple_table(
        [b for b in R["scopes"] if b["id"] in ("P1", "P2", "P4", "P6a", "P6b")]) + [
        "", "All P1 to P6 categories for both scopes are in results.json.", ""]
    L += ["## 7. Access sites by access_class, and sort sites (D-020, D-006)", ""] + md_simple_table(R["access"]) + [""]
    L += md_simple_table([R["sort_share"], R["p1_known_class"]] + [b for b in R["sort"] if b["id"].endswith("P1")]) + [""]
    L += ["## 8. Usage questions of section 4", "",
          "| question | estimand | status | from labels | category | per repository [95% CI] | pooled per site | "
          "sites (of) | repos with one | weighted total (SE) | readable |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for row in R["section4"]:
        if not row["estimates"]:
            note = row.get("reason") or f"see {row.get('see')}"
            L.append(f"| {row['q']} | – | {row['status']} | {row['from_labels']} | {note} | | | | | | |")
            continue
        for b in row["estimates"]:
            for c, v in b["categories"].items():
                e = v["repo"]
                cn = v.get("counts")
                L.append(f"| {row['q']} | {b['id']} | {b['status']} | {row['from_labels']} | {c} | {ci_s(e)} | "
                         f"{ci_s(v.get('site'))} | {(str(cn['sites']) + ' (' + str(cn['of_sites']) + ')') if cn else e['n_hits']} | "
                         f"{cn['repositories_with_one'] if cn else '–'} | "
                         f"{(fm(cn['weighted_total'], 0) + ' (' + fm(cn['weighted_total_se'], 0) + ')') if cn else '–'} | "
                         f"{fm(e['readable'])} |")
    L += ["", "## 9. Sensitivity analyses (sections 0.4, 0.5)", "",
          "| variant | P1 [95% CI] | repos | sites |", "|---|---|---|---|",
          f"| as registered | {ci_s(R['confirmatory'][0]['categories']['above_single']['repo'])} | "
          f"{R['confirmatory'][0]['categories']['above_single']['repo']['n_repos']} | "
          f"{R['confirmatory'][0]['categories']['above_single']['repo']['n_sites']} |"]
    for name, v in R["sensitivity"].items():
        e = v["estimates"][0]["categories"]["above_single"]["repo"]
        extra = f" ({v['dropped_units']} units dropped)" if "dropped_units" in v else ""
        L.append(f"| {name}{extra} | {ci_s(e)} | {e['n_repos']} | {e['n_sites']} |")
    sp = R["supplementary"]
    if sp.get("strata"):
        for h, v in sp["strata"].items():
            e1 = v["own"]["categories"]["above_single"]["repo"]
            e2 = v["added_to_primary"]["categories"]["above_single"]["repo"]
            L.append(f"| C++ stratum {h} on its own ({v['units']} units) | {ci_s(e1)}{flag(e1)} | {e1['n_repos']} | {e1['n_sites']} |")
            L.append(f"| primary + {h} at its weight | {ci_s(e2)} | {e2['n_repos']} | {e2['n_sites']} |")
    elif sp.get("note"):
        L.append(f"| supplementary strata | {sp['note']} | | |")
    L += ["", "All P1 to P6 categories of each variant are in results.json.", ""]
    dm = R["domains"]
    L += ["## 10. Domain estimates by covariate (7.6, exploratory)", "",
          f"Covariates: {', '.join(dm['covariates'])}. {dm['contrasts_tested']} contrasts tested (levels with at "
          f"least 10 contributing repositories), Benjamini-Hochberg at q = 0.05 over all of them: "
          f"{dm['discoveries']} discoveries. P1 rows below; every P1 to P3 row is in results.json. No causal reading.",
          "", "| covariate | level | estimate | rest | difference (SE) | p | BH-adjusted p | discovery | repos | readable |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for r in dm["rows"]:
        if r["estimand"] != "P1" and not r.get("discovery"):
            continue
        lab = r["level"] + ("" if r["estimand"] == "P1" else f" ({r['estimand']} {r['category']})")
        L.append(f"| {r['covariate']} | {lab} | {fm(r['est'])} | {fm(r['rest'])} | {fm(r['diff'])} ({fm(r['diff_se'])}) | "
                 f"{fm(r.get('p'))} | {fm(r.get('p_bh'))} | {fm(r.get('discovery')) if r['tested'] else ('mirror of the other level' if r.get('mirror_of_first_level') else 'not tested')} | "
                 f"{r['n_repos']} | {fm(r['readable'])} |")
    bs = R["build_status"]
    L += ["", "## 11. Build status, duplicates", "",
          f"- Build status: {'see results.json (build_status)' if bs.get('available') else bs['note']}.",
          f"- {R['duplicates']['note']}.", "", "## Provenance", "",
          f"- seed `{res['provenance']['seed']}`, bootstrap seed `{res['provenance']['bootstrap_seed']}`",
          f"- code hash `{res['provenance']['code_hash']}`", f"- {len(res['provenance']['inputs'])} input files hashed "
          "(results.json, provenance.inputs)", f"- generated {res['provenance']['generated']}", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


# ---------------------------------------------------------------------------- main
def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items() if not str(k).startswith("_")}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, float):
        return _f(o)
    return o


def load_supplementary(supp_root, units, tv, allow):
    md = os.path.join(supp_root or "", "_manifests", "cpp")
    if not supp_root or not os.path.isdir(md):
        return None
    regs, comp = load_regions(supp_root, "cpp", md, None, tv)
    comp["reference_missing"] = []        # labelled once, no doubled share (0.4)
    if not is_complete(comp) and not allow:
        return {"skipped": "supplementary labelling incomplete: " + completeness_message(comp)}
    regs, lost = adjust_nonresponse(regs)
    return {"regs": regs, "completeness_message": completeness_message(comp), "lost_cells": lost}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--lang", required=True, choices=K.LANGS)
    ap.add_argument("--labels-root", default=os.path.join(MS, "labels"))
    ap.add_argument("--manifest-dir")
    ap.add_argument("--reference", help="adjudicated reference (default <labels-root>/_adjudication/<lang>/reference "
                                        "when it exists)")
    ap.add_argument("--label-error", help="label_error.json of double_label.py (default beside the reference)")
    ap.add_argument("--covariates", help="CSV keyed by unit_key; other columns are categorical covariates")
    ap.add_argument("--units", default=os.path.join(MS, "units-final.csv"))
    ap.add_argument("--units-md", default=os.path.join(MS, "units-final.md"))
    ap.add_argument("--supplementary-root", default=os.path.join(MS, "labels-supplementary"))
    ap.add_argument("--out-dir")
    ap.add_argument("--B", type=int, default=2000, help="bootstrap replicates (7.1: 2000)")
    ap.add_argument("--K", type=int, default=200, help="error-model replicates of the label-error sensitivity")
    ap.add_argument("--allow-incomplete-for-testing", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    lang = a.lang
    md = a.manifest_dir or os.path.join(a.labels_root, "_manifests", lang)
    ref = a.reference
    if ref is None:
        d = os.path.join(a.labels_root, "_adjudication", lang, "reference")
        ref = d if os.path.isdir(d) else None
    le_path = a.label_error
    if le_path is None:
        d = os.path.join(a.labels_root, "_adjudication", lang, "label_error.json")
        le_path = d if os.path.exists(d) else None
    out_dir = a.out_dir or os.path.join(MS, "results", lang)
    say = (lambda m: None) if a.quiet else (lambda m: print(f"[{lang}] {m}", file=sys.stderr))

    tv = class_vectors(lang)
    regs, comp = load_regions(a.labels_root, lang, md, ref, tv)
    complete = is_complete(comp)
    msg = completeness_message(comp)
    if not complete and not a.allow_incomplete_for_testing:
        print(f"REFUSED (preregistration section 9, stopping rule): {msg}. No estimate is computed before all "
              "drawn regions are labelled and the doubled quarter is adjudicated.", file=sys.stderr)
        return 3
    attach_features(regs, tv)
    units, cov_names = load_units(a.units, a.units_md, lang, a.covariates)
    # build status from the manifests where units-final.csv has none
    for r in K.read_csv(os.path.join(md, "regions.csv")):
        if r.get("build_status") and r["repo"] in units and not units[r["repo"]].get("build_status"):
            units[r["repo"]]["build_status"] = r["build_status"]
    used, lost = adjust_nonresponse(regs)
    Xtot = load_frame_totals(md)
    label_error = K.read_json(le_path) if le_path else None
    supp = load_supplementary(a.supplementary_root, units, tv, a.allow_incomplete_for_testing) if lang == "cpp" else None
    an = Analysis(lang, units, used, Xtot, B=a.B, K=a.K, label_error=label_error, covariate_names=cov_names,
                  supp=supp, progress=say)
    results = an.run()
    results["design"]["regions_with_line_ranges"] = sum(
        1 for r in K.read_csv(os.path.join(md, "regions.csv")) if len(json.loads(r["ranges"] or "[]")) > 1)
    ch, per = code_hash()
    extra = [a.units, a.units_md, a.covariates, le_path] + [os.path.join(ROOT, "spec", "tables", f"{lang}{s}.json")
                                                           for s in ("", ".additions")]
    if supp and supp.get("regs"):
        extra += [os.path.join(a.supplementary_root, "_manifests", "cpp", "regions.csv")]
    out = {"language": lang, "incomplete": not complete, "completeness_message": msg,
           "completeness": {k: (len(v) if isinstance(v, list) else v) for k, v in comp.items()},
           "region_nonresponse": {"skipped": len(comp["skipped"]), "lost_cells": lost},
           "provenance": {"seed": MAIN_SEED, "bootstrap_seed": BOOT_SEED, "label_error_seed": LABEL_ERROR_SEED,
                          "B": a.B, "K": a.K, "code_hash": ch, "code_files": per,
                          "inputs": input_files(a.labels_root, lang, md, ref, extra),
                          "reference": ref, "label_error": le_path, "python": platform.python_version(),
                          "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                          "argv": sys.argv[1:] if argv is None else list(argv)},
           "table_vectors": tv, "results": results}
    out = clean(out)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    write_markdown(os.path.join(out_dir, "results.md"), lang, out)
    say(f"wrote {out_dir}/results.json and results.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
