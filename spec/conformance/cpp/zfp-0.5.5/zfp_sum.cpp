// Conformance corpus, C++: a bundled library in a directory named with a version number
// (codebook v2 R-CTX-VENDOR: zfp-0.5.5 is vendored).
#include <vector>

int idiom_I179_versioned_vendor_dir(const std::vector<int>& v) {
  int s = 0;
  for (int x : v) s += x;  // SITE I179.a
  return s;
}
