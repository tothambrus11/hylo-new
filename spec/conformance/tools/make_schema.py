"""Writes spec/record.schema.json (spec version 2). Run: python3 -I make_schema.py <out>"""
import json, sys
U = "unknown"
def enum(*v): return {"enum": list(v) + [U]}
LEVEL = {"enum": ["P0", "P1", "P2", "P3", "F", "L", U]}
cap = {
  "type": "object", "additionalProperties": False,
  "required": ["passes","direction","access","size","position","stability","mutation","element","order"],
  "properties": {
    "passes": enum("single","restartable","multi"),
    "direction": enum("forward","reverse_only","double_ended","reverse_step"),
    "access": enum("sequential","random","contiguous"),
    "size": enum("none","finite","exact","infinite"),
    "position": enum("none","equality","ordered"),
    "stability": enum("none","stable"),
    "mutation": {"type":"array","uniqueItems":True,"items":{"enum":["swap","assign","append","structural",U]}},
    "element": enum("transient","value","proxy","reference"),
    "order": enum("none","sequenced","sorted"),
  }}
basis = {"type":"object","additionalProperties":False,
  "properties":{k:{"enum":["type","doc","assumption",U]} for k in cap["properties"]}}
anchor = {"type":"object","additionalProperties":False,"required":["path","line","col"],
  "properties":{"path":{"type":"string"},"line":{"type":"integer","minimum":1},
  "col":{"type":"integer","minimum":1},"token":{"type":"string"},"ordinal":{"type":"integer","minimum":0}}}
OPS = ["for_each","fold","count","find","find_last","contains","any_all","min_max","compare","search_subseq","is_sorted","nth",
 "map","filter","filter_map","flat_map","flatten","scan","inspect","view",
 "zip","enumerate","take","take_while","drop","drop_while","drop_last","step","chunk","window","split","group","dedup","concat","cycle","product","intersperse",
 "sort","select","reverse","rotate","partition","shuffle","heap",
 "binary_search","merge","set_algebra",
 "fill","copy","replace","swap_elements","index_write",
 "collect",
 "index_read","front","back","slice","size","is_empty","raw_view",
 "append","insert","erase","retain","resize","trim", U]
CLASSES = ["contiguous_growable","fixed_array","slice_view","string","bit_array","linked_list","deque","hash_map","hash_set",
 "sorted_map","sorted_set","insertion_ordered_map","insertion_ordered_set","heap","integer_range","multidim_array",
 "generator","io","lazy_adaptor","tuple_heterogeneous","user_defined","raw_buffer","float_range","sparse_array", U]
structure = {"type":"object","required":["class"],"additionalProperties":False,
  "properties":{"class":{"enum":CLASSES},"over":{"$ref":"#/$defs/structure"},
  "element_unit":{"enum":["code_unit","byte","scalar","grapheme",U]},"std":{"type":"boolean"},
  "extent":{"type":"integer","minimum":0}}}
stage = {"type":"object","required":["op","form"],"additionalProperties":False,
  "properties":{"op":{"enum":OPS},"form":enum("lazy","eager","in_place","terminal"),
  "native":{"type":"string"},"inputs":{"type":"array","items":{"type":"string"}},
  "syntax":enum("call","method","operator","pipe","comprehension","broadcast","macro","subscript","loop"),
  "args":{"type":"object","properties":{"k":enum("literal","constant","variable","absent"),
     "stable":{"type":"boolean"},"key":{"type":"boolean"},"commutative":{"type":"boolean"},
     "dims":{"type":"boolean"},"hashed":{"type":"boolean"},"from_end":{"type":"boolean"},
     "lo":enum("literal","constant","variable","absent"),"hi":enum("literal","constant","variable","absent"),
     "ends":enum("both","start","end"),"unordered":{"type":"boolean"}},"additionalProperties":True},
  "evaluation":enum("recompute","memoize"),"anchor":{"$ref":"#/$defs/anchor"}}}
PATTERNS = ["inc_unit","inc_const","inc_var","inc_data","dec_unit","dec_const","dec_var","dec_data","converging",
 "two_cursor_forward","constant","halving","nested_storage_order","nested_cross_order","random","whole","none",U]
