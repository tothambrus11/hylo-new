#!/usr/bin/env python3
"""Validate a records.jsonl file against spec/record.schema.json and the cross-field
invariants of spec/schema.md.

Usage:
  python3 -I analyzers/common/validate.py RECORDS.jsonl [--profile full|compact]
          [--report report.json] [--strict] [--schema PATH] [--no-jsonschema]

Exit status: 0 = no errors (warnings allowed), 1 = at least one error (with --strict,
warnings count as errors), 2 = the input could not be read.

The report (JSON, also printed as a summary on stderr) lists every finding as
{line, anchor, code, severity, message, rule} and adds derived data: per-axis
provided-satisfies-required counts (schema.md 4.4; a requirement above provided is a
finding, not an error, so it is reported, not flagged).

This module also holds the shared vocabulary (axes, orders, satisfaction, needed
class) imported by compare.py, metrics.py and sample_sites.py.
See analyzers/common/docs/validation.md for every check and its source.
"""
import argparse
import copy
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
DEFAULT_SCHEMA = os.path.join(REPO_ROOT, "spec", "record.schema.json")

# ---------------------------------------------------------------- vocabulary (schema.md 4)
AXES = ["passes", "direction", "access", "size", "position", "stability", "mutation", "element", "order"]
ORDERS = {
    "passes": ["single", "restartable", "multi"],
    "direction": ["forward", "reverse_only", "double_ended", "reverse_step"],
    "access": ["sequential", "random", "contiguous"],
    "size": ["none", "finite", "exact"],          # + "infinite", provided only
    "position": ["none", "equality", "ordered"],
    "stability": ["none", "stable"],
    "element": ["transient", "value", "proxy", "reference"],
    "order": ["none", "sequenced", "sorted"],
}
MUT_FLAGS = ["swap", "assign", "append", "structural"]
MUT_SUMMARY_ORDER = ["none", "swap", "assign", "append", "structural"]   # schema.md 3, `mutation`
PROVIDED_ONLY = {"size": {"infinite"}, "element": {"transient", "proxy"}}  # schema.md 4.1
UNKNOWN = "unknown"
LEVELS = ["P0", "P1", "P2", "P3", "F"]   # L (labeller) is outside the ladder

KIND_FAMILY = {"call": "library", "pipeline": "library", "comprehension": "library", "broadcast": "library",
               "foreach_loop": "loop", "index_loop": "loop", "cursor_loop": "loop",
               "recursion": "recursion", "access": "access"}
LANG_EXT = {"cpp": (".cpp", ".cc", ".cxx", ".c++", ".h", ".hpp", ".hh", ".hxx", ".ipp", ".tpp", ".inl"),
            "rust": (".rs",), "swift": (".swift",), "julia": (".jl",)}
VECTOR_FIELDS = ["provided", "required", "used", "required_min", "inner_required", "declared"]

# Needed-capability classes used to stratify the label sample (sampling/design.md 7.2).
CLASSES = ["single", "multipass", "bidirectional", "random", "unknown"]


def is_unknown_value(v):
    return v == UNKNOWN or v == [UNKNOWN]


def vector_all_unknown(vec):
    return isinstance(vec, dict) and all(is_unknown_value(vec.get(ax, UNKNOWN)) for ax in AXES)


def vector_any_unknown(vec):
    return isinstance(vec, dict) and any(is_unknown_value(vec.get(ax, UNKNOWN)) for ax in AXES)


def satisfies(axis, provided, required):
    """schema.md 4.4. Returns True, False, or None (undecidable: an unknown on either side,
    or a value outside the axis vocabulary)."""
    if provided is None or required is None or is_unknown_value(provided) or is_unknown_value(required):
        return None
    if axis == "mutation":
        if not isinstance(provided, list) or not isinstance(required, list):
            return None
        p = set(provided)
        for r in required:
            if r in p or (r == "swap" and "assign" in p) or (r == "append" and "structural" in p):
                continue
            return False
        return True
    if axis == "size" and provided == "infinite":
        return required == "none"
    if axis == "element" and provided == "transient":
        # R-ELEM-2: transient satisfies value when the element is used within the step or is
        # copyable; the codebook records which. Treated as satisfied for `value`.
        return required in ("transient", "value")
    order = ORDERS[axis]
    if provided not in order or required not in order:
        return None
    return order.index(provided) >= order.index(required)


