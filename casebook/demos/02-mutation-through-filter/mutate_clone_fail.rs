fn main() { let mut v = vec![2, 4]; let it = v.iter_mut().filter(|x| **x % 2 == 0); let _c = it.clone(); }
