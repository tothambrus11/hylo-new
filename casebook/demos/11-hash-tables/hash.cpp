// Case 11: unordered_map. Cost of the first position after mass erasure; order change on rehash.
#include <cstdio>
#include <cstdlib>
#include <unordered_map>
#include <vector>
std::unordered_map<long, long> m;
long sink;
extern "C" __attribute__((noinline)) void probe_first() { sink += m.begin()->first; }
extern "C" __attribute__((noinline)) void probe_iterate() { for (auto& kv : m) sink += kv.first; }
int main(int argc, char** argv) {
    long n = std::atol(argv[1]);
    if (n > 0) {   // fill with n keys, erase all but the last inserted; the table keeps its buckets
        for (long i = 0; i < n; ++i) m[i * 7919] = i;
        for (long i = 0; i < n - 1; ++i) m.erase(i * 7919);
        probe_first(); probe_iterate();
        std::printf("buckets=%zu size=%zu\n", m.bucket_count(), m.size());
        return 0;
    }
    // order of iteration before and after a rehash
    std::unordered_map<long, long> h; h.reserve(16);
    for (long i = 0; i < 12; ++i) h[i * 37] = i;
    std::vector<long> before; for (auto& kv : h) before.push_back(kv.first);
    for (long i = 12; i < 100; ++i) h[i * 37] = i;     // forces rehash
    std::vector<long> after; for (auto& kv : h) if (kv.first < 12 * 37) after.push_back(kv.first);
    int same = 0; for (size_t i = 0; i < before.size(); ++i) same += before[i] == after[i];
    std::printf("relative order of the first 12 keys kept after rehash at %d of 12 positions\n", same);
}
