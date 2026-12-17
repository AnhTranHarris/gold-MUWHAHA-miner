#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
using namespace std;
// Parent offers are chronological; optional inherited rejected rows can be reconsidered by the new heads.
// No position cancellation. Score and capacity decisions precede next-quote fill.
extern "C" int route(int n,const int64_t*dt,const int64_t*t,const int32_t*f,const int8_t*parent,const int32_t*elig,const float*score,const float*cost,const float*win,const double*th,int allowed,int competitive,int8_t*out){array<int64_t,3>slot{-1,-1,-1};int lastfill=-1,count=0;for(int i=0;i<n;i++){out[i]=-1;int free=0,k=-1;for(int j=0;j<3;j++)if(slot[j]<dt[i]){free++;if(k<0)k=j;}if(!free||f[i]==lastfill)continue;int s=parent[i];double best=-1e30;if(s<0){for(int a=0;a<2;a++)if((allowed&(1<<a))&&(elig[i]&(1<<a))){double penalty=competitive?cost[i]*(free==1?1.:free==2?.35:0.):0;double q=score[2*i+a]-penalty-th[a];if(q>=0&&q>best){best=q;s=a;}}}else if(competitive==2){ // parent also faces learned cost when the last slot is at stake
 double q=score[2*i+s]-cost[i]*(free==1?1.:free==2?.35:0.);if(q<th[s]-.08&&free==1)s=-1;
}if(s<0)continue;if(t[i]-dt[i]>2000){slot[k]=dt[i]+2000;continue;}out[i]=s;slot[k]=t[i]+30000;lastfill=f[i];count++;}return count;}
