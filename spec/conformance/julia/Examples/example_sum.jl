# Conformance corpus, Julia: example-code context idiom under a capitalised "Examples/" segment
# (codebook v2 R-CTX-ROLE: segments match case-insensitively, so code_role = example).
function idiom_I177_example_dir_capitalised(v::Vector{Int})
    s = 0
    for x in v  # SITE I177.a
        s += x
    end
    return s
end
