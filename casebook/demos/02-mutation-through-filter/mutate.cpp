// Case 02: mutation through filter that changes the predicate result.
#include <cstdio>
#include <vector>
#include <ranges>
#include <range/v3/view/filter.hpp>
#include <range/v3/range/access.hpp>
#include <flux.hpp>

static bool even(int x) { return x % 2 == 0; }
template <class R> void show(const char* label, R&& r) {
    std::printf("   %-34s [", label); for (int x : r) std::printf(" %d", x); std::puts(" ]");
}

int main() {
    std::puts("A. one traversal that flips the predicate of every visited element (P3725 'revive monsters')");
    { std::vector<int> v{2, 4, 6, 8}; int n = 0; for (int& x : v | std::views::filter(even)) { x += 1; ++n; }
      std::printf("   std visited %d of 4\n", n); }
    { std::vector<int> v{2, 4, 6, 8}; int n = 0; auto f = v | ranges::views::filter(even); for (int& x : f) { x += 1; ++n; }
      std::printf("   range-v3 visited %d of 4\n", n); }
    { std::vector<int> v{2, 4, 6, 8}; int n = 0; auto f = flux::filter(flux::mut_ref(v), even); for (int& x : f) { x += 1; ++n; }
      std::printf("   flux visited %d of 4\n", n); }

    std::puts("B. second traversal of the SAME filter object after the flip (all elements are now odd)");
    { std::vector<int> v{2, 4, 6, 8}; auto f = v | std::views::filter(even); for (int& x : f) x += 1; show("std::views::filter:", f); }
    { std::vector<int> v{2, 4, 6, 8}; auto f = v | ranges::views::filter(even); for (int& x : f) x += 1; show("range-v3 views::filter:", f); }
    { std::vector<int> v{2, 4, 6, 8}; auto f = flux::filter(flux::mut_ref(v), even); for (int& x : f) x += 1; show("flux::filter:", f); }

    std::puts("C. forward pass sees 4 elements; flip one (6->7); walk backward from end with --");
    { std::vector<int> v{2, 4, 6, 8}; auto f = v | std::views::filter(even);
      long fwd = std::ranges::distance(f);
      *std::ranges::next(f.begin(), 2) += 1;
      long back = 0; for (auto it = f.end(); it != f.begin();) { --it; ++back; }
      std::printf("   std: forward %ld, backward %ld (positions 2 and 3 of the forward pass no longer exist)\n", fwd, back); }
}
