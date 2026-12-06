// Case 06: Rust zip. Capabilities are the intersection of the parts; no positions, so no in-place
// algorithm can run on a zip: sorting parallel arrays goes through a permutation.
use std::collections::LinkedList;
fn main() {
    let a = vec![3, 1, 2]; let l: LinkedList<i32> = [30, 10, 20].into_iter().collect();
    let z = a.iter().zip(l.iter());
    println!("A. zip(vec, list).size_hint() = {:?} (ExactSizeIterator: both parts are)", z.size_hint());
    let r: Vec<_> = a.iter().zip(a.iter()).rev().collect();
    println!("   zip(vec, vec).rev() = {:?}", r);
    let inf = a.iter().zip(0..);
    println!("   zip(vec, 0..).size_hint() = {:?}", inf.size_hint());
    println!("B. sort keys and values together: sort a permutation, then apply it (no zip sort)");
    for n in [1000usize, 10000, 100000] {
        let mut k: Vec<usize> = (0..n).map(|i| (i * 7919) % n).collect();
        let mut v: Vec<i64> = k.iter().map(|&x| -(x as i64)).collect();
        let mut perm: Vec<usize> = (0..n).collect();
        perm.sort_by_key(|&i| k[i]);
        k = perm.iter().map(|&i| k[i]).collect(); v = perm.iter().map(|&i| v[i]).collect();
        let ok = k.windows(2).all(|w| w[0] <= w[1]) && k.iter().zip(&v).all(|(a, b)| *b == -(*a as i64));
        println!("   N={n}: sorted via permutation, pairs kept = {ok}; extra memory = {} indices + 2 new vectors", perm.len());
    }
}