resolution = {"type":"object","additionalProperties":LEVEL}
source = {"type":"object","required":["id","role","structure","provided","required"],"additionalProperties":False,
  "properties":{"id":{"type":"string","pattern":"^s[0-9]+$"},"role":enum("input","inout","sink"),
  "expr":{"type":"string"},"native_type":{"type":"string"},"structure":{"$ref":"#/$defs/structure"},
  "provided":{"$ref":"#/$defs/cap"},"provided_basis":{"$ref":"#/$defs/basis"},
  "required":{"$ref":"#/$defs/cap"},"used":{"$ref":"#/$defs/cap"},"required_min":{"$ref":"#/$defs/cap"},
  "inner_required":{"$ref":"#/$defs/cap"},"declared":{"$ref":"#/$defs/cap"},"declared_native":{"type":"string"},
  "access_pattern":{"enum":PATTERNS},"provided_traits":{"$ref":"#/$defs/traits"},"resolution":{"$ref":"#/$defs/resolution"}}}
context = {"type":"object","required":["code_role","macro","vendored","generated"],"additionalProperties":False,
  "properties":{"generic":{"type":"object","additionalProperties":False,"properties":{
      "in_generic_definition":{"type":"boolean"},"type_params":{"type":"array","items":{"type":"string"}},"dynamic":{"type":"boolean"}}},
   "code_role":enum("src","test","bench","example","build","doc"),"macro":enum("none","argument","body"),
   "macro_name":{"type":"string"},"vendored":{"type":"boolean"},"generated":{"type":"boolean"},
   "header":{"type":"boolean"},"text_op":{"type":"boolean"},"conditional":{"type":"boolean"}}}
LANGS = ["cpp","rust","swift","julia","c","objc","objcpp","other"]
KINDS = ["call","pipeline","comprehension","broadcast","foreach_loop","index_loop","cursor_loop","recursion","access",U]
site = {"type":"object","additionalProperties":False,
  "required":["schema_version","record_type","anchor","repo","commit","language","analyzer","kind","kind_family","stages",
              "sources","consumption","early_exit","mutation","execution","escapes","context","resolution"],
  "properties":{
   "schema_version":{"enum":["0","1","2"]},"record_type":{"const":"site"},"anchor":{"$ref":"#/$defs/anchor"},
   "repo":{"type":"string"},"commit":{"type":"string"},"language":{"enum":LANGS},"language_basis":{"enum":["extension","header_rule"]},
   "analyzer":{"$ref":"#/$defs/analyzer"},"function":{"type":"string"},
   "kind":{"enum":KINDS},"kind_family":enum("library","loop","recursion","access"),
   "stages":{"type":"array","minItems":1,"items":{"$ref":"#/$defs/stage"}},
   "uses":{"type":"array","items":{"$ref":"#/$defs/stage"}},
   "sources":{"type":"array","minItems":1,"items":{"$ref":"#/$defs/source"}},
   "consumption":{"type":"object","required":["mode"],"additionalProperties":False,"properties":{
      "mode":enum("materialize","scalar","position","loop","side_effect","in_place","lazy_escape","multi_use","discarded","view"),
      "into":{"anyOf":[{"enum":CLASSES},{"type":"null"}]}}},
   "early_exit":enum("none","data","count","data_and_count"),
   "mutation":enum("none","swap","assign","append","structural"),
   "execution":enum("sequential","parallel","async"),
   "escapes":{"anyOf":[{"type":"boolean"},{"const":U}]},
   "escape_kinds":{"type":"array","items":{"enum":["returned","stored","passed_unknown","captured"]}},
   "idiom":{"anyOf":[{"enum":OPS},{"type":"null"}]},
   "nest_depth":{"type":"integer","minimum":1},
   "joint":{"type":"object","properties":{"finiteness":{"enum":["any"]}},"additionalProperties":False},
   "retraversal_group":{"type":["string","null"]},
   "context":{"$ref":"#/$defs/context"},"resolution":{"$ref":"#/$defs/resolution"},
   "rules":{"type":"array","items":{"type":"string"}},"notes":{"type":"string"},
   "confidence":{"enum":["high","medium","low"]},
   "low_confidence_fields":{"type":"array","items":{"type":"string"}},
   "site_status":{"enum":["site","not_site","undetermined"]},
   "status_basis":{"enum":["external_type","external_value","generic_unconstrained","tuple_homogeneity",
                           "external_macro","declaration_not_read"]},
   "status_checked":{"type":"array","uniqueItems":True,"items":{"enum":["declaration","repository","uses","tables"]}},
   "access_class":enum("const_index","computed_index","slice","size_query","raw_view","structural"),
   "retraversal_with":{"type":"array","items":{"$ref":"#/$defs/anchor"}},
   "rerun":{"type":"boolean"},"continues":{"$ref":"#/$defs/anchor"}}}
