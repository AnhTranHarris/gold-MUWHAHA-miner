// Four independent original prediction banks, one event-local transport.
#include <initializer_list>
// Uses the very same NumPy OpenBLAS GEMV ABI, not approximated arithmetic.
#include <cmath>
#include <cstdint>
#include <cstring>
extern "C" int tl_observer_basis(const float*,float*,float*,float*,float*);
using Gemv=void(*)(int,int,int64_t,int64_t,float,const float*,int64_t,const float*,int64_t,float,float*,int64_t);
static float clip01(float v){return v<0.f?0.f:v>1.f?1.f:v;}
static void product(Gemv mul,int m,int n,const float* b,const float* x,float* y){
 mul(101,112,m,n,1.f,b,n,x,1,0.f,y,1);
}
extern "C" int tl_observer_forecasts(Gemv mul,const float* x,const float* bc,const float* br,const float* dt,const float* dte,const float* ds,const float* dse,float* out){
 if(!mul||!x||!bc||!br||!dt||!dte||!ds||!dse||!out)return 0;
 float b0[45],b1[157],d0[30],d1[72],p[31];if(!tl_observer_basis(x,b0,b1,d0,d1))return 0;
 auto hazard=[&](int w,const float*z,const float*c,float*y){
  product(mul,w,31,c,z,p);y[0]=p[0];
  for(int a=0;a<6;a++){
   float *r=y+1+a*4;const float *u=p+1+a*5;
   for(int k=0;k<4;k++)r[k]=clip01(u[k]);
   float sum=((r[0]+r[1])+r[2])+r[3];
   for(int k=0;k<4;k++)r[k]=sum>0.f?r[k]/sum:0.f;
   y[25+a]=u[4];
  }
 };
 auto surface=[&](int w,const float*z,const float*c,const float*e,float*y){
  product(mul,w,84,c,z,y);product(mul,w,2,e,z,y+84);
  for(int i=0;i<14;i++){float*r=y+i*6;for(int k:{1,2,3,5})r[k]=clip01(r[k]);if(r[4]<0.f)r[4]=0.f;}
 };
 hazard(45,b0,bc,out);hazard(157,b1,br,out+31);
 surface(30,d0,dt,dte,out+62);surface(72,d1,ds,dse,out+148);
 for(int i=0;i<234;i++)if(!std::isfinite(out[i]))return 0;
 return 1;
}
