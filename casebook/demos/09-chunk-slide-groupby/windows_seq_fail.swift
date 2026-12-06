@main struct M { static func main() { let s = sequence(first: 0) { $0 < 5 ? $0 + 1 : nil }; _ = s.windows(ofCount: 2) } }
