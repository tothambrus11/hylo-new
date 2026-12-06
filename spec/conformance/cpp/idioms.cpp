// Conformance corpus, C++ implementations (C++23, checked with clang 18 + libstdc++ 13).
// One idiom per function; "SITE <id>.<record>" marks the line of each site's anchor token
// (schema.md section 2.2). "NOSITE <id>" marks traps that must produce no record.
// Idioms with no natural C++ form are listed in ../catalogue.md and are absent here.
// Context idioms live in: test/test_idioms.cpp (I97), third_party/vendored.cpp (I98),
// gen/generated_sum.cpp (I99), header_site.h + tu_a.cpp + tu_b.cpp (I100).
#include <algorithm>
#include <cassert>
#include <cstring>
#include <iterator>
#include <ostream>
#include <cstddef>
#include <deque>
#include <execution>
#include <functional>
#include <istream>
#include <list>
#include <map>
#include <regex>
#include <numeric>
#include <optional>
#include <ranges>
#include <span>
#include <stdexcept>
#include <string_view>
#include <array>
#include <string>
#include <tuple>
#include <unordered_map>
#include <utility>
#include <vector>

namespace conf {

struct Rec {
  int key;
  int id;
};

int idiom_I01_sum_int(const std::vector<int>& v) {
  return std::accumulate(v.begin(), v.end(), 0);  // SITE I01.a
}

double idiom_I02_fold_float_closure(const std::vector<double>& v) {
  return std::accumulate(v.begin(), v.end(), 0.0,  // SITE I02.a
                         [](double acc, double x) { return acc * 0.5 + x; });
}

long idiom_I03_count_if(const std::vector<int>& v) {
  return std::ranges::count_if(v, [](int x) { return x > 0; });  // SITE I03.a
}

int idiom_I04_find_element(const std::vector<int>& v, int t) {
  auto it = std::ranges::find_if(v, [t](int x) { return x > t; });  // SITE I04.a
  return it != v.end() ? *it : 0;
}

std::vector<int>::const_iterator idiom_I05_find_index_returned(const std::vector<int>& v) {
  return std::ranges::find_if(v, [](int x) { return x < 0; });  // SITE I05.a
}

void idiom_I06_find_then_erase(std::vector<int>& v, int x) {
  auto it = std::ranges::find(v, x);  // SITE I06.a
  if (it != v.end()) v.erase(it);     // SITE I06.b
}

bool idiom_I07_any_negative(const std::vector<int>& v) {
  return std::ranges::any_of(v, [](int x) { return x < 0; });  // SITE I07.a
}

bool idiom_I08_contains_value(const std::vector<int>& v, int x) {
  return std::ranges::find(v, x) != v.end();  // SITE I08.a
}

int idiom_I09_min_value(const std::vector<int>& v) {
  return std::ranges::min(v);  // SITE I09.a
}

Rec idiom_I10_max_by_key(const std::vector<Rec>& v) {
  return *std::ranges::max_element(v, {}, &Rec::key);  // SITE I10.a
}

void idiom_I11_sort_ints_in_place(std::vector<int>& v) {
  std::ranges::sort(v);  // SITE I11.a
}

void idiom_I12_stable_sort_by_key(std::vector<Rec>& v) {
  std::ranges::stable_sort(v, {}, &Rec::key);  // SITE I12.a
}

std::vector<int> idiom_I13_sorted_copy(const std::vector<int>& v) {
  auto c = v;
  std::ranges::sort(c);  // SITE I13.a
  return c;
}

bool idiom_I14_binary_search_contains(const std::vector<int>& v, int x) {
  return std::ranges::binary_search(v, x);  // SITE I14.a
}

void idiom_I15_sorted_insert(std::vector<int>& v, int x) {
  auto it = std::ranges::lower_bound(v, x);  // SITE I15.a
  v.insert(it, x);                           // SITE I15.b
}

void idiom_I16_reverse_in_place(std::vector<int>& v) {
  std::ranges::reverse(v);  // SITE I16.a
}

double idiom_I17_reverse_view_loop(const std::vector<int>& v) {
  double s = 0;
  for (int x : v | std::views::reverse) s = s * 0.5 + x;  // SITE I17.a
  return s;
}

std::vector<int> idiom_I18_reverse_copy(const std::vector<int>& v) {
  return std::vector<int>(v.rbegin(), v.rend());  // SITE I18.a
}

void idiom_I19_rotate_left_k(std::vector<int>& v, std::size_t k) {
  std::ranges::rotate(v, v.begin() + k);  // SITE I19.a
}

void idiom_I20_partition_in_place(std::vector<int>& v) {
  std::ranges::partition(v, [](int x) { return x % 2 == 0; });  // SITE I20.a
}

void idiom_I21_dedup_adjacent_in_place(std::vector<int>& v) {
  v.erase(std::unique(v.begin(), v.end()), v.end());  // SITE I21.a
}

void idiom_I22_retain_if(std::vector<int>& v) {
  std::erase_if(v, [](int x) { return x < 0; });  // SITE I22.a
}

void idiom_I23_transform_in_place(std::vector<int>& v) {
  std::ranges::transform(v, v.begin(), [](int x) { return 2 * x; });  // SITE I23.a
}

void idiom_I24_fill_zero(std::vector<int>& v) {
  std::ranges::fill(v, 0);  // SITE I24.a
}

void idiom_I25_append_all(std::vector<int>& b, const std::vector<int>& a) {
  b.insert(b.end(), a.begin(), a.end());  // SITE I25.a
}

int idiom_I26_zip_dot_int(const std::vector<int>& a, const std::vector<int>& b) {
  return std::inner_product(a.begin(), a.end(), b.begin(), 0);  // SITE I26.a
}

std::vector<std::tuple<int, int>> idiom_I27_zip_with_infinite_counter(const std::vector<int>& v) {
  auto z = std::views::zip(v, std::views::iota(1)) | std::views::common;
  return std::vector<std::tuple<int, int>>(z.begin(), z.end());  // SITE I27.a
}

double idiom_I28_zip_reverse_loop(const std::vector<int>& a, const std::vector<int>& b) {
  double s = 0;
  for (auto [x, y] : std::views::zip(a, b) | std::views::reverse) s = s * 0.5 + x * y;  // SITE I28.a
  return s;
}

long idiom_I29_enumerate_loop(const std::vector<int>& v) {
  long s = 0;
  for (auto [i, x] : std::views::enumerate(v)) s += i * x;  // SITE I29.a
  return s;
}

std::vector<long> idiom_I30_take_from_infinite() {
  auto r = std::views::iota(1L) | std::views::transform([](long x) { return x * x; }) | std::views::take(10) |
           std::views::common;
  return std::vector<long>(r.begin(), r.end());  // SITE I30.a
}

int idiom_I31_step_by_2_sum(const std::vector<int>& v) {
  return std::ranges::fold_left(v | std::views::stride(2), 0, std::plus<>{});  // SITE I31.a
}

std::vector<int> idiom_I32_chunks_sum(const std::vector<int>& v) {
  auto sums = v | std::views::chunk(3) | std::views::transform([](auto c) {
                return std::ranges::fold_left(c, 0, std::plus<>{});  // SITE I32.b
              });
  return std::vector<int>(sums.begin(), sums.end());  // SITE I32.a
}

std::vector<int> idiom_I33_adjacent_diffs(const std::vector<int>& v) {
  auto d = v | std::views::pairwise_transform([](int a, int b) { return b - a; });
  return std::vector<int>(d.begin(), d.end());  // SITE I33.a
}

std::vector<int> idiom_I34_moving_sum_k(const std::vector<int>& v, std::size_t k) {
  auto sums = v | std::views::slide(k) | std::views::transform([](auto w) {
                return std::ranges::fold_left(w, 0, std::plus<>{});  // SITE I34.b
              });
  return std::vector<int>(sums.begin(), sums.end());  // SITE I34.a
}

std::vector<int> idiom_I35_flatten_nested(const std::vector<std::vector<int>>& vv) {
  auto j = vv | std::views::join;
  return std::vector<int>(j.begin(), j.end());  // SITE I35.a
}

long idiom_I36_count_runs(const std::vector<int>& v) {
  return std::ranges::distance(v | std::views::chunk_by(std::ranges::equal_to{}));  // SITE I36.a
}

// I37 concat_loop: no natural form (views::concat is C++26).

std::vector<int> idiom_I38_filter_map_collect(const std::vector<int>& v) {
  auto r = v | std::views::filter([](int x) { return x % 2 == 0; }) | std::views::transform([](int x) { return x * x; });
  return std::vector<int>(r.begin(), r.end());  // SITE I38.a
}

std::pair<long, int> idiom_I39_lazy_multi_use(const std::vector<int>& v) {
  auto f = v | std::views::filter([](int x) { return x % 2 == 0; });  // SITE I39.a
  long c = std::ranges::distance(f);
  int s = std::ranges::fold_left(f, 0, std::plus<>{});
  return {c, s};
}

int idiom_I40_lazy_map_indexed(const std::vector<int>& v, std::size_t k) {
  auto t = v | std::views::transform([](int x) { return x * x; });
  return t[k];  // SITE I40.a
}

double idiom_I41_lazy_filter_reversed_loop(const std::vector<int>& v) {
  double s = 0;
  for (int x : v | std::views::filter([](int x) { return x > 0; }) | std::views::reverse) s = s * 0.5 + x;  // SITE I41.a
  return s;
}

double idiom_I42_lazy_local_single_use(const std::vector<int>& v) {
  auto evens = v | std::views::filter([](int x) { return x % 2 == 0; });
  double s = 0;
  for (int x : evens) s = s * 0.5 + x;  // SITE I42.a
  return s;
}

auto idiom_I43_lazy_returned(const std::vector<int>& v) {
  return v | std::views::transform([](int x) { return x * x; });  // SITE I43.a
}

template <class R>
int project_helper(R&& r) {
  int n = 0;
  for (int x : r) n += x;  // HELPER-SITE (belongs to project_helper, not compared)
  return n;
}

int idiom_I44_lazy_passed_unknown(const std::vector<int>& v) {
  return project_helper(v | std::views::filter([](int x) { return x > 0; }));  // SITE I44.a
}

int idiom_I45_lazy_passed_library(const std::vector<int>& v) {
  return std::ranges::fold_left(v | std::views::filter([](int x) { return x > 0; }), 0, std::plus<>{});  // SITE I45.a
}

int idiom_I46_foreach_sum(const std::vector<int>& v) {
  int s = 0;
  for (int x : v) s += x;  // SITE I46.a
  return s;
}

int idiom_I47_foreach_break_find(const std::vector<int>& v, int t) {
  int r = -1;
  for (int x : v) {  // SITE I47.a
    if (x > t) {
      r = x;
      break;
    }
  }
  return r;
}

int idiom_I48_index_loop_read(const std::vector<int>& a) {
  int s = 0;
  for (std::size_t i = 0; i < a.size(); ++i) s += a[i];  // SITE I48.a
  return s;
}

void idiom_I49_index_loop_lockstep(const std::vector<int>& a, std::vector<int>& c, const std::vector<int>& b) {
  for (std::size_t i = 0; i < a.size(); ++i) c[i] = a[i] + b[i];  // SITE I49.a
}

int idiom_I50_index_loop_stride(const std::vector<int>& a) {
  int s = 0;
  for (std::size_t i = 0; i < a.size(); i += 3) s += a[i];  // SITE I50.a
  return s;
}

void idiom_I51_index_loop_backward(const std::vector<int>& a, std::vector<int>& out) {
  for (std::size_t i = a.size(); i-- > 0;) out.push_back(a[i]);  // SITE I51.a
}

bool idiom_I52_palindrome_two_index(const std::vector<int>& a) {
  for (std::size_t i = 0, j = a.size(); i + 1 < j; ++i, --j)  // SITE I52.a
    if (a[i] != a[j - 1]) return false;
  return true;
}

void idiom_I53_neighbors_diff_loop(const std::vector<int>& a, std::vector<int>& out) {
  for (std::size_t i = 1; i < a.size(); ++i) out.push_back(a[i] - a[i - 1]);  // SITE I53.a
}

bool idiom_I54_hand_binary_search(const std::vector<int>& a, int x) {
  std::size_t lo = 0, hi = a.size();
  while (lo < hi) {  // SITE I54.a
    std::size_t mid = lo + (hi - lo) / 2;
    if (a[mid] == x) return true;
    if (a[mid] < x)
      lo = mid + 1;
    else
      hi = mid;
  }
  return false;
}

std::size_t idiom_I55_compaction_two_cursor(std::vector<int>& a) {
  std::size_t w = 0;
  for (std::size_t r = 0; r < a.size(); ++r)  // SITE I55.a
    if (a[r] != 0) a[w++] = a[r];
  return w;
}

int idiom_I56_nested_arrays_sum(const std::vector<std::vector<int>>& m) {
  int s = 0;
  for (std::size_t i = 0; i < m.size(); ++i)        // SITE I56.a
    for (std::size_t j = 0; j < m[i].size(); ++j)   // SITE I56.b
      s += m[i][j];
  return s;
}

int idiom_I57_dense_storage_order(const std::vector<int>& a, std::size_t cols) {
  std::size_t rows = a.size() / cols;
  int s = 0;
  for (std::size_t i = 0; i < rows; ++i)  // SITE I57.a
    for (std::size_t j = 0; j < cols; ++j) s += a[i * cols + j];
  return s;
}

int idiom_I58_dense_cross_order(const std::vector<int>& a, std::size_t cols) {
  std::size_t rows = a.size() / cols;
  int s = 0;
  for (std::size_t j = 0; j < cols; ++j)  // SITE I58.a
    for (std::size_t i = 0; i < rows; ++i) s += a[i * cols + j];
  return s;
}

void idiom_I59_erase_while_iterating(std::vector<int>& v) {
  for (auto it = v.begin(); it != v.end();) {  // SITE I59.a
    if (*it < 0)
      it = v.erase(it);
    else
      ++it;
  }
}

void idiom_I60_insert_dup_index(std::vector<int>& v) {
  for (std::size_t i = 0; i < v.size(); ++i) {  // SITE I60.a
    if (v[i] < 0) {
      v.insert(v.begin() + i + 1, v[i]);
      ++i;
    }
  }
}

void idiom_I61_list_insert_stable(std::list<int>& l) {
  for (auto it = l.begin(); it != l.end(); ++it)  // SITE I61.a
    if (*it < 0) l.insert(it, *it);
}

double idiom_I62_mean_variance_twice(const std::vector<double>& v) {
  double n = static_cast<double>(v.size());  // SITE I62.a
  double m = 0;
  for (double x : v) m += x;  // SITE I62.b
  m /= n;
  double s = 0;
  for (double x : v) s += (x - m) * (x - m);  // SITE I62.c
  return s / n;
}

int idiom_I63_len_bound_absorbed(const std::vector<int>& a) {
  std::size_t n = a.size();
  int s = 0;
  for (std::size_t i = 0; i < n; ++i) s += a[i];  // SITE I63.a
  return s;
}

int idiom_I64_cursor_loop_explicit(const std::vector<int>& v) {
  int s = 0;
  for (auto it = v.begin(); it != v.end(); ++it) s += *it;  // SITE I64.a
  return s;
}

std::size_t idiom_I65_c_string_sentinel(const char* p) {
  std::size_t n = 0;
  while (*p) {  // SITE I65.a
    ++n;
    ++p;
  }
  return n;
}

int idiom_I66_subrange_sum_const_ends(const std::vector<int>& v) {
  return std::accumulate(v.begin() + 1, v.end() - 1, 0);  // SITE I66.a
}

char idiom_I67_kth_character(const std::string& s, std::size_t k) {
  return s[k];  // SITE I67.a
}

void idiom_I68_insertion_sort(std::vector<int>& a) {
  for (std::size_t i = 1; i < a.size(); ++i) {  // SITE I68.a
    int key = a[i];
    std::size_t j = i;
    while (j > 0 && a[j - 1] > key) {  // SITE I68.b
      a[j] = a[j - 1];
      --j;
    }
    a[j] = key;
  }
}

int c_sum(const int* p, std::size_t n) {
  int s = 0;
  for (std::size_t i = 0; i < n; ++i) s += p[i];  // HELPER-SITE (belongs to c_sum, not compared)
  return s;
}

int idiom_I69_pass_to_c_api(const std::vector<int>& v) {
  return c_sum(v.data(), v.size());  // SITE I69.a
}

std::vector<const int*> idiom_I70_collect_refs(const std::vector<int>& v) {
  std::vector<const int*> out;
  for (const int& x : v)  // SITE I70.a
    if (x > 0) out.push_back(&x);
  return out;
}

long idiom_I71_bitvector_count(const std::vector<bool>& v) {
  return std::count(v.begin(), v.end(), true);  // SITE I71.a
}

bool idiom_I72_compare_substring_positions(const std::string& s) {
  return s.find("ab") < s.find("cd");  // SITE I72.a I72.b
}

bool idiom_I73_string_contains_char(const std::string& s, char c) {
  return s.find(c) != std::string::npos;  // SITE I73.a
}

std::vector<int> idiom_I74_sorted_intersection(const std::vector<int>& a, const std::vector<int>& b) {
  std::vector<int> out;
  std::ranges::set_intersection(a, b, std::back_inserter(out));  // SITE I74.a
  return out;
}

void idiom_I75_parallel_map(const std::vector<double>& a, std::vector<double>& out) {
  std::transform(std::execution::par, a.begin(), a.end(), out.begin(), [](double x) { return x * x; });  // SITE I75.a
}

// I76 async_stream_sum: no natural form.

int idiom_I77_recursive_sum(std::span<const int> s) {
  return s.empty() ? 0 : s.front() + idiom_I77_recursive_sum(s.subspan(1));  // SITE I77.a
}

int idiom_I78_recursive_max_split(std::span<const int> s) {
  if (s.size() == 1) return s[0];
  std::size_t mid = s.size() / 2;
  return std::max(idiom_I78_recursive_max_split(s.first(mid)),  // SITE I78.a
                  idiom_I78_recursive_max_split(s.subspan(mid)));
}

void idiom_I79_broadcast_axpy_inplace(double a, const std::vector<double>& x, std::vector<double>& y) {
  std::ranges::transform(x, y, y.begin(), [a](double xi, double yi) { return a * xi + yi; });  // SITE I79.a
}

std::vector<int> idiom_I80_broadcast_scalar_map(const std::vector<int>& v) {
  auto r = v | std::views::transform([](int x) { return x + 1; });
  return std::vector<int>(r.begin(), r.end());  // SITE I80.a
}

int idiom_I81_skip_absent_sum(const std::vector<std::optional<int>>& v) {
  auto r = v | std::views::filter([](const std::optional<int>& o) { return o.has_value(); }) |
           std::views::transform([](const std::optional<int>& o) { return *o; });
  return std::ranges::fold_left(r, 0, std::plus<>{});  // SITE I81.a
}

// I82 eachline_reverse: no natural form.

double idiom_I83_heterogeneous_tuple_trap() {
  return std::apply([](auto... xs) { return (0.0 + ... + (xs * 2)); }, std::tuple{1, 2.0, 3});  // NOSITE I83
}

// I84 ntuple_map: no natural form.

std::optional<int> idiom_I85_option_map_trap(std::optional<int> o) {
  return o.transform([](int x) { return x * 2; });  // NOSITE I85
}

int idiom_I86_keyed_lookup_trap(const std::map<int, int>& m, int k) {
  auto it = m.find(k);  // NOSITE I86
  return it != m.end() ? it->second : 0;
}

int idiom_I87_find_in_hashmap(const std::unordered_map<int, int>& m, int t) {
  auto it = std::ranges::find_if(m, [t](const auto& kv) { return kv.second > t; });  // SITE I87.a
  return it != m.end() ? it->first : -1;
}

int idiom_I88_hashmap_values_sum_loop(const std::unordered_map<int, int>& m) {
  int s = 0;
  for (const auto& [k, val] : m) s += val;  // SITE I88.a
  return s;
}

std::vector<int> idiom_I89_sorted_map_keys(const std::map<int, int>& m) {
  auto ks = m | std::views::keys;
  return std::vector<int>(ks.begin(), ks.end());  // SITE I89.a
}

int idiom_I90_list_sum(const std::list<int>& l) {
  return std::accumulate(l.begin(), l.end(), 0);  // SITE I90.a
}

std::size_t idiom_I91_io_count_nonempty(std::istream& in) {
  std::string line;
  std::size_t n = 0;
  while (std::getline(in, line))  // SITE I91.a
    if (line != "") ++n;
  return n;
}

void idiom_I92_macro_argument_all(const std::vector<int>& v) {
  assert(std::ranges::all_of(v, [](int x) { return x > 0; }));  // SITE I92.a
}

#define SUM_ALL(v, acc) for (auto x_ : (v)) (acc) += x_;  // SITE I93.a

int idiom_I93_macro_body_loop(const std::vector<int>& a, const std::vector<int>& b) {
  int s = 0;
  SUM_ALL(a, s)
  SUM_ALL(b, s)
  return s;
}

template <std::ranges::random_access_range R>
int gsum(R&& r) {
  int s = 0;
  for (int x : r) s += x;  // SITE I94.a
  return s;
}

int idiom_I94_generic_overconstrained(const std::vector<int>& v) {
  return gsum(v);  // SITE I94.i
}

template <class C>
auto idiom_I95_generic_unconstrained_index(const C& c) {
  return c[c.size() / 2];  // SITE I95.a
}

template <class T>
void idiom_I96_uninstantiated_sort(T& xs) {
  std::sort(xs.begin(), xs.end());  // SITE I96.a
}

void idiom_I101_index_write_single(std::vector<int>& v, std::size_t k, int x) {
  v[k] = x;  // SITE I101.a
}

void idiom_I102_swap_two(std::vector<int>& v, std::size_t i, std::size_t j) {
  std::swap(v[i], v[j]);  // SITE I102.a
}

int idiom_I103_slice_variable_sum(const std::vector<int>& v, std::size_t i, std::size_t j) {
  return std::accumulate(v.begin() + i, v.begin() + j, 0);  // SITE I103.a
}

int idiom_I104_back_access(const std::vector<int>& v) {
  return v.back();  // SITE I104.a
}

std::vector<double> idiom_I105_prealloc_then_fill(const std::vector<double>& a) {
  std::vector<double> out(a.size());  // SITE I105.a
  for (std::size_t i = 0; i < a.size(); ++i) out[i] = a[i] * 2.0;  // SITE I105.b
  return out;
}

void idiom_I106_pop_back(std::vector<int>& v) {
  v.pop_back();  // SITE I106.a
}

void idiom_I107_push_back(std::vector<int>& v, int x) {
  v.push_back(x);  // SITE I107.a
}

// I108 matrix_column_sums: no natural form.

long idiom_I109_nested_pairs_loop(const std::vector<int>& a, int t) {
  long n = 0;
  for (std::size_t i = 0; i < a.size(); ++i)        // SITE I109.a
    for (std::size_t j = i + 1; j < a.size(); ++j)  // SITE I109.b
      if (a[i] + a[j] == t) ++n;
  return n;
}

int idiom_I110_is_empty_check(const std::vector<int>& v) {
  if (v.empty()) return 0;  // SITE I110.a
  return 1;
}

// ======================================================================== spec v2 idioms
// (I111-I207; each covers a codebook v2 rule, see ../catalogue.md)

long idiom_I111_bound_equals_creation_length(int n) {
  std::vector<int> a(n, 1);
  long s = 0;
  for (int i = 0; i < n; ++i) s += a[i];  // SITE I111.a
  return s;
}

double idiom_I112_bound_unrelated_prefix(const double* p, int n) {
  double s = 0;
  for (int i = 0; i < n; ++i) s += p[i];  // SITE I112.a
  return s;
}

int idiom_I113_slice_local_multi(const std::vector<int>& v, std::size_t lo, std::size_t hi) {
  std::span<const int> s = std::span<const int>(v).subspan(lo, hi - lo);  // SITE I113.a
  int t = 0;
  for (int x : s) t += x;  // SITE I113.b
  return t + static_cast<int>(s.size());  // SITE I113.c
}

int consume_span(std::span<const int> s) {
  int t = 0;
  for (int x : s) t += x;  // HELPER-SITE (belongs to consume_span, not compared)
  return t;
}

int idiom_I114_slice_passed_unknown(const std::vector<int>& v, std::size_t k) {
  return consume_span(std::span<const int>(v).subspan(k));  // SITE I114.a
}

int idiom_I115_whole_range_view_trap(const std::vector<int>& v) {
  return consume_span(std::span<const int>(v));  // NOSITE I115
}

int idiom_I116_const_bounds_slice_sum(const std::vector<int>& v) {
  return std::accumulate(v.begin() + 2, v.begin() + 5, 0);  // SITE I116.a
}

std::size_t idiom_I117_raw_view_iso_c(const std::string& s) {
  return std::strlen(s.c_str());  // SITE I117.a
}

std::string idiom_I119_string_concat_two(const std::string& a, const std::string& b) {
  return a + b;  // SITE I119.a
}

std::string idiom_I120_string_concat_literal(const std::string& s) {
  return s + ".txt";  // SITE I120.a
}

void idiom_I121_string_append_seq(std::string& s, const std::string& t) {
  s += t;  // SITE I121.a
}

std::string idiom_I122_string_decode_ctor(const std::vector<char>& bytes) {
  return std::string(bytes.begin(), bytes.end());  // SITE I122.a
}

std::string idiom_I123_string_conversion_trap(std::string_view sv) {
  return std::string(sv);  // NOSITE I123
}

bool idiom_I128_retraversal_branches(const std::vector<int>& a, bool c, int x) {
  if (c) return std::find(a.begin(), a.end(), x) != a.end();  // SITE I128.a
  return std::any_of(a.begin(), a.end(), [x](int y) { return y > x; });  // SITE I128.b
}

long idiom_I129_nested_rerun_other_source(const std::vector<int>& a, const std::vector<int>& b) {
  long n = 0;
  for (int x : a)    // SITE I129.a
    for (int y : b)  // SITE I129.b
      if (x == y) ++n;
  return n;
}

int idiom_I130_continued_cursor(const std::vector<int>& v) {
  auto it = v.begin();
  while (it != v.end() && *it == 0) ++it;  // SITE I130.a
  int s = 0;
  for (; it != v.end(); ++it) s += *it;  // SITE I130.b
  return s;
}

std::size_t idiom_I131_secondary_cursor_compaction(const std::vector<int>& a, std::vector<int>& out) {
  std::size_t k = 0;
  for (std::size_t i = 0; i < a.size(); ++i) {  // SITE I131.a
    if (a[i] > 0) {
      out[k] = a[i];
      ++k;
    }
  }
  return k;
}

int idiom_I132_foreach_var_index(const std::vector<int>& a, const std::vector<std::size_t>& idxs) {
  int s = 0;
  for (std::size_t idx : idxs) s += a[idx];  // SITE I132.a
  return s;
}

int idiom_I133_derived_local_index(const std::vector<int>& a, std::size_t cols) {
  std::size_t rows = a.size() / cols;
  int s = 0;
  for (std::size_t r = 0; r < rows; ++r) {  // SITE I133.a
    for (std::size_t c = 0; c < cols; ++c) {
      std::size_t k = r * cols + c;
      s += a[k];
    }
  }
  return s;
}

int idiom_I134_header_subscript_outer(const std::vector<std::vector<int>>& m) {
  int s = 0;
  for (std::size_t i = 0; i < m.size(); ++i)  // SITE I134.a
    for (int x : m[i]) s += x;                // SITE I134.b
  return s;
}

int idiom_I135_bounds_check_guard(const std::vector<int>& a, std::size_t i) {
  return i < a.size() ? a[i] : 0;  // SITE I135.a
}

void idiom_I136_erase_remove_two_statements(std::vector<int>& v) {
  auto it = std::remove_if(v.begin(), v.end(), [](int x) { return x < 0; });
  v.erase(it, v.end());  // SITE I136.a
}

void idiom_I137_resize_vec(std::vector<int>& v, std::size_t n) {
  v.resize(n);  // SITE I137.a
}

std::size_t idiom_I138_find_first_of_set(const std::string& s) {
  return s.find_first_of(" \t");  // SITE I138.a
}

template <class T>
std::size_t idiom_I139_generic_element_only(const std::vector<T>& v) {
  std::size_t n = 0;
  for (const T& x : v) {  // SITE I139.a
    (void)x;
    ++n;
  }
  return n;
}

struct Obj {
  int alpha;
};

void idiom_I141_reference_element_field_write(const std::vector<Obj*>& ws) {
  for (Obj* w : ws) w->alpha = 0;  // SITE I141.a
}

int idiom_I142_assert_in_loop(const std::vector<int>& v) {
  int s = 0;
  for (int x : v) {  // SITE I142.a
    assert(x >= 0);
    s += x;
  }
  return s;
}

int idiom_I143_throwing_check_in_loop(const std::vector<int>& v) {
  int s = 0;
  for (int x : v) {  // SITE I143.a
    if (x < 0) throw std::invalid_argument("negative element");
    s += x;
  }
  return s;
}

[[noreturn]] void idiom_I144_infinite_source_loop(std::vector<long>& log) {
  for (long n : std::views::iota(0L)) log.push_back(n);  // SITE I144.a
  __builtin_unreachable();
}

void sink_call();
void idiom_I146_counting_foreach_trap() {
  std::ranges::for_each(std::views::iota(0, 3), [](int) { sink_call(); });  // NOSITE I146
}

bool contains(const std::vector<int>& v, int x) {
  return std::find(v.begin(), v.end(), x) != v.end();  // HELPER-SITE (belongs to contains, not compared)
}

bool idiom_I147_repo_wrapper_call_trap(const std::vector<int>& v, int x) {
  return contains(v, x);  // NOSITE I147
}

struct Counter {
  int n;
  int size() const { return n; }
};

int idiom_I148_user_method_trap(const Counter& c) {
  return c.size();  // NOSITE I148
}

int idiom_I150_first_element(const std::vector<int>& v) {
  return v[0];  // SITE I150.a
}

constexpr std::size_t CENTER = 2;
int idiom_I151_const_index_named(const std::vector<int>& v) {
  return v[CENTER];  // SITE I151.a
}

int idiom_I156_fixed_pair_record(int lo, int len) {
  std::array<int, 2> sp{lo, len};
  int a = sp[0];  // SITE I156.a
  int b = sp[1];  // SITE I156.b
  return a + b;
}

template <class T>
void idiom_I158_generic_method_undetermined(T& t) {
  t.push_back(1);  // SITE I158.a
}

struct Ring {
  std::vector<int> d;
  int operator[](std::size_t i) const { return d[i % d.size()]; }  // HELPER-SITE (belongs to Ring, not compared)
};

int idiom_I159_repo_type_positional_subscript(const Ring& r, std::size_t k) {
  return r[k];  // SITE I159.a
}

int idiom_I160_straight_line_cursor(const std::vector<int>& v) {
  auto it = v.begin();
  int a = *it;  // SITE I160.a
  ++it;
  int b = *it;  // SITE I160.b
  return a - b;
}

int idiom_I161_back_via_prev_end(const std::vector<int>& v) {
  return *std::prev(v.end());  // SITE I161.a
}

void idiom_I163_slice_assign_dest(std::vector<int>& v, const std::vector<int>& x) {
  std::copy(x.begin(), x.end(), v.begin() + 2);  // SITE I163.a
}

void idiom_I164_merge_maps(std::unordered_map<int, int>& m1, const std::unordered_map<int, int>& m2) {
  m1.insert(m2.begin(), m2.end());  // SITE I164.a
}

bool idiom_I165_size_compare_zero(const std::vector<int>& v) {
  return v.size() > 0;  // SITE I165.a
}

bool is_prefix(std::span<const int> p, std::span<const int> s) {
  if (p.empty()) return true;
  if (s.empty() || p[0] != s[0]) return false;
  return is_prefix(p.subspan(1), s.subspan(1));  // SITE I169.a
}

int idiom_I169_recursion_mismatch_exit(const std::vector<int>& p, const std::vector<int>& s) {
  return is_prefix(p, s) ? 1 : 0;
}

int idiom_I170_worklist_loop(std::vector<int>& st) {
  int n = 0;
  while (!st.empty()) {  // SITE I170.a
    int x = st.back();
    st.pop_back();
    if (x > 1) st.push_back(x / 2);
    ++n;
  }
  return n;
}

void idiom_I171_descending_interior_start(const std::vector<int>& a, long s, std::vector<int>& out) {
  for (long i = s; i >= 0; --i) out.push_back(a[i]);  // SITE I171.a
}

long idiom_I172_modulo_wrap_neighbour(const std::vector<int>& a) {
  std::size_t n = a.size();
  long s = 0;
  for (std::size_t i = 0; i < n; ++i) s += a[i] * a[(i + 1) % n];  // SITE I172.a
  return s;
}

void idiom_I173_reversed_lockstep(const std::vector<int>& a, const std::vector<int>& b, std::vector<int>& out) {
  for (std::size_t i = a.size(); i-- > 0;) out.push_back(a[i] + b[i]);  // SITE I173.a
}

void idiom_I174_stream_sink_copy(const std::vector<int>& v, std::ostream& os) {
  std::copy(v.begin(), v.end(), std::ostream_iterator<int>(os, " "));  // SITE I174.a
}

void use_at(const std::vector<int>& v, std::size_t i);
void idiom_I175_escaping_loop_position(const std::vector<int>& v) {
  for (std::size_t i = 0; i < v.size(); ++i) use_at(v, i);  // SITE I175.a
}

int idiom_I176_conditional_compilation(const std::vector<int>& v) {
  int s = 0;
#if defined(CONF_FAST_PATH)
  for (int x : v) s += x;  // SITE I176.a
#else
  for (int x : v) s += x;  // SITE I176.b
#endif
  return s;
}

void idiom_I181_key_range_erase_trap(std::multimap<int, int>& m, int k) {
  auto r = m.equal_range(k);
  m.erase(r.first, r.second);  // NOSITE I181
}

std::string idiom_I182_substring_copy(const std::string& s, std::size_t pos, std::size_t n) {
  return s.substr(pos, n);  // SITE I182.a
}

int idiom_I183_destructure_pair(const std::array<int, 2>& arr) {
  auto [a, b] = arr;  // SITE I183.a
  return a + b;
}

void idiom_I185_shift_left_in_place(std::vector<int>& a) {
  for (std::size_t i = 0; i + 1 < a.size(); ++i) a[i] = a[i + 1];  // SITE I185.a
}

std::vector<int> idiom_I189_sorted_difference(const std::vector<int>& a, const std::vector<int>& b) {
  std::vector<int> out;
  std::set_difference(a.begin(), a.end(), b.begin(), b.end(), std::back_inserter(out));  // SITE I189.a
  return out;
}

int idiom_I197_size_local_two_reads(const std::vector<int>& v) {
  auto n = v.size();
  return v[n - 1] - v[n - 2];  // SITE I197.a I197.b
}

void idiom_I198_last_element_test_in_loop(const std::vector<int>& a, std::vector<int>& out) {
  for (std::size_t i = 0; i < a.size(); ++i) out.push_back(i + 1 < a.size() ? a[i] : -a[i]);  // SITE I198.a
}

bool idiom_I200_regex_search(const std::string& s) {
  return std::regex_search(s, std::regex("[0-9]+"));  // SITE I200.a
}

int idiom_I201_parse_trap(const std::string& s) {
  return std::stoi(s);  // NOSITE I201
}

}  // namespace conf
