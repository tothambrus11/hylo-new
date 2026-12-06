# Conformance corpus, Julia: test-code context idiom (path segment "test").
function idiom_I97_test_code_site(v::Vector{Int})
    s = 0
    for x in v  # SITE I97.a
        s += x
    end
    return s
end
