// Case 02: Rust. Each element is tested once per traversal; a traversal cannot be repeated
// on the same iterator, and a mutable filter iterator cannot be cloned.
fn main() {
    let mut v = vec![2, 4, 6, 8];
    let mut n = 0;
    for x in v.iter_mut().filter(|x| **x % 2 == 0) { *x += 1; n += 1; }
    println!("A. one traversal flipping every visited element: visited {n} of 4");
    let again: Vec<_> = v.iter().filter(|x| **x % 2 == 0).collect();
    println!("B. a second traversal must re-borrow the source: {:?}", again);
    let mut w = vec![2, 4, 6, 8];
    let mut it = w.iter_mut().filter(|x| **x % 2 == 0);
    let a = it.next().unwrap(); *a += 1;          // front element flipped
    let back: Vec<i32> = it.rev().map(|x| *x).collect();
    println!("C. double-ended consumption after flipping the front: back half yields {:?} (no element seen twice)", back);
}