def needed_class(record, field="required"):
    """Coarse needed-capability class of a site (sampling/design.md 7.2: single pass,
    multipass, bidirectional, random access, unknown). The class of a site is the highest
    class over its non-sink sources (sinks are written only). Mapping (an interpretation,
    docs/validation.md A7): access random/contiguous -> random; direction reverse_only,
    double_ended or reverse_step -> bidirectional; passes restartable or multi ->
    multipass; else single. Unknown when an axis that could raise the class is unknown
    and the known axes do not already give a higher class."""
    rank = {c: i for i, c in enumerate(CLASSES[:-1])}
    best, unknown_above = None, None
    srcs = [s for s in record.get("sources") or [] if s.get("role") != "sink"] or (record.get("sources") or [])
    if not srcs:
        return UNKNOWN
    for s in srcs:
        v = s.get(field)
        if not isinstance(v, dict):
            return UNKNOWN
        acc, dirn, pas = v.get("access", UNKNOWN), v.get("direction", UNKNOWN), v.get("passes", UNKNOWN)
        known = "single"
        unk = None   # lowest class an unknown axis could reach
        if acc in ("random", "contiguous"):
            known = "random"
        elif acc == UNKNOWN:
            unk = "random"
        if known != "random":
            if dirn in ("reverse_only", "double_ended", "reverse_step"):
                known = "bidirectional"
            elif dirn == UNKNOWN:
                unk = "bidirectional" if unk is None else unk
        if known == "single":
            if pas in ("restartable", "multi"):
                known = "multipass"
            elif pas == UNKNOWN:
                unk = "multipass" if unk is None else unk
        if best is None or rank[known] > rank[best]:
            best = known
        if unk is not None and (unknown_above is None or rank[unk] < rank[unknown_above]):
            unknown_above = unk
    if unknown_above is not None and rank[unknown_above] > rank[best]:
        return UNKNOWN
    return best


def anchor_key(a):
    """Matching key of an anchor (schema.md 2.3 rule 1): path, line, col, ordinal (default 0)."""
    return (a.get("path"), a.get("line"), a.get("col"), a.get("ordinal", 0) or 0)


def read_jsonl(path):
    """Yields (line_number, object or exception)."""
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                yield n, json.loads(line)
            except json.JSONDecodeError as e:
                yield n, e


def load_records(path):
    return [r for _, r in read_jsonl(path) if isinstance(r, dict)]


# ---------------------------------------------------------------- JSON Schema
def load_schema(path=DEFAULT_SCHEMA):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# Compact label profile (pilot/labelling-guide.md section 4): required fields of the
# full schema that a compact label may omit.
COMPACT_SITE_REQUIRED = ["schema_version", "record_type", "anchor", "repo", "commit", "language", "analyzer",
                         "kind", "kind_family", "stages", "sources", "consumption", "early_exit", "mutation",
                         "execution", "escapes", "context"]
COMPACT_SOURCE_REQUIRED = ["id", "role", "structure", "required"]


def compact_schema(schema):
    s = copy.deepcopy(schema)
    s["$defs"]["site"]["required"] = list(COMPACT_SITE_REQUIRED)
    s["$defs"]["source"]["required"] = list(COMPACT_SOURCE_REQUIRED)
    return s


