// Conformance corpus, Swift: test-code context idiom (path segment "Tests").
public func idiom_I97_test_code_site(_ a: [Int]) -> Int {
    var s = 0
    for x in a {  // SITE I97.a
        s += x
    }
    return s
}
