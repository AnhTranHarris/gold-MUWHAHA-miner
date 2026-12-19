// Complete singleton source inference packets; all distinct frozen model heads retained.
// The caller supplies NumPy's BLAS implementation and runs its original tanh ufunc.
#include <cmath>
#include <cstdint>
#include <cstring>
using Gemv=void(*)(int,int,int64_t,int64_t,float,const float*,int64_t,const float*,int64_t,float,float*,int64_t);
using Dot=float(*)(int64_t,const float*,int64_t,const float*,int64_t);
static void product(Gemv fn,int d,int k,const float*x,const float*w,float*y){
 fn(101,112,d,k,1.f,w,k,x,1,0.f,y,1);
}
static float clip(float x,float hi=1.f){return x<0.f?0.f:x>hi?hi:x;}
static float money(float t){return .5f+.5f*t;}
static float q13(const float*x,float t){return .58f*clip(x[0])+.20f*clip(x[1])+.22f*money(t);}
static float q12(const float*x,float t){return .65f*clip(x[0])+.35f*money(t);}
static float p12(const float*x,float t){return .35f*clip(x[0])+.15f*clip(x[1])+.20f*money(t)+.12f*x[3]+.07f*x[4]+.05f*x[5]+.03f*x[6]+.03f*x[7];}
extern "C" void tl48_v13_heads(Gemv gemv,Dot dot,const float*z,const int64_t*form,const float*const*w,float*r,float*t){
 for(int m=0;m<2;m++)for(int s=0;s<2;s++){
  int i=m*2+s;auto x=z+86*s;auto b=w+7*i;auto a=r+18*i;auto u=t+4*i;
  product(gemv,86,5,x,b[0],a);
  std::memcpy(a+5,a,20);
  if(form[s]<3){product(gemv,86,5,x,b[1]+form[s]*86*5,a+5);for(int j=0;j<5;j++)a[5+j]=.45f*a[j]+.55f*a[5+j];}
  product(gemv,86,3,x,b[2],a+10);
  a[13]=clip(dot(86,x,1,b[3],1));a[14]=dot(86,x,1,b[4],1);a[15]=clip(dot(86,x,1,b[5],1));
  product(gemv,86,2,x,b[6],a+16);
  u[0]=a[2];u[1]=a[7];u[2]=a[12];u[3]=a[14];
 }
}
extern "C" void tl48_v13_scores(int pop,const float*r,const float*t,float*out){
 for(int m=0;m<2;m++)for(int s=0;s<2;s++){
  int i=m*2+s;auto a=r+18*i;auto u=t+4*i;auto o=out+m*20+s*8;
  float cw=.65f+.35f*a[15],ql=q13(a+5,u[1]);
  o[0]=q13(a,u[0])*cw;o[1]=ql*cw;o[2]=(.82f*ql+.14f*q13(a+10,u[2])+.04f*a[13])*cw;
  o[3]=(.90f*ql+.10f*money(u[3]))*cw;o[4]=clip(a[5]);o[5]=a[7];o[6]=a[15];o[7]=a[14];
  auto l=out+m*20+16+s*2;float rank=clip(money(a[16]))*.65f+.35f*clip(a[17]);
  l[0]=pop==2?o[2]:0.f;l[1]=pop==2?.90f*o[2]+.10f*rank:0.f;
 }
}
extern "C" void tl48_v14_heads(Gemv gemv,Dot dot,const float*z,const float*cx,const float*const*w,float*r,float*t){
 for(int m=0;m<2;m++){
  for(int s=0;s<2;s++){
   int i=m*2+s;auto x=z+103*s;auto b=w+7*m+s*3;auto a=r+22*m+s*10;
   product(gemv,103,6,x,b[0],a);product(gemv,103,3,x,b[1],a+6);a[9]=dot(103,x,1,b[2],1);
   t[2*i]=a[2];t[2*i+1]=a[8];
  }
  product(gemv,73,2,cx,w[7*m+6],r+22*m+20);
 }
}
extern "C" void tl48_v14_scores(const float*r,const float*t,float*out){
 for(int m=0;m<2;m++){
  auto row=r+22*m;auto o=out+33*m;
  for(int s=0;s<2;s++){
   auto a=row+s*10;auto z=o+s*5;auto v=t+4*m+2*s;float w=clip(a[0]),margin=clip(a[1]),risk=clip(a[3]),cash=money(v[0]);
   z[0]=.68f*w+.18f*margin+.14f*cash;
   z[1]=.62f*w+.20f*margin+.14f*cash-.04f*risk;
   z[2]=.85f*z[0]+.12f*(.8f*clip(a[6])+.2f*money(v[1]))+.03f*clip(a[9]);
   z[3]=.43f*w+.19f*margin+.38f*cash;z[4]=w;
  }
  std::memcpy(o+10,row,22*4);
  o[32]=.045f*clip(row[20],3.f)+.035f*clip(row[21],3.f);
 }
}
extern "C" void tl48_v12_heads(Gemv gemv,Dot dot,const float*z,int group,const float*const*w,float*r,float*t){
 for(int m=0;m<2;m++)for(int s=0;s<2;s++){
  int i=m*2+s;auto x=z+161*s;auto b=w+4*i;auto a=r+14*i;
  product(gemv,161,5,x,b[0],a);product(gemv,161,5,x,b[1]+group*161*5,a+5);
  for(int j=0;j<5;j++)a[5+j]=.45f*a[j]+.55f*a[5+j];
  product(gemv,161,3,x,b[2],a+10);a[13]=clip(dot(161,x,1,b[3],1));
  t[3*i]=a[1];t[3*i+1]=a[6];t[3*i+2]=a[11];
 }
 for(int s=0;s<2;s++){
  auto x=z+161*s;auto a=r+56+9*s;product(gemv,161,8,x,w[16+2*s],a);a[8]=dot(161,x,1,w[17+2*s],1);t[12+s]=a[2];
 }
}
extern "C" void tl48_v12_scores(const float*r,const float*t,float*out){
 for(int m=0;m<2;m++){
  auto a=r+28*m;auto u=t+6*m;auto o=out+34*m;std::memcpy(o,a,28*4);
  float globald=q12(a+14,u[3])-q12(a,u[0]),locald=q12(a+19,u[4])-q12(a+5,u[1]);
  o[28]=globald;o[29]=locald;
  o[30]=.55f*locald+.45f*(.6f*(a[22]-a[8])/2.f+.4f*(a[23]-a[9])/2.f);
  o[31]=.70f*locald+.20f*(q12(a+24,u[5])-q12(a+10,u[2]))+.10f*(a[27]-a[13]);
  o[32]=clip(a[0]);o[33]=clip(a[14]);
 }
 auto a=r+56;auto o=out+68;std::memcpy(o,a,18*4);
 o[18]=p12(a+9,t[13])-p12(a,t[12]);o[19]=a[17]-a[8];o[20]=.65f*o[18]+.35f*o[19];
}
