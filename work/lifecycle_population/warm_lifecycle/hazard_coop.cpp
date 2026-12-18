// H06R4B exact event-local policy implementation. All original action,
// role, threshold, age, probability, and adaptive memory semantics retained.
#include <cstdint>
#include <cmath>
#include <algorithm>
#include <limits>
extern "C" int tl_h06r4b_event(float ax,int off,int group,int mode,
 float early0,const float* prob,const float* delta,const double* mm,
 const double* thresholds,int8_t* out) {
 if(!prob||!delta||!thresholds||!out||group<0||group>=6||mode<0||mode>1||!std::isfinite(ax)||ax<0||!std::isfinite(early0))return 0;
 for(int i=0;i<24;++i)if(!std::isfinite(prob[i]))return 0;
 for(int i=0;i<6;++i)if(!std::isfinite(delta[i]))return 0;
 for(int i=0;i<10;++i)if(!std::isfinite(thresholds[i]))return 0;
 float age=ax*30000.f;if(!std::isfinite(age))return 0;
 double early=early0, adjustment=0;
 if(mm){
   for(int i=0;i<6;++i)if(!std::isfinite(mm[i]))return 0;
   double n=mm[0];if(n<0)return 0;
   double w=std::min(.25,n/(n+300.)*.25),den=std::max(1.,n);
   early=double(early0)*(1.-w)+w*mm[2]/den;
   adjustment=(mm[3]/den-.5)*10.*w;
   if(!std::isfinite(early)||!std::isfinite(adjustment))return 0;
 }
 const int start=3*mode;
 const int durations[3]={1000,3000,5000};
 float bestv=-std::numeric_limits<float>::infinity();int best=0;
 for(int i=0;i<3;++i){
   int a=start+i;float value=mm?float(double(delta[a])+adjustment):delta[a];
   if(!std::isfinite(value))return 0;
   if(!(age+float(durations[i])<=29000.f&&prob[4*a+3]<.2f))value=-1e6f;
   if(value>bestv){bestv=value;best=i;}
 }
 float risk=prob[4*start]-prob[4*start+1];if(!std::isfinite(risk))return 0;
 float renew=prob[4*(start+best)+1],decay=prob[4*(start+best)];
 bool st=group%3==2, eligible=off>0;
 for(int i=0;i<10;++i){
   int role=i/2;double t=thresholds[i];
   out[2*i]=0;out[2*i+1]=-1;if(t>=1e8)continue;
   bool har=eligible&&st&&early>t&&risk>.05f&&double(bestv)<t;
   bool sur=eligible&&!st&&early>t+25.&&risk>.2f&&bestv<0;
   out[2*i]=(role==0?har:role==1?sur:role==4?(har||sur):false);
   bool at=eligible&&double(bestv)>t&&renew>decay&&renew>.2f;
   if(at&&(role==4||(role==2&&st)||(role==3&&!st)))out[2*i+1]=start+best;
 }
 return 1;
}
