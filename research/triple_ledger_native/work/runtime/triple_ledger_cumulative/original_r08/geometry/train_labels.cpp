
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <vector>
#include <cstdio>
#include <cstdlib>
struct Q{int64_t t;int32_t b,a;};
int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
#include "cooperative_trail.hpp"
extern "C" void training_labels(const Q*q,int n,const hgtrail::Episode*e,int count,float*x,float*y,uint8_t*valid){
 for(int i=0;i<count;++i){const auto&a=e[i];int at=a.anchor;auto f=trajectory::features(a.ctx,a.mark,hgtrail::scale_at(q,at,a.s),q[at].a-q[at].b,int(q[at].t-q[a.f].t),a.units);
  std::copy(f.begin(),f.end(),x+int64_t(i)*trajectory::NF);
  int current=int(std::lower_bound(q,q+n,a.time+1000,[](const Q&x,int64_t t){return x.t<t;})-q);
  current=std::min(n,current+1);auto p=hgtrail::path_values(q,current,a);bool known=true;for(auto v:p.valid)known=known&&v;valid[i]=known;
  for(int k=0;k<hgtrail::ACTIONS;++k){float*v=y+int64_t(i)*trajectory::NY+k*8;v[0]=std::max(0.,p.net[k]);v[1]=std::max(0.,-p.net[k]);v[2]=std::max(0.,p.loss[k]);v[3]=std::max(0.,-p.loss[k]);v[4]=p.net[k]-p.wait_net[k];v[5]=p.loss[k]-p.wait_loss[k];v[6]=p.worst[k];v[7]=p.worst[k]-p.wait_worst[k];}
 }
}
