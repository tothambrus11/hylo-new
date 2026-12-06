//! Conformance corpus, Rust implementations (checked with rustc 1.97, edition 2021).
//! One idiom per function; `SITE <id>.<record>` marks the line of each site's anchor token
//! (schema.md section 2.2); `NOSITE <id>` marks traps; `HELPER-SITE` marks sites of helper
//! functions that the comparison ignores. Functions take `&Vec<T>` rather than `&[T]` so
//! that the source structure is the growable array, as in the other languages (a `&[T]`
//! parameter is a `slice_view`). Context idioms: I97 is the `#[cfg(test)]` module at the end;
//! I98 is in vendor/vendored.rs; I99 in gen/generated_sum.rs.
#![allow(non_snake_case, dead_code, clippy::ptr_arg, clippy::needless_range_loop)]

use std::collections::{BTreeMap, BTreeSet, HashMap, LinkedList};
use std::io::BufRead;

#[derive(Clone, Debug)]
pub struct Rec {
    pub key: i32,
    pub id: i32,
}

pub fn idiom_I01_sum_int(v: &Vec<i32>) -> i32 {
    v.iter().sum() // SITE I01.a
}

pub fn idiom_I02_fold_float_closure(v: &Vec<f64>) -> f64 {
    v.iter().fold(0.0, |acc, &x| acc * 0.5 + x) // SITE I02.a
}

pub fn idiom_I03_count_if(v: &Vec<i32>) -> usize {
    v.iter().filter(|&&x| x > 0).count() // SITE I03.a
}

pub fn idiom_I04_find_element(v: &Vec<i32>, t: i32) -> i32 {
    v.iter().copied().find(|&x| x > t).unwrap_or(0) // SITE I04.a
}

pub fn idiom_I05_find_index_returned(v: &Vec<i32>) -> Option<usize> {
    v.iter().position(|&x| x < 0) // SITE I05.a
}

pub fn idiom_I06_find_then_erase(v: &mut Vec<i32>, x: i32) {
    if let Some(i) = v.iter().position(|&y| y == x) { // SITE I06.a
        v.remove(i); // SITE I06.b
    }
}

pub fn idiom_I07_any_negative(v: &Vec<i32>) -> bool {
    v.iter().any(|&x| x < 0) // SITE I07.a
}

pub fn idiom_I08_contains_value(v: &Vec<i32>, x: i32) -> bool {
    v.contains(&x) // SITE I08.a
}

pub fn idiom_I09_min_value(v: &Vec<i32>) -> Option<i32> {
    v.iter().min().copied() // SITE I09.a
}

pub fn idiom_I10_max_by_key(v: &Vec<Rec>) -> Option<Rec> {
    v.iter().max_by_key(|r| r.key).cloned() // SITE I10.a
}

pub fn idiom_I11_sort_ints_in_place(v: &mut Vec<i32>) {
    v.sort_unstable(); // SITE I11.a
}

pub fn idiom_I12_stable_sort_by_key(v: &mut Vec<Rec>) {
    v.sort_by_key(|r| r.key); // SITE I12.a
}

pub fn idiom_I13_sorted_copy(v: &Vec<i32>) -> Vec<i32> {
    let mut c = v.clone();
    c.sort_unstable(); // SITE I13.a
    c
}

pub fn idiom_I14_binary_search_contains(v: &Vec<i32>, x: i32) -> bool {
    v.binary_search(&x).is_ok() // SITE I14.a
}

pub fn idiom_I15_sorted_insert(v: &mut Vec<i32>, x: i32) {
    let i = v.partition_point(|&y| y < x); // SITE I15.a
    v.insert(i, x); // SITE I15.b
}

pub fn idiom_I16_reverse_in_place(v: &mut Vec<i32>) {
    v.reverse(); // SITE I16.a
}

pub fn idiom_I17_reverse_view_loop(v: &Vec<i32>) -> f64 {
    let mut s = 0.0;
    for &x in v.iter().rev() { // SITE I17.a
        s = s * 0.5 + x as f64;
    }
    s
}

pub fn idiom_I18_reverse_copy(v: &Vec<i32>) -> Vec<i32> {
    v.iter().rev().copied().collect() // SITE I18.a
}

pub fn idiom_I19_rotate_left_k(v: &mut Vec<i32>, k: usize) {
    v.rotate_left(k); // SITE I19.a
}

