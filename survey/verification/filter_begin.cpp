// Counts predicate calls when begin()/first() is called repeatedly on a filter
// whose only passing element is the last one. Compares std::views::filter (cached)
// with released Flux filter (uncached) and a reverse over each.
#include <ranges>
#include <vector>
#include <cstdio>
#include <iterator>
#include <flux.hpp>

static long calls = 0;
struct Pred { bool operator()(int x) const { ++calls; return x == 1; } };

int main() {
    const int n = 10000, reps = 100;
    std::vector<int> v(n, 0); v.back() = 1;

    // std::views::filter: repeated begin()
    {
        auto f = v | std::views::filter(Pred{});
        calls = 0;
        long sink = 0;
        for (int r = 0; r < reps; ++r) sink += *f.begin();
        std::printf("std filter_view: %d begin() calls -> %ld predicate calls (sink %ld)\n", reps, calls, sink);
        // copying the view drops the cache (non-propagating-cache)
        calls = 0;
        for (int r = 0; r < reps; ++r) { auto g = f; sink += *g.begin(); }
        std::printf("std filter_view copied each time: %d begin() -> %ld predicate calls\n", reps, calls);
    }
    // std reverse over filter: repeated begin()
    {
        auto f = v | std::views::filter(Pred{}) | std::views::reverse;
        calls = 0; long sink = 0;
        for (int r = 0; r < reps; ++r) sink += *f.begin();
        std::printf("std reverse(filter): %d begin() -> %ld predicate calls\n", reps, calls);
    }
    // Flux released filter: repeated first()
    {
        auto f = flux::filter(flux::ref(v), Pred{});
        calls = 0; long sink = 0;
        for (int r = 0; r < reps; ++r) { auto c = f.first(); sink += f[c]; }
        std::printf("flux filter: %d first() calls -> %ld predicate calls\n", reps, calls);
        static_assert(flux::multipass_sequence<decltype(f)>);
        static_assert(flux::bidirectional_sequence<decltype(f)>);
        static_assert(flux::const_iterable_sequence<decltype(f)>);
    }
    // Flux drop: repeated first() counting base increments is not observable via predicate;
    // skipped.
    return 0;
}
