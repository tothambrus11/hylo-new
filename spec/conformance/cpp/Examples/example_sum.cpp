// Conformance corpus, C++: example-code context idiom under a capitalised "Examples/" segment
// (codebook v2 R-CTX-ROLE: segments match case-insensitively, so code_role = example).
#include <vector>

int idiom_I177_example_dir_capitalised(const std::vector<int>& v) {
  int s = 0;
  for (int x : v) s += x;  // SITE I177.a
  return s;
}
