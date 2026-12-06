// Case 04: take(n) on a single-pass source. Which element does the stream yield next?
#include <cstdio>
#include <sstream>
#include <ranges>
#include <range/v3/view/istream.hpp>
#include <range/v3/view/take.hpp>
#include <range/v3/view/drop.hpp>
#include <flux.hpp>

int next_in(std::istream& s) { int x = -1; s >> x; return x; }

int main() {
    std::puts("A. stream '1 2 3 4 5 6': take 3 in a range-for loop, then read the next value from the stream");
    { std::istringstream s("1 2 3 4 5 6"); for (int x : std::views::istream<int>(s) | std::views::take(3)) (void)x;
      std::printf("   std::views::take             -> next value %d\n", next_in(s)); }
    { std::istringstream s("1 2 3 4 5 6"); for (int x : ranges::views::take(ranges::istream<int>(s), 3)) (void)x;
      std::printf("   range-v3 views::take         -> next value %d\n", next_in(s)); }
    { std::istringstream s("1 2 3 4 5 6"); for (int x : flux::take(flux::from_istream<int>(s), 3)) (void)x;
      std::printf("   flux::take (range-for)       -> next value %d\n", next_in(s)); }
    { std::istringstream s("1 2 3 4 5 6"); flux::take(flux::from_istream<int>(s), 3).for_each([](int) {});
      std::printf("   flux::take (for_each)        -> next value %d\n", next_in(s)); }
    { std::istringstream s("1 2 3 4 5 6"); auto t = flux::take(flux::from_istream<int>(s), 3);
      for (auto c = t.first(); !t.is_last(c); t.inc(c)) (void)t[c];
      std::printf("   flux::take (cursor loop)     -> next value %d\n", next_in(s)); }
    { std::istringstream s("1 2 3 4 5 6"); auto it = std::views::istream<int>(s);
      auto b = std::ranges::begin(it); for (int i = 0; i < 3; ++i) { (void)*b; if (i < 2) ++b; }
      std::printf("   hand loop, no ++ after last  -> next value %d (the view still holds %d)\n", next_in(s), *b); }
    std::puts("B. drop 2 then take 2 with std views, then read from the stream");
    { std::istringstream s("1 2 3 4 5 6"); for (int x : std::views::istream<int>(s) | std::views::drop(2) | std::views::take(2)) std::printf("   got %d\n", x);
      std::printf("   -> next value %d\n", next_in(s)); }
}
