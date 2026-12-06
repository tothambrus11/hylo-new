#include <algorithm>
#include <ranges>
#include <vector>
int main() { std::vector<int> k{3,1,2}, v{3,1,2}; auto z = std::views::zip(k, v); std::sort(z.begin(), z.end()); }
