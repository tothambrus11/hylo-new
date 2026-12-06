// Case 08: concatenation of heterogeneous sources (range-v3 views::concat, Flux chain;
// std::views::concat is C++26 and not in libstdc++ 13).
#include <cstdio>
#include <cstdint>
#include <vector>
#include <list>
#include <deque>
#include <ranges>
#include <range/v3/view/concat.hpp>
#include <range/v3/view/iota.hpp>
#include <range/v3/range/concepts.hpp>
#include <range/v3/range/primitives.hpp>
#include <flux.hpp>

template <class R> void caps(const char* n) {
    std::printf("   %-38s forward=%d bidi=%d random=%d sized=%d sizeof(iterator)=%zu\n", n, (int)ranges::forward_range<R>,
        (int)ranges::bidirectional_range<R>, (int)ranges::random_access_range<R>, (int)ranges::sized_range<R>, sizeof(ranges::iterator_t<R>));
}
int main() {
    std::vector<int> v{1, 2}; std::list<int> l{3}; std::deque<int> d{4, 5};
    std::puts("A. range-v3 views::concat: capability is the weakest component; iterator holds a variant");
    caps<decltype(ranges::views::concat(v, v))>("concat(vector, vector)");
    caps<decltype(ranges::views::concat(v, d))>("concat(vector, deque)");
    caps<decltype(ranges::views::concat(v, l))>("concat(vector, list)");
    caps<decltype(ranges::views::concat(v, d, v, d))>("concat(vector, deque, vector, deque)");
    std::printf("   sizeof(vector<int>::iterator)=%zu\n", sizeof(std::vector<int>::iterator));
    std::puts("B. Flux chain");
    auto c2 = flux::chain(flux::ref(v), flux::ref(v)); auto c3 = flux::chain(flux::ref(v), flux::from_range(l), flux::from_range(d));
    std::printf("   chain(vector, vector): random_access=%d sized=%d sizeof(cursor)=%zu\n", (int)flux::random_access_sequence<decltype(c2)>, (int)flux::sized_sequence<decltype(c2)>, sizeof(flux::cursor_t<decltype(c2)>));
    std::printf("   chain(vector, list, deque): bidirectional=%d random_access=%d sizeof(cursor)=%zu\n", (int)flux::bidirectional_sequence<decltype(c3)>, (int)flux::random_access_sequence<decltype(c3)>, sizeof(flux::cursor_t<decltype(c3)>));
    std::puts("C. size of a concatenation whose total exceeds the size type");
    { auto big = ranges::views::iota(std::int64_t{0}, INT64_MAX);
      auto c = ranges::views::concat(big, big);
      std::printf("   range-v3 concat(iota(0, INT64_MAX) x2): size() = %llu (type is %zu bytes, unsigned)\n", (unsigned long long)ranges::size(c), sizeof(ranges::size(c))); }
    { auto big = flux::iota(std::int64_t{0}, INT64_MAX);
      std::printf("   flux::chain(iota(0, INT64_MAX) x2).size(): overflow is checked; calling it next:\n"); std::fflush(stdout);
      auto c = flux::chain(big, big); std::printf("   = %lld\n", (long long)flux::size(c)); }
}
