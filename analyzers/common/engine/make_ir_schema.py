"""Generate ../ir.schema.json (the machine form of ../ir.md).

Run: python3 -m engine.make_ir_schema   (from analyzers/common)
The schema is the contract for front ends; change it only by adding optional fields and
record each change in the changelog of ir.md.
"""
import json
import os

LVL = {"enum": ["P0", "P1", "P2", "P3", "F"]}
EXT = {"^x_": {}}


def obj(props, required=(), extra=False):
    o = {"type": "object", "properties": dict(props), "patternProperties": EXT}
    o["properties"].setdefault("lvl", {"$ref": "#/$defs/lvl"})
    if required:
        o["required"] = list(required)
    if not extra:
        o["additionalProperties"] = False
    return o


def arr(item):
    return {"type": "array", "items": item}


S = {"type": "string"}
BOX = lambda t: {"anyOf": [t, {"type": "object", "required": ["value"], "properties": {"value": t, "lvl": LVL},  # noqa: E731
                                 "additionalProperties": False}]}
B = {"type": "boolean"}
I = {"type": "integer"}
REF = lambda n: {"$ref": f"#/$defs/{n}"}  # noqa: E731
IDS = arr(S)
REASON = {"enum": ["outside_population", "size_cap", "time_limit", "parse_failure", "not_in_build", "generated_excluded"]}
ORIGIN = {"enum": ["std", "repo", "dependency", "third_party", "unknown"]}