pub fn idiom_I21_dedup_adjacent_in_place(v: &mut Vec<i32>) {
    v.dedup(); // SITE I21.a
}

pub fn idiom_I22_retain_if(v: &mut Vec<i32>) {
    v.retain(|&x| x >= 0); // SITE I22.a
}

pub fn idiom_I24_fill_zero(v: &mut Vec<i32>) {
    v.fill(0); // SITE I24.a
}

pub fn idiom_I25_append_all(b: &mut Vec<i32>, a: &Vec<i32>) {
    b.extend_from_slice(a); // SITE I25.a
}

pub fn idiom_I26_zip_dot_int(a: &Vec<i32>, b: &Vec<i32>) -> i32 {
    a.iter().zip(b).map(|(x, y)| x * y).sum() // SITE I26.a
}

pub fn idiom_I27_zip_with_infinite_counter(v: &Vec<i32>) -> Vec<(i32, i32)> {
    v.iter().copied().zip(1..).collect() // SITE I27.a
}

pub fn idiom_I28_zip_reverse_loop(a: &Vec<i32>, b: &Vec<i32>) -> f64 {
    let mut s = 0.0;
    for (x, y) in a.iter().zip(b).rev() { // SITE I28.a
        s = s * 0.5 + (x * y) as f64;
    }
    s
}

pub fn idiom_I29_enumerate_loop(v: &Vec<i32>) -> i64 {
    let mut s = 0i64;
    for (i, &x) in v.iter().enumerate() { // SITE I29.a
        s += i as i64 * x as i64;
    }
    s
}

pub fn idiom_I30_take_from_infinite() -> Vec<i64> {
    (1i64..).map(|x| x * x).take(10).collect() // SITE I30.a
}

pub fn idiom_I31_step_by_2_sum(v: &Vec<i32>) -> i32 {
    v.iter().step_by(2).sum() // SITE I31.a
}

pub fn idiom_I32_chunks_sum(v: &Vec<i32>) -> Vec<i32> {
    v.chunks(3)
        .map(|c| c.iter().sum::<i32>()) // SITE I32.b
        .collect() // SITE I32.a
}

pub fn idiom_I33_adjacent_diffs(v: &Vec<i32>) -> Vec<i32> {
    v.windows(2).map(|w| w[1] - w[0]).collect() // SITE I33.a
}

pub fn idiom_I34_moving_sum_k(v: &Vec<i32>, k: usize) -> Vec<i32> {
    v.windows(k)
        .map(|w| w.iter().sum::<i32>()) // SITE I34.b
        .collect() // SITE I34.a
}

pub fn idiom_I35_flatten_nested(vv: &Vec<Vec<i32>>) -> Vec<i32> {
    vv.concat() // SITE I35.a
}

pub fn idiom_I36_count_runs(v: &Vec<i32>) -> usize {
    v.chunk_by(|a, b| a == b).count() // SITE I36.a
}

pub fn idiom_I37_concat_loop(a: &Vec<i32>, b: &Vec<i32>) -> f64 {
    let mut s = 0.0;
    for &x in a.iter().chain(b) { // SITE I37.a
        s = s * 0.5 + x as f64;
    }
    s
}

pub fn idiom_I38_filter_map_collect(v: &Vec<i32>) -> Vec<i32> {
    v.iter().filter(|&&x| x % 2 == 0).map(|&x| x * x).collect() // SITE I38.a
}

pub fn idiom_I39_lazy_multi_use(v: &Vec<i32>) -> (usize, i32) {
    let f = v.iter().filter(|&&x| x % 2 == 0); // SITE I39.a
    let c = f.clone().count();
    let s: i32 = f.sum();
    (c, s)
}

pub fn idiom_I41_lazy_filter_reversed_loop(v: &Vec<i32>) -> f64 {
    let mut s = 0.0;
    for &x in v.iter().filter(|&&x| x > 0).rev() { // SITE I41.a
        s = s * 0.5 + x as f64;
    }
    s
}

pub fn idiom_I42_lazy_local_single_use(v: &Vec<i32>) -> f64 {
    let evens = v.iter().filter(|&&x| x % 2 == 0);
    let mut s = 0.0;
    for &x in evens { // SITE I42.a
        s = s * 0.5 + x as f64;
    }
    s
}

