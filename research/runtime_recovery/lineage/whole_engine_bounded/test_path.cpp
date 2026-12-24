#include "../reciprocal/clean_geometry.hpp"
#include "../reciprocal/inherited_geometry.hpp"
#include "../reciprocal/cooperative_path.hpp"
#include "../reciprocal/rolling_broad_path.hpp"
#include <cstring>
int main(int argc,char**argv){
 Tape tape(argv[1]);const Q*q=tape.q+5015135;rolling_broad::Owner owner;
 uint64_t cases=0,nonzero=0;int bad=0;double maxdiff=0;
 for(int i=0;i<450000;i+=(i<2048?1:37)){
  int base=i<2000?0:max(0,i-(i%17==0?193:1024+i%500));
  auto span=std::span<const Q>(q+base,i-base+1);float raw[196]{},now[196]{},g[370]{},x[50]{};
  cooperative_path::features(span,i-base,raw,raw+72,raw+136);inherited_V11::trajectory(span,i-base,g);
  owner.features(q,base,i,now,now+72,now+136,x);++cases;
  for(int k=0;k<246;k++){
   float u=k<196?raw[k]:g[320+k-196],v=k<196?now[k]:x[k-196];
   if(memcmp(&u,&v,4)){if(u!=v)nonzero++;maxdiff=max(maxdiff,abs(double(u)-v));if(bad++<10)cerr<<"mismatch "<<i<<" "<<base<<" "<<k<<" "<<u<<" "<<v<<"\n";}
  }
 }
 cout<<"cases="<<cases<<" raw_steps="<<owner.raw<<" cached_blocks="<<owner.hits<<" builds="<<owner.builds<<" fixed_bytes="<<sizeof(owner)<<" bit_mismatches="<<bad<<" value_mismatches="<<nonzero<<" maxdiff="<<maxdiff<<"\n";return nonzero!=0;
}
