# Julia typed front end for levels P3 and F (analyzers/julia/README.md, "P3 and F").
#
# It writes *typed facts* keyed by file and line; analyzers/julia/jfront/join.py joins them to
# the syntactic site facts of the P1/P2 front end. One program, two drivers:
#
#   julia --startup-file=no typer.jl p3 ROOT OUT
#       Loads only Base and the standard library. Parses every .jl file under ROOT, evaluates the
#       type and method *definitions* it contains (no other top-level statement, no macro defined
#       in the project, no @generated function, no `using` of a non-stdlib package) in sandbox
#       modules, and runs type inference on every method so defined, with its declared signature.
#
#   julia --startup-file=no --project=ENV [--code-coverage=@ROOT] typer.jl f ROOT OUT [PKGNAME|-] [WORKLOAD]
#       The package PKGNAME is loaded from ENV (instantiated by the driver), then WORKLOAD is run
#       (the test suite `test/runtests.jl`, or for a directory without a package the given script).
#       Afterwards every method defined in a file under ROOT is enumerated from the global method
#       table, with the method instances that were compiled for it (precompile workload, tests:
#       Base.specializations), and each instance's typed code is read (code_typed_by_type,
#       unoptimised, with line information). Methods with a concrete declared signature that were
#       never compiled are inferred statically and marked so.
#
# Output (JSON lines): {"kind": "status"|"method"|"mi"|"typeinfo"|"error", ...}; see join.py.

module AnalyzerTyper
# (a module of its own, so that the test suite runs in Main as under Pkg.test, without name clashes)

const MODE = ARGS[1]
const ROOT = realpath(ARGS[2])
const OUT = ARGS[3]
const PKG = length(ARGS) >= 4 && ARGS[4] != "-" ? ARGS[4] : nothing
const WORKLOAD = length(ARGS) >= 5 ? abspath(ARGS[5]) : nothing
const MAX_MI = 24          # method instances read per method
const T0 = time()

# ----------------------------------------------------------------------------- tiny JSON writer
jesc(s::AbstractString) = replace(String(s), "\\" => "\\\\", "\"" => "\\\"", "\n" => "\\n", "\r" => "\\r", "\t" => "\\t",
                                  r"[\x00-\x1f]" => (m -> string("\\u", lpad(string(UInt32(m[1]), base=16), 4, '0'))))
json(x::Nothing) = "null"
json(x::Bool) = x ? "true" : "false"
json(x::Integer) = string(x)
json(x::AbstractFloat) = isfinite(x) ? string(x) : "null"
json(x::AbstractString) = string('"', jesc(x), '"')
json(x::Symbol) = json(string(x))
json(x::AbstractVector) = string("[", join((json(y) for y in x), ","), "]")
json(x::AbstractDict) = string("{", join((string(json(string(k)), ":", json(v)) for (k, v) in x), ","), "}")
json(x::Tuple) = json(collect(x))

const OUTIO = open(OUT, "w")
emit(d) = (println(OUTIO, json(d)); flush(OUTIO))

# ----------------------------------------------------------------------------- type spelling
function tstr(@nospecialize(T))
    Base.isvarargtype(T) && return string(T)
    T isa Core.Const && return tstr(typeof(T.val))
    T isa Core.PartialStruct && return tstr(T.typ)
    try
        T = Core.Compiler.widenconst(T)
    catch
        return string(T)
    end
    try
        if T isa DataType && T <: Tuple && !isempty(T.parameters) && !Base.isvarargtype(T.parameters[end]) &&
           all(p -> p === T.parameters[1], T.parameters) && isconcretetype(T)
            return string("NTuple{", length(T.parameters), ", ", tstr(T.parameters[1]), "}")
        end
        s = sprint(show, T; context = :module => Main)
        return s
    catch
        return "?"
    end
end
isconc(@nospecialize(T)) = try
    Base.isvarargtype(T) && return false
    T = Core.Compiler.widenconst(T)
    T isa Type && isconcretetype(T) && !(T <: Core.Box)
catch
    false
end

