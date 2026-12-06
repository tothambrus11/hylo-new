# Conformance corpus, Julia: vendored-code context idiom (path segment "vendor").
function idiom_I98_vendored_site(v::Vector{Int})
    s = 0
    for x in v  # SITE I98.a
        s += x
    end
    return s
end