defs = {
    "lvl": LVL,
    "pos": {"type": "object", "required": ["line"], "additionalProperties": False,
            "properties": {"path": S, "line": {"type": "integer", "minimum": 1}, "col": {"type": "integer", "minimum": 1}}},
    "anchor": {"type": "object", "required": ["path", "line", "col"], "additionalProperties": False,
               "properties": {"path": S, "line": {"type": "integer", "minimum": 1},
                              "col": {"type": "integer", "minimum": 1}, "token": S,
                              "ordinal": {"type": "integer", "minimum": 0}}},
    "type": obj({"spelled": S, "canonical": S, "element": S, "generic_param": {"type": ["string", "null"]},
                 "via": {"enum": ["declaration", "literal", "constructor", "library_return", "inference",
                                  "compiler", "trace"]},
                 "method_table": {"type": "object"},
                 "origin": {"enum": ["std", "builtin", "repo", "third_party", "unknown"]}, "module": S,
                 "decl_at": REF("pos"), "defines": arr({"enum": ["iteration_protocol", "int_subscript"]}),
                 "tuple": obj({"elements": IDS, "vararg": B}), "element_is_reference": B,
                 "extent": {"type": "integer", "minimum": 0}}),
    "index": {"type": "object", "additionalProperties": False, "patternProperties": EXT,
              "properties": {"terms": arr(obj({"ivar": S, "coef": {"type": ["integer", "string"]}}, ["ivar"])),
                             "const": I, "base": {"enum": ["start", "end"]},
                             "midpoint": IDS, "indirect": B, "var": B, "unknown": B, "lvl": LVL,
                             "k": {"enum": ["literal", "constant", "variable"]}, "constant": B, "names": IDS,
                             "key": {"enum": ["string", "symbol", "char", "other"]}, "value": S}},
    "binding_use": obj({"kind": {"enum": ["source_of", "position_arg", "returned", "stored", "passed",
                                          "absence_test", "deref_after_end_test", "number", "compared_order",
                                          "loop_bound", "index_expr", "ivar_init", "operand", "guard",
                                          "last_element_test"]},
                        "site": S, "callee": REF("callee")}, ["kind"]),
    "callee": obj({"name": S, "origin": {"enum": ["std", "repo", "dependency", "third_party", "unknown"]},
                   "known_library": B}),
    "binding": obj({"name": S, "id": S, "decl": {"enum": ["param", "local", "field", "global", "static",
                                                         "closure_param", "loop_var"]},
                    "reassigned": B, "declared_in": {"enum": ["same_file", "other_file", "not_found"]},
                    "decl_at": REF("pos"),
                    "init": obj({"kind": {"enum": ["copy", "clone", "to_vec", "collect", "convert", "sized",
                                                   "literal", "site_result", "call", "other"]},
                                 "of": S, "site": S, "first_use_is_this_site": B,
                                 "length": obj({"tokens": S, "dims": IDS, "declared": B,
                                                "invalidated_before": IDS})}, ["kind"]),
                    "uses": arr(REF("binding_use"))}),
    "value": obj({"vid": S, "expr": S, "binding": REF("binding"), "types": arr(REF("type")),
                  "derived": obj({"from": S, "how": {"enum": ["index", "field", "deref", "slice"]},
                                  "index": REF("index")}, ["from", "how"]),
                  "element_of": obj({"site": S, "stage": I}, ["site"]),
                  "literal_list": IDS, "is_scalar": B,
                  "from_call": obj({"name": S, "qualified": S, "origin": ORIGIN, "module": S}),
                  "sequence_uses": arr(obj({"kind": {"enum": ["foreach", "seq_call", "int_subscript"]},
                                            "anchor": REF("anchor"), "name": S}, ["kind"])),
                  "searched": arr({"enum": ["declaration", "repository", "uses"]})}, ["vid"]),
    "closure": obj({"params": I,
                    "shape": obj({"kind": {"enum": ["binop", "identity", "projection", "key_compare", "predicate",
                                                    "has_value", "deref", "other"]}, "op": S}, ["kind"]),
                    "body_sites": IDS, "captures_mutable": B,
                    "passes_param_to": arr(obj({"name": S, "origin": {"enum": ["std", "repo", "dependency", "unknown"]},
                                                "known_library": B}, ["name"]))}),
    "bound_spec": obj({"base": {"enum": ["start", "end", "var", "absent"]}, "offset": I,
                       "k": {"enum": ["literal", "constant", "variable"]}}),
    "arg": obj({"kind": {"enum": ["value", "stage", "iter", "range", "position", "index", "closure", "function",
                                  "projection", "exec_policy", "inserter", "literal", "variable", "keyword",
                                  "default", "splat", "other"]},
                "literal_kind": {"enum": ["char", "string", "regex", "integer", "float", "bool", "symbol", "other"]},
                "charset": B, "operand_role": {"enum": ["pattern", "constant"]},
                "implicit_conversion": obj({"to": S, "param_type": S, "anchor": REF("anchor")}),
                "value": S, "stage": S, "pos": {"enum": ["begin", "end", "rbegin", "rend", "data"]},
                "offset": obj({"sign": {"enum": ["+", "-"]}, "k": {"enum": ["literal", "constant", "variable"]},
                               "value": I}),
                "lo": REF("bound_spec"), "hi": REF("bound_spec"), "step": REF("bound_spec"),
                "site": S, "index": REF("index"), "closure": REF("closure"), "name": S, "curried": B,
                "literal": S, "constant": B, "keyword": S, "arg": REF("arg"), "label": S, "text": S}, ["kind"]),
    "stage": obj({"name": S, "spelled": S, "qualifier": S,
                  "syntax": {"enum": ["call", "method", "pipe", "operator", "subscript", "macro", "constructor",
                                      "property", "comprehension_clause", "pattern"]},
                  "anchor": REF("anchor"), "receiver": {"type": ["string", "null"]}, "args": arr(REF("arg")),
                  "arity": I, "trailing_closure": B,
                  "decl": obj({"qualified": S, "origin": ORIGIN, "trait": S, "path": S, "line": I, "module": S,
                               "kind": {"enum": ["function", "method", "constructor", "subscript", "operator", "macro"]},
                               "owner": S, "mutating": B}),
                  "implicit": B, "through": {"enum": ["field", "method"]}, "mutating": B,
                  "result_type": REF("type"), "receiver_is_iterator": BOX(B),
                  "mode": {"enum": ["read", "write", "readwrite"]}, "optional_chain": B, "implicit_self": B,
                  "comprehension_of": S}, ["name"]),
    "chain": obj({"stages": arr(REF("stage"))}, ["stages"]),
    "ivar_pos": obj({"kind": {"enum": ["start", "end", "ivar", "const", "var", "param", "sentinel", "none"]},
                     "of": S, "ivar": S, "offset": I, "value": {}, "name": S, "inclusive": B, "via_local": S, "from_size_of": S,
                     "tokens": S},
                    ["kind"]),
    "ivar": obj({"name": S, "kind": {"enum": ["integer", "iterator", "pointer", "state", "other"]}, "of": S,
                 "range": S, "init": REF("ivar_pos"), "bound": REF("ivar_pos"),
                 "updates": arr(obj({"delta": {"type": ["integer", "string"]}, "conditional": B, "from_call": I},
                                    ["delta"])),
                 "derived": obj({"kind": {"enum": ["midpoint"]}, "of": IDS}, ["kind"]), "secondary": B,
                 "continues": obj({"site": S, "copied": B, "compared_other": B, "revisited": B}, ["site"])},
                ["name", "kind"]),
    "access": obj({"value": S, "index": REF("index"), "mode": {"enum": ["read", "write", "readwrite"]},
                   "syntax": {"enum": ["subscript", "deref", "arrow", "call", "element"]},
                   "anchor": REF("anchor"), "element_ref": BOX({"enum": ["none", "kept"]}),
                   "subscripts": arr(REF("index")), "through": {"enum": ["field", "method"]}}, ["value", "mode"]),
    "call": obj({"value": S, "name": S, "spelled": S, "position": {"anyOf": [REF("index"), {"type": "null"}]},
                 "args_from_elements": B, "result_to_ivar": {"type": ["string", "null"]}, "anchor": REF("anchor"),
                 "element_ref": BOX({"enum": ["none", "kept"]}), "args": arr(REF("arg")), "conditional": B,
                 "syntax": {"enum": ["method", "call"]}, "mutating": B}, ["value", "name"]),
    "exit": obj({"kind": {"enum": ["break", "return", "throw", "try", "goto", "condition", "assert", "panic",
                                   "abort"]},
                 "depends": arr({"enum": ["element", "ivar", "other"]}),
                 "returns": {"enum": ["element", "position", "const", "other", "none"]}, "conditional": B},
                ["kind"]),
    "effect": obj({"kind": {"enum": ["update", "assign", "call", "element_ref_escapes", "other"]}, "var": S,
                   "var_type": BOX(S), "op": S, "rhs": {"enum": ["element", "elements", "index", "const", "position", "other"]},
                   "conditional": B, "callee": S, "origin": S, "args_from_elements": B,
                   "how": {"enum": ["collected", "stored", "returned", "compared"]}, "text": S}, ["kind"]),
    "loop": obj({"syntax": {"enum": ["range_for", "for_in", "c_for", "while", "do_while", "loop", "while_let",
                                     "for_await", "for_multi"]},
                 "anchor": REF("anchor"), "header": REF("chain"), "iterates": S,
                 "element": obj({"names": IDS, "binding": {"enum": ["value", "ref", "mut_ref", "destructure"]},
                                 "destructured": arr(obj({"names": IDS, "from": S, "how": S}, ["names"]))}),
                 "locals": arr(obj({"name": S, "assigned_once": B, "before_loop": B, "index": REF("index"),
                                    "reads": IDS, "expr": S}, ["name"])),
                 "condition_tests_empty": S, "drains": obj({"value": S, "call": S}), "reslices": S,
                 "induction": arr(REF("ivar")),
                 "condition_reads": arr({"enum": ["element", "traversal", "other"]}),
                 "accesses": arr(REF("access")), "calls": arr(REF("call")), "exits": arr(REF("exit")),
                 "effects": arr(REF("effect")), "loops": arr(REF("loop")), "body_sites": IDS, "header_filter": B},
                ["syntax"]),
    "comprehension": obj({"bracket": S,
                          "generators": arr(obj({"vars": IDS, "iterates": S, "header": REF("chain")})),
                          "filters": I, "element_shape": REF("closure"), "into": REF("type"), "driver_call": S}),
    "broadcast": obj({"operands": IDS, "target": S, "in_place": B, "dotted": IDS, "macro": B}),
    "recursion": obj({"param": S,
                      "calls": arr(obj({"anchor": REF("anchor"),
                                        "derivation": obj({"kind": {"enum": ["drop_front", "drop_back",
                                                                             "split_first", "split_second",
                                                                             "other"]},
                                                           "k": I, "at": {"enum": ["midpoint", "var"]}}, ["kind"]),
                                        "copies": B})),
                      "base_case": {"enum": ["empty", "size_le_1", "other"]}, "combine": REF("closure"),
                      "params": IDS, "exits": arr(REF("exit"))}),
    "result": obj({"use": {"enum": ["discarded", "returned", "stored", "bound", "passed", "absence_test",
                                    "deref_after_end_test", "compared_order", "condition", "operand", "iterated",
                                    "loop_bound", "ivar_init", "index_expr", "arg_with_raw_view",
                                    "collected_into", "assignment_target", "guard", "last_element_test",
                                    "branch_of_conditional", "unknown"]},
                   "callee": REF("callee"), "binding": REF("binding"), "compared_with": S, "site": S,
                   "into": REF("type"), "element_refs": B, "in_loop_header": S, "from_closure": B, "compound_op": S,
                   "zero_test": B}),
    "function": obj({"id": S, "name": S, "qualified": S,
                     "kind": {"enum": ["function", "method", "lambda", "macro", "toplevel", "closure", "accessor",
                                       "short_form"]}, "macro_name": S,
                     "generic_params": arr(obj({"name": S, "constraint": S,
                                                "kind": {"enum": ["type", "auto", "impl_trait", "some", "any",
                                                                  "dyn", "untyped", "abstract"]}},
                                               ["name"]))}),
    "context": obj({"enclosing_attrs": IDS,
                    "macro": obj({"role": {"enum": ["none", "argument", "body"]}, "name": S,
                                  "defined_in_repo": B, "expansion_time": B}),
                    "in_doc_comment": B, "conditional": B, "compiled": B}),
    "valuebox": obj({"value": {}}),
}

