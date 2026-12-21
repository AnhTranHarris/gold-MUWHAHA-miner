#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
namespace cohort18 {
constexpr int K=6,B=4096;
struct Cell{int64_t ts=-1;double an[2]{},aw[2]{},ac[2]{},vn[2]{},pn[2]{},pw[2]{},pc[2]{};void age(int64_t t,double half){if(ts>=0){double f=exp2(-double(t-ts)/half);for(int s=0;s<2;s++){an[s]*=f;aw[s]*=f;ac[s]*=f;vn[s]*=f;pn[s]*=f;pw[s]*=f;pc[s]*=f;}}ts=t;}};

struct State { vector<Cell> tab=vector<Cell>(2*K*B);int j=0;int64_t matured=0,actual=0,virt=0;double half[2]={5400000.,172800000.};
 int next=0; void step(int i,const int64_t*dt,const int64_t*t,const int8_t*p,const int32_t*y,const int32_t*keys,const float*neural,int variant,int8_t*out,float*evidence,int64_t*receipt,int base=0) {if(i+base!=next++||j<base)throw 1;j-=base;
 auto cell=[&](int h,int k,int i)->Cell&{return tab[(h*K+k)*B+keys[i*K+k]];};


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
 receipt[0]=matured;receipt[1]=actual;receipt[2]=virt;j+=base;

} }; }
extern "C" void* v18_cohort_new(){return new cohort18::State;}
extern "C" void v18_cohort_free(void*p){delete static_cast<cohort18::State*>(p);}
extern "C" int v18_cohort_step(void*h,int i,const int64_t*dt,const int64_t*t,const int8_t*p,const int32_t*y,const int32_t*keys,const float*neural,int variant,int8_t*out,float*evidence,int64_t*receipt){try{static_cast<cohort18::State*>(h)->step(i,dt,t,p,y,keys,neural,variant,out,evidence,receipt);return 1;}catch(...){return 0;}}
namespace probe18 {
constexpr int K=6,B=4096;
struct Cell{int64_t ts=-1;double n=0,w[2]{},cash[2]{},dom[2]{},exclusive[2]{};void age(int64_t t,double half){if(ts>=0){double f=exp2(-double(t-ts)/half);n*=f;for(int s=0;s<2;s++){w[s]*=f;cash[s]*=f;dom[s]*=f;exclusive[s]*=f;}}ts=t;}};

struct State { vector<Cell> tab=vector<Cell>(2*K*B);double half[2]={1200000.,28800000.};int j=0;int64_t matured=0,strict=0,last=-1;
 int next=0; void step(int i,const int64_t*dt,const int64_t*t,const int32_t*y,const int32_t*keys,float*out,int64_t*receipt,int base=0) {if(i+base!=next++||j<base)throw 1;j-=base;
 auto cell=[&](int h,int k,int i)->Cell&{return tab[(h*K+k)*B+keys[i*K+k]];};


  while(j<i&&t[j]+32000<=dt[i]){matured++;double wt=last<0?1.:clamp((t[j]-last)/1000.,.03,1.);last=t[j];if(y[3*j]&&t[j]-dt[j]<=2000){strict++;double g[2]={double(y[3*j+1]),double(y[3*j+2])};for(int h=0;h<2;h++)for(int k=0;k<K;k++){auto &c=cell(h,k,j);c.age(dt[i],half[h]);c.n+=wt;for(int s=0;s<2;s++){c.w[s]+=wt*(g[s]>0);c.cash[s]+=wt*asinh(g[s]/100.);c.dom[s]+=wt*((g[s]>g[1-s])?.999:(g[s]==g[1-s]?.5:.001));c.exclusive[s]+=wt*(g[s]>0&&g[1-s]<=0);}}}j++;}
  double pw[2][2]{},ec[2][2]{},dm[2][2]{},ex[2][2]{},ws[2]{};
  for(int h=0;h<2;h++)for(int k=0;k<K;k++){auto &c=cell(h,k,i);c.age(dt[i],half[h]);double n0=c.n;double w=n0/(n0+25);if(k==0)w*=.35;ws[h]+=w;for(int s=0;s<2;s++){pw[h][s]+=w*(c.w[s]+12.5)/(n0+25);ec[h][s]+=w*c.cash[s]/(n0+25);dm[h][s]+=w*(c.dom[s]+12.5)/(n0+25);ex[h][s]+=w*c.exclusive[s]/(n0+25);}}
  for(int h=0;h<2;h++)for(int s=0;s<2;s++){double w=max(1e-6,ws[h]);pw[h][s]/=w;ec[h][s]/=w;dm[h][s]/=w;ex[h][s]/=w;}
  double d0=.65*(pw[0][0]-pw[0][1])+.20*(ex[0][0]-ex[0][1])+.15*(ec[0][0]-ec[0][1]);double d1=.65*(pw[1][0]-pw[1][1])+.20*(ex[1][0]-ex[1][1])+.15*(ec[1][0]-ec[1][1]);float*p=out+6*i;p[0]=d0;p[1]=d1;p[2]=.55*d0+.45*d1;p[3]=.45*d1+.55*(d0-d1)+.10*(dm[0][0]-dm[0][1]);for(int s=0;s<2;s++)p[4+s]=.4*(2*pw[0][s]+ec[0][s])+.6*(2*pw[1][s]+ec[1][s]);
 receipt[0]=matured;receipt[1]=strict;j+=base;

} }; }
extern "C" void* v18_probe_new(){return new probe18::State;}
extern "C" void v18_probe_free(void*p){delete static_cast<probe18::State*>(p);}
extern "C" int v18_probe_step(void*h,int i,const int64_t*dt,const int64_t*t,const int32_t*y,const int32_t*keys,float*out,int64_t*receipt){try{static_cast<probe18::State*>(h)->step(i,dt,t,y,keys,out,receipt);return 1;}catch(...){return 0;}}

extern "C" int v18_cohort_step_offset(void*h,int i,const int64_t*dt,const int64_t*t,const int8_t*p,const int32_t*y,const int32_t*keys,const float*neural,int variant,int8_t*out,float*evidence,int64_t*receipt,int base){try{static_cast<cohort18::State*>(h)->step(i,dt,t,p,y,keys,neural,variant,out,evidence,receipt,base);return 1;}catch(...){return 0;}}
extern "C" int v18_probe_step_offset(void*h,int i,const int64_t*dt,const int64_t*t,const int32_t*y,const int32_t*keys,float*out,int64_t*receipt,int base){try{static_cast<probe18::State*>(h)->step(i,dt,t,y,keys,out,receipt,base);return 1;}catch(...){return 0;}}
extern "C" int v18_cohort_cursor(void*h){return static_cast<cohort18::State*>(h)->j;}
extern "C" int v18_probe_cursor(void*h){return static_cast<probe18::State*>(h)->j;}