function under_root(file)
    f = string(file)
    (f == "none" || startswith(f, "REPL")) && return nothing
    p = try
        isabspath(f) ? f : abspath(f)
    catch
        return nothing
    end
    rp = try
        realpath(p)
    catch
        p
    end
    startswith(rp, ROOT * "/") || return nothing
    return rp[length(ROOT)+2:end]
end

# ----------------------------------------------------------------------------- typed code
const PKGMODS = Set{Module}()

function origin_of(m::Module)
    r = Base.moduleroot(m)
    (r === Base || r === Core || r === Main.Base) && return "std"
    r in PKGMODS && return "repo"
    p = try
        pathof(r)
    catch
        nothing
    end
    if p !== nothing
        under_root(p) !== nothing && return "repo"
        occursin(joinpath("share", "julia", "stdlib"), p) && return "std"
        return "dependency"
    end
    # modules without a path: stdlib loaded from the sysimage, or a sandbox module of p3
    string(nameof(r)) in STDLIBS && return "std"
    startswith(string(nameof(r)), "P3Sandbox") && return "repo"
    return "unknown"
end

const STDLIBS = Set(["Base", "Core", "LinearAlgebra", "Statistics", "Random", "Printf", "Dates", "SparseArrays", "Test",
                     "DelimitedFiles", "Distributed", "Serialization", "Sockets", "SharedArrays", "Unicode", "UUIDs",
                     "Markdown", "InteractiveUtils", "Logging", "Mmap", "Pkg", "TOML", "Base64", "SHA", "FileWatching",
                     "LibGit2", "Libdl", "CRC32c", "Profile", "REPL", "Downloads", "Tar", "ArgTools", "NetworkOptions",
                     "LazyArtifacts", "Artifacts", "StyledStrings", "Future", "OpenBLAS_jll", "libblastrampoline_jll"])

argtype(ci, @nospecialize(a)) = begin
    if a isa Core.SSAValue
        ci.ssavaluetypes[a.id]
    elseif a isa Core.SlotNumber
        ci.slottypes[a.id]
    elseif a isa Core.Argument
        ci.slottypes[a.n]
    elseif a isa GlobalRef
        isdefined(a.mod, a.name) ? Core.Const(getglobal(a.mod, a.name)) : Any
    elseif a isa QuoteNode
        Core.Const(a.value)
    elseif a isa Expr
        Any
    else
        Core.Const(a)
    end
end

function fname_of(@nospecialize(ft))
    if ft isa Core.Const
        f = ft.val
        if f isa Function || f isa Type
            n = try
                string(nameof(f))
            catch
                string(f)
            end
            m = try
                f isa Type ? parentmodule(f) : parentmodule(f)
            catch
                Main
            end
            return n, m
        end
    end
    T = Core.Compiler.widenconst(ft)
    if T isa DataType && T <: Function && isdefined(T, :instance)
        f = T.instance
        return string(nameof(f)), parentmodule(f)
    end
    if T isa DataType && T <: Type && !isempty(T.parameters) && T.parameters[1] isa Type
        t = T.parameters[1]
        return (try string(nameof(t)) catch; string(t) end), (try parentmodule(t) catch; Main end)
    end
    return nothing, nothing
end

function line_of(ci, i)
    lis = try
        Base.IRShow.buildLineInfoNode(ci.debuginfo, nothing, i)
    catch
        return nothing, 0
    end
    isempty(lis) && return nothing, 0
    l = lis[1]           # outermost frame: the line in the method's own file (inlined callees are inner)
    return string(l.file), Int(l.line)
end

