// Case 16: a generic reverse on a bidirectional, non-random-access collection.
// (1) rs-stl's BidirectionalCollectionExt::reverse, which loops `while s.count() > 1`;
// (2) a reverse by double-ended consumption of std iter_mut(), which needs no positions.
use std::collections::LinkedList;
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
use stl::{BidirectionalCollection, BidirectionalCollectionExt, Collection, ReorderableCollection, Slice, SliceMut, UnsafeSubSequence};

static STEPS: AtomicU64 = AtomicU64::new(0);

/// A view of a Vec that offers only bidirectional steps (no O(1) jump or distance) and counts them.
pub struct Bidi { base: *mut i64, s: usize, e: usize }
unsafe impl Send for Bidi {}
impl Collection for Bidi {
    type Position = usize; type Element = i64;
    type ElementRef<'a> = &'a i64 where Self: 'a;
    type SubSequence = Bidi;
    fn start(&self) -> usize { self.s }
    fn end(&self) -> usize { self.e }
    fn form_next(&self, p: &mut usize) { STEPS.fetch_add(1, Relaxed); *p += 1; }
    fn at(&self, i: &usize) -> &i64 { unsafe { self.unsafe_at(i) } }
    fn slice(&self, from: usize, to: usize) -> Slice<'_, Bidi> { unsafe { Slice::new(self.unsafe_slice(from, to)) } }
}
impl BidirectionalCollection for Bidi { fn form_prior(&self, p: &mut usize) { STEPS.fetch_add(1, Relaxed); *p -= 1; } }
impl ReorderableCollection for Bidi {
    fn swap_at(&mut self, i: &usize, j: &usize) { unsafe { std::ptr::swap(self.base.add(*i), self.base.add(*j)) } }
    fn slice_mut(&mut self, from: usize, to: usize) -> SliceMut<'_, Bidi> { unsafe { SliceMut::new(self.unsafe_slice(from, to)) } }
}
impl UnsafeSubSequence for Bidi {
    unsafe fn unsafe_at<'a>(&self, i: &usize) -> &'a i64 { unsafe { &*self.base.add(*i) } }
    unsafe fn unsafe_slice(&self, from: usize, to: usize) -> Bidi { Bidi { base: self.base, s: from, e: to } }
    unsafe fn set_start(&mut self, p: usize) { self.s = p }
    unsafe fn set_end(&mut self, p: usize) { self.e = p }
}

fn main() {
    println!("position steps (form_next + form_prior) for rs-stl reverse on a bidirectional collection of N elements");
    for n in [1000usize, 10000, 100000] {
        let mut v: Vec<i64> = (0..n as i64).collect();
        let mut c = Bidi { base: v.as_mut_ptr(), s: 0, e: n };
        STEPS.store(0, Relaxed);
        c.reverse();
        let ok = v.iter().rev().copied().eq(0..n as i64);
        println!("   N={n}: {} steps (N^2/4 = {}), reversed correctly = {ok}", STEPS.load(Relaxed), n * n / 4);
    }
    println!("std: reverse a LinkedList in place by double-ended consumption of iter_mut() (no positions)");
    for n in [1000usize, 10000, 100000] {
        let mut l: LinkedList<i64> = (0..n as i64).collect();
        let mut it = l.iter_mut(); let mut pulls = 0u64;
        loop {
            let a = it.next(); if a.is_none() { break; } pulls += 1;
            let b = it.next_back(); if b.is_none() { break; } pulls += 1;
            std::mem::swap(a.unwrap(), b.unwrap());
        }
        let ok = l.iter().rev().copied().eq(0..n as i64);
        println!("   N={n}: {pulls} element pulls, reversed correctly = {ok}");
    }
}
