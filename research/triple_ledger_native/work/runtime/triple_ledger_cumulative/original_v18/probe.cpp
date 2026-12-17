#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
constexpr int K=6,B=4096;
struct Cell{int64_t ts=-1;double n=0,w[2]{},cash[2]{},dom[2]{},exclusive[2]{};void age(int64_t t,double half){if(ts>=0){double f=exp2(-double(t-ts)/half);n*=f;for(int s=0;s<2;s++){w[s]*=f;cash[s]*=f;dom[s]*=f;exclusive[s]*=f;}}ts=t;}};
// This is a research-probe book, NOT the executed-trade or perfect-trade book.
extern "C" void probes(int n,const int64_t*dt,const int64_t*t,const int32_t*y,const int32_t*keys,float*out,int64_t*receipt){
 vector<Cell>tab(2*K*B);double half[2]={1200000.,28800000.};int j=0;int64_t matured=0,strict=0,last=-1;
 auto cell=[&](int h,int k,int i)->Cell&{return tab[(h*K+k)*B+keys[i*K+k]];};
 for(int i=0;i<n;i++){
  while(j<i&&t[j]+32000<=dt[i]){matured++;double wt=last<0?1.:clamp((t[j]-last)/1000.,.03,1.);last=t[j];if(y[3*j]&&t[j]-dt[j]<=2000){strict++;double g[2]={double(y[3*j+1]),double(y[3*j+2])};for(int h=0;h<2;h++)for(int k=0;k<K;k++){auto &c=cell(h,k,j);c.age(dt[i],half[h]);c.n+=wt;for(int s=0;s<2;s++){c.w[s]+=wt*(g[s]>0);c.cash[s]+=wt*asinh(g[s]/100.);c.dom[s]+=wt*((g[s]>g[1-s])?.999:(g[s]==g[1-s]?.5:.001));c.exclusive[s]+=wt*(g[s]>0&&g[1-s]<=0);}}}j++;}
  double pw[2][2]{},ec[2][2]{},dm[2][2]{},ex[2][2]{},ws[2]{};
  for(int h=0;h<2;h++)for(int k=0;k<K;k++){auto &c=cell(h,k,i);c.age(dt[i],half[h]);double n0=c.n;double w=n0/(n0+25);if(k==0)w*=.35;ws[h]+=w;for(int s=0;s<2;s++){pw[h][s]+=w*(c.w[s]+12.5)/(n0+25);ec[h][s]+=w*c.cash[s]/(n0+25);dm[h][s]+=w*(c.dom[s]+12.5)/(n0+25);ex[h][s]+=w*c.exclusive[s]/(n0+25);}}
  for(int h=0;h<2;h++)for(int s=0;s<2;s++){double w=max(1e-6,ws[h]);pw[h][s]/=w;ec[h][s]/=w;dm[h][s]/=w;ex[h][s]/=w;}
  double d0=.65*(pw[0][0]-pw[0][1])+.20*(ex[0][0]-ex[0][1])+.15*(ec[0][0]-ec[0][1]);double d1=.65*(pw[1][0]-pw[1][1])+.20*(ex[1][0]-ex[1][1])+.15*(ec[1][0]-ec[1][1]);float*p=out+6*i;p[0]=d0;p[1]=d1;p[2]=.55*d0+.45*d1;p[3]=.45*d1+.55*(d0-d1)+.10*(dm[0][0]-dm[0][1]);for(int s=0;s<2;s++)p[4+s]=.4*(2*pw[0][s]+ec[0][s])+.6*(2*pw[1][s]+ec[1][s]);
 }
 receipt[0]=matured;receipt[1]=strict;
}
