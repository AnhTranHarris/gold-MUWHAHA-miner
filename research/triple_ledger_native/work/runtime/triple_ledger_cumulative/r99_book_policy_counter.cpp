// Additive side-specific observation adapter for the original V16 policy counter.
// The original capacity and offer functions are compiled unchanged.  No new order
// routing or coefficients. A missing outcome is an unknown, never a zero cash fill.
#include "original_v16/competition.cpp"
#include <map>
extern "C" void r99_book_counter(int n,const int64_t*dt,const int64_t*t,
 const int8_t*p,const int32_t*mask,const float*score,const double*th,
 const int32_t*cash,const uint8_t*known,const int64_t*ready,int book,
 int64_t cutoff,float*out,int32_t*st,int8_t*chosen,int64_t*mature,
 int32_t*unresolved,int32_t*compared){
 S slots{-1,-1,-1};
 for(int i=0;i<n;i++){
  int j=avail(slots,dt[i]);st[i]=state(slots,dt[i]);chosen[i]=-1;
  std::fill(out+4*i,out+4*i+4,0.f);mature[i]=-1;unresolved[i]=0;compared[i]=0;
  if(j<0||t[i]-dt[i]>2000)continue;
  S yes=slots,no=slots;yes[j]=t[i]+30000;
  // Keep both action identities before economic evaluation. Identical actions
  // cancel even if unobserved, while different directions never cancel by name.
  std::map<int,int> diff;
  for(int z=i+1;z<n&&dt[z]<=dt[i]+90000;z++){
   if(t[z]-dt[z]>2000)continue;
   for(int b=0;b<2;b++){
    auto &rs=b?no:yes;int k=avail(rs,dt[z]);if(k<0)continue;
    int s=offer(z,state(rs,dt[z]),p,mask,score,th);if(s<0)continue;
    rs[k]=t[z]+30000;diff[2*z+s]+=b?1:-1;
   }
  }
  // A branch is label-eligible only after its last possible child horizon.
  int64_t end=dt[i]+125000;int64_t last=end;
  if(end<cutoff){
   for(auto [k,sign]:diff){
    if(!sign)continue;compared[i]++;
    bool v=known[k]&&ready[k]<cutoff;
    int64_t g=v?int64_t(cash[k]):0;
    if(book==2)g=-g; // objective only; signed economics retained upstream.
    out[4*i]+=sign*(v?g:0);out[4*i+1]+=sign*(v&&g>0);
    out[4*i+2]+=sign;out[4*i+3]+=sign*!v;
    if(!v)unresolved[i]++;else last=std::max(last,ready[k]);
   }
   mature[i]=last;
  }
  int s=offer(i,st[i],p,mask,score,th);if(s>=0){slots[j]=t[i]+30000;chosen[i]=s;}
 }
}
