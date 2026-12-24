#include <cstring>
#include "clean_geometry.hpp"
#include "inherited_geometry.hpp"
#include "cooperative_path.hpp"
#ifdef NEW
#include "rolling_broad_path.hpp"
#endif
#include <cstdio>
int main(int argc,char**argv){
 Tape tape(argv[1]);const Q*q=tape.q+5015135;Market m;
#ifdef NEW
 rolling_broad::Owner owner;
#endif
 uint64_t hash=1469598103934665603ULL; for(int i=0;i<450000;i++){
  m.advance(q[i]);if(i>1200&&!(m.events||i%37==0))continue;
  auto base=max<int64_t>(0,m.base-(i%19==0?0:0));auto span=std::span<const Q>(q+base,i-base+1);int d=span.size()-1;float f[1162]{};
#ifdef NEW
  array<SamplePath16,8> shared;auto v=m.features(&shared);inherited_V6::feat(span,d,f);inherited_V7::features(span,d,f+180);owner.features(q,base,i,f+372,f+444,f+508,f+888);inherited_V11::trajectory(span,d,f+568,false);inherited_V15::feature(span,d,f+938,&shared,base);inherited_V16::feature(span,d,f+1022,&shared,base);
#else
  auto v=m.features();inherited_V6::feat(span,d,f);inherited_V7::features(span,d,f+180);cooperative_path::features(span,d,f+372,f+444,f+508);inherited_V11::trajectory(span,d,f+568);inherited_V15::feature(span,d,f+938);inherited_V16::feature(span,d,f+1022);
#endif
  for(float x:v){uint32_t w;memcpy(&w,&x,4);hash=(hash^w)*1099511628211ULL;}for(float x:f){uint32_t w;memcpy(&w,&x,4);hash=(hash^w)*1099511628211ULL;}
 }
 cout<<hash<<"\n";}
