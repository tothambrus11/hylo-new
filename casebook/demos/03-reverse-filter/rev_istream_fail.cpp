#include <ranges>
#include <sstream>
int main() { std::istringstream s("1 2 3"); auto r = std::views::istream<int>(s) | std::views::reverse; (void)r; }