pub fn idiom_I43_lazy_returned(v: &Vec<i32>) -> impl Iterator<Item = i32> + '_ {
    v.iter().map(|&x| x * x) // SITE I43.a
}

fn project_helper<'a, I: Iterator<Item = &'a i32>>(it: I) -> i32 {
    it.sum() // HELPER-SITE (belongs to project_helper, not compared)
}

pub fn idiom_I44_lazy_passed_unknown(v: &Vec<i32>) -> i32 {
    project_helper(v.iter().filter(|&&x| x > 0)) // SITE I44.a
}

pub fn idiom_I45_lazy_passed_library(v: &Vec<i32>) -> i32 {
    v.iter().filter(|&&x| x > 0).sum() // SITE I45.a
}

pub fn idiom_I46_foreach_sum(v: &Vec<i32>) -> i32 {
    let mut s = 0;
    for &x in v { // SITE I46.a
        s += x;
    }
    s
}

pub fn idiom_I47_foreach_break_find(v: &Vec<i32>, t: i32) -> i32 {
    let mut r = -1;
    for &x in v { // SITE I47.a
        if x > t {
            r = x;
            break;
        }
    }
    r
}

pub fn idiom_I48_index_loop_read(a: &Vec<i32>) -> i32 {
    let mut s = 0;
    for i in 0..a.len() { // SITE I48.a
        s += a[i];
    }
    s
}

pub fn idiom_I49_index_loop_lockstep(a: &Vec<i32>, c: &mut Vec<i32>, b: &Vec<i32>) {
    for i in 0..a.len() { // SITE I49.a
        c[i] = a[i] + b[i];
    }
}

pub fn idiom_I50_index_loop_stride(a: &Vec<i32>) -> i32 {
    let mut s = 0;
    for i in (0..a.len()).step_by(3) { // SITE I50.a
        s += a[i];
    }
    s
}

pub fn idiom_I51_index_loop_backward(a: &Vec<i32>, out: &mut Vec<i32>) {
    for i in (0..a.len()).rev() { // SITE I51.a
        out.push(a[i]);
    }
}

pub fn idiom_I52_palindrome_two_index(a: &Vec<i32>) -> bool {
    let (mut i, mut j) = (0, a.len());
    while i + 1 < j { // SITE I52.a
        if a[i] != a[j - 1] {
            return false;
        }
        i += 1;
        j -= 1;
    }
    true
}

pub fn idiom_I53_neighbors_diff_loop(a: &Vec<i32>, out: &mut Vec<i32>) {
    for i in 1..a.len() { // SITE I53.a
        out.push(a[i] - a[i - 1]);
    }
}

pub fn idiom_I54_hand_binary_search(a: &Vec<i32>, x: i32) -> bool {
    let (mut lo, mut hi) = (0, a.len());
    while lo < hi { // SITE I54.a
        let mid = lo + (hi - lo) / 2;
        if a[mid] == x {
            return true;
        }
        if a[mid] < x {
            lo = mid + 1;
        } else {
            hi = mid;
        }
    }
    false
}

pub fn idiom_I55_compaction_two_cursor(a: &mut Vec<i32>) -> usize {
    let mut w = 0;
    for r in 0..a.len() { // SITE I55.a
        if a[r] != 0 {
            a[w] = a[r];
            w += 1;
        }
    }
    w
}

pub fn idiom_I56_nested_arrays_sum(m: &Vec<Vec<i32>>) -> i32 {
    let mut s = 0;
    for i in 0..m.len() { // SITE I56.a
        for j in 0..m[i].len() { // SITE I56.b
            s += m[i][j];
        }
    }
    s
}

pub fn idiom_I57_dense_storage_order(a: &Vec<i32>, cols: usize) -> i32 {
    let rows = a.len() / cols;
    let mut s = 0;
    for i in 0..rows { // SITE I57.a
        for j in 0..cols {
            s += a[i * cols + j];
        }
    }
    s
}

pub fn idiom_I58_dense_cross_order(a: &Vec<i32>, cols: usize) -> i32 {
    let rows = a.len() / cols;
    let mut s = 0;
    for j in 0..cols { // SITE I58.a
        for i in 0..rows {
            s += a[i * cols + j];
        }
    }
    s
}

pub fn idiom_I59_erase_while_iterating(v: &mut Vec<i32>) {
    let mut i = 0;
    while i < v.len() { // SITE I59.a
        if v[i] < 0 {
            v.remove(i);
        } else {
            i += 1;
        }
    }
}

