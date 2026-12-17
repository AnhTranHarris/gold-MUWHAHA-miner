#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
struct Cell{int64_t last=-1;double n[2]{},res[2]{},vn=0,vr=0;void decay(int64_t t,double h){double k=last<0?1.:exp2(-double(t-last)/h);for(int s=0;s<2;s++){n[s]*=k;res[s]*=k;}vn*=k;vr*=k;last=t;}};
// x columns: side scores 0,1; estimated win 2,3; signed sell advantage 4;
// learned competing-opportunity pressure 5; side-specific location advantage 6,7.
// labels are read ONLY for selected trades after fill+32s, and never for admission otherwise.
extern "C" int route10(int n,const int64_t*dt,const int64_t*t,const int32_t*group,const int8_t*base,const int8_t*parent,const float*x,const int32_t*y,const int32_t*valid,double threshold,int type,int8_t*out){
 if(n<=0)return 0;array<array<Cell,263>,2> mem{};int64_t slots[3]={-1,-1,-1};int j=0,count=0;double ema=0.,prior=0.;int64_t prev=dt[0];
 for(int i=0;i<n;i++){out[i]=-1;const float*p=x+8*i;int s=base[i];if(s<0||s>1)return -1;int free=0,k0=-1;for(int k=0;k<3;k++)if(slots[k]<dt[i]){free++;if(k0<0)k0=k;}
 if(type>=5){while(j<i&&t[j]+32000<=dt[i]){if(out[j]>=0&&valid[j]){int a=out[j],b=y[2*j+1]>y[2*j];for(int h=0;h<2;h++){int g=group[5*j+1+h];if(g<0||g>=263)return -2;auto&c=mem[h][g];c.decay(dt[i],h?7200000.:1800000.);c.n[a]++;c.res[a]+=(y[2*j+a]>0)-x[8*j+2+a];if(y[2*j+b]>0&&y[2*j]!=y[2*j+1]){c.vn++;c.vr+=(2*b-1)*tanh(abs(double(y[2*j+1])-y[2*j])/100.);}}}j++;}}
 double correction[2]={},vcor=0.;if(type>=5){for(int h=0;h<2;h++){int g=group[5*i+1+h];if(g<0||g>=263)return -2;auto&c=mem[h][g];c.decay(dt[i],h?7200000.:1800000.);for(int a=0;a<2;a++)correction[a]+=.5*c.res[a]/(c.n[a]+40);vcor+=.5*c.vr/(c.vn+60);}}
 double d=p[4]+.50*(correction[1]-correction[0])+.10*vcor;
 if(type>=4&&abs(d)>.07)s=d>0;
 double sc=p[s]; // recompute admission using the FINAL proposed side, never previous-side opportunity.
 if(type==2||type==6){double congestion=(3-free)/3.;sc-=.13*congestion*max(0.,double(p[5])-(sc-.35)*1.5);}
 if(type==3||type==6){double now=p[s];sc+=.05*p[6+s]+.12*(now-prior);}
 if(type>=5)sc+=.28*correction[s];
 double k=exp(-max(0.,double(dt[i]-prev))/30000.);if(i==0){prior=p[s];ema=0.;}else{prior=k*prior+(1-k)*p[s];ema=k*ema+(1-k)*(3-free)/3.;}prev=dt[i];
 if(type==7){if(parent[i]>=0){out[i]=s;count++;}continue;}
 if(free==0||sc<threshold)continue;
 if(t[i]-dt[i]>2000){slots[k0]=dt[i]+2000;continue;}out[i]=s;slots[k0]=t[i]+30000;count++;
 }return count;}
