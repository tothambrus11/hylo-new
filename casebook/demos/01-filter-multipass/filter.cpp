// Case 01: filter as a multipass collection. Counts predicate calls.
#include <cstdio>
#include <vector>
#include <list>
#include <ranges>
#include <range/v3/view/filter.hpp>
#include <range/v3/range/access.hpp>
#include <range/v3/range/concepts.hpp>
#include <flux.hpp>

static long calls = 0;
struct Odd { bool operator()(int x) const { ++calls; return x % 2 != 0; } };

// P rejected elements, then 10 accepted ones.
std::vector<int> make(int P) { std::vector<int> v(P, 0); v.insert(v.end(), 10, 1); return v; }

int main() {
    std::puts("A. predicate calls for 5 calls of begin()/first() on the same filter object");
    std::puts("   P(rejected prefix)   std::views::filter   range-v3 views::filter   flux::filter v0.4");
    for (int P : {1000, 10000, 100000}) {
        auto v = make(P);
        long s, r, f;
        { calls = 0; auto fv = v | std::views::filter(Odd{}); for (int i = 0; i < 5; ++i) (void)fv.begin(); s = calls; }
        { calls = 0; auto fv = v | ranges::views::filter(Odd{}); for (int i = 0; i < 5; ++i) (void)ranges::begin(fv); r = calls; }
        { calls = 0; auto fv = flux::filter(flux::ref(v), Odd{}); for (int i = 0; i < 5; ++i) (void)fv.first(); f = calls; }
        std::printf("   %8d             %10ld           %10ld               %10ld\n", P, s, r, f);
    }

    std::puts("B. 'if (!empty(f)) for (x : f)' pattern: predicate calls (N = P + 10 elements)");
    for (int P : {1000, 10000, 100000}) {
        auto v = make(P); long s, f, sum = 0;
        { calls = 0; auto fv = v | std::views::filter(Odd{}); if (!fv.empty()) for (int x : fv) sum += x; s = calls; }
        { calls = 0; auto fv = flux::filter(flux::ref(v), Odd{}); if (!fv.is_empty()) for (int x : fv) sum += x; f = calls; }
        std::printf("   P=%-7d std=%ld (=N+%ld)  flux=%ld (=N+%ld)\n", P, s, s - (P + 10), f, f - (P + 10));
    }

    std::puts("C. does the std cache survive a copy? begin(); copy; begin() on the copy (P=10000)");
    { auto v = make(10000); calls = 0; auto fv = v | std::views::filter(Odd{}); (void)fv.begin(); auto c = fv; (void)c.begin();
      std::printf("   base vector (random access): predicate calls %ld\n", calls); }
    { auto v0 = make(10000); std::list<int> v(v0.begin(), v0.end());
      calls = 0; auto fv = v | std::views::filter(Odd{}); (void)fv.begin(); auto c = fv; (void)c.begin();
      std::printf("   base list (bidirectional):   predicate calls %ld\n", calls); }

    std::puts("D. const iteration (is the filter usable through a const reference?)");
    using SF = decltype(std::declval<std::vector<int>&>() | std::views::filter(Odd{}));
    using RF = decltype(std::declval<std::vector<int>&>() | ranges::views::filter(Odd{}));
    using FF = decltype(flux::filter(flux::ref(std::declval<std::vector<int>&>()), Odd{}));
    std::printf("   std::ranges::range<const std filter_view>       = %d\n", (int)std::ranges::range<const SF>);
    std::printf("   ranges::range<const range-v3 filter view>       = %d\n", (int)ranges::range<const RF>);
    std::printf("   flux::const_iterable_sequence<flux filter>      = %d\n", (int)flux::const_iterable_sequence<FF>);
    std::printf("   std::ranges::forward_range<std filter_view>     = %d (multipass)\n", (int)std::ranges::forward_range<SF>);
    std::printf("   flux::multipass_sequence<flux filter>           = %d\n", (int)flux::multipass_sequence<FF>);

    std::puts("E. stale cache: v={0,0,1,1}; begin(); then v[0]=1; count the elements of the same view");
    { std::vector<int> v{0, 0, 1, 1};
      auto fs = v | std::views::filter(Odd{}); (void)fs.begin();
      auto fr = v | ranges::views::filter(Odd{}); (void)ranges::begin(fr);
      auto ff = flux::filter(flux::ref(v), Odd{}); (void)ff.first();
      v[0] = 1;
      long ns = std::ranges::distance(fs), nr = ranges::distance(fr), nf = ff.count();
      long fresh = std::ranges::distance(v | std::views::filter(Odd{}));
      std::printf("   std=%ld range-v3=%ld flux=%ld; a freshly built std view gives %ld\n", ns, nr, nf, fresh); }
}
