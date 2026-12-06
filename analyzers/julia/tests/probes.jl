# Probes cited by spec/tables/julia.additions.json and analyzers/julia/README.md (status V-table).
# Run: julia --startup-file=no analyzers/julia/tests/probes.jl
using Test
@testset "julia.additions.json probes" begin
    @test typeof(x^2 for x in 1:3) <: Base.Generator
    g = (x for x in 1:3 if isodd(x))
    @test typeof(g) <: Base.Generator && typeof(g.iter) <: Base.Iterators.Filter
    @test occursin("setindex!", string(Meta.lower(Main, :(a[i] = x))))
    @test occursin("getindex", string(Meta.lower(Main, :(a[i]))))
    @test popat!([1, 2, 3], 2) == 2
    @test startswith(string(typeof(Iterators.filter(iseven, [1]))), "Base.Iterators.Filter{")
    @test startswith(string(typeof(skipmissing([1, missing]))), "Base.SkipMissing{")
    @test StepRangeLen <: AbstractRange && LinRange <: AbstractRange
    @test string(NTuple{3,Int64}) == "Tuple{Int64, Int64, Int64}"   # printed form: the F front end respells it NTuple{3, Int64}
    @test typeof(keys(Dict(1 => 2))) <: Base.KeySet
    @test typeof(values(Dict(1 => 2))) <: Base.ValueIterator
    @test isconcretetype(Vector{Int}) && isconcretetype(Vector{Real}) && !isconcretetype(AbstractVector{Int}) && !isconcretetype(Vector)
    @test typeof(eachindex([1, 2])) == Base.OneTo{Int64}
    @test typeof(axes([1 2; 3 4], 1)) == Base.OneTo{Int64}
    @test typeof(zeros(3)) == Vector{Float64}
end
