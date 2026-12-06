"""Semantic oracle on libclang (Python bindings) for the P3 and F front ends.

The structure of every fact comes from the tree-sitter pass (`syntax.py`); this module answers
location-keyed questions with the compiler's view of each translation unit:

* `decl_at(path, line, col)`: the declaration a name token refers to (qualified name, origin),
* `decl_type(path, line, col)`: the type of the variable/parameter/field declared at a name token,
* `expr_type(path, l1, c1, l2, c2)`: the type of the expression with exactly that extent,
* `macro_at(path, line, col)`: the function-like macro invocation whose argument contains a position,
* `instantiations(path, line, col)`: concrete template arguments seen for the template whose name
  is declared at that position (F only),
* `loop_convert(path, line, col)`: clang-tidy modernize-loop-convert verdict for a `for` keyword.

Translation units are added one by one (`add_tu`). Entries for a header seen by several units are
merged: the first unit that supplies a location wins (header sites are deduplicated by anchor), and
instantiations are united over all units (deduplicated by template and type arguments).
"""
import os
import re
import subprocess

import clang.cindex as ci

from . import typespell as T

LIBCLANG = os.environ.get("CPPFE_LIBCLANG", "/usr/lib/llvm-18/lib/libclang.so.1")
_configured = False


def configure():
    global _configured
    if not _configured:
        if os.path.exists(LIBCLANG):
            ci.Config.set_library_file(LIBCLANG)
        _configured = True


def libclang_version():
    configure()
    try:
        return ci.conf.lib.clang_getClangVersion().decode() if hasattr(ci.conf.lib.clang_getClangVersion(), "decode") \
            else str(ci.conf.lib.clang_getClangVersion())
    except Exception:
        try:
            v = ci.conf.lib.clang_getClangVersion()
            return ci._CXString.from_result(v) if hasattr(ci, "_CXString") else str(v)
        except Exception:
            return "unknown"


SYSTEM_PREFIXES = ("/usr/include", "/usr/lib/gcc", "/usr/lib/llvm", "/usr/local/include", "/usr/lib/clang")
REF_KINDS = None
LAMBDA_RE = re.compile(r"\(lambda at [^)]*\)")
ANON_RE = re.compile(r"\((anonymous|unnamed) [a-z]+ at [^)]*\)")


def _clean(s):
    s = LAMBDA_RE.sub("(lambda)", s)
    s = ANON_RE.sub(r"(\1)", s)
    return s


def _result_of(qt):
    """'int (std::span<int>) const' -> 'int' (the text before the top-level parameter list)."""
    depth = 0
    for i, ch in enumerate(qt):
        if ch in "<[":
            depth += 1
        elif ch in ">]":
            depth -= 1
        elif ch == "(" and depth == 0 and i > 0 and qt[i - 1] == " ":
            return qt[:i].strip()
    return None


