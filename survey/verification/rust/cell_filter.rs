use std::cell::Cell;
fn main(){
    let v: Vec<_> = (1..=6).map(Cell::new).collect();
    let evens = v.iter().filter(|x| x.get() % 2 == 0);
    for (i, j) in evens.clone().zip(evens.skip(1)) {
        println!("({}, {})", i.get(), j.get());
        j.set(j.get() + 1);
    }
}
