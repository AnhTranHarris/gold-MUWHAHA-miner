
#include <cstdint>
#include <algorithm>
#include <array>
#include "persistence.hpp"
struct Q{int64_t t;int32_t b,a;};
struct T{int64_t f,e,s,orig,units,net,decision,settle_ms;};
constexpr int NA=-1000000000;
constexpr int lat[4]={0,250,1000,2000};
// Per side and latency: max achievable settlement before historical exit (retrospective),
// its causal request ordinal, settlement ordinal, first fixed persistence request and settlement witnesses.
extern "C" int scan(const Q*q,int n,const T*rows,int N,int32_t*out){
 for(int i=0;i<N;i++){auto t=rows[i];if(t.f<0||t.e>=n||t.e<=t.f)return 0;int f=t.f,end=t.e;while(end>f&&q[end].t>q[f].t+30000)--end;
  for(int s=0;s<2;s++){
   auto cash=[&](int j){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;};
   int req[3]={-1,-1,-1};hg49::Run run;int next[4]={f+3,f+3,f+3,f+3};bool gap=false;
   for(int l=0;l<4;l++){int32_t*z=out+((i*2+s)*4+l)*13;z[0]=NA;z[1]=z[2]=-1;for(int h=0;h<3;h++){z[3+3*h]=NA;z[4+3*h]=z[5+3*h]=-1;}z[12]=0;}
   for(int j=f+1;j<=end;j++){
    gap|=q[j].t-q[j-1].t>2000;if(gap)break;
    if(j<f+2)continue;
    run.observe(q[j].t-q[f].t,cash(j));
    for(int h=0;h<3;h++)if(req[h]<0&&run.first[h]>=0)req[h]=j;
    for(int l=0;l<4;l++){
     int32_t*z=out+((i*2+s)*4+l)*13;
     int &k=next[l];k=std::max(k,j+1);while(k<=end&&q[k].t<q[j].t+lat[l])++k;
     if(k>end)continue;
     // reject intervals crossing missing data, not an executable witness.
     bool gap2=false;for(int g=j+1;g<=k;g++)if(q[g].t-q[g-1].t>2000){gap2=true;break;}if(gap2)continue;
     int v=cash(k);if(v>z[0]){z[0]=v;z[1]=j;z[2]=k;}++z[12];
     for(int h=0;h<3;h++)if(req[h]==j){z[3+3*h]=v;z[4+3*h]=j;z[5+3*h]=k;}
    }
   }
  }
 }
 return 1;
}