function read_code(@nospecialize(tt), method, mfile = string(method.file))
    res = try
        Base.code_typed_by_type(tt; optimize = false, debuginfo = :source)
    catch e
        return nothing, string("code_typed: ", sprint(showerror, e))[1:min(end, 300)]
    end
    isempty(res) && return nothing, "no code"
    ci, rt = res[1]
    ci isa Core.CodeInfo || return nothing, "no CodeInfo"
    slots = Dict{String,Any}()
    for (k, nm) in enumerate(ci.slotnames)
        s = string(nm)
        (isempty(s) || startswith(s, "#")) && continue
        T = ci.slottypes === nothing ? Any : ci.slottypes[k]
        slots[s] = Dict("t" => tstr(T), "c" => isconc(T))
    end
    calls = Any[]
    lines = Set{Int}()
    for i in 1:length(ci.code)
        f, ln = line_of(ci, i)
        (f === nothing || ln == 0) && continue
        under_root(f) == under_root(mfile) || continue
        # statements attributed to lines before the definition come from macro expansions (e.g. `@view`)
        ln >= method.line - 1 || method.line == 0 || continue
        push!(lines, ln)
        st = ci.code[i]
        if st isa Expr && (st.head === :call || st.head === :invoke)
            args = st.head === :invoke ? st.args[2:end] : st.args
            isempty(args) && continue
            fn, fm = fname_of(argtype(ci, args[1]))
            fn === nothing && continue
            ats = Any[argtype(ci, a) for a in args[2:end]]
            rt_i = ci.ssavaluetypes isa Vector ? ci.ssavaluetypes[i] : Any
            d = Dict{String,Any}("line" => ln, "f" => fn, "fmod" => string(fm), "args" => [tstr(a) for a in ats],
                                 "argc" => [isconc(a) for a in ats], "ret" => tstr(rt_i), "retc" => isconc(rt_i), "pc" => i)
            # the method the call dispatches to (when the argument types decide it)
            if all(isconc, ats) || true
                try
                    fv = argtype(ci, args[1])
                    if fv isa Core.Const
                        tt2 = Tuple{typeof(fv.val), map(Core.Compiler.widenconst, ats)...}
                        ms = Base._methods_by_ftype(tt2, -1, Base.get_world_counter())
                        if ms isa Vector && length(ms) == 1
                            mm = ms[1].method
                            d["origin"] = origin_of(mm.module)
                            d["qualified"] = string(mm.module, ".", mm.name)
                        end
                    end
                catch
                end
            end
            push!(calls, d)
        end
    end
    return Dict("slots" => slots, "calls" => calls, "ret" => tstr(rt), "lines" => sort!(collect(lines))), nothing
end

# ----------------------------------------------------------------------------- method-existence facts (R-PROV-JULIA)
const TYPEINFO_DONE = Set{String}()
const TYPES_SEEN = Dict{String,Any}()

note_type!(@nospecialize(T)) = begin
    T = Core.Compiler.widenconst(T)
    if T isa DataType && isconcretetype(T) && !(T <: Function) && !(T <: Type) && !(T <: Number) && !(T <: Core.Box) &&
       !(T <: Symbol) && !(T <: Nothing) && !(T <: Missing)
        TYPES_SEEN[tstr(T)] = T
    end
end

function rtypes(f, tt)
    try
        rts = Base.return_types(f, tt)
        isempty(rts) && return "nomethod"
        all(r -> r === Union{}, rts) && return "throws"
        return "ok"
    catch
        return "error"
    end
end

function typeinfo(T)
    ms = Dict{String,Any}()
    ms["iterate"] = rtypes(iterate, (T,))
    ms["length"] = rtypes(length, (T,))
    ms["size"] = rtypes(size, (T,))
    ms["getindex_int"] = rtypes(getindex, (T, Int))
    ms["firstindex"] = rtypes(firstindex, (T,))
    ms["lastindex"] = rtypes(lastindex, (T,))
    ms["keys"] = rtypes(keys, (T,))
    ms["eachindex"] = rtypes(eachindex, (T,))
    ms["prevind"] = rtypes(prevind, (T, Int))
    ms["iterate_reverse"] = rtypes(iterate, (Iterators.Reverse{T},))
    ms["setindex_int"] = rtypes(setindex!, (T, Any, Int))
    ms["push"] = rtypes(push!, (T, Any))
    ms["deleteat"] = rtypes(deleteat!, (T, Int))
    ms["pointer"] = rtypes(pointer, (T,))
    ms["strides"] = rtypes(strides, (T,))
    sup = String[]
    for (nm, S) in (("AbstractArray", AbstractArray), ("AbstractVector", AbstractVector), ("DenseArray", DenseArray),
                    ("AbstractRange", AbstractRange), ("AbstractString", AbstractString), ("AbstractDict", AbstractDict),
                    ("AbstractSet", AbstractSet), ("IO", IO), ("Tuple", Tuple), ("AbstractChannel", AbstractChannel))
        T <: S && push!(sup, nm)
    end
    isz = try
        string(Base.IteratorSize(T))
    catch
        "?"
    end
    el = try
        tstr(eltype(T))
    catch
        "?"
    end
    return Dict("kind" => "typeinfo", "type" => tstr(T), "methods" => ms, "isa" => sup, "iteratorsize" => isz, "eltype" => el,
                "module" => string(parentmodule(T)), "origin" => origin_of(parentmodule(T)))
