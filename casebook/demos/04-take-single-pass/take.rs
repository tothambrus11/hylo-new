// Case 04: Rust. next() fuses read and advance, so take(n) never pulls element n+1.
use std::cell::Cell;
use std::io::BufRead;
fn main() {
    let reads = Cell::new(0);
    let mut src = (1..=6).inspect(|_| reads.set(reads.get() + 1));
    let got: Vec<i32> = src.by_ref().take(3).collect();
    println!("A. counting source 1..=6: take(3) gave {:?} after {} reads; next() then gives {:?}", got, reads.get(), src.next());
    let mut lines = std::io::Cursor::new("l1\nl2\nl3\nl4\n").lines();
    let first: Vec<String> = lines.by_ref().take(3).map(|l| l.unwrap()).collect();
    println!("B. lines().by_ref().take(3) = {:?}; the next line is {:?}", first, lines.next().map(|l| l.unwrap()));
    let mut s = (1..=6).inspect(|_| reads.set(reads.get() + 1)); reads.set(0);
    let t: Vec<i32> = s.by_ref().take_while(|&x| x < 3).collect();
    println!("C. take_while(<3) gave {:?} after {} reads; next() gives {:?} (the element that stopped it is consumed)", t, reads.get(), s.next());
}