inst = {"type":"object","additionalProperties":False,
  "required":["schema_version","record_type","site_anchor","repo","commit","language","analyzer","type_args","sources","resolution"],
  "properties":{"schema_version":{"enum":["0","1","2"]},"record_type":{"const":"instantiation"},
   "site_anchor":{"$ref":"#/$defs/anchor"},"instantiated_at":{"$ref":"#/$defs/anchor"},
   "repo":{"type":"string"},"commit":{"type":"string"},"language":{"enum":LANGS},
   "analyzer":{"$ref":"#/$defs/analyzer"},"type_args":{"type":"array","items":{"type":"string"}},
   "sources":{"type":"array","items":{"type":"object","required":["id","structure","provided"],"additionalProperties":False,
      "properties":{"id":{"type":"string"},"native_type":{"type":"string"},"structure":{"$ref":"#/$defs/structure"},
      "provided":{"$ref":"#/$defs/cap"},"provided_basis":{"$ref":"#/$defs/basis"}}}},
   "resolution":{"$ref":"#/$defs/resolution"},"notes":{"type":"string"}}}
filerec = {"type":"object","additionalProperties":False,
  "required":["schema_version","record_type","repo","commit","analyzer","path","language","analysed"],
  "properties":{"schema_version":{"enum":["2"]},"record_type":{"const":"file"},"repo":{"type":"string"},
   "commit":{"type":"string"},"analyzer":{"$ref":"#/$defs/analyzer"},"path":{"type":"string"},
   "language":{"enum":LANGS},"language_basis":{"enum":["extension","header_rule"]},"analysed":{"type":"boolean"},
   "reason":{"enum":["outside_population","size_cap","time_limit","parse_failure","not_in_build","generated_excluded"]},
   "notes":{"type":"string"}}}
traits = {"type":"object","additionalProperties":False,"properties":{
  "costs":{"type":"array","items":{"enum":["linear_first","cached_first","linear_end","departure",U]}},
  "size_hint":{"type":"boolean"},"splittable":enum("none","unbalanced","balanced"),
  "segmented":{"type":"boolean"},"const_iterable":{"enum":[True,False,"n/a",U]},"distinct":{"type":"boolean"}}}
schema = {"$schema":"https://json-schema.org/draft/2020-12/schema",
  "$id":"https://example.invalid/research/spec/record.schema.json",
  "title":"Neutral traversal-site record, version 2 (see spec/schema.md and spec/CHANGELOG.md)",
  "oneOf":[{"$ref":"#/$defs/site"},{"$ref":"#/$defs/instantiation"},{"$ref":"#/$defs/file"}],
  "$defs":{"traits":traits,"cap":cap,"basis":basis,"anchor":anchor,"structure":structure,"stage":stage,"source":source,
    "context":context,"resolution":resolution,"site":site,"instantiation":inst,"file":filerec,
    "analyzer":{"type":"object","required":["name","version","level"],"additionalProperties":False,
      "properties":{"name":{"type":"string"},"version":{"type":"string"},"level":{"enum":["P0","P1","P2","P3","F","L"]}}}}}
json.dump(schema, open(sys.argv[1],"w"), indent=1)
