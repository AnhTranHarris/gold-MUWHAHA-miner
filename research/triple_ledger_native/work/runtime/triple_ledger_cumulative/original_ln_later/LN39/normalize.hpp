#pragma once
#include "../LN36/profit_engine.hpp"
// Causal, exponentially weighted score-level adjustment. No outcomes or month identity.
struct Normalizer39 {
 double mean[2]{},var[2]{.01,.01}; I last=-1000000000000000000LL,start=0;
 double update(I t,double s,int mode){I dt=t-last;if(dt<0)throw std::runtime_error("normalizer chronology");if(dt>14400000){mean[0]=mean[1]=s;var[0]=var[1]=.01;start=t;dt=0;}double w=std::min(1.,double(t-start)/120000.),z[2]{};for(int k=0;k<2;++k)z[k]=(s-mean[k])/(.03+std::sqrt(std::max(0.,var[k])));double o=s;switch(mode){case 0:break;case 1:o=s-.5*w*mean[0];break;case 2:o=s-.8*w*mean[1];break;case 3:o=s+.06*w*std::clamp(z[0],-4.,4.);break;case 4:o=s+.06*w*std::clamp(z[1],-4.,4.);break;case 5:o=w*z[0]+(1-w)*s/.1;break;default:throw std::runtime_error("mode");}for(int k=0;k<2;++k){double a=1-std::exp(-std::max(1.,double(dt))/(k==0?1800000.:7200000.)),d=s-mean[k];mean[k]+=a*d;var[k]=(1-a)*(var[k]+a*d*d);}last=t;return o;}
};