pub fn idiom_I60_insert_dup_index(v: &mut Vec<i32>) {
    let mut i = 0;
    while i < v.len() { // SITE I60.a
        if v[i] < 0 {
            let x = v[i];
            v.insert(i + 1, x);
            i += 2;
        } else {
            i += 1;
        }
    }
}

pub fn idiom_I62_mean_variance_twice(v: &Vec<f64>) -> f64 {
    let n = v.len() as f64; // SITE I62.a
    let mut m = 0.0;
    for &x in v { // SITE I62.b
        m += x;
    }
    m /= n;
    let mut s = 0.0;
    for &x in v { // SITE I62.c
        s += (x - m) * (x - m);
    }
    s / n
}

pub fn idiom_I63_len_bound_absorbed(a: &Vec<i32>) -> i32 {
    let n = a.len();
    let mut s = 0;
    for i in 0..n { // SITE I63.a
        s += a[i];
    }
    s
}

pub fn idiom_I64_cursor_loop_explicit(v: &Vec<i32>) -> i32 {
    let mut s = 0;
    let mut it = v.iter();
    while let Some(&x) = it.next() { // SITE I64.a
        s += x;
    }
    s
}

pub fn idiom_I66_subrange_sum_const_ends(v: &Vec<i32>) -> i32 {
    v[1..v.len() - 1].iter().sum() // SITE I66.a
}

pub fn idiom_I67_kth_character(s: &str, k: usize) -> Option<char> {
    s.chars().nth(k) // SITE I67.a
}

pub fn idiom_I68_insertion_sort(a: &mut Vec<i32>) {
    for i in 1..a.len() { // SITE I68.a
        let key = a[i];
        let mut j = i;
        while j > 0 && a[j - 1] > key { // SITE I68.b
            a[j] = a[j - 1];
            j -= 1;
        }
        a[j] = key;
    }
}

fn c_sum(p: *const i32, n: usize) -> i32 {
    // SAFETY: callers pass a pointer and length taken from one live slice.
    let s = unsafe { std::slice::from_raw_parts(p, n) };
    s.iter().sum() // HELPER-SITE (belongs to c_sum, not compared)
}

pub fn idiom_I69_pass_to_c_api(v: &Vec<i32>) -> i32 {
    c_sum(v.as_ptr(), v.len()) // SITE I69.a
}

pub fn idiom_I70_collect_refs(v: &Vec<i32>) -> Vec<&i32> {
    v.iter().filter(|&&x| x > 0).collect() // SITE I70.a
}

pub fn idiom_I72_compare_substring_positions(s: &str) -> bool {
    s.find("ab") < s.find("cd") // SITE I72.a I72.b
}

pub fn idiom_I73_string_contains_char(s: &str, c: char) -> bool {
    s.contains(c) // SITE I73.a
}

pub fn idiom_I74_sorted_intersection(a: &BTreeSet<i32>, b: &BTreeSet<i32>) -> Vec<i32> {
    a.intersection(b).copied().collect() // SITE I74.a
}

pub fn idiom_I77_recursive_sum(s: &[i32]) -> i32 {
    if s.is_empty() {
        0
    } else {
        s[0] + idiom_I77_recursive_sum(&s[1..]) // SITE I77.a
    }
}

pub fn idiom_I78_recursive_max_split(s: &[i32]) -> i32 {
    if s.len() == 1 {
        return s[0];
    }
    let (l, r) = s.split_at(s.len() / 2);
    idiom_I78_recursive_max_split(l).max(idiom_I78_recursive_max_split(r)) // SITE I78.a
}

pub fn idiom_I79_broadcast_axpy_inplace(a: f64, x: &Vec<f64>, y: &mut Vec<f64>) {
    for (yi, &xi) in y.iter_mut().zip(x) { // SITE I79.a
        *yi += a * xi;
    }
}

pub fn idiom_I80_broadcast_scalar_map(v: &Vec<i32>) -> Vec<i32> {
    v.iter().map(|&x| x + 1).collect() // SITE I80.a
}

pub fn idiom_I81_skip_absent_sum(v: &Vec<Option<i32>>) -> i32 {
    v.iter().flatten().sum() // SITE I81.a
}

pub fn idiom_I84_ntuple_map(a: [i32; 3]) -> [i32; 3] {
    a.map(|x| 2 * x) // SITE I84.a
}

