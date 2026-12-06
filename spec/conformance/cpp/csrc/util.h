/* Conformance corpus: a pure-C header in a repository that has C sources (csrc/util.c).
   Codebook v2 R-LANG-2: no C++-only token and the repository has a .c file, so the header is
   C, outside the population: no record. */
#ifndef CONF_UTIL_H
#define CONF_UTIL_H
static inline int idiom_I180_c_header_trap(const int *a, int n) {
  int s = 0;
  for (int i = 0; i < n; i++) s += a[i]; /* NOSITE I180 */
  return s;
}
#endif