end

# ----------------------------------------------------------------------------- collection over the method table
function sig_info(m::Method)
    sig = m.sig
    u = Base.unwrap_unionall(sig)
    ps = u isa DataType ? collect(u.parameters) : Any[]
    names = try
        [string(x) for x in Base.method_argnames(m)]
    catch
        String[]
    end
    decl = String[]
    conc = Bool[]
    for (k, p) in enumerate(ps)
        k == 1 && continue
        push!(decl, p isa TypeVar ? string(p.name, "<:", p.ub) : tstr(p))
        push!(conc, !(p isa TypeVar) && !Base.isvarargtype(p) && (p isa Type && isconcretetype(p)))
    end
    generic = sig isa UnionAll || !all(conc)
    return names, decl, conc, generic
end

function bounded_sig(m::Method)
    # TypeVars replaced by their upper bounds: the widest signature (used for static inference of generic methods at P3)
    sig = m.sig
    vars = TypeVar[]
    while sig isa UnionAll
        push!(vars, sig.var)
        sig = sig.body
    end
    try
        out = sig
        for v in reverse(vars)
            out = ccall(:jl_substitute_var, Any, (Any, Any, Any), out, v, v.ub)
        end
        return out
    catch
        return nothing
    end
end

# file of a closure whose method has no file of its own (comprehension and generator bodies: `none:0`)
const CLOSURE_FILE = Dict{Method,String}()

function closure_file(m::Method)
    for mi in Base.specializations(m)
        mi isa Core.MethodInstance || continue
        res = try
            Base.code_typed_by_type(mi.specTypes; optimize = false, debuginfo = :source)
        catch
            continue
        end
        isempty(res) && continue
        ci = res[1][1]
        ci isa Core.CodeInfo || continue
        for i in 1:length(ci.code)
            f, ln = line_of(ci, i)
            f !== nothing && under_root(f) !== nothing && return f
        end
    end
    return nothing
end

function collect_methods(mode)
    meths = Method[]
    mods = Set{Module}()
    stray = Method[]
    Base.visit(Core.methodtable) do m
        m isa Method || return
        rel = under_root(m.file)
        if rel === nothing
            startswith(string(m.name), "#") && push!(stray, m)
            return
        end
        push!(meths, m)
        push!(mods, m.module)
    end
    for m in stray
        m.module in mods || continue
        f = closure_file(m)
        # comprehension/generator bodies carry no line information at all: emitted with file "?" and their
        # closure type, which join.py locates through the call in the enclosing method that receives it
        CLOSURE_FILE[m] = f === nothing ? "?" : f
        push!(meths, m)
    end
    nmi = 0
    nstatic = 0
    for m in meths
      try
        mfile = get(CLOSURE_FILE, m, string(m.file))
        rel = mfile == "?" ? "?" : under_root(mfile)
        names, decl, conc, generic = sig_info(m)
        key = string(rel, ":", m.line, ":", m.name, ":", hash(m.sig))
        emit(Dict("kind" => "method", "key" => key, "file" => rel, "line" => Int(m.line), "name" => string(m.name),
                  "module" => string(m.module), "argnames" => names, "decl" => decl, "concrete_args" => conc,
                  "generic" => generic, "isva" => m.isva,
                  "closure_type" => (startswith(string(m.name), "#") ? tstr(Base.unwrap_unionall(m.sig).parameters[1]) : nothing)))
        k = 0
        seen = false
        if mode == "f"
            for mi in Base.specializations(m)
                mi isa Core.MethodInstance || continue
                k += 1
                k > MAX_MI && break
                tt = mi.specTypes
                tu = Base.unwrap_unionall(tt)
                spec = tu isa DataType ? [tstr(p) for p in tu.parameters[2:end]] : String[]
                specc = tu isa DataType ? all(p -> p isa Type && isconcretetype(p), tu.parameters[2:end]) : false
                code, err = read_code(tt, m, mfile)
                d = Dict{String,Any}("kind" => "mi", "method" => key, "spec" => spec, "spec_concrete" => specc && !(tt isa UnionAll),
                                     "source" => "trace")
                if code !== nothing
                    merge!(d, code)
                    for c in code["calls"], a in c["args"]
                    end
                else
                    d["error"] = err
                end
                emit(d)
                nmi += 1
                seen = true
                code === nothing || note_types_from(tt)
            end
        end
        if !seen && (mode == "p3" || !generic)
            # static inference: the declared signature (concrete methods: exact; generic methods at P3: upper bounds)
            tt = generic ? bounded_sig(m) : m.sig
            tt === nothing && continue
            code, err = read_code(tt, m, mfile)
            tu = Base.unwrap_unionall(tt)
            spec = tu isa DataType ? [tstr(p) for p in tu.parameters[2:end]] : String[]
            d = Dict{String,Any}("kind" => "mi", "method" => key, "spec" => spec, "spec_concrete" => !generic,
                                 "source" => "static")
            if code !== nothing
                merge!(d, code)
            else
                d["error"] = err
            end
            emit(d)
            nstatic += 1
            code === nothing || note_types_from(tt)
        end
      catch e
        emit(Dict("kind" => "error", "stage" => "collect", "method" => string(m), "error" => sprint(showerror, e)[1:min(end, 300)]))
      end
    end
    return length(meths), nmi, nstatic