class Semantics:
    def __init__(self, level, roots, repo_files):
        configure()
        self.level = level
        self.roots = [os.path.realpath(r).rstrip("/") + "/" for r in roots]
        self.repo_files = set(repo_files)
        self.refs = {}          # (rel, line, col) -> info
        self.decl_types = {}    # (rel, line, col) -> type info
        self.expr_types = {}    # (rel, l1, c1, l2, c2) -> type info
        self.macros = {}        # rel -> [(l1, c1, l2, c2, name, in_repo, name_end_col)]
        self.insts = {}         # (rel, line, col) of a template name -> {tuple(type_args): at}
        self.loopconv = {}      # (rel, line, col) -> verdict dict
        self.covered = set()    # repo files reached by at least one translation unit
        self.tu_log = []
        self.index = ci.Index.create()
        self._macro_seen = set()
        self.tu_args = {}       # main file path -> (args, cwd)
        self.cover_tu = {}      # rel -> main file path of the first unit that reached it
        self._lambda_cache = {}
        self.field_types = {}   # qualified field name -> type info (F-P3MEMBER fallback through declarations)
        self.tu_status = {}     # main file path -> add_tu stat
        self.compiled = {}      # rel -> True when a unit without a fatal error reached it

    # ------------------------------------------------------------------ paths
    def rel(self, path):
        if not path:
            return None
        rp = os.path.realpath(path)
        for r in self.roots:
            if rp.startswith(r):
                rel = rp[len(r):]
                return rel if rel in self.repo_files else None
        return None

    def origin_of(self, cursor, qualified):
        loc = cursor.location
        f = loc.file.name if loc.file else None
        if f is None:
            return "unknown"
        if self.rel(f) is not None:
            return "repo"
        rp = os.path.realpath(f)
        if rp.startswith(SYSTEM_PREFIXES) and (qualified.startswith("std::") or qualified.startswith("__gnu_cxx::") or
                                                "/c++/" in rp or "/bits/" in rp or rp.endswith(".h") and "/usr/include/" in rp
                                                and "::" not in qualified):
            return "std"
        return "dependency"

    # ------------------------------------------------------------------ type info
    def type_info(self, ty):
        try:
            canon_t = ty.get_canonical()
            canon = canon_t.spelling
            spelled = ty.spelling
        except Exception:
            return None
        if not canon:
            return None
        dependent = "type-parameter-" in canon or canon_t.kind in (ci.TypeKind.UNEXPOSED, ci.TypeKind.DEPENDENT) \
            or "<dependent type>" in canon or "<bound member function type>" in canon
        c = _clean(T.clean_compiler_spelling(canon))
        info = {"canonical": c, "spelled": _clean(T.squash(spelled)), "dependent": dependent}
        el = T.element_of(c)
        if el:
            info["element"] = el
        try:
            self._type_origin(canon_t, info)
        except Exception:
            pass
        return info

    def _type_origin(self, canon_t, info):
        """origin / module / decl_at / defines of a type (IR 2, 16.2), from its declaration."""
        t = canon_t
        for _ in range(3):
            if t.kind in (ci.TypeKind.POINTER, ci.TypeKind.LVALUEREFERENCE, ci.TypeKind.RVALUEREFERENCE):
                info["_indirect"] = True
                t = t.get_pointee()
            else:
                break
        if t.kind in (ci.TypeKind.CONSTANTARRAY, ci.TypeKind.INCOMPLETEARRAY, ci.TypeKind.VARIABLEARRAY):
            info["origin"] = "builtin"
            if t.kind == ci.TypeKind.CONSTANTARRAY:
                info["extent"] = t.element_count
            return
        if 2 <= t.kind.value <= 40:          # builtin (void, integers, floating point, nullptr_t, ...)
            info["origin"] = "builtin"
            info.pop("_indirect", None)
            return
        d = t.get_declaration()
        info.pop("_indirect", None)
        if d is None or d.kind == ci.CursorKind.NO_DECL_FOUND or d.location.file is None:
            return
        q = self.qualified_name(d)
        o = self.origin_of(d, q)
        info["origin"] = {"dependency": "third_party"}.get(o, o)
        if info["origin"] == "repo":
            r = self.rel(d.location.file.name)
            info["decl_at"] = {"path": r, "line": d.location.line}
            names = set()
            try:
                defn = d.get_definition() or d
                for ch in defn.get_children():
                    if ch.kind in (ci.CursorKind.CXX_METHOD, ci.CursorKind.FUNCTION_TEMPLATE):
                        names.add(ch.spelling)
                    elif ch.kind == ci.CursorKind.CXX_BASE_SPECIFIER:
                        names.add("<base>")
                if defn is not d or names:
                    dd = []
                    if {"begin", "end"} <= names:
                        dd.append("iteration_protocol")
                    if "operator[]" in names:
                        dd.append("int_subscript")
                    if dd or "<base>" not in names:
                        info["defines"] = dd
            except Exception:
                pass
        elif info["origin"] == "third_party":
            rp = os.path.realpath(d.location.file.name)
            m = re.match(r"^/usr(?:/local)?/include/([^/]+)/", rp)
            if m:
                info["module"] = m.group(1)

    # ------------------------------------------------------------------ translation units
    def add_tu(self, path, args, cwd=None, unsaved=None):
        """Parse one translation unit and index every cursor located in a repository file."""
        # 0x200 = CXTranslationUnit_KeepGoing: do not stop at fatal errors such as a missing header
        opts = ci.TranslationUnit.PARSE_DETAILED_PROCESSING_RECORD | ci.TranslationUnit.PARSE_INCOMPLETE | 0x200
        old = os.getcwd()
        stat = {"file": path, "errors": 0, "fatal": 0, "first_error": None, "ok": False}
        try:
            if cwd:
                os.chdir(cwd)
            tu = self.index.parse(path, args=args, options=opts, unsaved_files=unsaved)
        except ci.TranslationUnitLoadError as e:
            stat["first_error"] = f"libclang could not load the translation unit: {e}"
            stat["fatal"] = 1
            self.tu_log.append(stat)
            return stat
        finally:
            os.chdir(old)
        for d in tu.diagnostics:
            if d.severity >= ci.Diagnostic.Error:
                stat["errors"] += 1
                if d.severity >= ci.Diagnostic.Fatal:
                    stat["fatal"] += 1
                if stat["first_error"] is None:
                    loc = d.location
                    fn = self.rel(loc.file.name) if loc.file else None
                    stat["first_error"] = f"{fn or os.path.basename(loc.file.name) if loc.file else '?'}:{loc.line}: {d.spelling}"[:300]
        main_rel = self.rel(path)
        self.tu_args[path] = (list(args), cwd)
        if main_rel:
            self.covered.add(main_rel)
            self.cover_tu.setdefault(main_rel, path)
        try:
            for inc in tu.get_includes():
                r = self.rel(inc.include.name) if inc.include else None
                if r:
                    self.covered.add(r)
                    self.cover_tu.setdefault(r, path)
        except Exception:
            pass
        self._index_tu(tu)
        stat["ok"] = stat["fatal"] == 0
        self.tu_log.append(stat)
        self.tu_status[path] = stat
        reached = [main_rel] if main_rel else []
        try:
            reached += [self.rel(inc.include.name) for inc in tu.get_includes() if inc.include]
        except Exception:
            pass
        for r in reached:
            if r:
                self.compiled[r] = self.compiled.get(r, False) or stat["ok"]
        return stat

    def compiled_files(self):
        """Repository files reached by a translation unit that parsed without a fatal error."""
        return {r for r, ok in self.compiled.items() if ok}

    def _index_tu(self, tu):
        CK = ci.CursorKind
        ref_kinds = {CK.DECL_REF_EXPR, CK.MEMBER_REF_EXPR, CK.OVERLOADED_DECL_REF, CK.TEMPLATE_REF, CK.TYPE_REF,
                     CK.CALL_EXPR}
        decl_kinds = {CK.VAR_DECL, CK.PARM_DECL, CK.FIELD_DECL}
        local_refs, local_decls, local_exprs = {}, {}, {}
        stack = []
        for c in tu.cursor.get_children():
            loc = c.location
            if c.kind == CK.MACRO_INSTANTIATION:
                self._macro(c)
                continue
            if c.kind in (CK.MACRO_DEFINITION, CK.INCLUSION_DIRECTIVE):
                continue
            if loc.file is None or self.rel(loc.file.name) is None:
                # declarations outside the repository: only descend into namespaces that may hold repo code
                if c.kind == CK.NAMESPACE:
                    stack.append(c)
                continue
            stack.append(c)
        while stack:
            c = stack.pop()
            try:
                kids = list(c.get_children())
            except Exception:
                kids = []
            loc = c.location
            rel = self.rel(loc.file.name) if loc.file else None
            if rel is not None:
                k = c.kind
                if k in ref_kinds:
                    key = (rel, loc.line, loc.column)
                    prio = 0 if k in (CK.DECL_REF_EXPR, CK.MEMBER_REF_EXPR, CK.TEMPLATE_REF, CK.OVERLOADED_DECL_REF) else 1
                    old = local_refs.get(key)
                    if old is None or prio < old[0]:
                        info = self._ref_info(c)
                        if info is not None:
                            local_refs[key] = (prio, info)
                    self._maybe_instantiation(c, rel)
                if k in decl_kinds:
                    ti = self.type_info(c.type)
                    if ti is not None and not self._invalid(c):
                        local_decls[(rel, loc.line, loc.column)] = ti
                        if k == CK.FIELD_DECL:
                            try:
                                self.field_types.setdefault(_clean(self.qualified_name(c)), ti)
                            except Exception:
                                pass
                if k.is_expression():
                    ext = c.extent
                    if ext.start.file is not None and ext.end.file is not None:
                        key = (rel, ext.start.line, ext.start.column, ext.end.line, ext.end.column)
                        # F-P3DECAY: an implicit conversion (array-to-pointer decay, lvalue-to-rvalue) has the
                        # extent of the expression it converts; the inner expression is visited later and wins
                        ti = self.type_info(c.type)
                        if ti is not None and (key not in local_exprs or k != CK.UNEXPOSED_EXPR or
                                               local_exprs[key].get("dependent")):
                            local_exprs[key] = ti
            elif c.kind == CK.NAMESPACE:
                pass
            for ch in kids:
                cl = ch.location
                if cl.file is None or self.rel(cl.file.name) is not None or ch.kind == CK.NAMESPACE or \
                        ch.kind.is_expression() or ch.kind.is_statement():
                    stack.append(ch)
        for key, (prio, info) in local_refs.items():
            self.refs.setdefault(key, info)
        for key, ti in local_decls.items():
            self.decl_types.setdefault(key, ti)
        for key, ti in local_exprs.items():
            self.expr_types.setdefault(key, ti)

    @staticmethod
    def _invalid(c):
        try:
            return bool(ci.conf.lib.clang_isInvalidDeclaration(c))
        except Exception:
            return False

    def member_type(self, base_canonical, fld):
        """Type of member `fld` of the class `base_canonical` (pointers, references and smart pointers stripped)
        from the field declarations the compiler saw (any unit), or None."""
        b = T.strip_cv_ref(base_canonical or "").rstrip("*").strip()
        head, args = T.split_template(b)
        if head.split("::")[-1] in ("shared_ptr", "unique_ptr", "intrusive_ptr", "weak_ptr") and args:
            b = T.strip_cv_ref(args[0]).rstrip("*").strip()
            head, args = T.split_template(b)
        ti = self.field_types.get(f"{head}::{fld}") or self.field_types.get(f"{b}::{fld}")
        if ti is not None:
            return ti
        tail = "::" + head.split("::")[-1] + "::" + fld
        cands = [v for k, v in self.field_types.items() if k.endswith(tail) or k == tail[2:]]
        if len({c["canonical"] for c in cands}) == 1:
            return cands[0]
        return None

    def qualified_name(self, cur):
        parts = []
        c = cur
        depth = 0
        while c is not None and depth < 20:
            depth += 1
            k = c.kind
            if k == ci.CursorKind.TRANSLATION_UNIT:
                break
            name = c.spelling or c.displayname
            if k in (ci.CursorKind.NAMESPACE,):
                if name and name not in ("__cxx11", "__1", "__gnu_debug") and not name.startswith("__"):
                    parts.append(name)
                elif name and name.startswith("__") and name not in ("__cxx11", "__1"):
                    parts.append(name)
            elif name:
                parts.append(name)
            try:
                c = c.semantic_parent
            except Exception:
                break
        q = "::".join(reversed(parts))
        q = q.replace("std::__cxx11::", "std::").replace("std::__1::", "std::")
        return q

    def _ref_info(self, c):
        try:
            ref = c.referenced
        except Exception:
            ref = None
        if ref is None or ref.kind == ci.CursorKind.INVALID_FILE:
            return None
        if ref.kind == ci.CursorKind.OVERLOADED_DECL_REF or c.kind == ci.CursorKind.OVERLOADED_DECL_REF:
            # an unresolved call in a template definition (`std::sort(xs.begin(), xs.end())` with dependent
            # arguments): the reference names an overload set; its first member tells where the name is declared
            try:
                n = ci.conf.lib.clang_getNumOverloadedDecls(c)
                first = ci.conf.lib.clang_getOverloadedDecl(c, 0) if n else None
            except Exception:
                first = None
            if first is None or first.kind == ci.CursorKind.INVALID_FILE:
                return None
            ref = first
        try:
            q = self.qualified_name(ref)
        except Exception:
            q = ref.spelling
        if not q:
            return None
        info = {"qualified": _clean(q), "origin": self.origin_of(ref, q), "kind": str(ref.kind).split(".")[-1]}
        try:
            CK = ci.CursorKind
            if ref.kind in (CK.VAR_DECL, CK.PARM_DECL, CK.FIELD_DECL) and not self._invalid(ref):
                ti = self.type_info(ref.type)
                if ti is not None and not ti["dependent"]:
                    info["type"] = ti
                    sp = ref.type.spelling
                    if ref.kind == CK.VAR_DECL and (sp.startswith("const ") or "constexpr" in sp) and \
                            ref.type.get_canonical().kind in (ci.TypeKind.INT, ci.TypeKind.UINT, ci.TypeKind.LONG,
                                                              ci.TypeKind.ULONG, ci.TypeKind.LONGLONG,
                                                              ci.TypeKind.ULONGLONG, ci.TypeKind.SHORT,
                                                              ci.TypeKind.USHORT, ci.TypeKind.CHAR_S,
                                                              ci.TypeKind.UCHAR):
                        info["const_integral"] = True
            if ref.location.file is not None:
                r = self.rel(ref.location.file.name)
                if r is not None:
                    info["path"], info["line"] = r, ref.location.line
                elif info["origin"] == "dependency":
                    m = re.match(r"^/usr(?:/local)?/include/([^/]+)/", os.path.realpath(ref.location.file.name))
                    if m:
                        info["module"] = m.group(1)
            if ref.kind in (CK.CXX_METHOD, CK.CONSTRUCTOR, CK.DESTRUCTOR, CK.CONVERSION_FUNCTION):
                par = ref.semantic_parent
                if par is not None:
                    info["owner"] = _clean(self.qualified_name(par))
                try:
                    info["mutating"] = not ref.is_const_method() and not ref.is_static_method()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            if ref.kind in (ci.CursorKind.FUNCTION_DECL, ci.CursorKind.CXX_METHOD, ci.CursorKind.FUNCTION_TEMPLATE):
                rt = ref.result_type
                if rt is not None and rt.kind != ci.TypeKind.INVALID:
                    ti = self.type_info(rt)
                    if ti and not ti["dependent"]:
                        info["result_type"] = ti["canonical"]
        except Exception:
            pass
        return info

    def _maybe_instantiation(self, c, rel):
        if self.level != "F":
            return
        try:
            ref = c.referenced
        except Exception:
            return
        if ref is None:
            return
        try:
            tpl = ci.conf.lib.clang_getSpecializedCursorTemplate(ref)
        except Exception:
            return
        if tpl is None or tpl.kind == ci.CursorKind.INVALID_FILE or tpl.location.file is None:
            # a method of a class-template specialization: use the class's arguments
            return
        trel = self.rel(tpl.location.file.name)
        if trel is None:
            return
        n = ref.get_num_template_arguments()
        if n is None or n < 0:
            # a member of a class-template specialisation: the class's template arguments
            try:
                par = ref.semantic_parent
                n = par.get_num_template_arguments()
                ref = par
            except Exception:
                return
            if n is None or n < 0:
                return
        args = []
        for i in range(n):
            try:
                t = ref.get_template_argument_type(i)
                args.append(_clean(T.squash(t.spelling)) if t.kind != ci.TypeKind.INVALID else
                            str(ref.get_template_argument_value(i)))
            except Exception:
                args.append("?")
        key = (trel, tpl.location.line, tpl.location.column)
        at = {"path": rel, "line": c.location.line, "col": c.location.column, "token": c.spelling or ""}
        self.insts.setdefault(key, {}).setdefault(tuple(args), at)

    def _macro(self, c):
        loc = c.location
        rel = self.rel(loc.file.name) if loc.file else None
        if rel is None:
            return
        ext = c.extent
        key = (rel, ext.start.line, ext.start.column, ext.end.line, ext.end.column)
        if key in self._macro_seen:
            return
        self._macro_seen.add(key)
        in_repo = False
        try:
            d = c.referenced
            if d is not None and d.location.file is not None:
                in_repo = self.rel(d.location.file.name) is not None
        except Exception:
            pass
        name = c.spelling
        self.macros.setdefault(rel, []).append((ext.start.line, ext.start.column, ext.end.line, ext.end.column, name,
                                               in_repo, ext.start.column + len(name)))

    # ------------------------------------------------------------------ queries
    def decl_at(self, rel, line, col):
        return self.refs.get((rel, line, col))

    def decl_type(self, rel, line, col):
        ti = self.decl_types.get((rel, line, col))
        if ti is None or ti.get("dependent"):
            return None
        return ti

    def expr_type(self, rel, l1, c1, l2, c2):
        ti = self.expr_types.get((rel, l1, c1, l2, c2))
        if ti is None or ti.get("dependent"):
            return None
        return ti

    def macro_at(self, rel, line, col):
        best = None
        for (l1, c1, l2, c2, name, in_repo, name_end) in self.macros.get(rel, []):
            if (line, col) < (l1, c1) or (line, col) >= (l2, c2):
                continue
            if line == l1 and col < name_end:
                continue     # the macro name itself
            if best is None or (l1, c1) > (best[0], best[1]):
                best = (l1, c1, name, in_repo)
        if best is None:
            return None
        return {"name": best[2], "defined_in_repo": best[3]}

    def instantiations(self, rel, line, col):
        out = []
        for args, at in sorted(self.insts.get((rel, line, col), {}).items()):
            out.append({"type_args": list(args), "at": at})
        return out

    # ------------------------------------------------------------------ lambdas (filtered AST dump)
    def lambda_info(self, rel, func_name):
        """Instantiated parameter types and result types of the lambdas inside function `func_name`.

        Uses `clang -Xclang -ast-dump=json -Xclang -ast-dump-filter=<func_name>` on the unit that reached the
        file, with the unit's own arguments: the dump lists the implicit instantiations of a generic lambda's
        call operator, which the Python bindings do not expose. -> {(line, col): {"params": {name: [types]},
        "returns": [types]}} keyed by the position of the lambda's call operator (its '[')."""
        key = (rel, func_name)
        if key in self._lambda_cache:
            return self._lambda_cache[key]
        out = {}
        self._lambda_cache[key] = out
        main = self.cover_tu.get(rel)
        if not main or main not in self.tu_args or not func_name or not re.match(r"^[A-Za-z_]\w*$", func_name):
            return out
        args, cwd = self.tu_args[main]
        a2 = [x for x in args if x not in ("-Wno-everything",)]
        cmd = ["clang++", "-fsyntax-only", "-Xclang", "-ast-dump=json", "-Xclang", f"-ast-dump-filter={func_name}"] + a2 + [main]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, cwd=cwd)
            txt = r.stdout
        except Exception:
            return out
        if len(txt) > 200_000_000:
            return out
        import json as _json
        dec = _json.JSONDecoder()
        i, docs = 0, []
        while i < len(txt):
            while i < len(txt) and txt[i].isspace():
                i += 1
            if i >= len(txt):
                break
            try:
                o, j = dec.raw_decode(txt, i)
            except ValueError:
                break
            docs.append(o)
            i = j
        state = {"file": None, "line": None}

        def upd(loc):
            if isinstance(loc, dict):
                if "spellingLoc" in loc:
                    upd(loc["spellingLoc"])
                    return
                if "file" in loc:
                    state["file"] = loc["file"]
                if "line" in loc:
                    state["line"] = loc["line"]

        def walk(n, lam):
            if not isinstance(n, dict):
                return
            loc = n.get("loc")
            upd(loc)
            here = (state["file"], state["line"], loc.get("col") if isinstance(loc, dict) else None)
            rng = n.get("range") or {}
            upd(rng.get("begin"))
            upd(rng.get("end"))
            k = n.get("kind")
            if k == "CXXMethodDecl" and n.get("name") == "operator()" and lam is not None and not n.get("isImplicit"):
                if here[0] and self.rel(here[0]) == rel and here[1] and here[2]:
                    ent = out.setdefault((here[1], here[2]), {"params": {}, "returns": []})
                    qt = (n.get("type") or {}).get("qualType", "")
                    ret = _result_of(qt)
                    if ret and "auto" not in ret.split() and ret not in ent["returns"]:
                        ent["returns"].append(ret)
                    for c in n.get("inner", []) or []:
                        if c.get("kind") == "ParmVarDecl" and c.get("name"):
                            t = (c.get("type") or {}).get("qualType", "")
                            if t and "auto" not in t.split() and "type-parameter" not in t:
                                lst = ent["params"].setdefault(c["name"], [])
                                if t not in lst:
                                    lst.append(t)
            for c in n.get("inner", []) or []:
                walk(c, lam if k != "LambdaExpr" else n)

        for d in docs:
            walk(d, None)
        return out

    def loop_convert(self, rel, line, col):
        return self.loopconv.get((rel, line, col))

    # ------------------------------------------------------------------ clang-tidy baseline
    def run_loop_convert(self, path, args=None, build_dir=None, cwd=None, timeout=300, c_for_lines=None):
        """Run clang-tidy modernize-loop-convert on one translation unit and record verdicts.

        Verdicts are recorded for every `for` keyword given in c_for_lines {rel: [(line, col)]}: convertible
        if clang-tidy warned there, else not (for files the unit reached)."""
        cmd = ["clang-tidy", "--quiet", "-checks=-*,modernize-loop-convert", "--header-filter=.*", path]
        if build_dir:
            cmd += ["-p", build_dir]
        else:
            cmd += ["--"] + (args or [])
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
            out = r.stdout
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": "timeout"}
        except FileNotFoundError:
            return {"ok": False, "error": "clang-tidy not found"}
        warned = set()
        for m in re.finditer(r"^(.*?):(\d+):(\d+): warning: use range-based for loop instead \[modernize-loop-convert\]",
                             out, re.M):
            rel = self.rel(m.group(1))
            if rel:
                warned.add((rel, int(m.group(2)), int(m.group(3))))
        for rel, locs in (c_for_lines or {}).items():
            for (line, col) in locs:
                key = (rel, line, col)
                if key in warned:
                    self.loopconv[key] = {"convertible": True, "check": "modernize-loop-convert",
                                          "min_confidence": "reasonable"}
                else:
                    self.loopconv.setdefault(key, {"convertible": False, "check": "modernize-loop-convert",
                                                   "min_confidence": "reasonable"})
        return {"ok": True, "warnings": len(warned)}
