// Case 03: reverse of filter. Counts predicate calls for a full traversal.
#include <cstdio>
#include <vector>
#include <ranges>
#include <sstream>
#include <range/v3/view/filter.hpp>
#include <range/v3/view/reverse.hpp>
#include <range/v3/range/access.hpp>
#include <flux.hpp>

static long calls = 0;
struct Sel { bool operator()(int x) const { ++calls; return x % 10 == 0; } };

int main() {
    std::puts("A. full traversal, 1 element in 10 passes; predicate calls (N elements)");
    std::puts("   N        std fwd   std rev   rv3 rev   flux fwd  flux rev(for)  flux rev(for_each)");
    for (int N : {1000, 10000, 100000}) {
        std::vector<int> v(N); for (int i = 0; i < N; ++i) v[i] = i + 1;
        long s = 0, a, b, c, d, e, f;
        calls = 0; for (int x : v | std::views::filter(Sel{})) s += x; a = calls;
        calls = 0; for (int x : v | std::views::filter(Sel{}) | std::views::reverse) s += x; b = calls;
        calls = 0; { auto r = v | ranges::views::filter(Sel{}) | ranges::views::reverse; for (int x : r) s += x; } c = calls;
        calls = 0; for (int x : flux::filter(flux::ref(v), Sel{})) s += x; d = calls;
        calls = 0; for (int x : flux::reverse(flux::filter(flux::ref(v), Sel{}))) s += x; e = calls;
        calls = 0; flux::reverse(flux::filter(flux::ref(v), Sel{})).for_each([&](int x) { s += x; }); f = calls;
        std::printf("   %-8d %-9ld %-9ld %-9ld %-9ld %-14ld %ld\n", N, a, b, c, d, e, f);
    }
    std::puts("B. rejected prefix of P elements, then 10 passing elements; reverse traversal");
    std::puts("   P        std rev   rv3 rev   flux rev(for)  flux rev(for_each)  flux rev(first/is_last/inc loop)  flux zip(rev,iota).for_each");
    for (int P : {1000, 10000, 100000}) {
        std::vector<int> v(P, 1); for (int i = 0; i < 10; ++i) v.push_back(10);
        long s = 0, b, c, e, f, g, h;
        calls = 0; flux::zip(flux::reverse(flux::filter(flux::ref(v), Sel{})), flux::ints()).for_each([&](auto p) { s += std::get<0>(p); }); h = calls;
        calls = 0; { auto r = flux::reverse(flux::filter(flux::ref(v), Sel{}));
          for (auto cur = r.first(); !r.is_last(cur); r.inc(cur)) s += r[cur]; } g = calls;
        calls = 0; for (int x : v | std::views::filter(Sel{}) | std::views::reverse) s += x; b = calls;
        calls = 0; { auto r = v | ranges::views::filter(Sel{}) | ranges::views::reverse; for (int x : r) s += x; } c = calls;
        calls = 0; for (int x : flux::reverse(flux::filter(flux::ref(v), Sel{}))) s += x; e = calls;
        calls = 0; flux::reverse(flux::filter(flux::ref(v), Sel{})).for_each([&](int x) { s += x; }); f = calls;
        std::printf("   %-8d %-9ld %-9ld %-14ld %-19ld %-33ld %ld\n", P, b, c, e, f, g, h);
    }
    std::puts("C. single-pass sources cannot be reversed in C++ ranges");
    using IV = std::ranges::basic_istream_view<int, char>;
    std::printf("   bidirectional_range<istream_view<int>> = %d; forward_range = %d\n",
                (int)std::ranges::bidirectional_range<IV>, (int)std::ranges::forward_range<IV>);
}
