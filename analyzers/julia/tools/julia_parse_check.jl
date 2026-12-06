# For each file path read from stdin, report whether Julia's own parser (JuliaSyntax, Base in 1.13)
# accepts the whole file: prints "<ok|error>\t<path>\t<first error line or 0>".
# Run: julia --startup-file=no julia_parse_check.jl < paths.txt
for path in eachline(stdin)
    src = try
        read(path, String)
    catch
        println("unreadable\t", path, "\t0"); continue
    end
    ex = try
        Meta.parseall(src; filename = path)
    catch e
        println("error\t", path, "\t0"); continue
    end
    bad = 0
    stack = Any[ex]
    lastline = 0
    while !isempty(stack)
        x = pop!(stack)
        if x isa Expr
            if x.head === :error || x.head === :incomplete
                bad = lastline
                break
            end
            for a in x.args
                a isa LineNumberNode && (lastline = a.line)
                push!(stack, a)
            end
        end
    end
    println(bad == 0 && !(ex isa Expr && any(a -> a isa Expr && a.head in (:error, :incomplete), ex.args)) ? "ok" : "error", "\t", path, "\t", bad)
end
