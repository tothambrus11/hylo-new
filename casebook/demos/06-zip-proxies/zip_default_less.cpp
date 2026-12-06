#include <algorithm>
#include <ranges>
#include <vector>
int main() { std::vector<int> k{3,1,2}, v{3,1,2}; std::ranges::sort(std::views::zip(k, v)); }
