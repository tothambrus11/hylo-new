#include <ranges>
#include <list>
#include <vector>
#include <cstdio>
static long calls=0;
struct Pred{ bool operator()(int x) const {++calls; return x==1;} };
template<class C> void run(const char* name){
  C v(10000,0); v.back()=1;
  auto f = v | std::views::filter(Pred{});
  (void)*f.begin();
  calls=0; long s=0;
  for(int r=0;r<100;++r){ auto g=f; s+=*g.begin(); }
  std::printf("%s: copy then begin x100 -> %ld predicate calls\n", name, calls);
}
int main(){ run<std::vector<int>>("vector base (random access)"); run<std::list<int>>("list base (bidirectional)"); }
