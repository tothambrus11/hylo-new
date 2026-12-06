"""Julia type spellings at P2: canonical spelling, element type, and whether an annotation is
concrete, abstract/parametric (making the method a generic definition, codebook R-CTX-GENERIC)
or undecidable from the file.

Everything here is a fact about spellings and about Base's fixed type vocabulary, available
from one file without loading anything (analyzers/README.md, level P2).
"""
import re

ALIASES = {"Int": "Int64", "UInt": "UInt64"}

# Base types known to be concrete when fully parameterised (checked with Julia 1.13.4:
# isconcretetype(Vector{Int}) etc.; see tests/test_jtypes.py for the probe list).
CONCRETE_HEADS = {
    "Int", "Int8", "Int16", "Int32", "Int64", "Int128", "UInt", "UInt8", "UInt16", "UInt32", "UInt64", "UInt128",
    "Float16", "Float32", "Float64", "BigInt", "BigFloat", "Bool", "Char", "String", "Symbol", "Nothing", "Missing",
    "Vector", "Matrix", "Array", "BitVector", "BitMatrix", "BitArray", "Dict", "Set", "IdDict", "UnitRange", "StepRange",
    "OneTo", "Base.OneTo", "IOStream", "IOBuffer", "SubString", "Channel", "Tuple", "NTuple", "Pair", "SubArray",
    "Complex", "Rational", "Ptr", "Regex", "Task", "Expr", "Module", "LinRange", "StepRangeLen",
}
# number of type parameters a concrete instance needs (absent = 0)
NPARAMS = {"Vector": 1, "Matrix": 1, "Array": 2, "BitArray": 1, "Dict": 2, "Set": 1, "IdDict": 2, "UnitRange": 1,
           "StepRange": 2, "OneTo": 1, "Base.OneTo": 1, "SubString": 1, "Channel": 1, "Pair": 2, "Complex": 1,
           "Rational": 1, "Ptr": 1, "LinRange": 1, "StepRangeLen": 4, "SubArray": 5}
ABSTRACT_HEADS = {
    "Any", "AbstractVector", "AbstractArray", "AbstractMatrix", "AbstractVecOrMat", "AbstractString", "AbstractDict",
    "AbstractSet", "AbstractRange", "AbstractUnitRange", "AbstractFloat", "AbstractChar", "Real", "Number", "Integer",
    "Signed", "Unsigned", "Function", "IO", "DenseArray", "DenseVector", "DenseMatrix", "StridedArray", "StridedVector",
    "StridedMatrix", "Union", "Type", "DataType", "AbstractIrrational", "AbstractSparseArray", "AbstractSparseVector",
    "AbstractSparseMatrix", "AbstractChannel", "AbstractPattern", "AbstractIterable", "Base.AbstractVecOrTuple",
    "AbstractDisplay", "Exception", "AbstractRNG", "Callable", "Base.Callable", "Iterators.Stateful",
}


def split_top(s, sep=","):
    out, d, cur = [], 0, ""
    for ch in s:
        if ch in "{([":
            d += 1
        elif ch in "})]":
            d -= 1
        if ch == sep and d == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def head_params(t):
    t = t.strip()
    m = re.match(r"^([A-Za-z_][\w.]*)\s*\{(.*)\}$", t, re.S)
    if not m:
        return t, []
    return m.group(1), split_top(m.group(2))


def canonical(t):
    """Canonical spelling: aliases resolved, `Array{T,1}` as `Vector{T}`, one space after commas."""
    t = re.sub(r"\s+", " ", t.strip())
    if t.startswith("::"):
        t = t[2:].strip()
    h, ps = head_params(t)
    h = ALIASES.get(h, h)
    if not ps:
        return h
    ps = [canonical(p) for p in ps]
    if h == "Array" and len(ps) == 2 and ps[1] == "1":
        return f"Vector{{{ps[0]}}}"
    if h == "Array" and len(ps) == 2 and ps[1] == "2":
        return f"Matrix{{{ps[0]}}}"
    return f"{h}{{{', '.join(ps)}}}"


def element(t):
    h, ps = head_params(canonical(t))
    if h in ("Vector", "Matrix", "Array", "Set", "UnitRange", "StepRange", "OneTo", "Base.OneTo", "AbstractVector",
             "AbstractArray", "AbstractMatrix", "DenseVector", "DenseArray", "Channel", "SubArray", "AbstractSet",
             "AbstractRange", "AbstractUnitRange", "StridedVector", "StridedArray", "LinRange") and ps:
        return ps[0]
    if h == "NTuple" and len(ps) == 2:
        return ps[1]
    if h in ("Dict", "AbstractDict", "IdDict") and len(ps) == 2:
        return f"Pair{{{ps[0]}, {ps[1]}}}"
    if h in ("String", "SubString", "AbstractString"):
        return "Char"
    if h in ("BitVector", "BitArray", "BitMatrix"):
        return "Bool"
    if h == "Tuple" and ps and len(set(ps)) == 1:
        return ps[0]
    return None


def classify(t, struct_names=(), abstract_names=(), where_vars=()):
    """'concrete' | 'abstract' | None (undecidable from the file) for an annotation spelling."""
    t = canonical(t)
    if t.startswith("<:"):
        return "abstract"
    h, ps = head_params(t)
    if h in where_vars:
        return "abstract"
    if h in ABSTRACT_HEADS or h in abstract_names:
        return "abstract"
    if h in ("Base.Iterators.Stateful",):
        return "abstract"
    if h in CONCRETE_HEADS or h in ALIASES.values():
        need = NPARAMS.get(h, 0)
        if h in ("Tuple",):
            sub = [classify(p, struct_names, abstract_names, where_vars) for p in ps]
            if any(s == "abstract" for s in sub):
                return "abstract"
            return "concrete" if all(s == "concrete" for s in sub) else None
        if h == "NTuple":
            if len(ps) != 2:
                return "abstract"
            if not re.fullmatch(r"\d+", ps[0]):
                return "abstract" if ps[0] in where_vars else None
            return classify(ps[1], struct_names, abstract_names, where_vars)
        if need == 0:
            return "concrete" if not ps else None
        if len(ps) < need:
            return "abstract"   # unparameterised UnionAll such as `Vector` or `Dict`
        sub = []
        for p in ps:
            if re.fullmatch(r"-?\d+", p) or p.startswith(":"):
                sub.append("concrete")
            else:
                sub.append(classify(p, struct_names, abstract_names, where_vars))
        if any(s == "abstract" for s in sub):
            # Vector{Real} is concrete in Julia (an array of an abstract element type); only a
            # free type variable or `<:` makes the annotation parametric.
            if any(p.startswith("<:") or head_params(p)[0] in where_vars for p in ps):
                return "abstract"
            return "concrete"
        if any(s is None for s in sub):
            return None
        return "concrete"
    if h in struct_names:
        return "concrete" if not ps or all(head_params(p)[0] not in where_vars for p in ps) else "abstract"
    return None


def literal_type(kind, text=None):
    if kind == "integer_literal":
        return "Int64"
    if kind == "float_literal":
        return "Float32" if text and "f" in text.lower() and "e" not in text.lower() else "Float64"
    if kind == "string_literal":
        return "String"
    if kind == "character_literal":
        return "Char"
    if kind == "boolean_literal":
        return "Bool"
    return None
