// Case 09: chunk, slide and chunk_by: which source capability each needs, and what is cached.
#include <cstdio>
#include <vector>
#include <forward_list>
#include <sstream>
#include <ranges>
#include <range/v3/view/chunk_by.hpp>
#include <range/v3/range/access.hpp>
#include <flux.hpp>

static long pcalls = 0, reads = 0;
struct Same { bool operator()(int a, int b) const { ++pcalls; return a / 100 == b / 100; } };   // groups of 100
struct Read { int operator()(int x) const { ++reads; return x; } };

template <class R> void caps(const char* n) {
    constexpr bool c = requires(R r) { std::views::chunk(r, 2); };
    constexpr bool s = requires(R r) { std::views::slide(r, 2); };
    constexpr bool g = requires(R r) { std::views::chunk_by(r, Same{}); };
    std::printf("   %-26s chunk=%d slide=%d chunk_by=%d\n", n, (int)c, (int)s, (int)g);
}
int main() {
    std::puts("A. which std adaptors accept which source (requires-expression)");
    caps<std::vector<int>&>("vector (random access)");
    caps<std::forward_list<int>&>("forward_list (forward)");
    caps<std::ranges::istream_view<int>&>("istream_view (input)");
    std::puts("B. chunk_by predicate calls: 5 x begin(), then one full traversal (groups of 100)");
    std::puts("   N        std 5xbegin  std full  rv3 5xbegin  flux 5xfirst  flux full");
    for (int N : {1000, 10000, 100000}) {
        std::vector<int> v(N); for (int i = 0; i < N; ++i) v[i] = i;
        long a, b, c, d, e;
        pcalls = 0; { auto g = v | std::views::chunk_by(Same{}); for (int i = 0; i < 5; ++i) (void)g.begin(); a = pcalls;
          pcalls = 0; long n = 0; for (auto&& grp : g) n += std::ranges::distance(grp); b = pcalls; }
        pcalls = 0; { auto g = v | ranges::views::chunk_by(Same{}); for (int i = 0; i < 5; ++i) (void)ranges::begin(g); c = pcalls; }
        pcalls = 0; { auto g = flux::chunk_by(flux::ref(v), Same{}); for (int i = 0; i < 5; ++i) (void)g.first(); d = pcalls;
          pcalls = 0; long n = 0; g.for_each([&](auto&& grp) { n += flux::count(grp); }); e = pcalls; }
        std::printf("   %-8d %-12ld %-9ld %-12ld %-13ld %ld\n", N, a, b, c, d, e);
    }
    std::puts("C. element reads (through a counting transform) to visit every element of every window/chunk, k=3");
    for (int N : {1000, 10000, 100000}) {
        std::vector<int> v(N); for (int i = 0; i < N; ++i) v[i] = i; long s = 0;
        reads = 0; for (auto&& w : v | std::views::transform(Read{}) | std::views::slide(3)) for (int x : w) s += x; long sl = reads;
        reads = 0; for (auto&& w : v | std::views::transform(Read{}) | std::views::chunk(3)) for (int x : w) s += x;
        std::printf("   N=%-7d slide(3): %ld reads (%.2f per element)   chunk(3): %ld reads\n", N, sl, (double)sl / N, reads);
    }
    std::puts("D. chunk on an input range keeps the shared position in the view: '1..7' | chunk(3)");
    { std::istringstream s("1 2 3 4 5 6 7"); for (auto&& c : std::views::istream<int>(s) | std::views::chunk(3)) { std::printf("  ["); for (int x : c) std::printf(" %d", x); std::printf(" ]"); } std::puts(""); }
}
