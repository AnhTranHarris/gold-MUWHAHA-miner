#include <algorithm>
#include <cmath>
#include <cstdint>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
constexpr int F=36,K=6;
extern "C" void micro(const Q*q,int n,const int*f,const int8_t*s,const int16_t*ref,int N,float*x,int32_t*rr,int8_t*state){
 for(int i=0;i<N;i++){
  int u=f[i],j=u+ref[i];if(ref[i]<=0||j>=n||q[j].t-q[u].t>=30000)continue;int sg=s[i]?-1:1;
  auto mark=[&](int z){return s[i]?q[u].b-q[z].a-2:q[z].b-q[u].a-2;};
  int v=mark(j),hi=mark(u),lo=hi,changes=0;bool gap=false;for(int z=u+1;z<=j;z++){if(q[z].t-q[z-1].t>2000){gap=true;break;}int w=mark(z);hi=max(hi,w);lo=min(lo,w);changes+=(w>0)!=(mark(z-1)>0);}if(gap)continue;
  state[i]=v>0?2:hi>0?1:0;auto *a=x+i*F;auto as=[](double z){return float(asinh(z));};
  a[0]=1;a[1]=as(v/100.);a[2]=as(hi/100.);a[3]=as(lo/100.);a[4]=as((hi-v)/100.);a[5]=(q[j].t-q[u].t)/30000.;a[6]=as((q[j].a-q[j].b)/10.);a[7]=as((q[j].t-q[j-1].t)/100.);a[8]=as(changes/5.);a[9]=as(sg*(q[j].b-q[j-1].b)/5.);a[10]=as(sg*(q[j].a-q[j-1].a)/5.);
  int lags[]={1,4,16,64};for(int k=0;k<4;k++){int p=max(0,j-lags[k]);a[11+k*4]=as(sg*(q[j].b-q[p].b)/10.);a[12+k*4]=as(sg*(q[j].a-q[p].a)/10.);a[13+k*4]=as((q[j].a-q[j].b-q[p].a+q[p].b)/10.);a[14+k*4]=as((q[j].t-q[p].t)/100.);}
  for(int k=0;k<3;k++){int span=k==0?100:k==1?500:2000;int p=upper_bound(q,q+j+1,q[j].t-span,[](int64_t t,const Q &z){return t<z.t;})-q-1;p=max(0,p);a[27+k*3]=as(sg*(q[j].b-q[p].b)/10.);a[28+k*3]=as(sg*(q[j].a-q[p].a)/10.);a[29+k*3]=as((q[j].a-q[j].b-q[p].a+q[p].b)/10.);}
  int d[K]={100,250,500,1000,500,1000};for(int k=0;k<K;k++){
   for(int p=j+1;p<n&&q[p].t-q[u].t<=30000;p++){
    if(q[p].t-q[p-1].t>2000)break;int dv=mark(p)-v;
    if(q[p].t-q[j].t>=d[k]||(k>=4&&(dv>=5||dv<=-10))){rr[i*K+k]=p-u;break;}
   }
  }
 }
}
