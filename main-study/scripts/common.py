"""Shared loading for the main-study design scripts (pilot evidence, read only).

Builds, per language, against the adjudicated reference
(pilot/analysis/adjudication/<language>/reference/):

- units: one row per pilot unit (repository) with stratum, frame domain, tier, pi_i, w_i,
  eligibility, lines L_i, dependents D_i, build status, slug;
- regions: one row per sample-B region (random 50-line block, D-015) with its within-repository
  inclusion probability and every reference site anchored in it;
- a_tasks: one row per sample-A task (proxy-detected P1 site) with its weight and the reference
  label at the task (or "nosite").

Site variables follow spec/schema.md: traversal = kind_family in {library, loop, recursion}
(D-020); needed class = schema 4.5 (analyzers/common/validate.needed_class); core required axes
= passes, direction, access, size, position, mutation (analyzers/README.md core tier).

Nothing is written outside main-study/ and /home/user/research-work/main-design/.
"""
import csv
import gzip
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
MS = os.path.dirname(HERE)
ROOT = os.path.dirname(MS)
sys.path.insert(0, os.path.join(ROOT, "pilot", "analysis"))
sys.path.insert(0, os.path.join(ROOT, "analyzers", "common"))
sys.path.insert(0, MS)
import pilot_data as PD  # noqa: E402
import validate as V  # noqa: E402

LANGS = ["cpp", "rust", "swift", "julia"]
WORK = "/home/user/research-work/main-design"
CHECKOUTS = "/home/user/research-work/pilot-units"
RECORDS = "/home/user/research-work/pilot-records"
OUT = os.path.join(MS, "out")
TRAVERSAL = ("library", "loop", "recursion")
CORE_AXES = ["passes", "direction", "access", "size", "position", "mutation"]
ORDERS = {
    "passes": ["single", "restartable", "multi"],
    "direction": ["forward", "reverse_only", "double_ended", "reverse_step"],
    "access": ["sequential", "random", "contiguous"],
    "size": ["none", "finite", "exact"],
    "position": ["none", "equality", "ordered"],
    "mutation": ["none", "swap", "assign", "append", "structural"],
}
CLASSES = ["single", "multipass", "bidirectional", "random", "unknown"]


