#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include "v16_stream_core.cpp" // original step kernel, use its exact admission math
// Exact existing V15 side geometry, fused into one call.
namespace geom {
template<int N> void select(float*&p,const float*x,const int(&j)[N]){for(int i:j)*p++=x[i];}
template<int N> void multiply(float*&p,const float*x,const int(&a)[N],const float*y,const int(&b)[N]){for(int i=0;i<N;i++)*p++=x[a[i]]*y[b[i]];}
void copy(float*&p,const float*x,int n){std::copy_n(x,n,p);p+=n;}
}
using namespace geom;
extern "C" int tl_v15_pack(const float* u,const float* top,int pop,int mask,int old,int s,float* o) noexcept {
    float* p=o;const float* w=top+s*42;const float* oth=top+(1-s)*42;const float* own=u+s*24;
    const int othj[]={0,1,4,8,9,10,14,15,18,22,23,24,28,29,32,36,37,38};
    const int rec[]={2,10,18},conf[]={3,11,19},dep[]={1,9,17},f[]={0,14,28},g[]={1,15,29},r[]={8,22,36},h[]={9,23,37},v[]={10,24,38};
    *p++=1;copy(p,u,72);copy(p,w,42);select(p,oth,othj);
    for(int j=0;j<6;j++)*p++=float((uint32_t(mask)>>(6*s+j))&1);
    for(int j=0;j<6;j++)*p++=float((uint32_t(old)>>j)&1);
    for(int j=0;j<4;j++)*p++=float(pop==j);
    multiply(p,own,rec,own,conf);multiply(p,own,dep,own,rec);multiply(p,w,f,w,g);multiply(p,w,f,w,r);multiply(p,w,f,w,h);multiply(p,w,v,w,g);multiply(p,own,rec,w,f);multiply(p,w,g,own,conf);
    return p-o==173;
}
extern "C" int tl_v15_geometry(const float*u,const float*top,const float*x,const float*z,int pop,int mask,int old,float*out,int32_t*groups){
 for(int s=0;s<2;s++){
  if(!tl_v15_pack(u,top,pop,mask,old,s,out+173*s))return 0;
  int m=(mask>>(6*s))&63,stage=(m&56)>0?2:m>0?1:0;const float*w=z+42*s;
  float rec=w[0]-w[28];int k=rec<-.08f?0:rec>.08f?2:1;float vol=x[50];int l=vol<.15f?0:vol>.35f?2:1;
  groups[s]=(((pop*3+stage)*3+k)*3+l);
 }return 1;
}
extern "C" int tl_v19_pack(const float*u,const float*cosine,float*out){
 float*p=out;*p++=1;copy(p,u,78);copy(p,cosine,24);
 const int a[]={0,8,16,24,32,1,9,17,25,33,40,48,56,43,51,59,64,65,66};
 const int b[]={2,10,18,26,34,6,14,22,30,38,41,49,57,44,52,60,40,41,42};
 multiply(p,u,a,u,b);return p-out==122;
}
extern "C" int tl_v19_pair(const float*u,const float*cosine,float*out){
 float*p=out;*p++=1;copy(p,u,216);copy(p,cosine,24);
 const int cols[]={0,1,2,3,6,8,9,10,14,16,17,18,22,24,25,26,30,32,33,34,38,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,58,59,60,61,62,63,64,65,66,67,68,69,70,71};
 for(int j:cols)*p++=u[j]*u[j+144];return p-out==294;
}
extern "C" int tl_v16_fused(int64_t dt,int64_t t,const int32_t*mask,const int8_t*p,const float*z,const double*th,const uint8_t*fb,int64_t*slots,int64_t*fixed,int64_t*pc,int32_t*out,float*branch){
 const int cfg[11][2]={{0,1},{0,2},{0,3},{1,1},{1,2},{1,3},{2,3},{3,3},{3,3},{3,3},{4,3}};
 const int conf[5][3]={{0,0,0},{1,0,0},{0,0,1},{0,0,1},{1,1,0}};
 for(int mode=0;mode<2;mode++){
  const float*v=z+618+86*mode;const double*h=th+32*mode;const uint8_t*b=fb+16*mode;int32_t*o=out+16*mode;int base=p[mode];
  for(int i=0;i<11;i++){
   int k=cfg[i][0],allow=cfg[i][1];int64_t*s=slots+48*mode+3*i;
   if(b[i])o[i]=base;
   else if(k==0)o[i]=base>=0&&(allow&(1<<(1-base)))&&v[1-base]>h[2*i+1-base]?1-base:base;
   else o[i]=v16_step(s,dt,t,i==8?o[2]:base,mask,v+2+14*(k-1),h+2*i,allow,i!=8&&i!=10,0);
  }
  for(int k=0;k<5;k++){
   int i=11+k,um=conf[k][0],kind=conf[k][1],correct=conf[k][2];
   o[i]=b[i]?base:v16_step(slots+48*mode+3*i,dt,t,correct?o[2]:base,mask,v+58+14*kind,h+2*i,3,um==0,um);
  }
  float*bs=branch+14*mode;std::copy_n(v+2+28,14,bs);double bth[2]{h[18],h[19]};if(b[9]){std::fill_n(bs,14,0.f);bth[0]=bth[1]=INFINITY;}
  v16_parent_step(fixed+3*mode,dt,t,base);v16_step(pc+3*mode,dt,t,base,mask,bs,bth,3,1,0);
 }return 1;
}
