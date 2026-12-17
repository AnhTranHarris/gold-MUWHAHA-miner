#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
struct Cell{double n=0,w=0,u=0,vn=0,v=0;int64_t last=0;void decay(int64_t t){double d=last?exp2(-double(t-last)/1800000.):1.;n*=d;w*=d;u*=d;vn*=d;v*=d;last=t;}};
// Sorted candidate stream, accepted parent proposals only. At most 3 reserved slots. One action per distinct fill ordinal.
extern "C" int route(int n,const int64_t*dt,const int64_t*t,const int32_t*f,const int8_t*parent,const int32_t*mask,const float*score,const float*win,const float*cash,const int32_t*valid,const int32_t*y,const double*th,int allowed,int adapt,int8_t*out){
 array<int64_t,3> slot{-1,-1,-1};array<array<Cell,12>,2> book{};int j=0,count=0,lastfill=-1;auto cell=[&](int i,int s)->Cell&{int z=(mask[i]>>(3*s))&7;int form=(z&1)?0:(z&2)?1:(z&4)?2:3;return book[s][form+4*((dt[i]/21600000)%3)];};
 for(int i=0;i<n;i++){out[i]=-1;while(j<i&&t[j]+32000<=dt[i]){int s=out[j];if(adapt&&s>=0&&valid[j]){auto &a=cell(j,s);a.decay(dt[i]);a.n++;a.w+=(y[2*j+s]>0)-win[2*j+s];a.u+=asinh(y[2*j+s]/100.)-cash[2*j+s];int b=y[2*j+1]>y[2*j];if(y[2*j+b]>0&&y[2*j]!=y[2*j+1]){for(int side=0;side<2;side++){auto &v=cell(j,side);v.decay(dt[i]);v.vn++;v.v+=(b==side)-.5;}}}j++;}
 int s=parent[i];if(s<0){double best=-1e30;for(int k=0;k<2;k++){if(!(allowed&(1<<k))||!((mask[i]>>(3*k))&7))continue;double u=score[2*i+k];if(adapt){auto&a=cell(i,k);a.decay(dt[i]);u+=.15*a.w/(a.n+30)+.05*a.u/(a.n+30)+.07*a.v/(a.vn+30);}double d=u-th[k];if(d>=0&&d>best){s=k;best=d;}}}
 if(s<0||f[i]==lastfill)continue;int k=0;while(k<3&&slot[k]>=dt[i])k++;if(k==3)continue;if(t[i]-dt[i]>2000){slot[k]=dt[i]+2000;continue;}out[i]=s;lastfill=f[i];slot[k]=t[i]+30000;count++;}return count;}
