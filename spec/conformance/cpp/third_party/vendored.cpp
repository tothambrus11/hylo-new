// Conformance corpus, C++: vendored-code context idiom (path segment "third_party").
#include <vector>

int idiom_I98_vendored_site(const std::vector<int>& v) {
  int s = 0;
  for (int x : v) s += x;  // SITE I98.a
  return s;
}
