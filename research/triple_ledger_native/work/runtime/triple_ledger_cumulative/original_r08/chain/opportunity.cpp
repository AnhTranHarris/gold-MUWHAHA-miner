#include <cstdlib>
#include <cstdint>
struct Q{int64_t t;int32_t b,a;};
#include "opportunity.hpp"
extern "C" void oc_features(const Q*q,const int*f,const int8_t*s,const int64_t*o,int n,int j,int target,int side,double bal,double eq,double margin,int units,const float*reserve,double buffer,float*z){hgchain::features(q,f,s,o,n,j,target,side,bal,eq,margin,units,reserve,buffer,z);}