class MiniValidator:
    """Fallback validator for the JSON Schema subset used by record.schema.json (type, enum,
    const, required, properties, additionalProperties, items, minItems, uniqueItems,
    pattern, minimum, oneOf, anyOf, $ref). Used only when the `jsonschema` package is
    missing; the test-suite checks that both agree on the test inputs."""

    def __init__(self, schema):
        self.root = schema

    def _resolve(self, ref):
        assert ref.startswith("#/")
        node = self.root
        for part in ref[2:].split("/"):
            node = node[part]
        return node

    @staticmethod
    def _type_ok(t, v):
        if isinstance(t, list):
            return any(MiniValidator._type_ok(x, v) for x in t)
        return {"object": isinstance(v, dict), "array": isinstance(v, list), "string": isinstance(v, str),
                "integer": isinstance(v, int) and not isinstance(v, bool),
                "number": isinstance(v, (int, float)) and not isinstance(v, bool),
                "boolean": isinstance(v, bool), "null": v is None}[t]

    @staticmethod
    def _eq(a, b):
        if isinstance(a, bool) or isinstance(b, bool):
            return type(a) is type(b) and a == b
        return a == b

    def errors(self, v, s=None, path="$"):
        s = self.root if s is None else s
        out = []
        if "$ref" in s:
            out += self.errors(v, self._resolve(s["$ref"]), path)
        if "oneOf" in s:
            ok = [sub for sub in s["oneOf"] if not self.errors(v, sub, path)]
            if len(ok) != 1:
                # report the errors of the branch selected by record_type when possible
                best = min((self.errors(v, sub, path) for sub in s["oneOf"]), key=len)
                out += best if best else [(path, f"matches {len(ok)} oneOf branches")]
        if "anyOf" in s and not any(not self.errors(v, sub, path) for sub in s["anyOf"]):
            out.append((path, "matches no anyOf branch"))
        if "type" in s and not self._type_ok(s["type"], v):
            out.append((path, f"type {type(v).__name__} is not {s['type']}"))
            return out
        if "enum" in s and not any(self._eq(v, e) for e in s["enum"]):
            out.append((path, f"{v!r} not in enum"))
        if "const" in s and not self._eq(v, s["const"]):
            out.append((path, f"{v!r} != const {s['const']!r}"))
        if isinstance(v, dict):
            for k in s.get("required", []):
                if k not in v:
                    out.append((path, f"missing required property '{k}'"))
            props = s.get("properties", {})
            for k, x in v.items():
                if k in props:
                    out += self.errors(x, props[k], f"{path}.{k}")
                elif s.get("additionalProperties") is False:
                    out.append((path, f"additional property '{k}'"))
                elif isinstance(s.get("additionalProperties"), dict):
                    out += self.errors(x, s["additionalProperties"], f"{path}.{k}")
        if isinstance(v, list):
            if "minItems" in s and len(v) < s["minItems"]:
                out.append((path, f"fewer than {s['minItems']} items"))
            if s.get("uniqueItems") and len({json.dumps(x, sort_keys=True) for x in v}) != len(v):
                out.append((path, "items not unique"))
            if "items" in s:
                for i, x in enumerate(v):
                    out += self.errors(x, s["items"], f"{path}[{i}]")
        if isinstance(v, str) and "pattern" in s and not re.search(s["pattern"], v):
            out.append((path, f"{v!r} does not match {s['pattern']}"))
        if isinstance(v, (int, float)) and not isinstance(v, bool) and "minimum" in s and v < s["minimum"]:
            out.append((path, f"{v} < minimum {s['minimum']}"))
        return out


def make_schema_checker(schema, use_jsonschema=True):
    """Returns (name, function(record) -> list of (path, message))."""
    if use_jsonschema:
        try:
            import jsonschema  # noqa: F401
            from jsonschema import Draft202012Validator
            v = Draft202012Validator(schema)

            def check(rec):
                out = []
                for e in v.iter_errors(rec):
                    # oneOf failures: descend into the branch for this record_type
                    if e.validator == "oneOf" and e.context:
                        rt = rec.get("record_type") if isinstance(rec, dict) else None
                        branch = 0 if rt == "site" else 1 if rt == "instantiation" else None
                        sub = [c for c in e.context if branch is None or c.relative_schema_path[0] == branch]
                        for c in sub:
                            out.append(("$" + "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in c.absolute_path),
                                        c.message[:300]))
                        if not sub:
                            out.append(("$", e.message[:300]))
                    else:
                        out.append(("$" + "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in e.absolute_path),
                                    e.message[:300]))
                return out
            import importlib.metadata as md
            return f"jsonschema {md.version('jsonschema')}", check
        except ImportError:
            pass
    mv = MiniValidator(schema)
    return "builtin-subset", lambda rec: mv.errors(rec)


# ---------------------------------------------------------------- invariants
class Findings:
    def __init__(self):
        self.items = []

    def add(self, line, rec, code, severity, message, rule=None):
        anchor = None
        if isinstance(rec, dict):
            a = rec.get("anchor") or rec.get("site_anchor")
            if isinstance(a, dict):
                anchor = f"{a.get('path')}:{a.get('line')}:{a.get('col')}"
        self.items.append({"line": line, "anchor": anchor, "code": code, "severity": severity,
                           "message": message, "rule": rule})


def _level_ok(analyzer_level, value):
    """schema.md 6: an analyzer at level X never reports a resolution higher than X.
    Interpretation (docs/validation.md A2): L may report only L or unknown; ladder levels
    may report any level <= X but never L."""
    if value == UNKNOWN:
        return True
    if analyzer_level == "L":
        return value == "L"
    if value == "L" or value not in LEVELS or analyzer_level not in LEVELS:
        return False
    return LEVELS.index(value) <= LEVELS.index(analyzer_level)


