#include <algorithm>
#include <array>
#include <cstdint>
#include <cmath>
using namespace std;
struct Q { int64_t t; int32_t b,a; };
constexpr int AG=6,HH=4,LL=2,ST=3,REN=3,KEYS=AG*2*ST*2*REN*2*2*HH*LL, COL=8;
constexpr int ages[AG]={1000,3000,5000,10000,15000,20000},hs[HH]={1000,3000,5000,8000},ls[LL]={0,1000};
int lb(const Q*q,int l,int n,int64_t t){return lower_bound(q+l,q+n,t,[](const Q&v,int64_t x){return v.t<x;})-q;}
int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
int fill(const Q*q,int n,int f,int r,int lat,const int32_t*gap){if(r>=n||r<=f||q[r].t>q[f].t+29000||gap[r]!=gap[f])return -1;int e=lat?lb(q,r+1,n,q[r].t+lat):r+1;return e<n&&gap[e]==gap[f]&&q[e].t<=q[f].t+30000?e:-1;}
extern "C" void atlas(const Q*q,int n,const int32_t*gap,const int32_t*f,const int8_t*side,int N,int64_t*out,int64_t*obs){
 for(int i=0;i<N;i++){
  int u=f[i],s=side[i],sg=s?-1:1,p=u,hi=cash(q,u,u,s),lo=hi;bool ever=false;
  for(int a=0;a<AG;a++){
   obs[a*2]++;int64_t t=q[u].t+ages[a];int j=lb(q,max(u+1,p),n,t);if(j>=n||gap[j]!=gap[u]||q[j].t>t+500)continue;obs[a*2+1]++;
   for(int k=p+1;k<=j;k++){int v=cash(q,u,k,s);hi=max(hi,v);lo=min(lo,v);ever|=v>0;}p=j;
   int v=cash(q,u,j,s),st=v>0?2:ever?1:0,ad=lo<=-100,range=max(1,hi-lo);
   // Use only observed mid changes, not future candles. Compare signed 1s and 3s movement.
   int j1=max(u,lb(q,u,j+1,q[j].t-1000)-1),j3=max(u,lb(q,u,j+1,q[j].t-3000)-1);
   int d1=sg*((q[j].a+q[j].b)-(q[j1].a+q[j1].b));int d3=sg*((q[j].a+q[j].b)-(q[j3].a+q[j3].b));
   int ren=(d1>0&&d3>0)?2:(d1<0&&d3<0)?0:1;
   // Intratrade geometry: profitable drawdown >=38.2% of observed run-up; otherwise recovery >=61.8% of observed range.
   int fib=st==2?1000LL*(hi-v)>=382LL*max(1,hi-lo):1000LL*(v-lo)>=618LL*range;
   int sp=q[j].a-q[j].b>q[u].a-q[u].b;
   for(int h=0;h<HH;h++){
    int64_t target=q[j].t+hs[h];if(target>q[u].t+29000)continue;int r=lb(q,j+1,n,target);
    for(int l=0;l<LL;l++){
     int key=((((((((a*2+s)*ST+st)*2+ad)*REN+ren)*2+fib)*2+sp)*HH+h)*LL+l);auto*z=out+key*COL;z[0]++;
     int e0=fill(q,n,u,j,ls[l],gap),e1=fill(q,n,u,r,ls[l],gap);if(e0<0||e1<0)continue;
     int now=cash(q,u,e0,s),later=cash(q,u,e1,s),d=later-now;z[1]++;z[2]+=d;z[3]+=int64_t(d)*d;z[4]+=later>0;z[5]+=d>25;z[6]+=d<-25;z[7]+=now>0;
    }
   }
  }
 }
}
