f(v::Vector{Union{Missing,Int}}) = sum(skipmissing(v); init = 0)
