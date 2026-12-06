// Case 14: infinite sequences and generators in C++ (std, range-v3, Flux v0.4).
#include <cstdio>
#include <cstdint>
#include <sstream>
#include <ranges>
#include <range/v3/view/iota.hpp>
#include <range/v3/view/generate.hpp>
#include <range/v3/range/traits.hpp>
#include <flux.hpp>

template <class S> concept flux_reversible = requires(S s) { flux::reverse(std::move(s)); };

int main(int argc, char**) {
    if (argc > 1) { auto r = std::views::reverse(std::views::iota(0)); std::printf("%d\n", *r.begin()); return 0; }
    using I = decltype(std::views::iota(0));
    std::puts("A. std::views::iota(0): capabilities of an unbounded sequence");
    std::printf("   random_access=%d sized=%d common=%d; reverse(iota(0)) compiles=%d; iota(0)|take(5)|reverse possible=%d\n",
        (int)std::ranges::random_access_range<I>, (int)std::ranges::sized_range<I>, (int)std::ranges::common_range<I>,
        (int)requires(I r) { std::views::reverse(r); },
        (int)requires(I r) { std::views::reverse(std::views::take(r, 5)); });
    std::puts("B. finiteness as a static property");
    std::printf("   range-v3 cardinality: iota(0)=%ld (infinite=%ld), generate(f)=%ld (unknown=%ld)\n",
        (long)ranges::range_cardinality<decltype(ranges::views::iota(0))>::value, (long)ranges::infinite,
        (long)ranges::range_cardinality<decltype(ranges::views::generate([] { return 1; }))>::value, (long)ranges::unknown);
    std::printf("   flux: infinite_sequence<ints()>=%d bounded=%d; reverse(ints()) possible=%d\n",
        (int)flux::infinite_sequence<decltype(flux::ints())>, (int)flux::bounded_sequence<decltype(flux::ints())>,
        (int)flux_reversible<decltype(flux::ints())>);
    std::puts("C. ordered positions on an unbounded sequence of a narrow integer type: iota(uint8_t(254))");
    { auto r = std::views::iota(std::uint8_t{254}); auto a = r.begin() + 1, b = a + 1;
      std::printf("   *a=%d *b=%d (b is one step after a); a < b is %d; b - a = %ld\n", *a, *b, (int)(a < b), (long)(b - a)); }
    std::puts("D. restartability: begin() twice on an istream view");
    { std::istringstream s("1 2 3 4"); auto v = std::views::istream<int>(s);
      int first = *v.begin(); int second = *v.begin();
      std::printf("   first begin() reads %d, second begin() reads %d\n", first, second); }
    std::puts("   (std::generator is C++23 but not in libstdc++ 13: not run)");
}