end

function note_types_from(@nospecialize(tt))
    res = try
        Base.code_typed_by_type(tt; optimize = false)
    catch
        return
    end
    isempty(res) && return
    ci = res[1][1]
    ci isa Core.CodeInfo || return
    if ci.slottypes !== nothing
        foreach(note_type!, ci.slottypes)
    end
    if ci.ssavaluetypes isa Vector
        foreach(note_type!, ci.ssavaluetypes)
    end
end

# ----------------------------------------------------------------------------- P3: definitions only, in sandboxes
const SANDBOX_N = Ref(0)
new_sandbox() = (SANDBOX_N[] += 1; Module(Symbol("P3Sandbox", SANDBOX_N[])))

is_def_head(h) = h in (:function, :struct, :abstract, :primitive, :export, :public)
const SAFE_MACROS = Set([Symbol("@inline"), Symbol("@noinline"), Symbol("@propagate_inbounds"), Symbol("@inbounds"),
                         Symbol("@kwdef"), Symbol("@doc"), Symbol("@nospecialize"), Symbol("@assume_effects"),
                         Symbol("@views"), Symbol("@fastmath"), Symbol("@simd"), Symbol("@boundscheck"), Symbol("@static"),
                         Symbol("@enum"), Symbol("@deprecate"), Symbol("@eval")])

function macro_sym(ex)
    m = ex.args[1]
    m isa Symbol && return m
    m isa GlobalRef && return m.name
    if m isa Expr && m.head === :. && length(m.args) == 2
        q = m.args[2]
        return q isa QuoteNode ? q.value : nothing
    end
    return nothing
end

function uses_project_macro(ex, defined_macros)
    found = Ref(false)
    walk(x) = begin
        if x isa Expr
            if x.head === :macrocall
                ms = macro_sym(x)
                if ms !== nothing && !(ms in SAFE_MACROS) && !isdefined(Base, ms) && !isdefined(Core, ms)
                    found[] = true
                    return
                end
            end
            foreach(walk, x.args)
        end
    end
    walk(ex)
    return found[]
end

