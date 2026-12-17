#include <algorithm>
#include <cmath>
#include <cstdint>
using namespace std;
struct Q{int64_t t;int32_t b,a;};constexpr int S=64,A=6,NA=-1000000000;
// dynamic intratrade peak/trough-reanchored economic barrier; every action uses observed quote trigger then next quote.
extern "C" void hazards(const Q*q,int n,const int*f,const int8_t*s,const int32_t*off,int N,int8_t*type,int32_t*cash,int32_t*req,int32_t*markout){for(int i=0;i<N;i++){int u=f[i],last=u;int64_t t=q[u].t;int cost=max(10,q[u].a-q[u].b+2);auto mark=[&](int j){return s[i]?q[u].b-q[j].a-2:q[j].b-q[u].a-2;};int end=u;while(end+1<n&&q[end+1].t<=t+30000&&q[end+1].t-q[end].t<=2000)end++;int hi=mark(u),lo=hi;for(int k=0;k<S;k++){int ix=i*S+k;if(off[ix]<=0)continue;int j=u+off[ix];if(j>end)continue;for(int l=last+1;l<=j;l++){hi=max(hi,mark(l));lo=min(lo,mark(l));}last=j;int v=mark(j);markout[ix]=v;int width=max(cost,hi-lo);for(int a=0;a<A;a++){int h=a%3;int64_t until=q[j].t+(h==0?1000:h==1?3000:5000);if(until>t+29000)continue;int up=v+cost,down=v-cost;if(a>=3){ // relative to observed extremes: distinguish reclaim from expansion and decay
 int z=max(cost,int(round(.382*width)));up=v>0?max(v+cost,hi+z):max(cost,v+z);down=v>0?max(0,v-z):min(v-cost,lo-z);
 }int ia=ix*A+a;for(int l=j+1;l<end;l++){int w=mark(l);int c=w>=up?1:w<=down?0:q[l].t>=until?2:3;if(c!=3){type[ia]=c;cash[ia]=mark(l+1);req[ia]=l-u;break;}}}}}}
