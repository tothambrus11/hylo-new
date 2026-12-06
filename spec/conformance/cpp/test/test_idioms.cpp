// Conformance corpus, C++: test-code context idiom (code_role = test by path segment "test").
#include <vector>

int idiom_I97_test_code_site(const std::vector<int>& v) {
  int s = 0;
  for (int x : v) s += x;  // SITE I97.a
  return s;
}
