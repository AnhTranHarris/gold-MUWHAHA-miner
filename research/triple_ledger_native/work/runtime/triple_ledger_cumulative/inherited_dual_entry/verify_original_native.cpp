// Re-execute the unmodified original native specialist on original received
// quotes and original actual fill/settlement events, admitted only at their ordinals.
#include <cstdint>
struct Q { int64_t t; int32_t b,a; };
#include "original_c49_51/dual_ledger.hpp"
#include "original_c49_51/sensing.hpp"
#include "original_c49_51/topology.hpp"
#include "original_c49_51/specialist.hpp"
#include <cstdio>
extern "C" int replay_inherited(const Q*q,int nq,const int32_t*f,int n,const int8_t*chosen,const float*advice,const int8_t*state,const int8_t*group,const int8_t*legacy,int mode,const int64_t*events,int ne,double*out){
 try{
  hg41::Ledger book;book.init(2LL*n);hg42::Sensing sense;sense.warm(q,f[0]);hg43::Specialist learner;learner.init(n,mode,advice,state,group,legacy);
  int k=0,e=0;for(int j=f[0];j<nq&&k<n;++j){
   if(f[k]==j){float fast[180],top[84];sense.fast.features(fast);hg43::feature(sense.clocks.q,int(sense.clocks.q.size())-1,top);learner.decide(k,state[k],chosen[k],j-1,q[j-1].t,fast,top,book);++k;}
   sense.receive(j,q[j]);book.quote(j,q[j].t,q[j].b,q[j].a);
   for(;e<ne&&events[6LL*e]==j;++e){auto*v=events+6LL*e;if(v[1]==0)book.settle(int(v[2]),j,q[j].t,int(v[5]));else book.fill(int(v[2]),j,q[j].t,q[j].b,q[j].a,int(v[3]),int(v[4]));}
  }
  if(k!=n)return 0;std::copy(learner.trace.begin(),learner.trace.end(),out);return 1;
 }catch(const std::exception& e){fprintf(stderr,"original replay: %s\n",e.what());return 0;}
}
