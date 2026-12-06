//! Conformance corpus, Rust: example-code context idiom under a capitalised "Examples/" segment
//! (codebook v2 R-CTX-ROLE: segments match case-insensitively, so code_role = example).
#![allow(non_snake_case)]

pub fn idiom_I177_example_dir_capitalised(v: &Vec<i32>) -> i32 {
    let mut s = 0;
    for &x in v { // SITE I177.a
        s += x;
    }
    s
}
