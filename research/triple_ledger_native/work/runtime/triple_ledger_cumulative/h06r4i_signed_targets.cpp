// Additive loss-objective mirror; original target scanner preserved.
#include <cstdint>
#include <algorithm>
struct Q{int64_t t;int32_t b,a;};
extern "C" void hits_signed(const Q*q,int n,const int*f,const int8_t*s,const int*target,const int*stop,int N,int K,int sign,int*hit,int*guard){for(int i=0;i<N;i++){int u=f[i];int*o=hit+i*K,*g=guard+i*K;const int*p=target+i*K,*b=stop+i*K;int pending=K,pendg=K;for(int j=u+1;j<n&&q[j].t<=q[u].t+28000;j++){int v=s[i]?q[u].b-q[j].a-2:q[j].b-q[u].a-2;v*=sign;for(int k=0;k<K;k++){if(o[k]<0&&v>=p[k]){o[k]=j-u;--pending;}if(g[k]<0&&(v>=p[k]||v<=-b[k])){g[k]=j-u;--pendg;}}if(pending==0&&pendg==0)break;}}}
