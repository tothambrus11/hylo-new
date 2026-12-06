// Case 06: zip of sources with different capabilities; proxy elements; in-place algorithms.
#include <cstdio>
#include <vector>
#include <list>
#include <ranges>
#include <algorithm>
#include <range/v3/view/zip.hpp>
#include <range/v3/algorithm/sort.hpp>
#include <range/v3/range/concepts.hpp>
#include <flux.hpp>

template <class R> void caps(const char* name) {
    std::printf("   %-28s input=%d forward=%d bidi=%d random=%d sized=%d reference-is-language-ref=%d\n", name,
        (int)std::ranges::input_range<R>, (int)std::ranges::forward_range<R>, (int)std::ranges::bidirectional_range<R>,
        (int)std::ranges::random_access_range<R>, (int)std::ranges::sized_range<R>,
        (int)std::is_reference_v<std::ranges::range_reference_t<R>>);
}

int main() {
    std::puts("A. capability of std::views::zip = the weakest component");
    caps<decltype(std::views::zip(std::declval<std::vector<int>&>(), std::declval<std::vector<int>&>()))>("zip(vector, vector)");
    caps<decltype(std::views::zip(std::declval<std::vector<int>&>(), std::declval<std::list<int>&>()))>("zip(vector, list)");
    caps<decltype(std::views::zip(std::declval<std::vector<int>&>(), std::views::iota(0)))>("zip(vector, iota(0))");
    std::puts("B. sort keys and values together through the proxy (tuple of references)");
    for (int N : {1000, 10000, 100000}) {
        std::vector<int> k(N), v(N); for (int i = 0; i < N; ++i) { k[i] = (i * 7919) % N; v[i] = -k[i]; }
        auto k2 = k, v2 = v, k3 = k, v3 = v;
        auto key = [](auto&& t) { return std::get<0>(t); };
        std::ranges::sort(std::views::zip(k, v), {}, key);
        ranges::sort(ranges::views::zip(k2, v2), {}, key);
        auto fz = flux::zip(flux::mut_ref(k3), flux::mut_ref(v3)); flux::sort(fz, [](auto&& a, auto&& b) { return std::get<0>(a) < std::get<0>(b); });
        bool ok = std::ranges::is_sorted(k) && std::ranges::equal(k, k2) && std::ranges::equal(k, k3);
        for (int i = 0; i < N; ++i) ok = ok && v[i] == -k[i] && v2[i] == -k2[i] && v3[i] == -k3[i];
        std::printf("   N=%-7d std::ranges::sort, ranges::sort (range-v3), flux::sort on zip: (by key) pairs kept together and sorted = %d\n", N, (int)ok);
    }
    { std::vector<int> k{3, 1, 2}, v{30, 10, 20}; auto z = std::views::zip(k, v);
      std::ranges::rotate(z, z.begin() + 1); std::printf("   std::ranges::rotate(zip, +1): k={%d,%d,%d} v={%d,%d,%d}\n", k[0], k[1], k[2], v[0], v[1], v[2]); }
    std::puts("C. what the in-place algorithms need from zip");
    using Z = decltype(std::views::zip(std::declval<std::vector<int>&>(), std::declval<std::vector<int>&>()));
    using I = std::ranges::iterator_t<Z>;
    std::printf("   std::permutable<zip iterator>=%d  std::sortable<zip iterator>=%d  indirectly_swappable=%d\n",
        (int)std::permutable<I>, (int)std::sortable<I>, (int)std::indirectly_swappable<I>);
    std::printf("   iterator_category is random_access_iterator_tag (Cpp17 classic algorithms)? %d\n",
        (int)std::is_same_v<std::iterator_traits<I>::iterator_category, std::random_access_iterator_tag>);
    using FZ = decltype(flux::zip(flux::mut_ref(std::declval<std::vector<int>&>()), flux::mut_ref(std::declval<std::vector<int>&>())));
    std::printf("   flux: random_access_sequence<zip>=%d  writable via swap_at (element_t is a reference: %d)\n",
        (int)flux::random_access_sequence<FZ>, (int)std::is_reference_v<flux::element_t<FZ>>);
}
