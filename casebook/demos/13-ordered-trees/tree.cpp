// Case 13: std::set. Step, count-based jump, key-based jump, distance (instructions via callgrind).
#include <cstdio>
#include <cstdlib>
#include <set>
#include <iterator>
#include <ranges>
std::set<long> s; long n, sink;
extern "C" __attribute__((noinline)) void probe_traverse() { long t = 0; for (long x : s) t += x; sink += t; }
extern "C" __attribute__((noinline)) void probe_next_half() { sink += *std::next(s.begin(), n / 2); }
extern "C" __attribute__((noinline)) void probe_lower_bound() { sink += *s.lower_bound(n / 2); }
extern "C" __attribute__((noinline)) void probe_distance() { sink += std::distance(s.begin(), s.end()); }
extern "C" __attribute__((noinline)) void probe_size() { sink += (long)s.size(); }
int main(int argc, char** argv) {
    n = std::atol(argv[1]); for (long i = 0; i < n; ++i) s.insert(i);
    probe_traverse(); probe_next_half(); probe_lower_bound(); probe_distance(); probe_size();
    if (argc > 2) {
        std::printf("bidirectional_range<set>=%d random_access_range<set>=%d sized_range<set>=%d\n",
            (int)std::ranges::bidirectional_range<std::set<long>>, (int)std::ranges::random_access_range<std::set<long>>, (int)std::ranges::sized_range<std::set<long>>);
        auto it = s.find(5); s.insert(-5); s.erase(6); for (long i = 1000; i < 2000; ++i) s.insert(i);
        std::printf("iterator to 5 after inserting and erasing other keys still reads %ld\n", *it);
    }
}
