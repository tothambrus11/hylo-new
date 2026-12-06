#!/usr/bin/env python3
"""Validate a records.jsonl file against spec/record.schema.json and the cross-field
invariants of spec/schema.md (spec version 2; v0 and v1 records are accepted and get only the
checks of their version: CHANGELOG v2 section 7, V-1 to V-11).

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
from collections import defaultdict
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
TRAVERSAL_FAMILIES = ("library", "loop", "recursion")     # codebook 0.2 (D-020): the primary population
POPULATION_LANGS = ("cpp", "rust", "swift", "julia")      # codebook R-LANG-1
# Extensions per language (codebook R-LANG-1, v2). `.h` is decided per file by R-LANG-2 (cpp or c);
# it stays in the cpp tuple so that callers without the file text keep v1 behaviour.
LANG_EXT = {"cpp": (".cpp", ".cc", ".cxx", ".c++", ".cp", ".hpp", ".hh", ".hxx", ".h++", ".ipp", ".tpp", ".inl",
                    ".ixx", ".cppm", ".ino", ".h"),
            "rust": (".rs",), "swift": (".swift",), "julia": (".jl",)}
R_LANG_TABLE = {**{e: "cpp" for e in LANG_EXT["cpp"] if e != ".h"},
                ".c": "c", ".m": "objc", ".mm": "objcpp", ".cu": "other", ".cuh": "other",
                ".rs": "rust", ".swift": "swift", ".jl": "julia"}
_CPP_ONLY = re.compile(r"\b(?:namespace|template|class|typename|constexpr|nullptr)\b|\b(?:public|private|protected)\s*:"
                       r"(?!:)|::|#\s*include\s*<[A-Za-z_][A-Za-z0-9_]*>")
_C_COMMENT_STRING = re.compile(r"//[^\n]*|/\*.*?\*/|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'", re.S)


def header_is_cpp(text, repo_has_c_files):
    """codebook R-LANG-2: a `.h` file is cpp if it holds a C++-only token outside comments and
    string literals; otherwise cpp if the repository has no `.c` file; otherwise c."""
    if text is not None and _CPP_ONLY.search(_C_COMMENT_STRING.sub(" ", text)):
        return True
    return not repo_has_c_files


def lang_of_path(path, text=None, repo_has_c_files=None):
    """codebook R-LANG-1/2: (language, language_basis) of a file from its path (case-insensitive
    extension). For `.h` the file text and whether the repository has `.c` files decide; when
    they are not given the result is ("cpp", "header_rule") only if the text shows C++, else
    (None, "header_rule") meaning "cpp or c" (callers decide)."""
    p = (path or "").lower()
    base = p.rsplit("/", 1)[-1]
    if base.endswith(".swiftinterface"):
        return "other", "extension"
    ext = "." + base.rsplit(".", 1)[-1] if "." in base else ""
    if ext == ".h":
        if text is None and repo_has_c_files is None:
            return None, "header_rule"
        return ("cpp" if header_is_cpp(text, bool(repo_has_c_files)) else "c"), "header_rule"
    return R_LANG_TABLE.get(ext, "other"), "extension"


def allowed_langs(path):
    """Languages a record may carry for a file at this path (R-LANG-1; `.h`: cpp or c)."""
    lang, basis = lang_of_path(path)
    return {"cpp", "c"} if lang is None else {lang}


# Path rules of codebook R-CTX-VENDOR and R-CTX-GEN (v2), used for the in-scope rule of the region
# frame (main-study/region-frame.md 1.1) and by sample_sites.py.
VENDOR_SEGMENTS_V2 = {"vendor", "third_party", "third-party", "thirdparty", "external", "extern", "deps",
                      "node_modules", "pods", "carthage", "contrib", "3rdparty", "extlibs"}
VERSIONED_DIR = re.compile(r"^[A-Za-z][A-Za-z0-9_.+]*[-_]v?[0-9]+([._][0-9]+)+$")
GEN_DIRS_V2 = {"build", "target", ".build", "out"}
GEN_NAME = re.compile(r"(\.pb\.(cc|h)$|_pb2\.|\.g\.|_generated\.|\.generated\.swift$)", re.I)


def vendored_path(rel, lang=None):
    parts = rel.split("/")[:-1]
    low = [p.lower() for p in parts]
    if ".build/checkouts" in "/".join(low):
        return True
    for i, p in enumerate(low):
        if p == "deps" and lang == "julia" and rel.endswith("deps/build.jl"):
            continue
        if p in VENDOR_SEGMENTS_V2 or VERSIONED_DIR.match(parts[i]):
            return True
    return False


def generated_path(rel):
    parts = rel.split("/")
    if any(p in GEN_DIRS_V2 or p.startswith("cmake-build-") for p in parts[:-1]):
        return True
    return bool(GEN_NAME.search(parts[-1]))


def in_scope_path(rel, lang, text=None, repo_has_c_files=None):
    """In-scope file of the region frame by path (region-frame.md 1.1, v2 rules): its language by
    R-LANG is `lang`, it is not vendored and not generated by the path rules. A `.h` file without
    text and repository information counts as in scope for cpp (v1 behaviour)."""
    if vendored_path(rel, lang) or generated_path(rel):
        return False
    fl, _ = lang_of_path(rel, text, repo_has_c_files)
    if fl is None:
        return lang == "cpp"
    return fl == lang


VECTOR_FIELDS = ["provided", "required", "used", "required_min", "inner_required", "declared"]

# ---------------------------------------------------------------- v2 vocabulary
SITE_STATUSES = ("site", "not_site", "undetermined")
STATUS_CHECKLIST = ("declaration", "repository", "uses", "tables")      # codebook R-STATUS-3
# codebook R-ACCESS: op -> access class (index ops are decided by args.k)
ACCESS_TABLE = {"size": "size_query", "is_empty": "size_query", "raw_view": "raw_view",
                "append": "structural", "insert": "structural", "erase": "structural", "resize": "structural",
                "slice": "slice"}
INDEX_OPS = ("index_read", "index_write", "front", "back", "swap_elements", "nth")
ACCESS_OPS = set(ACCESS_TABLE) | set(INDEX_OPS)
INDEX_KIND_REQUIRED = ("index_read", "index_write", "swap_elements", "nth", "insert", "erase")   # V-5


def is_v2(rec):
    return isinstance(rec, dict) and rec.get("schema_version") == "2"


def site_status(rec):
    """schema.md 1: an absent site_status means `site` (v0 and v1 records)."""
    return rec.get("site_status") or "site"


def counted(rec):
    """A site record that counts as a candidate (`site` or `undetermined`; not `not_site`)."""
    return rec.get("record_type") == "site" and site_status(rec) != "not_site"


def expected_access_class(rec):
    """codebook R-ACCESS: the access class the table gives for a single-stage access site, or
    None when no row decides (op outside the table, missing or unknown index kind)."""
    st = rec.get("stages") or []
    if len(st) != 1:
        return None
    op = st[0].get("op")
    if op in ACCESS_TABLE:
        return ACCESS_TABLE[op]
    if op in ("front", "back"):
        return "const_index"
    if op in ("index_read", "index_write", "swap_elements", "nth"):
        k = (st[0].get("args") or {}).get("k")
        if k == "variable":
            return "computed_index"
        if k in ("literal", "constant") and op != "nth":
            return "const_index"
    return None


def confidence_of(rec):
    """Labeller confidence: the `confidence` field (v1+), else the v0 `conf=` header of notes."""
    c = rec.get("confidence")
    if c in ("high", "medium", "low"):
        return c
    m = re.match(r"\s*conf=(high|medium|low)", rec.get("notes") or "")
    return m.group(1) if m else None


def low_fields_of(rec):
    """Fields the labeller is unsure of: `low_confidence_fields` (v2), else the `low=` convention."""
    if isinstance(rec.get("low_confidence_fields"), list):
        return list(rec["low_confidence_fields"])
    m = re.search(r"low=([^;]+)", rec.get("notes") or "")
    return [x.strip() for x in m.group(1).split(",") if x.strip()] if m else []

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
                        branch = {"site": 0, "instantiation": 1, "file": 2}.get(rt)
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
              "context.code_role": [ctx.get("code_role")], "context.macro": [ctx.get("macro")],
              # v2 keys (schema.md 6)
              "site_status": [rec.get("site_status")], "access_class": [rec.get("access_class")],
              "retraversal": [rec.get("retraversal_group")] if rec.get("retraversal_group") else []}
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
    # V-3: loops and recursion keep their mode when they escape, multi_use keeps multi_use (R-SCOPE v2)
    if esc is True and mode not in ("lazy_escape", "position", "multi_use", UNKNOWN, None) and \
            fam not in ("loop", "recursion"):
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
    _check_language(lang, p, line, rec, F)
    if lang in ("c", "objc", "objcpp", "other"):
        F.add(line, rec, "LANGUAGE-SCOPE", "error", f"site record with language {lang} (outside the population)",
              "codebook R-LANG-3 (V-2)")
    c = rec.get("commit")
    if isinstance(c, str) and not re.fullmatch(r"[0-9a-f]{40}", c):
        F.add(line, rec, "COMMIT-FORM", "warning", "commit is not 40 lowercase hex digits", "schema.md 3 (`commit`)")
    check_site_v2(rec, line, F, profile)


def _check_language(lang, p, line, rec, F):
    """V-2: the file extension fits `language` by the R-LANG table (`.h`: cpp or c)."""
    if lang not in R_LANG_TABLE.values() and lang not in ("c",):
        return
    if "." not in os.path.basename(p):
        return
    if lang not in allowed_langs(p):
        F.add(line, rec, "LANGUAGE-EXTENSION", "warning", f"language {lang} but path {p}",
              "schema.md 3 (`language`), codebook R-LANG-1")


# Field ids accepted in low_confidence_fields besides paths that resolve in the record (V-10):
# the comparator's field ids.
LOW_CONF_IDS = {"anchor", "needed_class", "stages.ops", "stages.forms", "terminal_op", "sources.count",
                "required.all_axes", "required.core_axes", "site_status", "status_basis", "access_class",
                "retraversal_with", "retraversal_group", "consumption", "context", "stages", "sources"}


def _field_path_ok(rec, path):
    """V-10: does `path` name a field of the record schema (resolved through the record, with
    sources and stages as lists and capability vectors addressed with or without `sources.`)?"""
    if path in LOW_CONF_IDS:
        return True
    parts = [x for x in path.replace("[]", "").split(".") if x]
    if not parts:
        return False
    if parts[0] in VECTOR_FIELDS + ["structure", "role", "expr", "native_type", "access_pattern", "declared_native"]:
        parts = ["sources"] + parts
    if parts[0] == "args":
        parts = ["stages"] + parts

    def walk(objs, ps):
        if not ps:
            return True
        nxt = []
        for o in objs:
            if isinstance(o, list):
                for x in o:
                    if isinstance(x, dict) and ps[0] in x:
                        nxt.append(x[ps[0]])
            elif isinstance(o, dict) and ps[0] in o:
                nxt.append(o[ps[0]])
        if not nxt:
            # vector axes and schema-known keys need not be present to be nameable
            return len(ps) == 1 and ps[0] in AXES + ["class", "element_unit", "mode", "into", "in_generic_definition",
                                                     "code_role", "macro", "vendored", "generated", "k", "from_end",
                                                     "op", "form"]
        return walk(nxt, ps[1:])
    return walk([rec], parts)


def check_site_v2(rec, line, F, profile):
    """Checks added for spec version 2 (CHANGELOG v2 section 7, V-4 to V-10)."""
    v2 = is_v2(rec)
    fam = rec.get("kind_family")
    level = (rec.get("analyzer") or {}).get("level")
    st = rec.get("stages") or []
    status = site_status(rec)
    # V-7 site status
    basis = rec.get("status_basis")
    if (basis is not None) != (status == "undetermined"):
        F.add(line, rec, "STATUS", "error", f"status_basis {'present' if basis else 'missing'} with site_status {status}",
              "codebook R-STATUS-3 (V-7)")
    if status == "undetermined" and level == "L":
        missing = [s for s in STATUS_CHECKLIST if s not in (rec.get("status_checked") or [])]
        if missing:
            F.add(line, rec, "STATUS", "error", f"labeller answers undetermined without checklist steps {missing}",
                  "codebook R-STATUS-3 (V-7)")
        if basis == "declaration_not_read":
            F.add(line, rec, "STATUS", "error", "declaration_not_read is never a labeller's basis",
                  "codebook R-STATUS-3, 6.2 (V-7)")
    if basis == "declaration_not_read" and level in ("P3", "F"):
        F.add(line, rec, "STATUS", "error", f"declaration_not_read at level {level}", "codebook 6.2 (V-7)")
    # V-4 access class, V-5 index kind, V-6 early exit and raw views
    if v2:
        ac = rec.get("access_class")
        if fam == "access":
            if ac is None:
                F.add(line, rec, "ACCESS-CLASS", "error", "access site without access_class", "codebook R-ACCESS (V-4)")
            else:
                exp = expected_access_class(rec)
                ops = [x.get("op") for x in st]
                if len(st) != 1 or (ops[0] not in ACCESS_OPS and ops[0] != UNKNOWN):
                    F.add(line, rec, "ACCESS-CLASS", "error", f"access site with stages {ops}: kind_family access needs "
                          "exactly one stage whose op is in the R-ACCESS table", "codebook R-ACCESS (V-4)")
                elif exp is not None and ac != exp:
                    F.add(line, rec, "ACCESS-CLASS", "error", f"access_class {ac}, R-ACCESS gives {exp}",
                          "codebook R-ACCESS (V-4)")
                elif exp is None and ac == UNKNOWN and ops[0] in ACCESS_TABLE:
                    F.add(line, rec, "ACCESS-CLASS", "error", f"access_class unknown although op {ops[0]} decides it",
                          "codebook R-ACCESS (V-4)")
            for j, x in enumerate(st):
                if x.get("op") in INDEX_KIND_REQUIRED and "k" not in (x.get("args") or {}):
                    F.add(line, rec, "INDEX-KIND", "error", f"stage {j} ({x.get('op')}) of an access site without args.k",
                          "codebook R-ACCESS index kinds (V-5)")
        elif ac is not None and fam not in (UNKNOWN, None):
            F.add(line, rec, "ACCESS-CLASS", "error", f"access_class on a {fam} site", "schema.md 3 (V-4)")
        if st and st[-1].get("op") == "raw_view" and (rec.get("consumption") or {}).get("mode") not in ("position", UNKNOWN):
            F.add(line, rec, "RAW-VIEW-MODE", "error", "raw_view site whose consumption is not position",
                  "codebook R-OP raw_view v2 (V-6)")
    if fam == "access" and rec.get("early_exit") not in ("none", None):
        F.add(line, rec, "ACCESS-EARLY-EXIT", "error" if v2 else "warning",
              f"access site with early_exit {rec.get('early_exit')}", "codebook R-EXIT v2 (V-6)")
    # V-9 compact profile, v2 labeller records: function and sources[].expr
    if profile == "compact" and v2 and status != "not_site":
        if not rec.get("function"):
            F.add(line, rec, "COMPACT-V2-FIELD", "error", "v2 label without `function`", "labelling guide v2 4 (V-9)")
        for i, s in enumerate(rec.get("sources") or []):
            if not s.get("expr"):
                F.add(line, rec, "COMPACT-V2-FIELD", "error", f"sources[{i}] without `expr`", "labelling guide v2 4 (V-9)")
    # V-10 low_confidence_fields name fields of the record
    for f in rec.get("low_confidence_fields") or []:
        if not isinstance(f, str) or not _field_path_ok(rec, f):
            F.add(line, rec, "LOW-CONF-FIELDS", "warning", f"low_confidence_fields entry {f!r} names no field of the record",
                  "schema.md 3 (V-10)")
    # confidence (schema v1 field; v2 drops the conf=/low= headers in notes)
    if level == "L":
        hdr = re.match(r"\s*conf=(high|medium|low)", rec.get("notes") or "")
        if v2 and status != "not_site" and rec.get("confidence") is None:
            F.add(line, rec, "CONFIDENCE", "warning", "v2 label without the confidence field", "labelling guide v2 6")
        if hdr and rec.get("confidence") not in (None, hdr.group(1)):
            F.add(line, rec, "CONFIDENCE", "warning", f"confidence {rec.get('confidence')} but notes header conf={hdr.group(1)}",
                  "schema.md 3 (`confidence`)")
        if v2 and re.search(r"(^|;)\s*low=", rec.get("notes") or "") and "low_confidence_fields" not in rec:
            F.add(line, rec, "CONFIDENCE", "warning", "low= in notes but no low_confidence_fields", "schema.md 3 (V-10)")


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


ABSENT_KEY = "(absent)"


def check_file(rec, line, F, files_seen):
    """V-1: file records (schema.md 3.5): path form, language by R-LANG, reason iff not analysed,
    files outside the population are never analysed, one record per file and analyzer."""
    p = rec.get("path")
    _check_path(p, line, rec, F)
    lang = rec.get("language")
    if isinstance(p, str) and lang is not None and lang not in allowed_langs(p):
        F.add(line, rec, "LANGUAGE-EXTENSION", "warning", f"file record: language {lang} but path {p}",
              "codebook R-LANG-1 (V-1)")
    if rec.get("analysed") is True and lang in ("c", "objc", "objcpp", "other"):
        F.add(line, rec, "LANGUAGE-SCOPE", "error", f"file of language {lang} analysed (outside the population)",
              "codebook R-LANG-1 (V-1)")
    if (rec.get("analysed") is False) != ("reason" in rec):
        F.add(line, rec, "FILE-REASON", "warning", "reason must be given exactly when analysed is false",
              "schema.md 3.5")
    k = (rec.get("repo"), rec.get("commit"), (rec.get("analyzer") or {}).get("name"), p)
    if k in files_seen:
        F.add(line, rec, "FILE-DUP", "warning", f"second file record for {p} (first on line {files_seen[k]})",
              "schema.md 3.5")
    else:
        files_seen[k] = line


def _norm_expr(e):
    return re.sub(r"\s+", "", e or "")


def _akey(a):
    return (a.get("path"), a.get("line"), a.get("col"), a.get("ordinal", 0) or 0) if isinstance(a, dict) else None


def check_retraversal(recs, F):
    """V-8 RETRAV-* (compact profile, level L, v2 records; codebook R-PASS-2 P3)."""
    trav = [(n, r) for n, r in recs if is_v2(r) and (r.get("analyzer") or {}).get("level") == "L"
            and counted(r) and r.get("kind_family") in TRAVERSAL_FAMILIES]
    if not trav:
        return
    in_file = {(r.get("repo"), r.get("commit")) + _akey(r.get("anchor")): (n, r) for n, r in trav}
    groups = defaultdict(list)
    for n, r in trav:
        if r.get("retraversal_group"):
            groups[(r.get("repo"), r.get("commit"), r.get("retraversal_group"))].append((n, r))
    for n, r in trav:
        if "retraversal_with" not in r:
            F.add(n, r, "RETRAV-TRACE", "error", "traversal site without retraversal_with", "codebook R-PASS-2 P3 (V-8)")
    # RETRAV-SINGLE and RETRAV-SYMMETRY
    for (repo, commit, g), mem in groups.items():
        if len(mem) == 1:
            n, r = mem[0]
            outside = [a for a in r.get("retraversal_with") or []
                       if (repo, commit) + (_akey(a) or ()) not in in_file]
            if not outside:
                F.add(n, r, "RETRAV-SINGLE", "error", f"group {g} has one member in the file and names no anchor outside it",
                      "codebook R-PASS-2 P3 (V-8)")
    for n, r in trav:
        for a in r.get("retraversal_with") or []:
            hit = in_file.get((r.get("repo"), r.get("commit")) + (_akey(a) or ()))
            if hit and (not r.get("retraversal_group") or hit[1].get("retraversal_group") != r.get("retraversal_group")):
                F.add(n, r, "RETRAV-SYMMETRY", "warning", f"retraversal_with names line {a.get('line')} col {a.get('col')}, "
                      "which is not in the same group", "codebook R-PASS-2 P3 (V-8)")
    # RETRAV-MISSED: same repo, commit, path, function and a shared input/inout expr, no shared group
    def exprs(r):
        return {_norm_expr(s.get("expr")) for s in r.get("sources") or []
                if s.get("role") in ("input", "inout") and s.get("expr")}
    bykey = defaultdict(list)
    for n, r in trav:
        bykey[(r.get("repo"), r.get("commit"), (r.get("anchor") or {}).get("path"), r.get("function"))].append((n, r))
    for key, lst in bykey.items():
        if key[3] is None:
            continue
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                (n1, r1), (n2, r2) = lst[i], lst[j]
                common = exprs(r1) & exprs(r2)
                if not common:
                    continue
                if r1.get("retraversal_group") and r1.get("retraversal_group") == r2.get("retraversal_group"):
                    continue
                if _akey(r1.get("continues")) == _akey(r2.get("anchor")) or _akey(r2.get("continues")) == _akey(r1.get("anchor")):
                    continue
                F.add(n2, r2, "RETRAV-MISSED", "warning", f"shares source {sorted(common)[0]!r} with line {n1} of the file "
                      "without a shared retraversal_group or a continues link", "codebook R-PASS-2 P2 (V-8)")
    # RETRAV-PASSES: a grouped input/inout source with required.passes single
    for (repo, commit, g), mem in groups.items():
        for n, r in mem:
            others = set()
            for m, o in mem:
                if o is not r:
                    others |= exprs(o)
            srcs = [s for s in r.get("sources") or [] if s.get("role") in ("input", "inout")]
            grouped = [s for s in srcs if s.get("expr") and _norm_expr(s["expr"]) in others]
            if not grouped and len(srcs) == 1:
                grouped = srcs
            for s in grouped:
                if (s.get("required") or {}).get("passes") == "single":
                    F.add(n, r, "RETRAV-PASSES", "error", f"grouped source {s.get('id')} ({s.get('expr')}) with passes single",
                          "codebook R-PASS-2 P3 (V-8)")
            if not grouped and srcs and all((s.get("required") or {}).get("passes") == "single" for s in srcs):
                F.add(n, r, "RETRAV-PASSES", "error", f"site in group {g} whose input sources all have passes single",
                      "codebook R-PASS-2 P3 (V-8)")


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
    # anchors unique within the file (schema.md 2.3 rule 1); v2: `not_site` records are exempt,
    # but must not share an anchor with a `site` or `undetermined` record (V-7)
    seen = {}
    sites_by_anchor = {}
    not_site_at = defaultdict(list)
    for n, r in recs:
        if r.get("record_type") == "site" and isinstance(r.get("anchor"), dict):
            k = (r.get("repo"), r.get("commit")) + anchor_key(r["anchor"])
            if not counted(r):
                not_site_at[k].append(n)
                continue
            if k in seen:
                F.add(n, r, "ANCHOR-DUP", "error", f"anchor duplicates line {seen[k]}", "schema.md 2.3 rule 1")
            else:
                seen[k] = n
            sites_by_anchor[anchor_key(r["anchor"])] = r
    for k, ns in not_site_at.items():
        if k in seen:
            for n in ns:
                F.add(n, None, "STATUS", "error", f"not_site record shares its anchor with the counted record on line "
                      f"{seen[k]}", "schema.md 2.3 item 9 (V-7)")
    # ordinal used only when needed (R-ANCHOR-6): warn on ordinal > 0 without a sibling
    by_tok = {}
    for n, r in recs:
        if counted(r) and isinstance(r.get("anchor"), dict):
            a = r["anchor"]
            by_tok.setdefault((r.get("repo"), r.get("commit"), a.get("path"), a.get("line"), a.get("col")),
                              []).append(a.get("ordinal", 0) or 0)
    for k, ords in by_tok.items():
        if sorted(ords) != list(range(len(ords))):
            F.add(None, None, "ANCHOR-ORDINAL", "warning", f"{k[0]} {k[2]}:{k[3]}:{k[4]} ordinals {sorted(ords)} "
                  "are not 0..n-1", "schema.md 2.1 / R-ANCHOR-6")
    files_seen = {}
    for n, r in recs:
        rt = r.get("record_type")
        if rt == "site":
            check_site(r, n, F, sat, profile)
        elif rt == "instantiation":
            check_instantiation(r, n, F, sites_by_anchor)
        elif rt == "file":
            check_file(r, n, F, files_seen)
    if profile == "compact":
        check_retraversal([(n, r) for n, r in recs if r.get("record_type") == "site"], F)
    status_counts, access_counts = defaultdict(int), defaultdict(int)
    for _, r in recs:
        if r.get("record_type") == "site":
            status_counts[site_status(r)] += 1
            if r.get("kind_family") == "access":
                access_counts[str(r.get("access_class", ABSENT_KEY))] += 1
    errs = sum(1 for x in F.items if x["severity"] == "error")
    warns = sum(1 for x in F.items if x["severity"] == "warning")
    by_code = {}
    for x in F.items:
        by_code.setdefault(f"{x['severity']}:{x['code']}", 0)
        by_code[f"{x['severity']}:{x['code']}"] += 1
    return {"file": path, "profile": profile, "schema_checker": checker_name, "lines": n_lines,
            "records": len(recs), "sites": sum(1 for _, r in recs if r.get("record_type") == "site"),
            "instantiations": sum(1 for _, r in recs if r.get("record_type") == "instantiation"),
            "files": sum(1 for _, r in recs if r.get("record_type") == "file"),
            "by_site_status": dict(status_counts), "by_access_class": dict(access_counts),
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
