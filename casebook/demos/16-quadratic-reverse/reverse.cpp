// Case 16: std::ranges::reverse on a bidirectional range counts its iterator steps.
#include <cstdio>
#include <list>
#include <ranges>
#include <algorithm>
#include <iterator>
static long steps = 0;
template <class It> struct Counting {      // bidirectional iterator wrapper that counts ++ and --
    using iterator_concept = std::bidirectional_iterator_tag; using iterator_category = std::bidirectional_iterator_tag;
    using value_type = std::iter_value_t<It>; using difference_type = std::iter_difference_t<It>;
    It it; decltype(auto) operator*() const { return *it; }
    Counting& operator++() { ++steps; ++it; return *this; } Counting operator++(int) { auto t = *this; ++*this; return t; }
    Counting& operator--() { ++steps; --it; return *this; } Counting operator--(int) { auto t = *this; --*this; return t; }
    bool operator==(const Counting&) const = default;
};
int main() {
    std::puts("iterator steps for std::ranges::reverse on a bidirectional (list) range of N elements");
    for (int N : {1000, 10000, 100000}) {
        std::list<int> l; for (int i = 0; i < N; ++i) l.push_back(i);
        using C = Counting<std::list<int>::iterator>;
        static_assert(std::bidirectional_iterator<C> && !std::random_access_iterator<C>);
        steps = 0; std::ranges::reverse(C{l.begin()}, C{l.end()});
        std::printf("   N=%d: %ld steps; reversed correctly = %d\n", N, steps, (int)std::ranges::equal(l | std::views::reverse, std::views::iota(0, N)));
    }
}
