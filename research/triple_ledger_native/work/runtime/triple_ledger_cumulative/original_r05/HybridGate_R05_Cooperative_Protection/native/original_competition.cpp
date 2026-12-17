#include <algorithm>
#include <array>
#include <vector>
#include <cstdint>
#include <cmath>
using namespace std;
using S=array<int64_t,3>;
int avail(const S&s,int64_t t){for(int j=0;j<3;j++)if(s[j]<t)return j;return -1;}
int state(const S&s,int64_t t){int n=0;int64_t r=INT64_MAX;for(auto v:s){if(v<t)n++;else r=min(r,v-t);}if(n==0)return -1;if(n==3)return 6;return (n-1)*3+(r<5000?0:r<15000?1:2);}
// Conditional comparison: accept one alternative versus skip, then replay the same parent offers.
// Label = cash sacrificed, wins sacrificed, count sacrificed, unknown sacrificed. Known sums only.
extern "C" void counter(int n,const int64_t*dt,const int64_t*t,const int8_t*p,const int32_t*y,float*out,int32_t*st){vector<int>o;for(int i=0;i<n;i++)if(p[i]>=0)o.push_back(i);S slots{-1,-1,-1};size_t k=0;for(int i=0;i<n;i++){int j=avail(slots,dt[i]);st[i]=state(slots,dt[i]);for(int a=0;a<4;a++)out[4*i+a]=0;if(p[i]<0&&j>=0&&t[i]-dt[i]<=2000){S yes=slots,no=slots;yes[j]=t[i]+30000;for(size_t u=k;u<o.size();u++){int z=o[u];if(dt[z]>dt[i]+90000)break;int a=avail(yes,dt[z]),b=avail(no,dt[z]);if(a>=0)yes[a]=t[z]+30000;if(b>=0)no[b]=t[z]+30000;int sign=(b>=0)-(a>=0);int v=y[5*z],g=y[5*z+1+p[z]];out[4*i]+=sign*(v?g:0);out[4*i+1]+=sign*(v&&g>0);out[4*i+2]+=sign;out[4*i+3]+=sign*!v;}}if(p[i]>=0){if(j>=0)slots[j]=t[i]+30000;k++;}}}
// Scores for seven possible states, two sides. Parent offers are preserved if capacity exists.
extern "C" int route(int n,const int64_t*dt,const int64_t*t,const int8_t*p,const int32_t*mask,const float*score,const double*th,int allowed,int sourceonly,int8_t*out){S slots{-1,-1,-1};int count=0;for(int i=0;i<n;i++){out[i]=-1;int j=avail(slots,dt[i]);if(j<0)continue;int s=p[i],st=state(slots,dt[i]);if(s<0){double best=0;for(int a=0;a<2;a++){if(!(allowed&(1<<a))||(sourceonly&&!mask[2*i+a]))continue;double v=score[(7*i+st)*2+a]-th[a];if(v>best){best=v;s=a;}}}if(s<0||t[i]-dt[i]>2000)continue;out[i]=s;slots[j]=t[i]+30000;count++;}return count;}
// Counterfactual branches use the same capacity-aware offer policy, not a frozen accepted stream.
// Include both selected and rejected offers in the next 90s. Parent side only as a baseline policy input.
static int offer(int i,int st,const int8_t*p,const int32_t*mask,const float*score,const double*th){if(p[i]>=0)return p[i];int s=-1;double best=0;for(int a=0;a<2;a++)if(mask[2*i+a]){double v=score[(7*i+st)*2+a]-th[a];if(v>best){best=v;s=a;}}return s;}
extern "C" void policy_counter(int n,const int64_t*dt,const int64_t*t,const int8_t*p,const int32_t*mask,const float*score,const double*th,const int32_t*y,float*out,int32_t*st,int8_t*chosen){S slots{-1,-1,-1};for(int i=0;i<n;i++){int j=avail(slots,dt[i]);st[i]=state(slots,dt[i]);chosen[i]=-1;for(int a=0;a<4;a++)out[4*i+a]=0;if(j<0||t[i]-dt[i]>2000)continue;S yes=slots,no=slots;yes[j]=t[i]+30000;
 for(int z=i+1;z<n&&dt[z]<=dt[i]+90000;z++){if(t[z]-dt[z]>2000)continue;for(int b=0;b<2;b++){auto &rs=b?no:yes;int k=avail(rs,dt[z]);if(k<0)continue;int s=offer(z,state(rs,dt[z]),p,mask,score,th);if(s<0)continue;rs[k]=t[z]+30000;int sign=b?1:-1;int v=y[5*z],g=y[5*z+1+s];out[4*i]+=sign*(v?g:0);out[4*i+1]+=sign*(v&&g>0);out[4*i+2]+=sign;out[4*i+3]+=sign*!v;}}
 int s=offer(i,st[i],p,mask,score,th);if(s>=0){slots[j]=t[i]+30000;chosen[i]=s;}}}
extern "C" int unified_route(int n,const int64_t*dt,const int64_t*t,const int8_t*p,const int32_t*mask,const float*score,const double*th,int mode,int8_t*out){S slots{-1,-1,-1};int count=0;for(int i=0;i<n;i++){out[i]=-1;int j=avail(slots,dt[i]);if(j<0||t[i]-dt[i]>2000)continue;int st=state(slots,dt[i]);int s=(mode==0)?p[i]:-1;double best=0;if(s<0){for(int a=0;a<2;a++){if(mode==0&&!mask[2*i+a])continue;double v=score[(7*i+st)*2+a]-th[a];if(v>best){best=v;s=a;}}}if(s>=0){out[i]=s;slots[j]=t[i]+30000;count++;}}return count;}