def _site_field_values(rec, key):
    """Values governed by a site-level resolution key; None when the key is not recognised.
    Source-level keys are handled per source (see _source_field_values)."""
    ctx = rec.get("context") or {}
    simple = {"kind": [rec.get("kind")], "kind_family": [rec.get("kind_family")],
              "consumption": [(rec.get("consumption") or {}).get("mode")],
              "into": [(rec.get("consumption") or {}).get("into")],
              "early_exit": [rec.get("early_exit")], "mutation": [rec.get("mutation")],
              "execution": [rec.get("execution")], "escapes": [rec.get("escapes")],
              "idiom": [rec.get("idiom")], "function": [rec.get("function")],
              "op": [s.get("op") for s in (rec.get("stages") or []) + (rec.get("uses") or [])],
              "form": [s.get("form") for s in (rec.get("stages") or []) + (rec.get("uses") or [])],
              "context": [ctx.get("code_role"), ctx.get("macro")],
              "context.code_role": [ctx.get("code_role")], "context.macro": [ctx.get("macro")]}
    if key in simple:
        return [v for v in simple[key] if v is not None]
    return None


SOURCE_KEYS = {"structure", "role", "access_pattern", "element_unit", "native_type"} | set(VECTOR_FIELDS)


def _source_field_values(src, key):
    """For a source: list of scalar values governed by `key` (vectors: their axes)."""
    if key == "structure":
        return [(src.get("structure") or {}).get("class")]
    if key == "element_unit":
        st = src.get("structure") or {}
        return [st["element_unit"]] if "element_unit" in st else []
    if key in ("role", "access_pattern", "native_type"):
        return [src[key]] if key in src else []
    base, _, axis = key.partition(".")
    if base in VECTOR_FIELDS:
        vec = src.get(base)
        if not isinstance(vec, dict):
            return []
        if axis:
            return [vec.get(axis)] if axis in vec else []
        return [vec.get(ax) for ax in AXES if ax in vec]
    return None


def _check_unknown_resolution(values, res, where, line, rec, F):
    """schema.md 6: a field whose value is unknown must have resolution unknown, and vice
    versa. For keys governing several values (vectors, stage lists) the field counts as
    unknown when all its values are unknown; a partly unknown field with a determined
    resolution is a warning (docs/validation.md A3)."""
    if not values:
        return
    unk = [is_unknown_value(v) for v in values]
    if res is None:
        if all(unk):
            F.add(line, rec, "RES-MISSING-FOR-UNKNOWN", "error",
                  f"{where}: value unknown but no resolution entry (must be 'unknown')", "schema.md 6")
        return
    if res == UNKNOWN and not all(unk):
        F.add(line, rec, "RES-UNKNOWN-VALUE-KNOWN", "error",
              f"{where}: resolution unknown but value is determined", "schema.md 6")
    elif res != UNKNOWN and all(unk):
        F.add(line, rec, "RES-KNOWN-VALUE-UNKNOWN", "error",
              f"{where}: value unknown but resolution {res}", "schema.md 6")
    elif res != UNKNOWN and any(unk):
        F.add(line, rec, "RES-PARTLY-UNKNOWN", "warning",
              f"{where}: partly unknown with resolution {res}", "schema.md 6 (interpretation A3)")


# Keys whose values must carry a resolution entry when unknown (schema.md 6 example plus
# the enumerated site fields).
SITE_RES_KEYS = ["kind", "op", "consumption", "escapes", "context", "early_exit", "mutation", "execution"]
SOURCE_RES_KEYS = ["structure", "provided", "required"]


