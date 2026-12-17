#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
constexpr int K=6,B=4096;
struct Cell{int64_t ts=-1;double an[2]{},aw[2]{},ac[2]{},vn[2]{},pn[2]{},pw[2]{},pc[2]{};void age(int64_t t,double half){if(ts>=0){double f=exp2(-double(t-ts)/half);for(int s=0;s<2;s++){an[s]*=f;aw[s]*=f;ac[s]*=f;vn[s]*=f;pn[s]*=f;pw[s]*=f;pc[s]*=f;}}ts=t;}};
// Observations are queued by modeled fill timestamp; maturity includes the 2s coverage witness.
extern "C" void run_cohort(int n,const int64_t*dt,const int64_t*t,const int8_t*p,const int32_t*y,const int32_t*keys,const float*neural,int variant,int8_t*out,float*evidence,int64_t*receipt){
 vector<Cell> tab(2*K*B);int j=0;int64_t matured=0,actual=0,virt=0;double half[2]={5400000.,172800000.};
 auto cell=[&](int h,int k,int i)->Cell&{return tab[(h*K+k)*B+keys[i*K+k]];};
 for(int i=0;i<n;i++){
  while(j<i&&t[j]+32000<=dt[i]){matured++;if(y[3*j]){int s=out[j],base=p[j];double g[2]={double(y[3*j+1]),double(y[3*j+2])};int best=g[1]>g[0];actual++;virt+=g[best]>0;for(int h=0;h<2;h++)for(int k=0;k<K;k++){auto&c=cell(h,k,j);c.age(dt[i],half[h]);c.an[s]++;c.aw[s]+=g[s]>0;c.ac[s]+=clamp(g[s]/100.,-20.,20.);if(g[best]>0)c.vn[best]++;c.pn[base]++;c.pw[base]+=(g[1-base]>0)-(g[base]>0);c.pc[base]+=clamp((g[1-base]-g[base])/100.,-20.,20.);}}j++;}
  int b=p[i],s=1-b;double dw=0,dc=0,vb=0,pw=0,pc=0,nx=0,pa=0,pq=0;
  // Pool overlapping experts by support, not by pretending overlapping samples are independent.
  for(int h=0;h<2;h++)for(int k=0;k<K;k++){auto&c=cell(h,k,i);c.age(dt[i],half[h]);double a=min(c.an[s],c.an[b]),v=c.vn[s]+c.vn[b],p0=c.pn[b];double wa=(a/(a+40))*(h?1.:.65),wv=(v/(v+50))*(h?1.:.65),wp=(p0/(p0+50))*(h?1.:.65);if(k==0){wa*=.35;wv*=.35;wp*=.35;}dw+=wa*(c.aw[s]/(c.an[s]+1)-c.aw[b]/(c.an[b]+1));dc+=wa*(c.ac[s]/(c.an[s]+1)-c.ac[b]/(c.an[b]+1));pa+=wa;vb+=wv*((c.vn[s]+5)/(v+10)-.5);pq+=wv;pw+=wp*c.pw[b]/(p0+25);pc+=wp*c.pc[b]/(p0+25);nx+=wp;}
  dw/=max(pa,1e-6);dc/=max(pa,1e-6);vb/=max(pq,1e-6);pw/=max(nx,1e-6);pc/=max(nx,1e-6);double z=(s==0?1:-1)*neural[i];bool flip=false;
  if(variant==0)flip=pa>=2&&pq>=2&&dw>.025&&dc>.035&&vb>.035;
  if(variant==1)flip=nx>=2&&pw>.012&&pc>.025;
  if(variant==2)flip=nx>=3&&pw>.025&&pc>.08;
  if(variant==3)flip=nx>=2&&pw>.008&&pc>.02&&z>.025&&vb>-.03;
  if(variant==4)flip=nx>=2&&pw+.12*z>.015&&pc>.04&&vb>0;
  out[i]=flip?s:b;float*e=evidence+6*i;e[0]=dw;e[1]=dc;e[2]=vb;e[3]=pw;e[4]=pc;e[5]=nx;
 }
 receipt[0]=matured;receipt[1]=actual;receipt[2]=virt;
}
