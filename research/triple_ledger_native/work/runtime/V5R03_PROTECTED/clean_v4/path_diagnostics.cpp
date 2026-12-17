#include <algorithm>
#include <cstdint>
#include <limits>
struct Q { int64_t t; int32_t b,a; }; static_assert(sizeof(Q)==16);
static int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
// Retrospective diagnostics only. Best eligible liquidation uses the *actual simulated*
// assigned exit delay and only quotes observed while the actual position remained open.
extern "C" void paths(const Q*q,int n,const int*f,const int8_t*s,const int64_t*o,int N,int lat,int64_t*out){
 for(int i=0;i<N;i++){
 const auto*r=o+16LL*i;auto*x=out+10LL*i; if(!r[14])continue;int a=f[i],e=r[1],sd=s[i];if(a<0||e<=a||e>=n)continue;
 int delay=lat;if(delay<0){uint64_t z=uint64_t(q[a].t)+uint64_t(a)*0x9e3779b97f4a7c15ULL+uint64_t(sd);z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;z^=z>>31;constexpr int ds[]={0,250,1000,2000};delay=ds[z&3];}
 int hi=cash(q,a,a,sd),lo=hi,peak=a;int best=std::numeric_limits<int>::min(),bestj=-1;int p=a+2;int rq=r[2]>=0?int(r[2]):int(std::lower_bound(q+a,q+e+1,r[3],[](const Q&z,int64_t t){return z.t<t;})-q)-1;rq=std::clamp(rq,a,e);
 int prebest=std::numeric_limits<int>::min();int64_t firstpositive=-1;
 for(int j=a+1;j<=e;j++){int v=cash(q,a,j,sd);if(v>hi){hi=v;peak=j;}lo=std::min(lo,v);if(firstpositive<0&&v>0)firstpositive=q[j].t-q[a].t;if(j==e)continue;
 p=std::max(p,j+1);while(p<=e&&q[p].t<q[j].t+delay)++p;if(p>e)continue;int u=cash(q,a,p,sd);if(u>best){best=u;bestj=p;}if(j<=rq&&p<=rq)prebest=std::max(prebest,u);
 }
 x[0]=hi;x[1]=lo;x[2]=best;x[3]=bestj<0?-1:q[bestj].t-q[a].t;x[4]=cash(q,a,rq,sd);x[5]=firstpositive;x[6]=q[peak].t-q[a].t;x[7]=q[e].t-q[a].t;x[8]=prebest;x[9]=rq;
 }
}
// Diagnostic-only paired 30-second directional ceiling. Complete coverage, 2s quote-gap rule,
// post-horizon witness, earliest liquidation after at least one observed decision following fill.
extern "C" void paired(const Q*q,int n,const int*f,const int8_t*s,const int64_t*o,int N,int lat,int64_t*out){
 for(int i=0;i<N;i++){const auto*r=o+16LL*i;auto*x=out+4LL*i;if(!r[14])continue;int a=f[i];auto deadline=q[a].t+30000;int end=a;
  while(end+1<n&&q[end+1].t<deadline&&q[end+1].t-q[end].t<=2000)++end;
  if(end+1>=n||q[end+1].t<deadline||q[end+1].t-q[end].t>2000||end<a+2)continue;
  int best[2]={std::numeric_limits<int>::min(),std::numeric_limits<int>::min()};int delay=lat;if(delay<0){uint64_t z=uint64_t(q[a].t)+uint64_t(a)*0x9e3779b97f4a7c15ULL+uint64_t(s[i]);z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;z^=z>>31;constexpr int ds[]={0,250,1000,2000};delay=ds[z&3];}int p=a+2;
  for(int j=a+1;j<end;j++){p=std::max(p,j+1);while(p<=end&&q[p].t<q[j].t+delay)++p;if(p>end)break;for(int sd=0;sd<2;sd++)best[sd]=std::max(best[sd],cash(q,a,p,sd));}
  if(best[0]==std::numeric_limits<int>::min())continue;x[0]=1;x[1]=best[s[i]];x[2]=best[1-s[i]];x[3]=best[s[i]]>=best[1-s[i]];
 }
}
