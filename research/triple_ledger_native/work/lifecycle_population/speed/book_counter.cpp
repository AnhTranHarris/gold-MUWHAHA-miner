// Exact streaming acceleration of r99_book_policy_counter.cpp.
// Same offer/slot rules, strict maturity, and ascending-key float additions.
#include "../../runtime/triple_ledger_cumulative/original_v16/competition.cpp"
#include <cstring>
#include <memory>
#include <utility>
struct Input {
    int64_t dt,t;
    int8_t p;
    int32_t mask[2];
    float score[14];
};
struct CachedRow {
    S before;
    int32_t st;
    int8_t chosen;
    bool branch_built=false;
    std::vector<std::pair<int,int>> diff;
};
struct Cache {
    std::vector<Input> input;
    std::vector<CachedRow> rows;
    S slots{-1,-1,-1};
    double th[2]{};
    bool initialized=false;
};
extern "C" void* tl_counter_new(){try{return new Cache;}catch(...){return nullptr;}}
extern "C" void tl_counter_free(void*p){delete static_cast<Cache*>(p);}
extern "C" int tl_counter(void*handle,int n,const int64_t*dt,const int64_t*t,
 const int8_t*p,const int32_t*mask,const float*score,const double*th,
 const int32_t*cash,const uint8_t*known,const int64_t*ready,int book,
 int64_t cutoff,float*out,int32_t*st,int8_t*chosen,int64_t*mature,
 int32_t*unresolved,int32_t*compared) {
 if(!handle||n<0||book<0||book>2)return 0;
 try {
 auto& c=*static_cast<Cache*>(handle);
 bool same=c.initialized&&n>=int(c.rows.size())&&!std::memcmp(c.th,th,2*sizeof(double));
 if(same)for(size_t i=0;i<c.input.size();++i){
   auto&x=c.input[i];
   if(x.dt!=dt[i]||x.t!=t[i]||x.p!=p[i]||std::memcmp(x.mask,mask+2*i,sizeof(x.mask))||std::memcmp(x.score,score+14*i,sizeof(x.score))){same=false;break;}
 }
 if(!same){c=Cache{};std::memcpy(c.th,th,2*sizeof(double));c.initialized=true;}
 for(int i=int(c.rows.size());i<n;++i){
   if(i&&dt[i]<dt[i-1]) return 0;
   Input x{};x.dt=dt[i];x.t=t[i];x.p=p[i];std::memcpy(x.mask,mask+2*i,sizeof(x.mask));std::memcpy(x.score,score+14*i,sizeof(x.score));c.input.push_back(x);
   const int j=avail(c.slots,dt[i]);
   CachedRow r{c.slots,state(c.slots,dt[i]),-1,false,{}};
   if(j>=0&&t[i]-dt[i]<=2000){
     const int s=offer(i,r.st,p,mask,score,th);
     if(s>=0){c.slots[j]=t[i]+30000;r.chosen=s;}
   }
   c.rows.push_back(std::move(r));
 }
 for(int i=0;i<n;++i){
   auto&r=c.rows[i];st[i]=r.st;chosen[i]=r.chosen;
   std::fill(out+4*i,out+4*i+4,0.f);mature[i]=-1;unresolved[i]=0;compared[i]=0;
   int j=avail(r.before,dt[i]);
   if(j<0||t[i]-dt[i]>2000||dt[i]+125000>=cutoff)continue;
   // A chronological source frontier must contain all offers strictly before cutoff.
   // If a nonstandard caller supplies an incomplete prefix, do not cache that branch.
   // Caller enforces received-prefix contract and monotonically increasing cutoff.
   if(!r.branch_built){
     S yes=r.before,no=r.before;yes[j]=t[i]+30000;
     for(int z=i+1;z<n&&dt[z]<=dt[i]+90000;++z){
       if(t[z]-dt[z]>2000)continue;
       int ys=-1,ns=-1;
       int k=avail(yes,dt[z]);
       if(k>=0){ys=offer(z,state(yes,dt[z]),p,mask,score,th);if(ys>=0)yes[k]=t[z]+30000;}
       k=avail(no,dt[z]);
       if(k>=0){ns=offer(z,state(no,dt[z]),p,mask,score,th);if(ns>=0)no[k]=t[z]+30000;}
       // Original std::map<int,int> iteration order: 2*z then 2*z+1.
       for(int s=0;s<2;++s){int sign=(ns==s)-(ys==s);if(sign)r.diff.emplace_back(2*z+s,sign);}
     }
     r.branch_built=true;
   }
   int64_t last=dt[i]+125000;
   for(auto [k,sign]:r.diff){
     compared[i]++;
     bool v=known[k]&&ready[k]<cutoff;
     int64_t g=v?int64_t(cash[k]):0;
     if(book==2)g=-g;
     out[4*i]+=sign*(v?g:0);out[4*i+1]+=sign*(v&&g>0);
     out[4*i+2]+=sign;out[4*i+3]+=sign*!v;
     if(!v)unresolved[i]++;else last=std::max(last,ready[k]);
   }
   mature[i]=last;
 }
 return 1;
 }catch(...){return 0;}
}
// V16 original target callback returns exactly one requested branch row.
// Advance both original chronological slot clocks to that row; evaluate
// that row's two conditional branches, preserving all original additions.
extern "C" int tl_v16_row(int n,int i,const int64_t*dt,const int64_t*t,
 const int8_t*p,const int32_t*mask,const float*score,const double*th,
 const int32_t*y,float*out) {
 if(i<0||i>=n)return 0;
 S fixed{-1,-1,-1},policy{-1,-1,-1};
 for(int z=0;z<i;++z) {
   int j=avail(fixed,dt[z]);
   if(j>=0&&p[z]>=0)fixed[j]=t[z]+30000;
   j=avail(policy,dt[z]);
   if(j>=0&&t[z]-dt[z]<=2000&&offer(z,state(policy,dt[z]),p,mask,score,th)>=0)policy[j]=t[z]+30000;
 }
 std::fill(out,out+11,0.f);out[4]=state(fixed,dt[i]);out[9]=state(policy,dt[i]);out[10]=-1;
 int j=avail(fixed,dt[i]);
 if(p[i]<0&&j>=0&&t[i]-dt[i]<=2000){
   S yes=fixed,no=fixed;yes[j]=t[i]+30000;
   for(int z=i+1;z<n&&dt[z]<=dt[i]+90000;++z)if(p[z]>=0){
     int a=avail(yes,dt[z]),b=avail(no,dt[z]);
     if(a>=0)yes[a]=t[z]+30000;if(b>=0)no[b]=t[z]+30000;
     int sign=(b>=0)-(a>=0);int v=y[5*z],g=y[5*z+1+p[z]];
     out[0]+=sign*(v?g:0);out[1]+=sign*(v&&g>0);out[2]+=sign;out[3]+=sign*!v;
   }
 }
 j=avail(policy,dt[i]);
 if(j>=0&&t[i]-dt[i]<=2000){
   S yes=policy,no=policy;yes[j]=t[i]+30000;
   for(int z=i+1;z<n&&dt[z]<=dt[i]+90000;++z){
     if(t[z]-dt[z]>2000)continue;
     for(int b=0;b<2;b++){
       auto&rs=b?no:yes;int k=avail(rs,dt[z]);if(k<0)continue;
       int s=offer(z,state(rs,dt[z]),p,mask,score,th);if(s<0)continue;
       rs[k]=t[z]+30000;int sign=b?1:-1;int v=y[5*z],g=y[5*z+1+s];
       out[5]+=sign*(v?g:0);out[6]+=sign*(v&&g>0);out[7]+=sign;out[8]+=sign*!v;
     }
   }
   out[10]=offer(i,int(out[9]),p,mask,score,th);
 }
 return 1;
}