def _f(x, default=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def lines_of(row, lang):
    for k in (f"{lang}_lines", "lines_after_e7", "lines", "swift_lines"):
        if row.get(k) not in (None, ""):
            v = _f(row[k])
            if v is not None:
                return v
    return None


def load_dependents(lang):
    """unit_key -> D_i for registry units (owner-filtered where the frame has it)."""
    D = {}
    fr = {"rust": "/home/user/research-work/sampling/frames/rust-frame.csv",
          "julia": "/home/user/research-work/sampling/frames/julia-frame.csv",
          "swift": "/home/user/research-work/sampling/frames/swift-frame.csv"}.get(lang)
    if fr and os.path.exists(fr):
        col = "dependent_packages" if lang == "swift" else "dependents"
        with open(fr, newline="") as f:
            for r in csv.DictReader(f):
                D[r["unit_key"]] = _f(r.get(col), 0.0) or 0.0
    return D


def load_units(lang):
    status = {}
    with open(os.path.join(ROOT, "pilot", "runs", lang, "units-status.csv"), newline="") as f:
        for r in csv.DictReader(f):
            status[r["unit_key"]] = r
    st2 = PD.load_status(lang)
    Dmap = load_dependents(lang)
    units = {}
    with open(os.path.join(ROOT, "pilot", "units.csv"), newline="") as f:
        for r in csv.DictReader(f):
            if r["language"] != lang:
                continue
            k = r["unit_key"]
            s = status.get(k, {})
            fd = r["frame_domain"]
            if fd == "R" and lang == "cpp":
                D = _f(r.get("popularity_value"), 0.0)
            elif fd == "R":
                D = Dmap.get(k, 0.0)
            else:
                D = 0.0
            units[k] = {
                "repo": k, "lang": lang, "slug": s.get("slug", ""), "frame_domain": fd,
                "stratum": r["stratum"], "tier": r["tier"], "N_h": _f(r["N_h"]), "n_h": _f(r["n_h"]),
                "pi_i": _f(r["pi_i"]), "w_i": _f(r["w_i"]), "domain_prov": r.get("domain_prov", ""),
                "eligibility": s.get("eligibility", ""), "checkout": s.get("checkout_outcome") or s.get("checkout", ""),
                "eligible": s.get("eligibility") == "OK", "L": lines_of(s, lang), "D": D,
                "build": st2.get(k, {}).get("build", ""), "status_row": s,
            }
    return units


def site_axes(rec):
    """Site-level value of each core required axis: the strongest over non-sink sources
    (mutation: the site's summary field)."""
    srcs = [s for s in rec.get("sources") or [] if s.get("role") != "sink"] or (rec.get("sources") or [])
    out = {}
    for ax in CORE_AXES:
        if ax == "mutation":
            out[ax] = rec.get("mutation", "unknown") or "none"
            continue
        best = None
        for s in srcs:
            v = (s.get("required") or {}).get(ax, "unknown")
            if v not in ORDERS[ax]:
                best = "unknown"
                break
            if best is None or ORDERS[ax].index(v) > ORDERS[ax].index(best):
                best = v
        out[ax] = best or "unknown"
    return out


def primary_source(rec):
    srcs = [s for s in rec.get("sources") or [] if s.get("role") != "sink"] or (rec.get("sources") or [])
    return srcs[0] if srcs else {}


def access_subkind(rec):
    """D-020 access sub-kinds from version-1 fields: constant-index, computed-index, slice,
    size query, structural modification (other: raw_view and anything else)."""
    ops = [st.get("op") for st in rec.get("stages") or []]
    src = primary_source(rec)
    pat = src.get("access_pattern")
    if any(o in ("append", "insert", "erase", "retain") for o in ops):
        return "structural"
    if any(o in ("size", "is_empty") for o in ops):
        return "size_query"
    if "slice" in ops:
        return "slice"
    if any(o in ("front", "back") for o in ops):
        return "constant_index"
    if any(o in ("index_read", "index_write") for o in ops):
        return "constant_index" if pat == "constant" else "computed_index"
    return "other"


def site_vars(rec):
    fam = rec.get("kind_family")
    cls = V.needed_class(rec)
    ax = site_axes(rec)
    src = primary_source(rec)
    return {
        "family": fam, "kind": rec.get("kind"), "traversal": fam in TRAVERSAL,
        "cls": cls, "axes": ax, "struct": (src.get("structure") or {}).get("class", "unknown"),
        "code_role": (rec.get("context") or {}).get("code_role", "unknown"),
        "escapes": rec.get("escapes"), "subkind": access_subkind(rec) if fam == "access" else None,
        "anchor": PD.anchor_key(rec), "rec": rec,
    }


def load_language(lang):
    units = load_units(lang)
    tasks = PD.load_tasks(lang)
    ref = PD.load_reference(lang, tasks)
    if ref is None:
        raise SystemExit(f"no adjudicated reference for {lang}")
    man_b = {}
    with open(os.path.join(ROOT, "pilot", "labels", "pilot-sites", lang, "manifest_B.csv"), newline="") as f:
        for r in csv.DictReader(f):
            man_b[r["task_id"]] = r
    man_a = {}
    with open(os.path.join(ROOT, "pilot", "labels", "pilot-sites", lang, "manifest_A.csv"), newline="") as f:
        for r in csv.DictReader(f):
            man_a[r["task_id"]] = r
    regions, a_tasks = [], []
    for tid, t in tasks.items():
        asg = ref["assign"].get(tid) or {}
        if t["sample"] == "B":
            m = man_b[tid]
            sites = [site_vars(r) for r in asg.get("labels", [])]
            regions.append({"task_id": tid, "repo": t["repo"], "path": t["path"],
                            "start": int(t["start_line"]), "end": int(t["end_line"]),
                            "pi_r": float(m["pi_f_given_i"]), "pi_i": float(m["pi_i"]),
                            "len": int(m["len_f"]), "L_i": float(m["L_i"]), "sites": sites,
                            "status": asg.get("status")})
        else:
            m = man_a[tid]
            lab = asg.get("labels") or []
            a_tasks.append({"task_id": tid, "repo": t["repo"], "proxy_class": m["proxy_class"],
                            "weight": float(m["weight"]), "pi_i": float(m["pi_i"]),
                            "pi_j_given_i": float(m["pi_j_given_i"]), "stratum_repo": m["stratum_repo"],
                            "status": asg.get("status"), "match": asg.get("match"),
                            "site": site_vars(lab[0]) if lab else None})
    return {"lang": lang, "units": units, "regions": regions, "a_tasks": a_tasks, "tasks": tasks, "ref": ref}


def iter_level_records(lang, slug, level):
    p = os.path.join(RECORDS, lang, slug, level, "records.jsonl.gz")
    if not os.path.exists(p):
        return
    with gzip.open(p, "rt") as f:
        for l in f:
            if l.strip():
                r = json.loads(l)
                if r.get("record_type") == "site":
                    yield r


def answer_minutes(lang):
    """[(task_id, labeller, part, minutes, status, n_labels)] from every answers.jsonl."""
    out = []
    base = os.path.join(ROOT, "pilot", "labels", "pilot-sites", lang)
    for lab in ("L1", "L2"):
        for part in sorted(os.listdir(os.path.join(base, lab))):
            p = os.path.join(base, lab, part, "answers.jsonl")
            if not os.path.exists(p):
                continue
            with open(p) as f:
                for l in f:
                    if l.strip():
                        a = json.loads(l)
                        out.append((a["task_id"], lab, part, a.get("minutes"), a.get("status"), a.get("labels")))
    return out


def dump(name, obj):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True, default=str)
