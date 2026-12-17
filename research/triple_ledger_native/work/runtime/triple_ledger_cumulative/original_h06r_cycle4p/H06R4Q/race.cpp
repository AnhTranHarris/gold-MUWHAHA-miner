#include <algorithm>
#include <cstdint>
#include <cmath>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
constexpr int A=7,F=12,K=3,L=3,NA=-1000000000;
static const int ages[A]={1000,3000,5000,10000,15000,20000,25000}, scales[K]={50,100,200},lat[L]={0,250,1000};
static int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
static int lb(const Q*q,int lo,int n,int64_t t){return lower_bound(q+lo,q+n,t,[](const Q&v,int64_t t){return v.t<t;})-q;}
// x only reads observed quotes through decision. Labels traverse future separately. Each label: event, fill cash, elapsed ms, target maintained.
extern "C" void scan(const Q*q,int n,const int32_t*gap,const int32_t*fs,const int8_t*ss,const int32_t*rs,int N,float*x,int32_t*o,int32_t*y,int labels){
 for(int i=0;i<N;i++){int f=fs[i],s=ss[i],r=rs[i];int64_t end=q[f].t+30000;int hi=lb(q,f+1,n,end+1);int j=f,peak=cash(q,f,f,s),trough=peak,peakj=f,troughj=f;double tv=0;bool ever=false;
 for(int a=0;a<A;a++){int k=lb(q,f+1,n,q[f].t+ages[a]);if(k>=n||q[k].t>end||gap[k]!=gap[f]||(r>0&&k-f>=r))break;for(;j<k;){int v=cash(q,f,++j,s);tv+=abs(v-cash(q,f,j-1,s));if(v>peak){peak=v;peakj=j;}if(v<trough){trough=v;troughj=j;}ever|=v>0;}int v=cash(q,f,k,s),g=v>0?2:ever?1:0;float*z=x+(i*A+a)*F;o[i*A+a]=k-f;int prev=lb(q,f,k+1,q[k].t-1000);z[0]=v/100.f;z[1]=(q[k].t-q[f].t)/30000.f;z[2]=peak/100.f;z[3]=trough/100.f;z[4]=(peak-v)/100.f;z[5]=(v-trough)/100.f;z[6]=(v-cash(q,f,prev,s))/100.f;z[7]=(q[k].t-q[peakj].t)/1000.f;z[8]=(q[k].t-q[troughj].t)/1000.f;z[9]=(q[k].a-q[k].b)/100.f;z[10]=(v-cash(q,f,f,s))/(1+tv);z[11]=g;
 if(!labels)continue;
 int hit[K]={-1,-1,-1},ev[K]={0,0,0};int unresolved=0;int h=k+1;for(;h<hi;h++){if(gap[h]!=gap[f]){unresolved=1;break;}int w=cash(q,f,h,s);for(int b=0;b<K;b++)if(hit[b]<0){int up=g==2?v+scales[b]:scales[b];int dn=v-scales[b];if(w>=up||w<=dn){hit[b]=h;ev[b]=w>=up?1:2;}}if(hit[0]>=0&&hit[1]>=0&&hit[2]>=0)break;}
 for(int b=0;b<K;b++)for(int l=0;l<L;l++){int32_t*out=y+(((i*A+a)*K+b)*L+l)*4;int t=hit[b];if(t<0){out[0]=(unresolved||hi>=n||gap[hi]!=gap[f])?3:0;continue;}int e=t+1;if(lat[l])e=max(e,lb(q,t,n,q[t].t+lat[l]));if(e>=n||q[e].t>end||gap[e]!=gap[f]){out[0]=3;continue;}int w=cash(q,f,e,s);out[0]=ev[b];out[1]=w;out[2]=q[e].t-q[k].t;out[3]=ev[b]==1?(w>=(g==2?v+scales[b]:scales[b])):(w<=v-scales[b]);}
 }
 }
}
