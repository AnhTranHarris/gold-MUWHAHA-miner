#include <algorithm>
#include <array>
#include <vector>
#include <cstdint>
#include <cmath>
using namespace std;
using S=array<int64_t,3>;
int avail(const S&s,int64_t t){for(int j=0;j<3;j++)if(s[j]<t)return j;return -1;}
int state(const S&s,int64_t t){int n=0;int64_t r=INT64_MAX;for(auto v:s){if(v<t)n++;else r=min(r,v-t);}if(n==0)return -1;if(n==3)return 6;return (n-1)*3+(r<5000?0:r<15000?1:2);}
int offer(int i,int st,const int8_t*p,const float*score,const double*th,int mode,int allowed){if(mode==0&&p[i]>=0)return p[i];int s=-1;double best=0;for(int a=0;a<2;a++){if(!(allowed&(1<<a)))continue;double z=score[(7*i+st)*2+a]-th[a];if(z>best){best=z;s=a;}}return s;}
extern "C" void route(int n,const int64_t*dt,const int64_t*t,const int8_t*p,const float*sc,const double*th,int mode,int allowed,int8_t*out){S slots{-1,-1,-1};for(int i=0;i<n;i++){out[i]=-1;int j=avail(slots,dt[i]);if(j<0||t[i]-dt[i]>2000)continue;int s=offer(i,state(slots,dt[i]),p,sc,th,mode,allowed);if(s>=0){out[i]=s;slots[j]=t[i]+30000;}}}
// Counterfactual labels use only retrospective branches. Future offers pruned only if impossible in ALL seven states.
extern "C" void branch(int n,const int64_t*dt,const int64_t*t,const int8_t*p,const float*sc,const double*th,const int32_t*y,float*out,int32_t*st,int8_t*chosen){vector<int>offers;for(int i=0;i<n;i++){if(t[i]-dt[i]>2000)continue;bool yes=p[i]>=0;for(int k=0;k<7&&!yes;k++)yes=offer(i,k,p,sc,th,0,3)>=0;if(yes)offers.push_back(i);}S slots{-1,-1,-1};size_t first=0;for(int i=0;i<n;i++){while(first<offers.size()&&offers[first]<=i)first++;int j=avail(slots,dt[i]);st[i]=state(slots,dt[i]);chosen[i]=-1;for(int a=0;a<4;a++)out[4*i+a]=0;if(j<0||t[i]-dt[i]>2000)continue;S yes=slots,no=slots;yes[j]=t[i]+30000;for(size_t u=first;u<offers.size();u++){int z=offers[u];if(dt[z]>dt[i]+90000)break;for(int b=0;b<2;b++){auto &rs=b?no:yes;int k=avail(rs,dt[z]);if(k<0)continue;int s=offer(z,state(rs,dt[z]),p,sc,th,0,3);if(s<0)continue;rs[k]=t[z]+30000;int sign=b?1:-1;int v=y[3*z],g=y[3*z+1+s];out[4*i]+=sign*(v?g:0);out[4*i+1]+=sign*(v&&g>0);out[4*i+2]+=sign;out[4*i+3]+=sign*!v;}}int s=offer(i,st[i],p,sc,th,0,3);if(s>=0){slots[j]=t[i]+30000;chosen[i]=s;}}}