def check_site(rec, line, F, sat_counts, profile):
    level = (rec.get("analyzer") or {}).get("level")
    res = rec.get("resolution") or {}
    compact = profile == "compact"

    # resolution levels (site and per source)
    for k, v in res.items():
        if not _level_ok(level, v):
            F.add(line, rec, "RES-LEVEL-ABOVE-ANALYZER", "error",
                  f"resolution[{k}]={v} not permitted for analyzer level {level}", "schema.md 6")
        if _site_field_values(rec, k) is None and k.partition(".")[0] not in SOURCE_KEYS:
            F.add(line, rec, "RES-KEY-UNRECOGNISED", "warning", f"resolution key '{k}' not recognised",
                  "schema.md 6")
    for i, s in enumerate(rec.get("sources") or []):
        for k, v in (s.get("resolution") or {}).items():
            if not _level_ok(level, v):
                F.add(line, rec, "RES-LEVEL-ABOVE-ANALYZER", "error",
                      f"sources[{i}].resolution[{k}]={v} not permitted for analyzer level {level}", "schema.md 6")

    # unknown <-> resolution unknown
    if not (compact and not rec.get("resolution")):
        keys = set(SITE_RES_KEYS) | {k for k in res if _site_field_values(rec, k) is not None}
        for k in sorted(keys):
            vals = _site_field_values(rec, k)
            _check_unknown_resolution(vals, res.get(k), k, line, rec, F)
        for i, s in enumerate(rec.get("sources") or []):
            sres = s.get("resolution") or {}
            keys = set(SOURCE_RES_KEYS) | {k for k in list(res) + list(sres) if k.partition(".")[0] in SOURCE_KEYS}
            for k in sorted(keys):
                vals = _source_field_values(s, k)
                eff = sres.get(k, res.get(k))
                _check_unknown_resolution(vals, eff, f"sources[{i}].{k}", line, rec, F)

    # kind_family consistent with kind (schema.md 5.1)
    kind, fam = rec.get("kind"), rec.get("kind_family")
    if kind in KIND_FAMILY and fam != KIND_FAMILY[kind]:
        F.add(line, rec, "KIND-FAMILY", "error", f"kind {kind} implies kind_family {KIND_FAMILY[kind]}, got {fam}",
              "schema.md 5.1")
    if kind == UNKNOWN and fam not in (UNKNOWN, None) and fam not in KIND_FAMILY.values():
        F.add(line, rec, "KIND-FAMILY", "error", f"invalid kind_family {fam}", "schema.md 5.1")
    stages = rec.get("stages") or []
    uses = rec.get("uses") or []
    # call vs pipeline (schema.md 5.1, last paragraph)
    if kind == "call" and (len(stages) != 1 or uses):
        F.add(line, rec, "KIND-CALL-STAGES", "error", f"kind call needs exactly one stage and no uses "
              f"({len(stages)} stages, {len(uses)} uses)", "schema.md 5.1")
    if kind == "pipeline" and len(stages) + len(uses) < 2:
        F.add(line, rec, "KIND-PIPELINE-STAGES", "error", "kind pipeline needs two or more stages", "schema.md 5.1")
    # loops end in for_each terminal loop (schema.md 3.1)
    if fam == "loop" and stages:
        last = stages[-1]
        if last.get("op") not in ("for_each", UNKNOWN) or last.get("form") not in ("terminal", UNKNOWN) \
                or last.get("syntax", "loop") != "loop":
            F.add(line, rec, "LOOP-FINAL-STAGE", "error", "a loop's final stage must be op for_each, "
                  "form terminal, syntax loop", "schema.md 3.1")
        mode = (rec.get("consumption") or {}).get("mode")
        if mode not in ("loop", UNKNOWN, None):
            F.add(line, rec, "LOOP-CONSUMPTION", "error", f"loop site with consumption.mode {mode}",
                  "schema.md 5.4 (`loop`: the site is a loop)")
    for j, st in enumerate(stages + uses):
        if "evaluation" in st and st.get("form") not in ("lazy", UNKNOWN):
            F.add(line, rec, "STAGE-EVALUATION", "error", f"stage {j}: evaluation on a non-lazy stage",
                  "schema.md 3.1")
    # stage inputs refer to sources or earlier stages
    src_ids = [s.get("id") for s in rec.get("sources") or []]
    for j, st in enumerate(stages):
        for inp in st.get("inputs") or []:
            m = re.fullmatch(r"stage:(\d+)", str(inp))
            if m:
                if int(m.group(1)) >= j:
                    F.add(line, rec, "STAGE-INPUT", "error", f"stage {j} input {inp} is not an earlier stage",
                          "schema.md 3.1")
            elif inp not in src_ids:
                F.add(line, rec, "STAGE-INPUT", "error", f"stage {j} input {inp} is not a source id", "schema.md 3.1")
    # escapes <-> escape_kinds (schema.md 3)
    esc = rec.get("escapes")
    if esc is True and not rec.get("escape_kinds"):
        F.add(line, rec, "ESCAPE-KINDS", "error", "escapes true but escape_kinds missing or empty", "schema.md 3")
    if esc is not True and "escape_kinds" in rec:
        F.add(line, rec, "ESCAPE-KINDS", "error", "escape_kinds present but escapes is not true", "schema.md 3")
    mode = (rec.get("consumption") or {}).get("mode")
    if mode == "lazy_escape" and esc is False:
        F.add(line, rec, "LAZY-ESCAPE", "error", "consumption lazy_escape requires escapes true", "schema.md 5.4")
    if esc is True and mode not in ("lazy_escape", "position", UNKNOWN, None):
        F.add(line, rec, "ESCAPE-MODE", "warning", f"escapes true with consumption {mode}", "codebook R-SCOPE")
    if mode == "multi_use" and not uses:
        F.add(line, rec, "MULTI-USE", "error", "consumption multi_use requires uses", "schema.md 3 / R-UNIT-2")
    if uses and mode not in ("multi_use", UNKNOWN):
        F.add(line, rec, "MULTI-USE", "error", f"uses present with consumption {mode}", "schema.md 3 / R-UNIT-2")
    if rec.get("idiom") not in (None,) and fam not in ("loop", "recursion", UNKNOWN):
        F.add(line, rec, "IDIOM-FAMILY", "error", "idiom is for loops and recursion only", "schema.md 3")
    if "nest_depth" in rec and rec["nest_depth"] > 1 and fam not in ("loop", UNKNOWN):
        F.add(line, rec, "NEST-DEPTH", "error", "nest_depth > 1 outside a loop site", "schema.md 3")
    # sources
    srcs = rec.get("sources") or []
    if len(set(src_ids)) != len(src_ids):
        F.add(line, rec, "SOURCE-ID-DUP", "error", "duplicate source ids", "schema.md 3.2")
    if src_ids and all(isinstance(x, str) for x in src_ids) and \
            sorted(src_ids, key=lambda x: int(x[1:]) if x[1:].isdigit() else 0) != [f"s{i}" for i in range(len(src_ids))]:
        F.add(line, rec, "SOURCE-ID-SEQ", "warning", f"source ids {src_ids} are not s0..s{len(src_ids)-1}",
              "schema.md 3.2")
    best_mut = "none"
    mut_unknown = False
    for i, s in enumerate(srcs):
        st = s.get("structure") or {}
        if st.get("class") == "string" and "element_unit" not in st:
            F.add(line, rec, "STRING-ELEMENT-UNIT", "error" if not compact else "warning",
                  f"sources[{i}]: string source without element_unit", "schema.md 3.2 / 5.3")
        if st.get("class") == "tuple_heterogeneous":
            F.add(line, rec, "TUPLE-SITE", "error", f"sources[{i}]: tuple_heterogeneous is never a site",
                  "codebook R-EXCL-4")
        for vf in ("required", "required_min", "inner_required", "used"):
            vec = s.get(vf)
            if not isinstance(vec, dict):
                continue
            if vf != "used":
                for ax, bad in PROVIDED_ONLY.items():
                    if vec.get(ax) in bad:
                        F.add(line, rec, "PROVIDED-ONLY-VALUE", "error",
                              f"sources[{i}].{vf}.{ax}={vec.get(ax)} is a provided-only value", "schema.md 4.1")
        if isinstance(s.get("declared"), dict) and isinstance(s.get("provided"), dict) and s["declared"] != s["provided"]:
            F.add(line, rec, "DECLARED-PROVIDED", "error", f"sources[{i}]: provided must equal declared",
                  "schema.md 3.2 (`declared`) / R-CTX-GENERIC 2")
        pb = s.get("provided_basis") or {}
        if pb.get("stability") not in (None, "doc", UNKNOWN):
            F.add(line, rec, "STABILITY-BASIS", "warning", f"sources[{i}]: stability basis {pb.get('stability')}",
                  "schema.md 4.1 stability: always provided_basis doc")
        req = s.get("required")
        if isinstance(req, dict):
            m = req.get("mutation")
            if m == [UNKNOWN] or (isinstance(m, list) and UNKNOWN in m):
                mut_unknown = True
            elif isinstance(m, list):
                for f in m:
                    if f in MUT_SUMMARY_ORDER and MUT_SUMMARY_ORDER.index(f) > MUT_SUMMARY_ORDER.index(best_mut):
                        best_mut = f
            # mutation [unknown] must be alone
            if isinstance(m, list) and UNKNOWN in m and len(m) > 1:
                F.add(line, rec, "MUTATION-UNKNOWN-MIXED", "error", f"sources[{i}].required.mutation mixes unknown "
                      "with flags", "schema.md 4 (mutation: the array [\"unknown\"])")
        # derived: satisfaction per axis
        prov = s.get("provided")
        if isinstance(prov, dict) and isinstance(req, dict):
            for ax in AXES:
                r = satisfies(ax, prov.get(ax), req.get(ax))
                c = sat_counts.setdefault(ax, {"satisfied": 0, "not_satisfied": 0, "undecidable": 0})
                c["satisfied" if r is True else "not_satisfied" if r is False else "undecidable"] += 1
    # mutation summary (schema.md 3, `mutation`)
    rm = rec.get("mutation")
    if srcs and all(isinstance(s.get("required"), dict) for s in srcs) and rm is not None:
        if mut_unknown:
            # some source's mutation is unknown: the summary may be unknown or any value >= best known flag
            if rm in MUT_SUMMARY_ORDER and MUT_SUMMARY_ORDER.index(rm) < MUT_SUMMARY_ORDER.index(best_mut):
                F.add(line, rec, "MUTATION-SUMMARY", "error", f"mutation {rm} below a source's flag {best_mut}",
                      "schema.md 3")
        elif rm != best_mut:
            F.add(line, rec, "MUTATION-SUMMARY", "error",
                  f"mutation {rm} but strongest source required.mutation is {best_mut}", "schema.md 3")
    # context
    ctx = rec.get("context") or {}
    if ctx.get("macro") == "body" and "macro_name" not in ctx:
        F.add(line, rec, "MACRO-NAME", "warning", "macro body site without macro_name", "codebook R-CTX-MACRO")
    # anchor form (schema.md 2.1)
    a = rec.get("anchor") or {}
    _check_path(a.get("path"), line, rec, F)
    lang = rec.get("language")
    p = a.get("path") or ""
    if lang in LANG_EXT and "." in os.path.basename(p) and not p.lower().endswith(LANG_EXT[lang]):
        F.add(line, rec, "LANGUAGE-EXTENSION", "warning", f"language {lang} but path {p}", "schema.md 3 (`language`)")
    c = rec.get("commit")
    if isinstance(c, str) and not re.fullmatch(r"[0-9a-f]{40}", c):
        F.add(line, rec, "COMMIT-FORM", "warning", "commit is not 40 lowercase hex digits", "schema.md 3 (`commit`)")