function p3_definition(ex)
    # returns the definition expression to evaluate, or nothing
    ex isa Expr || return nothing
    h = ex.head
    if h === :macrocall
        ms = macro_sym(ex)
        if ms === Symbol("@doc") || ms == Symbol("@doc_str")
            return p3_definition(ex.args[end])
        end
        ms in SAFE_MACROS || return nothing
        ms === Symbol("@eval") && return nothing
        inner = ex.args[end]
        p3_definition(inner) === nothing && return nothing
        return ex
    end
    h === :function && return ex
    if h === :(=) && length(ex.args) == 2
        lhs = ex.args[1]
        while lhs isa Expr && lhs.head in (:where, :(::))
            lhs = lhs.args[1]
        end
        if lhs isa Expr && lhs.head === :call
            return ex
        end
        return nothing
    end
    h in (:struct, :abstract, :primitive) && return ex
    if h === :const && ex.args[1] isa Expr && ex.args[1].head === :(=)
        rhs = ex.args[1].args[2]
        (rhs isa Number || rhs isa String || rhs isa Symbol || rhs isa QuoteNode) && return ex
    end
    return nothing
end

function p3_file(path, mod, depth, stats, visited)
    depth > 20 && return
    rp = realpath(path)
    rp in visited && return
    push!(visited, rp)
    src = try
        read(rp, String)
    catch
        stats["files_failed"] += 1
        return
    end
    ex = try
        Meta.parseall(src; filename = rp)
    catch e
        stats["files_failed"] += 1
        emit(Dict("kind" => "error", "file" => under_root(rp), "stage" => "parse", "error" => sprint(showerror, e)[1:min(end, 300)]))
        return
    end
    stats["files_analysed"] += 1
    p3_block(ex, mod, rp, depth, stats, visited)
end

function p3_block(ex, mod, file, depth, stats, visited)
    stmts = ex isa Expr && ex.head in (:toplevel, :block) ? ex.args : Any[ex]
    lnn = nothing
    for st in stmts
        if st isa LineNumberNode
            lnn = st
            continue
        end
        st isa Expr || continue
        if st.head === :module
            name = st.args[2]
            sub = try
                Core.eval(mod, Expr(:module, true, name, Expr(:block)))
            catch
                nothing
            end
            sub isa Module || continue
            p3_block(st.args[3], sub, file, depth, stats, visited)
            continue
        end
        if st.head === :call && st.args[1] === :include && length(st.args) == 2 && st.args[2] isa String
            inc = joinpath(dirname(file), st.args[2])
            isfile(inc) && p3_file(inc, mod, depth + 1, stats, visited)
            continue
        end
        if st.head in (:using, :import)
            # standard library only; anything else stays unresolved (P3 does not instantiate dependencies)
            ok = all(st.args) do a
                a isa Expr || return false
                inner = a.head === :(:) ? a.args[1] : a
                inner isa Expr && inner.head === :. && !isempty(inner.args) && string(inner.args[1]) in STDLIBS
            end
            if ok
                try
                    Core.eval(mod, st)
                catch
                end
            else
                stats["unresolved_imports"] += 1
            end
            continue
        end
        d = p3_definition(st)
        d === nothing && continue
        if uses_project_macro(d, nothing)
            stats["skipped_project_macro"] += 1
            continue
        end
        try
            Core.eval(mod, lnn === nothing ? d : Expr(:block, lnn, d))
            stats["definitions_ok"] += 1
        catch e
            stats["definitions_failed"] += 1
        end
    end
end

# ----------------------------------------------------------------------------- main
struct WorkloadExit <: Exception
    code::Int
end

