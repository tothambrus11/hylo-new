// Case 17: materialising a lazy pipeline into a vector: how size knowledge is obtained.
#include <cstdio>
#include <cstdlib>
#include <new>
#include <vector>
#include <ranges>
#include <sstream>
static long allocs = 0, pcalls = 0;
void* operator new(std::size_t n) { ++allocs; if (void* p = std::malloc(n)) return p; throw std::bad_alloc(); }
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, std::size_t) noexcept { std::free(p); }
struct Half { bool operator()(int x) const { ++pcalls; return x % 2 == 0; } };
int main() {
    std::puts("collect a filtered (half pass) or transformed sequence of N ints into a std::vector");
    std::puts("   N        filter: vector(b,e) pred calls / allocs   filter: push_back loop pred / allocs   transform: vector(b,e) allocs");
    for (int N : {1000, 10000, 100000}) {
        std::vector<int> src(N); for (int i = 0; i < N; ++i) src[i] = i;
        auto f = src | std::views::filter(Half{}) | std::views::common;
        pcalls = 0; allocs = 0; { std::vector<int> out(f.begin(), f.end()); } long p1 = pcalls, a1 = allocs;
        pcalls = 0; allocs = 0; { std::vector<int> out; for (int x : src | std::views::filter(Half{})) out.push_back(x); } long p2 = pcalls, a2 = allocs;
        auto t = src | std::views::transform([](int x) { return x + 1; });
        allocs = 0; { std::vector<int> out(t.begin(), t.end()); } long a3 = allocs;
        std::printf("   %-8d %10ld / %-26ld %10ld / %-26ld %ld\n", N, p1, a1, p2, a2, a3);
    }
    std::puts("   (std::ranges::to is C++23 but not in libstdc++ 13: not run)");
}
