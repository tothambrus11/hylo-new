#include <ranges>
#include <vector>
#include <iterator>
#include <type_traits>
int f(int x){return x+1;}
int main(){
  std::vector<int> v;
  auto t = v | std::views::transform(f);
  using I = std::ranges::iterator_t<decltype(t)>;
  static_assert(std::is_same_v<std::iterator_traits<I>::iterator_category, std::input_iterator_tag>);
  static_assert(std::random_access_iterator<I>);
  using B = std::vector<bool>::iterator;
  static_assert(std::is_same_v<std::iterator_traits<B>::iterator_category, std::random_access_iterator_tag>);
  static_assert(!std::is_reference_v<std::iter_reference_t<B>>);
  // iota unbounded: random access, not sized, not common
  auto io = std::views::iota(0);
  static_assert(std::ranges::random_access_range<decltype(io)> && !std::ranges::sized_range<decltype(io)> && !std::ranges::common_range<decltype(io)>);
  // filter over vector is bidirectional, not random access, not const-iterable
  auto fl = v | std::views::filter([](int){return true;});
  static_assert(std::ranges::bidirectional_range<decltype(fl)> && !std::ranges::random_access_range<decltype(fl)>);
  static_assert(!std::ranges::range<const decltype(fl)>);
  return 0;
}
