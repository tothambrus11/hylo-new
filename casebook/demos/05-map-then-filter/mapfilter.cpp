// Case 05: transform followed by filter. Counts calls of the transformation.
#include <cstdio>
#include <vector>
#include <ranges>
#include <range/v3/view/transform.hpp>
#include <range/v3/view/filter.hpp>
#include <range/v3/view/cache1.hpp>
#include <flux.hpp>

static long fcalls = 0;
struct Sq { int operator()(int x) const { ++fcalls; return x * x; } };
struct Even { bool operator()(int x) const { return x % 2 == 0; } };

int main() {
    std::puts("transformation calls for a full traversal; half the elements pass (N elements, K = N/2 pass)");
    std::puts("   N        std       range-v3  rv3+cache1  flux(for)  flux(for_each)");
    for (int N : {1000, 10000, 100000}) {
        std::vector<int> v(N); for (int i = 0; i < N; ++i) v[i] = i;
        long s = 0, a, b, c, d, e;
        fcalls = 0; for (int x : v | std::views::transform(Sq{}) | std::views::filter(Even{})) s += x; a = fcalls;
        fcalls = 0; { auto r = v | ranges::views::transform(Sq{}) | ranges::views::filter(Even{}); for (int x : r) s += x; } b = fcalls;
        fcalls = 0; { auto r = v | ranges::views::transform(Sq{}) | ranges::views::cache1 | ranges::views::filter(Even{}); for (int x : r) s += x; } c = fcalls;
        fcalls = 0; for (int x : flux::ref(v).map(Sq{}).filter(Even{})) s += x; d = fcalls;
        fcalls = 0; flux::ref(v).map(Sq{}).filter(Even{}).for_each([&](int x) { s += x; }); e = fcalls;
        std::printf("   %-8d %-9ld %-9ld %-11ld %-10ld %ld\n", N, a, b, c, d, e);
    }
    std::puts("   (std::views::cache_latest, the C++26 remedy, is not in libstdc++ 13: not run)");
}
