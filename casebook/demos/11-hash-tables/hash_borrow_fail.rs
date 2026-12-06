use std::collections::HashMap;
fn main() { let mut m = HashMap::new(); m.insert(1, 1); for (k, _) in m.iter() { m.insert(*k + 1, 0); } }
