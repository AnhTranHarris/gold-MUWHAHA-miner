#include <algorithm>
#include <cstdint>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
constexpr int S=64,H=7,L=2,NA=-1000000000;
constexpr int hs[H]={0,250,1000,3000,5000,8000,12000};
constexpr int ls[L]={0,1000};
extern "C" void labels(const Q*q,int n,const int*gap,const int*f,const int8_t*s,const int*off,int N,int32_t*out,int32_t*mins,int8_t*eligible){
 for(int i=0;i<N;i++){int u=f[i];int64_t end=q[u].t+30000;auto cash=[&](int j){return s[i]?q[u].b-q[j].a-2:q[j].b-q[u].a-2;};
 for(int k=0;k<S;k++){int o=off[i*S+k];if(o<=0)continue;int j=u+o,now=cash(j),r=j;
 for(int a=0;a<H;a++){int64_t target=q[j].t+hs[a];if(target>end-1000)continue;while(r<n&&q[r].t<target)r++;
 for(int l=0;l<L;l++){int z=((i*S+k)*H+a)*L+l;eligible[z]=1;if(r>=n||gap[r]!=gap[u]||q[r].t>end)continue;int e=r+1;
 if(ls[l])e=lower_bound(q+r+1,q+n,q[r].t+ls[l],[](const Q&v,int64_t t){return v.t<t;})-q;
 if(e>=n||q[e].t>end||gap[e]!=gap[u])continue;int mn=now;for(int p=j+1;p<=e;p++)mn=min(mn,cash(p));out[z]=cash(e)-now;mins[z]=mn-now;
 }}}}}
extern "C" void mark(const Q*q,const int*f,const int8_t*s,const int*off,int N,int32_t*out){for(int i=0;i<N;i++)for(int k=0;k<S;k++){int u=f[i],o=off[i*S+k];if(o>0)out[i*S+k]=s[i]?q[u].b-q[u+o].a-2:q[u+o].b-q[u].a-2;}}