function main()
    status = Dict{String,Any}("kind" => "status", "mode" => MODE, "root" => ROOT, "julia" => string(VERSION))
    if MODE == "p3"
        stats = Dict{String,Any}("files_analysed" => 0, "files_failed" => 0, "definitions_ok" => 0, "definitions_failed" => 0,
                                 "unresolved_imports" => 0, "skipped_project_macro" => 0)
        visited = Set{String}()
        # package entry first (so that included files share its module), then every other file on its own
        proj = joinpath(ROOT, "Project.toml")
        entry = nothing
        if isfile(proj)
            m = match(r"(?m)^name\s*=\s*\"([^\"]+)\"", read(proj, String))
            if m !== nothing && isfile(joinpath(ROOT, "src", m[1] * ".jl"))
                entry = joinpath(ROOT, "src", m[1] * ".jl")
            end
        end
        entry === nothing || p3_file(entry, new_sandbox(), 0, stats, visited)
        files = String[]
        for (dp, dns, fns) in walkdir(ROOT)
            filter!(d -> !startswith(d, "."), dns)
            for fn in fns
                endswith(fn, ".jl") && push!(files, joinpath(dp, fn))
            end
        end
        for f in sort(files)
            realpath(f) in visited && continue
            p3_file(f, new_sandbox(), 0, stats, visited)
        end
        merge!(status, stats)
        status["loaded"] = "stdlib-only"
    else
        status["load"] = "skipped"
        if PKG !== nothing
            try
                Core.eval(Main, Meta.parse("using $(PKG)"))
                status["load"] = "ok"
                push!(PKGMODS, Base.invokelatest(getglobal, Main, Symbol(PKG)))
            catch e
                status["load"] = "failed"
                status["load_error"] = sprint(showerror, e)[1:min(end, 1000)]
            end
        end
        status["tests"] = "not_run"
        pre_globals = Set(names(Main; all = true, imported = true))
        if WORKLOAD !== nothing && isfile(WORKLOAD) && (PKG === nothing || status["load"] == "ok")
            tw = time()
            try
                cd(dirname(WORKLOAD)) do
                    # the test suite runs in Main, as Pkg.test runs it; a call to exit() must not end the process
                    # before the collection, so Main gets its own `exit`
                    Core.eval(Main, :(exit(code::Integer = 0) = throw($(WorkloadExit)(code))))
                    Base.include(Main, WORKLOAD)
                end
                status["tests"] = "passed"
            catch e
                ee = e isa LoadError ? e.error : e
                if ee isa WorkloadExit && ee.code == 0
                    status["tests"] = "passed"
                else
                    status["tests"] = "failed"
                    status["test_error"] = sprint(showerror, e)[1:min(end, 1000)]
                end
            end
            status["test_seconds"] = round(time() - tw, digits = 1)
            # top-level (global) variables the test suite left in Main: their run-time types (`via: trace`). Locals of
            # `@testset` blocks are gone by now and stay untyped (README "Limits").
            ng = 0
            for nm in names(Main; all = true, imported = false)
                nm in pre_globals && continue
                s_nm = string(nm)
                (startswith(s_nm, "#") || s_nm in ("exit", "eval", "include")) && continue
                v = try
                    Base.invokelatest(getglobal, Main, nm)
                catch
                    continue
                end
                (v isa Module || v isa Function || v isa Type) && continue
                T = typeof(v)
                note_type!(T)
                emit(Dict("kind" => "global", "name" => s_nm, "type" => tstr(T), "concrete" => isconcretetype(T)))
                ng += 1
                ng >= 5000 && break
            end
            status["globals_typed"] = ng
        end
        # global constants and variables of the analysed package's modules (e.g. `const TEMP_CLEANUP = Dict(...)`)
        npg = 0
        for m in unique(PKGMODS)
            for nm in names(m; all = true, imported = false)
                s_nm = string(nm)
                startswith(s_nm, "#") && continue
                v = try
                    Base.invokelatest(getglobal, m, nm)
                catch
                    continue
                end
                (v isa Module || v isa Function || v isa Type) && continue
                T = typeof(v)
                note_type!(T)
                emit(Dict("kind" => "global", "name" => s_nm, "module" => string(m), "type" => tstr(T),
                          "concrete" => isconcretetype(T), "const" => isconst(m, nm)))
                npg += 1
                npg >= 20000 && break
            end
        end
        status["package_globals_typed"] = npg
        for m in Base.loaded_modules_array()
            p = try
                pathof(m)
            catch
                nothing
            end
            p !== nothing && under_root(p) !== nothing && push!(PKGMODS, m)
        end
    end
    tc = time()
    nm, nmi, nst = Base.invokelatest(collect_methods, MODE)
    for (s, T) in TYPES_SEEN
        s in TYPEINFO_DONE && continue
        push!(TYPEINFO_DONE, s)
        try
            emit(Base.invokelatest(typeinfo, T))
        catch
        end
    end
    status["methods"] = nm
    status["method_instances"] = nmi
    status["static_inferences"] = nst
    status["collect_seconds"] = round(time() - tc, digits = 1)
    status["seconds"] = round(time() - T0, digits = 1)
    emit(status)
    close(OUTIO)
end

end # module AnalyzerTyper

AnalyzerTyper.main()