def _check_path(p, line, rec, F):
    if not isinstance(p, str):
        return
    if p.startswith("/") or p.startswith("./") or "\\" in p or "/./" in p or p.split("/").count("..") or p == "":
        F.add(line, rec, "ANCHOR-PATH", "error", f"anchor path {p!r} must be repository-relative, '/'-separated, "
              "without './' or '..'", "schema.md 2.1")


def check_instantiation(rec, line, F, sites_by_anchor):
    level = (rec.get("analyzer") or {}).get("level")
    for k, v in (rec.get("resolution") or {}).items():
        if not _level_ok(level, v):
            F.add(line, rec, "RES-LEVEL-ABOVE-ANALYZER", "error",
                  f"resolution[{k}]={v} not permitted for analyzer level {level}", "schema.md 6")
    if level in ("L", "P0", "P1", "P2"):
        F.add(line, rec, "INSTANTIATION-LEVEL", "warning",
              f"instantiation record from level {level} (labellers and P0-P2 do not emit them)", "codebook R-CTX-GENERIC 4")
    sa = rec.get("site_anchor") or {}
    _check_path(sa.get("path"), line, rec, F)
    site = sites_by_anchor.get(anchor_key(sa))
    if site is None:
        F.add(line, rec, "INSTANTIATION-ORPHAN", "warning", "site_anchor names no site record in this file",
              "schema.md 2.2 R-ANCHOR-5")
    else:
        ids = {s.get("id") for s in site.get("sources") or []}
        for s in rec.get("sources") or []:
            if s.get("id") not in ids:
                F.add(line, rec, "INSTANTIATION-SOURCE-ID", "error", f"source id {s.get('id')} not in the site record",
                      "schema.md 3 (instantiation records)")


