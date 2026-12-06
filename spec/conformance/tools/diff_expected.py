"""List field-level differences between two versions of expected.jsonl, per language, and
(for C++ and Julia) whether the new value agrees with both conformance labellers.
Run: python3 -I diff_expected.py OLD.jsonl NEW.jsonl [LABEL_DIR] > diff.md
"""
import json, sys
L4 = ("cpp", "rust", "swift", "julia")
AX = ["passes", "direction", "access", "size", "position", "stability", "mutation", "element", "order"]
BASE = {"passes": "single", "direction": "forward", "access": "sequential", "size": "none", "position": "none",
        "stability": "none", "element": "value", "order": "none"}


def delta(v):
    if not isinstance(v, dict):
        return v
    return "Δ{" + ", ".join([v[k] for k in BASE if v.get(k) != BASE[k]] + list(v.get("mutation", []))) + "}"


def per_lang(rec, lang):
    r = dict(rec)
    r.update(rec.get("lang_overrides", {}).get(lang, {}))
    return r


def flat(r):
    out = {}
    for k in ("kind_family", "kind", "early_exit", "mutation", "execution", "escapes", "idiom_field", "nest_depth",
              "retraversal_group", "joint"):
        if k in r:
            out[k] = r[k]
    out["ops"] = tuple(s["op"] for s in r.get("stages", []))
    out["forms"] = tuple(s["form"] for s in r.get("stages", []))
    c = r.get("consumption")
    if c:
        out["consumption"] = (c["mode"], c.get("into"))
    out["context"] = json.dumps(r.get("context", {}), sort_keys=True)
    srcs = sorted(r.get("sources", []), key=lambda s: (s.get("role", ""), s["structure"]["class"], str(delta(s.get("required")))))
    out["n_sources"] = len(srcs)
    for i, s in enumerate(srcs):
        p = f"src[{s.get('role', '')}/{s['structure']['class']}#{i}]"
        for k in ("required", "required_min", "inner_required", "declared"):
            if k in s:
                out[f"{p}.{k}"] = delta(s[k])
    return out


def load(p):
    d = {}
    for line in open(p):
        r = json.loads(line)
        if r.get("record_type") == "none":
            continue
        d[(r["idiom"], r["record"])] = r
    return d


def labels(dirp):
    if not dirp:
        return {}
    out = {}
    for L in ("L1", "L2"):
        for lang in ("cpp", "julia"):
            for line in open(f"{dirp}/{L}/{lang}.jsonl"):
                r = json.loads(line)
                if r.get("is_site"):
                    out.setdefault((lang, r["idiom"], L), []).append(r)
    return out


def lab_flat(r):
    srcs = sorted(r["sources"], key=lambda s: (s["role"], s["class"], str(delta(s.get("required")))))
    out = {"early_exit": r["early_exit"], "consumption": (r["consumption"]["mode"], r["consumption"].get("into")),
           "ops": tuple(r["ops"]), "n_sources": len(srcs), "idiom_field": r.get("idiom_field")}
    for i, s in enumerate(srcs):
        p = f"src[{s['role']}/{s['class']}#{i}]"
        for k in ("required", "required_min"):
            if k in s:
                out[f"{p}.{k}"] = delta(s[k])
    return out


old, new = load(sys.argv[1]), load(sys.argv[2])
lab = labels(sys.argv[3] if len(sys.argv) > 3 else None)
changed = 0
agree_both = 0
labelled = 0
rows = []
for key in sorted(set(old) | set(new), key=lambda k: (int(k[0][1:]), k[1])):
    for lang in L4:
        o = per_lang(old[key], lang) if key in old and lang in old[key]["languages"] else None
        n = per_lang(new[key], lang) if key in new and lang in new[key]["languages"] else None
        if o is None and n is None:
            continue
        fo, fn = (flat(o) if o else {}), (flat(n) if n else {})
        diffs = [(k, fo.get(k), fn.get(k)) for k in sorted(set(fo) | set(fn)) if fo.get(k) != fn.get(k)]
        if not diffs:
            continue
        changed += 1
        verdict = ""
        if lang in ("cpp", "julia") and lab:
            ls = []
            for L in ("L1", "L2"):
                cand = lab.get((lang, key[0], L), [])
                # pick the labeller record that best matches the new expected record
                best = max(cand, key=lambda r: sum(lab_flat(r).get(k) == v for k, v in fn.items()), default=None)
                ls.append(lab_flat(best) if best else None)
            fields = [k for k, _, _ in diffs if all(l is not None and k in l for l in ls)]
            if fields:
                labelled += 1
                ok = all(all(l.get(k) == fn.get(k) for l in ls) for k in fields)
                agree_both += ok
                verdict = " — both labellers agree" if ok else " — not both labellers"
        rows.append(f"- **{key[0]}.{key[1]} [{lang}]**{verdict}: " +
                    "; ".join(f"`{k}`: {v0} → {v1}" for k, v0, v1 in diffs))
print("\n".join(rows))
print(f"\nchanged (record, language) pairs: {changed}; with labeller comparison on the changed fields: "
      f"{labelled}; of those agreeing with both labellers: {agree_both}")
