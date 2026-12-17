#include <cstdint>
#include <algorithm>
struct Q{int64_t t;int32_t b,a;};
extern "C" void scan(const Q*q,int n,const int*f,int N,int*result){for(int i=0;i<N;i++){int u=f[i],b=-1000000000,a=b,be=-1,ae=-1,j=u+1;bool ok=true;for(;j<n&&q[j].t<=q[u].t+30000;j++){if(q[j].t-q[j-1].t>2000){ok=false;break;}if(j<u+2)continue;int x=q[j].b-q[u].a-2,y=q[u].b-q[j].a-2;if(x>b){b=x;be=j;}if(y>a){a=y;ae=j;}}ok=ok&&j<n&&be>=0&&ae>=0&&q[j].t-q[j-1].t<=2000;int*z=result+i*5;z[0]=ok;z[1]=b;z[2]=a;z[3]=be;z[4]=ae;}}
