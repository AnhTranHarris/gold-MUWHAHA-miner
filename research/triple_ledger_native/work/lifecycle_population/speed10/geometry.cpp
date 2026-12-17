// Preserve exact V17 ordered BUY/SELL geometry and V18 cohort keys.
// NumPy still supplies original tanh, random-feature BLAS and cos evaluations.
#include <cstdint>
#include <cmath>
#include <cstring>
using I=int32_t;
extern "C" int tl_v17_geometry(const float* u,const float* h,int pop,float* b,float* basis,float* hx){
    for(int s=0;s<2;s++){
        const float* own=u+24*s,*top=u+72+42*s,*opp=u+24*(1-s),*ot=u+72+42*(1-s);
        float *bb=b+156*s,*o=basis+211*s,*q=hx+263*s;int i=0;
        auto add=[&](const float*p,int n){std::memcpy(bb+i,p,n*sizeof(float));i+=n;};
        add(own,24);add(top,42);add(opp,24);add(u+48,24);add(ot,42);
        o[0]=1;std::memcpy(o+1,bb,156*sizeof(float));i=189;
        for(int j=0;j<3;j++)o[i++]=own[2+8*j]*own[3+8*j];
        for(int j=0;j<3;j++)o[i++]=top[14*j]*top[6+14*j];
        for(int j=0;j<3;j++)o[i++]=top[8+14*j]*top[9+14*j];
        for(int j=0;j<3;j++)o[i++]=top[4+14*j]*top[10+14*j];
        for(int j=0;j<3;j++)o[i++]=own[1+8*j]*top[14*j];
        for(int j=0;j<3;j++)o[i++]=top[14*j]*top[1+14*j];
        for(int j=0;j<4;j++)o[i++]=pop==j?1.f:0.f;
        if(i!=211)return 0;
        constexpr int oi[12]={1,2,3,5,9,10,11,13,17,18,19,21};
        constexpr int ti[24]={0,1,3,5,6,8,9,10,14,15,17,19,20,22,23,24,28,29,31,33,34,36,37,38};
        float sh[36];i=0;for(int j:oi)sh[i++]=own[j];for(int j:ti)sh[i++]=top[j];
        const float sign=s==0?1.f:-1.f;
        const float t1=sign*h[14+s],t2=sign*h[28+s],t4=sign*h[56+s];
        float g[6]={t1,t2,t4,t1*t2,t2*t4,h[19]-h[61]};
        q[0]=1;i=1;auto put=[&](const float*p,int n){std::memcpy(q+i,p,n*sizeof(float));i+=n;};
        put(sh,36);put(u+48,24);put(h,84);put(g,6);
        constexpr int ii[18]={0,1,2,4,5,6,8,9,10,12,14,16,19,22,24,26,29,33};
        for(float v:g)for(int j:ii)q[i++]=v*sh[j];
        for(int j=0;j<4;j++)q[i++]=pop==j?1.f:0.f;
        if(i!=263)return 0;
    }return 1;
}
static I sign3(float v,float eps=.12f){return v< -eps?0:v>eps?2:1;}
extern "C" int tl_v18_keys(const float* x,const float* h,int64_t dt,int pop,I* o){
    if(dt<0||pop<0||pop>3)return 0;
    I clock=(dt/14400000)%6,a=sign3(x[0]+x[1]),b=sign3(x[20]+x[21]),c=sign3(x[44]+x[45]),
      d=sign3(x[60]+x[61]),e=sign3(x[72]+x[73]),f=sign3(x[88]+x[89]),spr=sign3(x[2],.05f),
      tr=sign3(h[28]+h[29]),lng=sign3(h[56]+h[57]),
      vol=(h[33]<.25f)?0:(h[33]<.5f)?1:2;
    o[0]=0;o[1]=pop+4*clock;o[2]=a+3*b+9*c+27*spr+81*pop;
    o[3]=tr+3*lng+9*vol+27*clock;
    o[4]=e+3*f+9*a+27*spr+81*pop;
    o[5]=b+3*d+9*tr+27*vol+81*pop;return 1;
}
