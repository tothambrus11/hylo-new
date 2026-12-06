// Case 07: flatten/join. Outer-element accesses for repeated begin; backward stepping; positions.
#include <cstdio>
#include <vector>
#include <ranges>
#include <range/v3/view/join.hpp>
#include <range/v3/view/transform.hpp>
#include <range/v3/view/reverse.hpp>
#include <range/v3/range/access.hpp>
#include <flux.hpp>

using VV = std::vector<std::vector<int>>;
static long outer = 0;
struct Touch { const std::vector<int>& operator()(const std::vector<int>& v) const { ++outer; return v; } };

VV make(int M) { VV vv(M); vv.push_back({1, 2, 3}); vv.push_back({}); vv.push_back({4}); return vv; }

int main() {
    std::puts("A. M empty inner ranges, then {1,2,3},{},{4}: outer-element reads for 5 calls of begin()/first()");
    std::puts("   M        std::views::join  range-v3 views::join  flux::flatten");
    for (int M : {1000, 10000, 100000}) {
        auto vv = make(M); long a, b, c;
        outer = 0; { auto j = vv | std::views::transform(Touch{}) | std::views::join; for (int i = 0; i < 5; ++i) (void)j.begin(); } a = outer;
        outer = 0; { auto j = vv | ranges::views::transform(Touch{}) | ranges::views::join; for (int i = 0; i < 5; ++i) (void)ranges::begin(j); } b = outer;
        outer = 0; { auto j = flux::flatten(flux::map(flux::ref(vv), Touch{})); for (int i = 0; i < 5; ++i) (void)j.first(); } c = outer;
        std::printf("   %-8d %-17ld %-21ld %ld\n", M, a, b, c);
    }
    std::puts("B. backward traversal of join (reverse) skips empty inner ranges: outer reads for a full reverse pass");
    for (int M : {1000, 10000, 100000}) {
        auto vv = make(M); long s = 0;
        outer = 0; for (int x : vv | std::views::transform(Touch{}) | std::views::join | std::views::reverse) s += x;
        std::printf("   M=%-7d std reverse(join): %ld outer reads for 4 elements\n", M, outer);
    }
    std::puts("C. capabilities of the flattened range");
    using J = decltype(std::declval<VV&>() | std::views::join);
    using I = std::ranges::iterator_t<J>;
    std::printf("   std join: bidirectional=%d random_access=%d sized=%d; iterator totally_ordered=%d equality=%d\n",
        (int)std::ranges::bidirectional_range<J>, (int)std::ranges::random_access_range<J>, (int)std::ranges::sized_range<J>,
        (int)std::totally_ordered<I>, (int)std::equality_comparable<I>);
    using F = decltype(flux::flatten(flux::ref(std::declval<VV&>())));
    std::printf("   flux flatten: multipass=%d bidirectional=%d ordered cursor=%d\n",
        (int)flux::multipass_sequence<F>, (int)flux::bidirectional_sequence<F>, (int)flux::ordered_cursor<flux::cursor_t<F>>);
}
