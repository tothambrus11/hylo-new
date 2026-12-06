// Case 15: erasing while traversing. Element moves for removing every even element.
#include <cstdio>
#include <vector>
#include <list>
#include <unordered_map>
#include <algorithm>
static long moves = 0;
struct E { int v; E(int x) : v(x) {} E(const E& o) : v(o.v) {} E& operator=(E&& o) noexcept { ++moves; v = o.v; return *this; }
           E(E&& o) noexcept : v(o.v) { ++moves; } E& operator=(const E& o) { ++moves; v = o.v; return *this; } };
int main() {
    std::puts("A. vector: element moves to remove the even elements (N elements)");
    std::puts("   N        erase(it) in a loop   std::erase_if   list: erase(it) in a loop");
    for (int N : {1000, 10000, 100000}) {
        std::vector<E> a, b; std::list<E> l; for (int i = 0; i < N; ++i) { a.emplace_back(i); b.emplace_back(i); l.emplace_back(i); }
        moves = 0; for (auto it = a.begin(); it != a.end();) { if (it->v % 2 == 0) it = a.erase(it); else ++it; } long m1 = moves;
        moves = 0; std::erase_if(b, [](const E& e) { return e.v % 2 == 0; }); long m2 = moves;
        moves = 0; for (auto it = l.begin(); it != l.end();) { if (it->v % 2 == 0) it = l.erase(it); else ++it; } long m3 = moves;
        std::printf("   %-8d %-21ld %-15ld %ld\n", N, m1, m2, m3);
    }
    std::puts("B. unordered_map: erase(it) returns the next position; elements visited while erasing evens");
    { std::unordered_map<int, int> m; for (int i = 0; i < 1000; ++i) m[i] = i; int visited = 0;
      for (auto it = m.begin(); it != m.end();) { ++visited; if (it->first % 2 == 0) it = m.erase(it); else ++it; }
      std::printf("   visited %d of 1000, %zu remain\n", visited, m.size()); }
}
