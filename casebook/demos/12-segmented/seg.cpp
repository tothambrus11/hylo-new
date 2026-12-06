// Case 12: std::deque (segmented) versus vector. Instructions per element are measured by callgrind.
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <vector>
#include <numeric>
#include <algorithm>
std::deque<int> d; std::vector<int> v; long sink;
extern "C" __attribute__((noinline)) void probe_deque_loop()   { long s = 0; for (int x : d) s += x; sink += s; }
extern "C" __attribute__((noinline)) void probe_deque_fill()   { std::fill(d.begin(), d.end(), 1); }
extern "C" __attribute__((noinline)) void probe_deque_rfill()  { std::ranges::fill(d, 2); }
extern "C" __attribute__((noinline)) void probe_deque_copy()   { std::copy(d.begin(), d.end(), v.begin()); }
extern "C" __attribute__((noinline)) void probe_vector_loop()  { long s = 0; for (int x : v) s += x; sink += s; }
extern "C" __attribute__((noinline)) void probe_vector_fill()  { std::fill(v.begin(), v.end(), 1); }
int main(int argc, char** argv) {
    long n = std::atol(argv[1]); d.assign(n, 1); v.assign(n, 1);
    probe_deque_loop(); probe_deque_fill(); probe_deque_rfill(); probe_deque_copy(); probe_vector_loop(); probe_vector_fill();
}
