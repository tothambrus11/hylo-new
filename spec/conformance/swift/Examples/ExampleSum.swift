// Conformance corpus, Swift: example-code context idiom under a capitalised "Examples/" segment
// (codebook v2 R-CTX-ROLE: segments match case-insensitively, so code_role = example).

public func idiom_I177_example_dir_capitalised(_ a: [Int]) -> Int {
    var s = 0
    for x in a { s += x }  // SITE I177.a
    return s
}
