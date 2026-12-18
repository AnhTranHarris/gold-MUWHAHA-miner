// Same original counterfactual competition and signed book target, evaluated
// from captured pre-offer slots, not by replaying arbitrary historical offers.
#include "original_v16/competition.cpp"
#include <map>
extern "C" int rolling_direct(int n,const int64_t*dt,const int64_t*t,const int8_t*p,
 const int32_t*mask,const float*score,const double*th,const int32_t*cash,
 const uint8_t*known,const int64_t*ready,int book,int64_t cutoff,
 const int64_t*pre,float*out,int32_t*info) {
 if(n<=0||book<0||book>2||dt[0]+125000>=cutoff)return 0;
 S slots{pre[0],pre[1],pre[2]};int j=avail(slots,dt[0]);info[0]=state(slots,dt[0]);
 std::fill(out,out+4,0.f);info[1]=0;info[2]=0;
 if(j<0||t[0]-dt[0]>2000)return 0;
 S yes=slots,no=slots;yes[j]=t[0]+30000;
 std::map<int,int> diff;
 for(int z=1;z<n&&dt[z]<=dt[0]+90000;z++){
  if(t[z]-dt[z]>2000)continue;
  for(int b=0;b<2;b++){auto&rs=b?no:yes;int k=avail(rs,dt[z]);if(k<0)continue;
   int s=offer(z,state(rs,dt[z]),p,mask,score,th);if(s<0)continue;
   rs[k]=t[z]+30000;diff[2*z+s]+=b?1:-1;}
 }
 for(auto[k,sign]:diff){if(!sign)continue;info[2]++;
  bool v=known[k]&&ready[k]<cutoff;int64_t g=v?int64_t(cash[k]):0;if(book==2)g=-g;
  out[0]+=sign*(v?g:0);out[1]+=sign*(v&&g>0);out[2]+=sign;out[3]+=sign*!v;
  if(!v)info[1]++;
 }
 return 1;
}