pub fn idiom_I85_option_map_trap(o: Option<i32>) -> Option<i32> {
    o.map(|x| x * 2) // NOSITE I85
}

pub fn idiom_I86_keyed_lookup_trap(m: &HashMap<i32, i32>, k: i32) -> i32 {
    m.get(&k).copied().unwrap_or(0) // NOSITE I86
}

pub fn idiom_I87_find_in_hashmap(m: &HashMap<i32, i32>, t: i32) -> i32 {
    m.iter().find(|(_, &val)| val > t).map(|(&k, _)| k).unwrap_or(-1) // SITE I87.a
}

pub fn idiom_I88_hashmap_values_sum_loop(m: &HashMap<i32, i32>) -> i32 {
    let mut s = 0;
    for (_, &val) in m { // SITE I88.a
        s += val;
    }
    s
}

pub fn idiom_I89_sorted_map_keys(m: &BTreeMap<i32, i32>) -> Vec<i32> {
    m.keys().copied().collect() // SITE I89.a
}

pub fn idiom_I90_list_sum(l: &LinkedList<i32>) -> i32 {
    l.iter().sum() // SITE I90.a
}

pub fn idiom_I91_io_count_nonempty<R: BufRead>(reader: R) -> usize {
    reader.lines().filter(|l| matches!(l, Ok(s) if s != "")).count() // SITE I91.a
}

pub fn idiom_I92_macro_argument_all(v: &Vec<i32>) {
    assert!(v.iter().all(|&x| x > 0)); // SITE I92.a
}

macro_rules! sum_all {
    ($v:expr, $acc:ident) => {
        for x in $v.iter() { // SITE I93.a
            $acc += x;
        }
    };
}

pub fn idiom_I93_macro_body_loop(a: &Vec<i32>, b: &Vec<i32>) -> i32 {
    let mut s = 0;
    sum_all!(a, s);
    sum_all!(b, s);
    s
}

pub fn gsum<S: AsRef<[i32]>>(s: S) -> i32 {
    let mut t = 0;
    for &x in s.as_ref() { // SITE I94.a
        t += x;
    }
    t
}

pub fn idiom_I94_generic_overconstrained(v: &Vec<i32>) -> i32 {
    gsum(v) // SITE I94.i
}

pub fn idiom_I101_index_write_single(v: &mut Vec<i32>, k: usize, x: i32) {
    v[k] = x; // SITE I101.a
}

pub fn idiom_I102_swap_two(v: &mut Vec<i32>, i: usize, j: usize) {
    v.swap(i, j); // SITE I102.a
}

pub fn idiom_I103_slice_variable_sum(v: &Vec<i32>, i: usize, j: usize) -> i32 {
    v[i..j].iter().sum() // SITE I103.a
}

pub fn idiom_I104_back_access(v: &Vec<i32>) -> Option<i32> {
    v.last().copied() // SITE I104.a
}

pub fn idiom_I105_prealloc_then_fill(a: &Vec<f64>) -> Vec<f64> {
    let mut out = vec![0.0; a.len()]; // SITE I105.a
    for i in 0..a.len() { // SITE I105.b
        out[i] = a[i] * 2.0;
    }
    out
}

pub fn idiom_I106_pop_back(v: &mut Vec<i32>) -> Option<i32> {
    v.pop() // SITE I106.a
}

pub fn idiom_I107_push_back(v: &mut Vec<i32>, x: i32) {
    v.push(x); // SITE I107.a
}

pub fn idiom_I109_nested_pairs_loop(a: &Vec<i32>, t: i32) -> usize {
    let mut n = 0;
    for i in 0..a.len() { // SITE I109.a
        for j in i + 1..a.len() { // SITE I109.b
            if a[i] + a[j] == t {
                n += 1;
            }
        }
    }
    n
}

pub fn idiom_I110_is_empty_check(v: &Vec<i32>) -> i32 {
    if v.is_empty() { // SITE I110.a
        0
    } else {
        1
    }
}

#[cfg(test)]
mod tests {
    pub fn idiom_I97_test_code_site(v: &Vec<i32>) -> i32 {
        let mut s = 0;
        for &x in v { // SITE I97.a
            s += x;
        }
        s
    }

    #[test]
    fn runs() {
        assert_eq!(idiom_I97_test_code_site(&vec![1, 2, 3]), 6);
    }
}
