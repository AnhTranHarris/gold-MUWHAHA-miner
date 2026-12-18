// Exact single-event H06R4D policy projection. Preserve all seven horizons,
// two execution latencies, five roles, original and shadow thresholds.
#include <cstdint>
#include <cmath>
#include <algorithm>
#include <limits>
extern "C" int tl_h06r4d_choices(const float *p,const float *ep,float ax,int off,int group,const double *gates,int8_t *out){
 if(!p||!ep||!gates||!out||group<0||group>5||!std::isfinite(ax))return 0;
 for(int i=0;i<84;++i)if(!std::isfinite(p[i]))return 0;
 if(!std::isfinite(ep[0])||!std::isfinite(ep[1]))return 0;
 const int HS[7]={0,250,1000,3000,5000,8000,12000};
 auto x=[&](int h,int l,int k){return p[(h*2+l)*6+k];};
 float age=ax*30000.f;
 if(!std::isfinite(age))return 0;
 float v=-1e6f;int best=0;
 for(int h=1;h<7;++h){
   float cover=std::min(x(h,0,5),x(h,1,5));
   if(double(age)+HS[h]>29000.1||cover<.96f)continue;
   float worst=std::numeric_limits<float>::infinity();
   for(int l=0;l<2;++l){
      float value=x(h,l,0)-x(0,l,0)-.10f*std::max(0.f,x(h,l,4)-x(0,l,4));
      if(!std::isfinite(value))return 0;
      worst=std::min(worst,value);
   }
   if(worst>v){v=worst;best=h;}
 }
 float gb=std::min(x(best,0,2),x(best,1,2)),lb=std::max(x(best,0,1),x(best,1,1));
 float early=std::min(ep[0],ep[1]),imcover=std::min(x(0,0,5),x(0,1,5));
 bool positive=group%3==2, eligible=off>0;
 for(int i=0;i<10;++i){
   double t0=gates[i];float t=float(t0);int role=i/2;
   out[3*i]=0;out[3*i+1]=-1;out[3*i+2]=0;
   if(t0>=1e8)continue;
   bool har=eligible&&positive&&early>t&&v<t&&imcover>=.97f;
   bool sur=eligible&&!positive&&early>float(t0+25.)&&v<0&&imcover>=.97f;
   bool mask=role==0?har:role==1?sur:role==4?(har||sur):false;
   bool at=eligible&&v>t&&gb>lb&&gb>.22f&&age<28000.f;
   at=at&&(role==4||(role==2&&positive)||(role==3&&!positive));
   out[3*i]=mask;out[3*i+1]=at?best:-1;out[3*i+2]=(v<=0||imcover<.96f);
 }
 return 1;
}
