// Conformance corpus, C++: header deduplication idiom (I100). Included by tu_a.cpp and
// tu_b.cpp; exactly one record is expected, anchored here.
#pragma once
#include <vector>

inline int idiom_I100_header_dedup(const std::vector<int>& v) {
  int s = 0;
  for (int x : v) s += x;  // SITE I100.a
  return s;
}
