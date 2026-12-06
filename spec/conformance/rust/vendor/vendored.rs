//! Conformance corpus, Rust: vendored-code context idiom (path segment "vendor").
#![allow(non_snake_case, dead_code)]
pub fn idiom_I98_vendored_site(v: &Vec<i32>) -> i32 {
    let mut s = 0;
    for &x in v { // SITE I98.a
        s += x;
    }
    s
}
