// Shared source feature transport. Separate specialist scalers and exact NumPy
// nonlinear projection retained. No cache across quote identity or authority.
#include <cstddef>
#include <cstdint>
extern "C" int tl_basis_pack(const float*x,const float*mu,const float*sd,int n,int lead,float*out){
 if(!x||!mu||!sd||!out||n<=0||lead<0||lead>1)return 0;
 if(lead)out[0]=1.f;
 for(int i=0;i<n;i++){
  float z=(x[i]-mu[i])/sd[i];
  if(z>5.f)z=5.f;else if(z< -5.f)z=-5.f;
  out[lead+i]=z;float q=z*z;out[lead+2*n+i]=q>9.f?9.f:q;
 }
 return 1;
}
extern "C" int tl_phi_pack(const float*z,float*out){
 if(!z||!out)return 0;out[0]=1.f;
 for(int i=0;i<187;i++){out[1+i]=z[i];out[188+i]=z[i]*z[i];}
 for(int i=0;i<72;i++)out[375+i]=z[i]*z[170];
 return 1;
}
extern "C" int tl_sign_pack(const float*x,int n,uint16_t*out){
 if(!x||!out||n<=0)return 0;
 for(int i=0;i<n;i++)for(int g=0;g<4;g++){
  uint16_t code=0;for(int k=0;k<8;k++)if(x[i*32+g*8+k]>0.f)code|=uint16_t(1u<<k);
  out[i*4+g]=code;
 }
 return 1;
}
