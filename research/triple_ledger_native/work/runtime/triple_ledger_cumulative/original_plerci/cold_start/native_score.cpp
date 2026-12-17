#include <cmath>
#include <cstdint>
// Flat numerical trees, explicit missing branch and logistic transform.
extern "C" void score_heads(const double*n,const int32_t*roots,const int32_t*offset,const double*constant,const uint8_t*binary,const float*x,int heads,double*out){
 for(int h=0;h<heads;h++){if(offset[h]==offset[h+1]){out[h]=constant[h];continue;}double a=0;for(int k=offset[h];k<offset[h+1];k++){int z=roots[k];while(n[6LL*z]>=0){const double*p=n+6LL*z;double v=x[int(p[0])];z=int((std::isnan(v)?p[5]>0:v<=p[1])?p[2]:p[3]);}a+=n[6LL*z+4];}out[h]=binary[h]?1/(1+std::exp(-a)):a;}
}
