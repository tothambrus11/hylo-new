# Smoke test of typed/typer.jl in both modes on a two-function fixture (runs the typer as a subprocess).
using Test
const TYPER = joinpath(@__DIR__, "..", "typed", "typer.jl")
dir = mktempdir()
write(joinpath(dir, "fix.jl"), """
g(xs) = sum(xs)
h(v::Vector{Int}) = g(v) + length(v)
""")
write(joinpath(dir, "work.jl"), "include(joinpath(@__DIR__, \"fix.jl\")); h([1, 2, 3])\n")
julia = joinpath(Sys.BINDIR, "julia")
function readrecs(p)
    [l for l in eachline(p)]
end
@testset "typer modes" begin
    out = joinpath(dir, "f.jsonl")
    run(`$julia --startup-file=no $TYPER f $dir $out - $(joinpath(dir, "work.jl"))`)
    recs = readrecs(out)
    @test any(occursin("\"kind\":\"status\"", r) && occursin("\"tests\":\"passed\"", r) for r in recs)
    @test any(occursin("\"kind\":\"mi\"", r) && occursin("\"spec\":[\"Vector{Int64}\"]", r) && occursin("\"source\":\"trace\"", r) for r in recs)
    @test any(occursin("\"generic\":true", r) && occursin("\"name\":\"g\"", r) for r in recs)
    out3 = joinpath(dir, "p3.jsonl")
    run(`$julia --startup-file=no $TYPER p3 $dir $out3`)
    recs3 = readrecs(out3)
    @test any(occursin("\"source\":\"static\"", r) && occursin("\"spec\":[\"Vector{Int64}\"]", r) for r in recs3)
    @test !any(occursin("\"source\":\"trace\"", r) for r in recs3)
end