site = obj({"fact": {"const": "site"}, "id": S, "anchor": REF("anchor"),
            "construct": {"enum": ["chain", "loop", "comprehension", "broadcast", "recursion"]},
            "function": REF("function"), "context": REF("context"), "values": arr(REF("value")),
            "chain": REF("chain"), "loop": REF("loop"), "comprehension": REF("comprehension"),
            "broadcast": REF("broadcast"), "recursion": REF("recursion"), "result": REF("result"),
            "instantiations": arr(obj({"type_args": IDS, "at": REF("anchor"), "values": arr(REF("value"))}))},
           ["fact", "id", "lvl", "anchor", "construct"])
filef = obj({"fact": {"const": "file"}, "path": S,
             "language": {"enum": ["cpp", "rust", "swift", "julia", "c", "objc", "objcpp", "other"]},
             "head_comments": IDS, "is_submodule": B, "included_by": IDS, "sibling_templates": IDS,
             "identical_upstream": REF("valuebox"), "build_role": REF("valuebox"), "imports": REF("valuebox"),
             "cpp_only_token": obj({"value": B, "token": S}, ["value"]), "analysed": B,
             "reason": REASON, "not_analysed_reason": REASON,
             "code_lines": arr({"type": "integer", "minimum": 1}),
             "code_lines_rle": arr({"type": "array", "items": I, "minItems": 2, "maxItems": 2}),
             "line_count": I, "size_bytes": I},
            ["fact", "path", "lvl"])
run = obj({"fact": {"const": "run"}, "ir_version": S,
           "front_end": {"type": "object", "properties": {"name": S, "version": S}},
           "language": S, "level": LVL, "repo_has_c_files": B}, ["fact"])
funcf = obj({"fact": {"const": "function"}, "id": S, "path": S,
             "kind": {"enum": ["function", "method", "closure", "accessor", "macro", "short_form"]},
             "name": S, "qualified": S, "start": REF("pos"), "end": REF("pos"),
             "parent": {"type": ["string", "null"]}, "parent_type": S, "outermost": B,
             "generic_params": arr(obj({"name": S, "constraint": S, "kind": S}, ["name"]))},
            ["fact", "id", "path", "kind", "start", "end", "outermost", "lvl"])

schema = {"$schema": "https://json-schema.org/draft/2020-12/schema",
          "$id": "https://example.invalid/research/analyzers/common/ir.schema.json",
          "title": "Site facts, IR 2 (see analyzers/common/ir.md; IR 1 files are valid); one object per line",
          "oneOf": [run, filef, funcf, site], "$defs": defs}

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ir.schema.json")
    with open(out, "w") as f:
        json.dump(schema, f, indent=1)
        f.write("\n")
    print("wrote", out)
