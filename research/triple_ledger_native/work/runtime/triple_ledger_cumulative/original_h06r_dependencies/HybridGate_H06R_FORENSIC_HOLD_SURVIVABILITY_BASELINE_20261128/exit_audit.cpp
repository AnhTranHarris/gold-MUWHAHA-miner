#include <algorithm>
#include <cstdint>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
extern "C" void exit_audit(const Q*q,int n,const int*f,const int8_t*s,const int*e,int N,int*out){
 const int NA=-1000000000;
 for(int i=0;i<N;i++){
  int u=f[i],ex=e[i],*r=out+8*i;fill(r,r+8,NA);if(ex<u+2||ex>=n||q[ex].t-q[u].t>30000)continue;
  int end=u;while(end+1<n&&q[end+1].t<=q[u].t+30000&&q[end+1].t-q[end].t<=2000)end++;
  if(end+1>=n||q[end+1].t<=q[u].t+30000||q[end+1].t-q[end].t>2000||ex>end)continue;
  auto mark=[&](int j){return s[i]?q[u].b-q[j].a-2:q[j].b-q[u].a-2;};int before=NA,after=NA,fi=-1,fa=-1,lo=mark(u);for(int j=u+2;j<=end;j++){int v=mark(j);if(j<ex){before=max(before,v);if(v>0&&fi<0)fi=j;}else if(j>ex){after=max(after,v);if(v>0&&fa<0)fa=j;}if(j<=ex)lo=min(lo,v);}
  r[0]=mark(ex);r[1]=before;r[2]=after;r[3]=fi<0?NA:int(q[fi].t-q[u].t);r[4]=fa<0?NA:int(q[fa].t-q[ex].t);r[5]=lo;r[6]=int(q[ex].t-q[u].t);r[7]=end-u;
 }
}
