"""Check spec/tables/<lang>.json and <lang>.additions.json (if present) against the enumerations of spec/record.schema.json.

Every structure class, capability value, basis value, provided trait, operation id, stage
form and element unit used by a table must be a value the record schema admits (the
table-internal pseudo-class `not_a_sequence` and the adaptor derivation words `as_base`,
`min`, `min:<value>` are the only exceptions). Every entry must carry a status mark and a
source. Exit status 1 on any error.

Run: python3 spec/tables/check_tables.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = json.load(open(os.path.join(HERE, "..", "record.schema.json")))
D = SCHEMA["$defs"]
CAP = {ax: set(D["cap"]["properties"][ax]["enum"]) if ax != "mutation" else set(D["cap"]["properties"][ax]["items"]["enum"])
       for ax in D["cap"]["properties"]}
BASIS = set(D["basis"]["properties"]["passes"]["enum"])
CLASSES = set(D["structure"]["properties"]["class"]["enum"])
UNITS = set(D["structure"]["properties"]["element_unit"]["enum"])
OPS = set(D["stage"]["properties"]["op"]["enum"])
FORMS = set(D["stage"]["properties"]["form"]["enum"])
TRAITS = D["traits"]["properties"]
MARKS = {"V", "S", "U", "unmarked", "corpus", "V-table"}
DERIV = {"as_base", "min", "restartable_if_bases", "reverse_only_if_equal_lengths"}

errors = []


def err(lang, where, msg):
    errors.append(f"[{lang}] {where}: {msg}")


def check_cap(lang, where, vec, partial=False, adaptor=False):
    if vec is None:
        return
    for ax, v in vec.items():
        if ax not in CAP:
            err(lang, where, f"unknown axis {ax}")
            continue
        if ax == "mutation":
            if adaptor and v == "as_base":
                continue
            if not isinstance(v, list) or any(x not in CAP[ax] for x in v):
                err(lang, where, f"bad mutation {v}")
            continue
        if adaptor and (v in DERIV or (isinstance(v, str) and v.startswith("min:") and v[4:] in CAP[ax])):
            continue
        if v not in CAP[ax]:
            err(lang, where, f"bad {ax} value {v!r}")
    if not partial and not adaptor and set(vec) != set(CAP):
        err(lang, where, f"provided vector must have all nine axes, has {sorted(vec)}")


def check_traits(lang, where, tr):
    for k, v in (tr or {}).items():
        if k not in TRAITS:
            err(lang, where, f"unknown provided trait {k}")
        elif "enum" in TRAITS[k] and v not in TRAITS[k]["enum"]:
            err(lang, where, f"bad trait value {k}={v}")
        elif TRAITS[k].get("type") == "array" and any(x not in TRAITS[k]["items"]["enum"] for x in v):
            err(lang, where, f"bad trait value {k}={v}")
        elif TRAITS[k].get("type") == "boolean" and not isinstance(v, bool):
            err(lang, where, f"trait {k} must be boolean")


def check_marks(lang, where, e):
    if e.get("status") not in MARKS:
        err(lang, where, f"status mark {e.get('status')!r} not in {sorted(MARKS)}")
    if not e.get("source"):
        err(lang, where, "missing source")


def main():
    files = []
    for lang in ("cpp", "rust", "swift", "julia"):
        files.append((lang, lang + ".json", False))
        if os.path.exists(os.path.join(HERE, lang + ".additions.json")):
            files.append((lang, lang + ".additions.json", True))
    for lang, fname, is_add in files:
        t = json.load(open(os.path.join(HERE, fname)))
        if is_add:
            lang = lang + " (additions)"
            for k in ("types", "protocols", "adaptors", "operations", "collisions", "library_returns"):
                t.setdefault(k, [])
            t.setdefault("scalar_types", {"integer": [1], "boolean": [1], "float": [1]})
        elif t.get("language") != lang:
            err(lang, "header", "language field mismatch")
        for b in t.get("default_basis", {}).values():
            if b not in BASIS:
                err(lang, "default_basis", f"bad basis {b}")
        for i, e in enumerate(t["types"]):
            w = f"types[{i}] {e['pattern'][0]}"
            check_marks(lang, w, e)
            if e["class"] not in CLASSES and e["class"] != "not_a_sequence":
                err(lang, w, f"class {e['class']} not in record schema")
            if e["class"] != "not_a_sequence" and e["class"] != "heap" and e["provided"] is None:
                err(lang, w, "provided missing")
            check_cap(lang, w, e["provided"])
            for ax, b in (e.get("provided_basis") or {}).items():
                if ax not in CAP or b not in BASIS:
                    err(lang, w, f"bad basis {ax}={b}")
            check_traits(lang, w, e.get("provided_traits"))
            if e.get("element_unit") and e["element_unit"] not in UNITS:
                err(lang, w, f"bad element_unit {e['element_unit']}")
            if e["class"] == "string" and not e.get("element_unit"):
                err(lang, w, "string class needs element_unit (schema §3.2)")
            for vn, ve in (e.get("views") or {}).items():
                check_marks(lang, w + f" view {vn}", ve)
                if "provided" in ve:
                    check_cap(lang, w + f" view {vn}", ve["provided"])
                if ve.get("element_unit") not in UNITS:
                    err(lang, w + f" view {vn}", "bad element_unit")
        for i, p in enumerate(t["protocols"]):
            w = f"protocols[{i}] {p['name']}"
            check_marks(lang, w, p)
            check_cap(lang, w, p["axes"], partial=True)
        for i, a in enumerate(t["adaptors"]):
            w = f"adaptors[{i}] {a['op']}"
            check_marks(lang, w, a)
            if a["op"] not in OPS:
                err(lang, w, "op not in record schema")
            check_cap(lang, w, a["provided"], adaptor=True)
            check_traits(lang, w, a.get("provided_traits"))
        for i, o in enumerate(t["operations"]):
            w = f"operations[{i}] {o['names'][0]}"
            check_marks(lang, w, o)
            if o["op"] not in OPS:
                err(lang, w, f"op {o['op']} not in record schema")
            if o["form"] not in FORMS:
                err(lang, w, f"form {o['form']} not in record schema")
            for st in o.get("expand", []) + o.get("expand_if_function_arg", []):
                if st[0] not in OPS or st[1] not in FORMS:
                    err(lang, w, f"bad expansion {st}")
            ka = o.get("args", {}).get("k")
            if ka and ka not in D["stage"]["properties"]["args"]["properties"]["k"]["enum"]:
                err(lang, w, f"bad args.k {ka}")
        for i, c in enumerate(t["collisions"]):
            w = f"collisions[{i}] {c['names'][0]}"
            check_marks(lang, w, c)
            if not c["rule"].startswith("R-EXCL-"):
                err(lang, w, "collision rule must be an R-EXCL id")
            for cl in c["when"].get("receiver_class", []) + c["when"].get("container_class", []):
                if cl not in CLASSES and cl != "not_a_sequence":
                    err(lang, w, f"class {cl} not in record schema")
        for i, r in enumerate(t["library_returns"]):
            check_marks(lang, f"library_returns[{i}] {r['callee']}", r)
        for k in ("integer", "boolean", "float"):
            if not is_add and not t["scalar_types"].get(k):
                err(lang, "scalar_types", f"missing {k}")
        print(f"[{lang}] {len(t['types'])} types, {len(t['protocols'])} protocols, {len(t['adaptors'])} adaptors, "
              f"{len(t['operations'])} operation entries, {len(t['collisions'])} collisions, {len(t['library_returns'])} library returns")
    for e in errors:
        print("ERROR", e)
    print("errors:", len(errors))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
