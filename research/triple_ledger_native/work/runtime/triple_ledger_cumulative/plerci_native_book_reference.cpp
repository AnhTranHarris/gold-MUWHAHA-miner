#include "parent/dual/dual_ledger.hpp"
#include "parent/third_ledger/max_loss_ledger.hpp"
struct Q{int64_t t;int32_t b,a;};
extern "C" int ledger_reference(const Q*q,int n,const int64_t*anchors,int k,int64_t*d,int64_t*l){
 try{hg41::Ledger a;maxloss::Ledger b;a.init(k);b.init(k);std::vector<std::vector<int>> fills(n),exits(n);
 for(int i=0;i<k;++i){auto r=anchors+5*i;if(r[0]<0||r[0]>=n||r[1]>=n)return 0;fills[r[0]].push_back(i);if(r[1]>=0)exits[r[1]].push_back(i);}
 for(int j=0;j<n;++j){auto v=q[j];a.quote(j,v.t,v.b,v.a);b.quote(j,v.t,v.b,v.a);for(auto i:exits[j]){auto r=anchors+5*i;a.settle(i,j,v.t,r[4]);b.settle(i,j,v.t,r[4]);}for(auto i:fills[j]){auto r=anchors+5*i;a.fill(i,j,v.t,v.b,v.a,r[2],r[3]);b.fill(i,j,v.t,v.b,v.a,r[2],r[3]);}}
 for(int i=0;i<k;++i){auto x=a.row_at(i),y=b.signed_row(i);std::copy(x.begin(),x.end(),d+23*i);std::copy(y.begin(),y.end(),l+23*i);}return k;
 }catch(...){return 0;}
}
