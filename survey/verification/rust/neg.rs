fn de<I: DoubleEndedIterator>(_: &I) {}
fn es<I: ExactSizeIterator>(_: &I) {}
fn main(){ es(&(0..=3i32)); }
