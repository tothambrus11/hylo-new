// Prints which C++20/23 iterator/range concepts standard containers and views
// satisfy (syntactic satisfaction only; semantic modelling is not checkable).
// Build: g++ -std=c++23 conformance.cpp && ./a.out   (see ../cpp.md, field 15)
#include <array>
#include <deque>
#include <forward_list>
#include <iostream>
#include <list>
#include <map>
#include <ranges>
#include <set>
#include <span>
#include <sstream>
#include <string>
#include <string_view>
#include <unordered_map>
#include <unordered_set>
#include <vector>
#if __has_include(<generator>)
#include <generator>
#endif

namespace r = std::ranges;
namespace v = std::views;

template <class T>
void row(const char* name) {
  using I = r::iterator_t<T>;
  auto b = [](bool x) { return x ? "Y" : "-"; };
  std::cout << name << " | " << b(r::input_range<T>) << " | " << b(r::forward_range<T>)
            << " | " << b(r::bidirectional_range<T>) << " | " << b(r::random_access_range<T>)
            << " | " << b(r::contiguous_range<T>) << " | " << b(r::sized_range<T>) << " | "
            << b(r::common_range<T>) << " | " << b(r::borrowed_range<T>) << " | " << b(r::view<T>)
            << " | " << b(r::range<const T>) << " | "
            << b(std::is_reference_v<std::iter_reference_t<I>>) << " | "
            << b(std::copyable<I>) << "\n";
}

inline auto pred = [](int x) { return x % 2 == 0; };
inline auto fn = [](int x) { return x * 2; };
inline auto eq = [](int a, int b) { return a == b; };
using Vec = std::vector<int>;
using RV = r::ref_view<Vec>;
using ISV = r::basic_istream_view<int, char>;

int main() {
  std::cout << "type | input | forward | bidi | random | contig | sized | common | borrowed | view | const-iterable | true ref | copyable iter\n";
  row<int[4]>("int[4]");
  row<std::array<int, 4>>("std::array<int,4>");
  row<Vec>("std::vector<int>");
  row<std::vector<bool>>("std::vector<bool>");
  row<std::deque<int>>("std::deque<int>");
  row<std::list<int>>("std::list<int>");
  row<std::forward_list<int>>("std::forward_list<int>");
  row<std::set<int>>("std::set<int>");
  row<std::map<int, int>>("std::map<int,int>");
  row<std::unordered_set<int>>("std::unordered_set<int>");
  row<std::unordered_map<int, int>>("std::unordered_map<int,int>");
  row<std::string>("std::string");
  row<std::string_view>("std::string_view");
  row<std::span<int>>("std::span<int>");
  row<ISV>("istream_view<int>");
  row<decltype(v::iota(0))>("iota_view<int> (unbounded)");
  row<decltype(v::iota(0, 10))>("iota_view<int,int>");
  row<decltype(std::declval<RV>() | v::filter(pred))>("filter_view<vector>");
  row<decltype(std::declval<RV>() | v::transform(fn))>("transform_view<vector>");
  row<decltype(std::declval<RV>() | v::take(3))>("take_view<vector>");
  row<decltype(std::declval<RV>() | v::drop(3))>("drop_view<vector>");
  row<decltype(std::declval<r::ref_view<std::list<int>>>() | v::drop(3))>("drop_view<list>");
  row<decltype(std::declval<RV>() | v::drop_while(pred))>("drop_while_view<vector>");
  row<decltype(std::declval<RV>() | v::take_while(pred))>("take_while_view<vector>");
  row<decltype(std::declval<RV>() | v::reverse)>("reverse_view<vector>");
  row<decltype(std::declval<RV>() | v::filter(pred) | v::reverse)>("reverse_view<filter_view<vector>>");
  row<decltype(std::declval<r::ref_view<std::vector<Vec>>>() | v::join)>("join_view<vector<vector>>");
  row<decltype(std::declval<RV>() | v::transform([](int) { return Vec{}; }) | v::join)>("join_view<prvalue inner>");
  row<decltype(std::declval<r::ref_view<std::string>>() | v::split(' '))>("split_view<string>");
  row<decltype(std::declval<r::ref_view<std::string>>() | v::lazy_split(' '))>("lazy_split_view<string>");
  row<decltype(std::declval<RV>() | v::chunk(2))>("chunk_view<vector>");
  row<decltype(std::declval<ISV>() | v::chunk(2))>("chunk_view<istream_view>");
  row<decltype(std::declval<RV>() | v::slide(2))>("slide_view<vector>");
  row<decltype(std::declval<RV>() | v::filter(pred) | v::slide(2))>("slide_view<filter_view<vector>>");
  row<decltype(std::declval<RV>() | v::chunk_by(eq))>("chunk_by_view<vector>");
  row<decltype(v::zip(std::declval<RV>(), std::declval<RV>()))>("zip_view<vector,vector>");
  row<decltype(std::declval<RV>() | v::stride(2))>("stride_view<vector>");
  row<decltype(std::declval<RV>() | v::as_const)>("as_const_view<vector>");
  row<decltype(std::declval<RV>() | v::common)>("common_view(ref_view<vector>)");
  row<decltype(v::cartesian_product(std::declval<RV>(), std::declval<RV>()))>("cartesian_product_view");
  row<decltype(std::declval<r::ref_view<std::vector<std::string>>>() | v::join_with(','))>("join_with_view<vector<string>>");
#if defined(__cpp_lib_ranges_enumerate)
  row<decltype(std::declval<RV>() | v::enumerate)>("enumerate_view<vector>");
#endif
#if defined(__cpp_lib_ranges_concat)
  row<decltype(v::concat(std::declval<RV>(), std::declval<RV>()))>("concat_view<vector,vector>");
#endif
#if defined(__cpp_lib_ranges_cache_latest)
  row<decltype(std::declval<RV>() | v::cache_latest)>("cache_latest_view<vector>");
#endif
#if defined(__cpp_lib_ranges_as_input) || defined(__cpp_lib_ranges_to_input)
  row<decltype(std::declval<RV>() | v::as_input)>("as_input_view<vector>");
#endif
#if defined(__cpp_lib_generator)
  row<std::generator<int>>("std::generator<int>");
#endif
  std::cout << "__cpp_lib_ranges=" << __cpp_lib_ranges << "\n";
}
