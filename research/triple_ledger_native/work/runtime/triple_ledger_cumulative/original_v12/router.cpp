#include <cstdint>
#include <cmath>
#include <vector>
#include <array>
#include <algorithm>
struct Cell{int64_t last=-1;double n[2]{},r[2]{},v=0,vn=0;void decay(int64_t t){double a=last<0?1.:exp2(-double(t-last)/1800000.);for(int i=0;i<2;i++){n[i]*=a;r[i]*=a;}v*=a;vn*=a;last=t;}};
extern "C" int adapt(int n,const int64_t*dt,const int64_t*t,const int8_t*parent,const int32_t*group,const float*score,const float*prob,const float*threshold,const int32_t*y,const int32_t*valid,int8_t*out){std::array<Cell,4> c{};int j=0;for(int i=0;i<n;i++){while(j<i&&t[j]+32000<=dt[i]){if(valid[j]){auto &a=c[group[j]];a.decay(dt[i]);int s=out[j];a.n[s]++;a.r[s]+=(y[2*j+s]>0)-prob[2*j+s];int v=y[2*j+1]>y[2*j];if(y[2*j+v]>0&&y[2*j]!=y[2*j+1]){a.vn++;a.v+=(v==1?1.:-1.)*tanh(abs(double(y[2*j+1])-y[2*j])/100.);}}j++;}auto &a=c[group[i]];a.decay(dt[i]);int s=parent[i];double delta=score[i]+.40*(a.r[1]/(a.n[1]+50)-a.r[0]/(a.n[0]+50))+.08*a.v/(a.vn+80);double d=s==0?delta:-delta;out[i]=d>threshold[i]?1-s:s;}return n;}
