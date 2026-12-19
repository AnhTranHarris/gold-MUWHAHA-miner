// Exact cooperative H06 event packet: independent banks, independent policies,
// one transport with prebound immutable coefficients and gate vectors.
#include <cstdint>
#include <cmath>
#include <algorithm>
using Gemv=void(*)(int,int,int64_t,int64_t,float,const float*,int64_t,const float*,int64_t,float,float*,int64_t);
extern "C" int tl_observer_forecasts(Gemv,const float*,const float*,const float*,const float*,const float*,const float*,const float*,float*);
extern "C" int tl_h06r4b_event(float,int,int,int,float,const float*,const float*,const double*,const double*,int8_t*);
extern "C" int tl_h06r4d_choices(const float*,const float*,float,int,int,const double*,int8_t*);
extern "C" int tl_wu44_event(Gemv mul,const float*x,int off,int g,const float*bc,const float*br,const float*dt,const float*dte,const float*ds,const float*dse,const double*hb,const double*sd,const double*memory,float*out,int8_t*haz,int8_t*surf){
 if(!x||!hb||!sd||!haz||!surf||g<0||g>5||off<0||!std::isfinite(x[1])||x[1]<0)return 0;
 if(!tl_observer_forecasts(mul,x,bc,br,dt,dte,ds,dse,out))return 0;
 // Preserve hazard's interleaved reanchor role/memory layout.
 int8_t temp[20], mem[20];
 if(!tl_h06r4b_event(x[1],off,g,0,out[0],out+1,out+25,nullptr,hb,haz))return 0;
 if(!tl_h06r4b_event(x[1],off,g,1,out[31],out+32,out+56,nullptr,hb+10,temp))return 0;
 const double*m=memory?memory+36*g+6*std::min(5,int(x[1]*6.f)):nullptr;
 if(!tl_h06r4b_event(x[1],off,g,1,out[31],out+32,out+56,m,hb+20,mem))return 0;
 for(int i=0;i<5;++i){std::copy_n(temp+4*i,4,haz+20+8*i);std::copy_n(mem+4*i,4,haz+24+8*i);}
 return tl_h06r4d_choices(out+62,out+146,x[1],off,g,sd,surf)
     &&tl_h06r4d_choices(out+148,out+232,x[1],off,g,sd+10,surf+30);
}
