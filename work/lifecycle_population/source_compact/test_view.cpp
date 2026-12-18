#include <cstdint>
#include <vector>
#include <cassert>
struct Q {int64_t t;int32_t b,a;};
#include "tl_received_view.hpp"
int main(){
 std::vector<Q> tape;
 tlquote::View v;
 tlquote::Prefix<1025> p;
 int64_t running=0;
 for(int j=0;j<30000;++j){
  tape.push_back({int64_t(j)*17,j,j+12});
  if(j==15321){v.clear();p.clear();running=0;}
  v.rebind_before(tape.data(),j);
  size_t n=v.size();bool rejected=false;
  try{(void)v[n];}catch(const std::out_of_range&){rejected=true;}assert(rejected);
  if(n)assert(v.back().b==j-1);
  v.append();assert(v.back().b==j&&v.size()==n+1);
  running+=j;p.push_back(running);
  for(size_t offset:{size_t(0),size_t(16),size_t(1024)}){
   if(n>=offset){int64_t expected=running;for(size_t k=0;k<offset;k++)expected-=j-k;assert(p[n-offset]==expected);}
  }
  if(n>=1025){rejected=false;try{(void)p[n-1025];}catch(const std::out_of_range&){rejected=true;}assert(rejected);}
 }
 tlquote::View s(tape.data()+10,50);assert(s[0].b==10&&s.back().b==59);
 assert(tlquote::appended==30000&&tlquote::borrowed==50);
}