def validate_file(path, profile="full", schema_path=DEFAULT_SCHEMA, use_jsonschema=True):
    schema = load_schema(schema_path)
    if profile == "compact":
        schema = compact_schema(schema)
    checker_name, checker = make_schema_checker(schema, use_jsonschema)
    F = Findings()
    sat = {}
    recs = []
    n_lines = 0
    for n, r in read_jsonl(path):
        n_lines += 1
        if isinstance(r, Exception):
            F.add(n, None, "JSON", "error", f"not valid JSON: {r}")
            continue
        if not isinstance(r, dict):
            F.add(n, None, "JSON", "error", "line is not a JSON object")
            continue
        for p, msg in checker(r):
            F.add(n, r, "SCHEMA", "error", f"{p}: {msg}", "record.schema.json")
        recs.append((n, r))
    # anchors unique within the file (schema.md 2.3 rule 1)
    seen = {}
    sites_by_anchor = {}
    for n, r in recs:
        if r.get("record_type") == "site" and isinstance(r.get("anchor"), dict):
            k = (r.get("repo"), r.get("commit")) + anchor_key(r["anchor"])
            if k in seen:
                F.add(n, r, "ANCHOR-DUP", "error", f"anchor duplicates line {seen[k]}", "schema.md 2.3 rule 1")
            else:
                seen[k] = n
            sites_by_anchor[anchor_key(r["anchor"])] = r
    # ordinal used only when needed (R-ANCHOR-6): warn on ordinal > 0 without a sibling
    by_tok = {}
    for n, r in recs:
        if r.get("record_type") == "site" and isinstance(r.get("anchor"), dict):
            a = r["anchor"]
            by_tok.setdefault((r.get("repo"), r.get("commit"), a.get("path"), a.get("line"), a.get("col")),
                              []).append(a.get("ordinal", 0) or 0)
    for k, ords in by_tok.items():
        if sorted(ords) != list(range(len(ords))):
            F.add(None, None, "ANCHOR-ORDINAL", "warning", f"{k[0]} {k[2]}:{k[3]}:{k[4]} ordinals {sorted(ords)} "
                  "are not 0..n-1", "schema.md 2.1 / R-ANCHOR-6")
    for n, r in recs:
        rt = r.get("record_type")
        if rt == "site":
            check_site(r, n, F, sat, profile)
        elif rt == "instantiation":
            check_instantiation(r, n, F, sites_by_anchor)
    errs = sum(1 for x in F.items if x["severity"] == "error")
    warns = sum(1 for x in F.items if x["severity"] == "warning")
    by_code = {}
    for x in F.items:
        by_code.setdefault(f"{x['severity']}:{x['code']}", 0)
        by_code[f"{x['severity']}:{x['code']}"] += 1
    return {"file": path, "profile": profile, "schema_checker": checker_name, "lines": n_lines,
            "records": len(recs), "sites": sum(1 for _, r in recs if r.get("record_type") == "site"),
            "instantiations": sum(1 for _, r in recs if r.get("record_type") == "instantiation"),
            "errors": errs, "warnings": warns, "by_code": by_code, "satisfaction_per_axis": sat,
            "findings": F.items}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("records")
    ap.add_argument("--profile", choices=["full", "compact"], default="full",
                    help="compact: labeller format of pilot/labelling-guide.md (fewer required fields)")
    ap.add_argument("--report", help="write the JSON report here (default: stdout)")
    ap.add_argument("--schema", default=DEFAULT_SCHEMA)
    ap.add_argument("--strict", action="store_true", help="warnings count as errors for the exit status")
    ap.add_argument("--no-jsonschema", action="store_true", help="use the built-in subset validator")
    a = ap.parse_args(argv)
    try:
        rep = validate_file(a.records, a.profile, a.schema, not a.no_jsonschema)
    except OSError as e:
        print(f"cannot read: {e}", file=sys.stderr)
        return 2
    txt = json.dumps(rep, indent=1)
    if a.report:
        with open(a.report, "w", encoding="utf-8") as f:
            f.write(txt + "\n")
    else:
        print(txt)
    print(f"{rep['file']}: {rep['records']} records, {rep['errors']} errors, {rep['warnings']} warnings "
          f"(schema checker: {rep['schema_checker']})", file=sys.stderr)
    for k, v in sorted(rep["by_code"].items()):
        print(f"  {k}: {v}", file=sys.stderr)
    bad = rep["errors"] + (rep["warnings"] if a.strict else 0)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
