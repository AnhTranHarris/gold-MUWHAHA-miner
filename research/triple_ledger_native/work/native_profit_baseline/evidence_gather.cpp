// Batch unchanged native evidence readers; no new prediction, filter or label.
#include <cstdint>
extern "C" int collect_evidence(void*h,int k,int64_t d,
 void*context,void*raw,void*publication,void*pair,void*calibration,void*ln,
 float*geo,int64_t*clock,void*frame,double*p,double*m,double*c,int64_t*lm,float*lx,double*ly){
 auto a=reinterpret_cast<int(*)(void*,int,int64_t,float*,int64_t*)>(context);
 auto b=reinterpret_cast<int(*)(void*,int,void*)>(raw);
 auto f=reinterpret_cast<int(*)(void*,int,int,int,int,double*,int)>(publication);
 auto g=reinterpret_cast<int(*)(void*,int,int,int,int,int,double*,int)>(pair);
 auto j=reinterpret_cast<int(*)(void*,int,int,int,int,int,int,double*,int)>(calibration);
 auto l=reinterpret_cast<int(*)(void*,int,int64_t,int64_t*,float*,double*)>(ln);
 if(a(h,k,d,geo,clock)!=1||b(h,k,frame)!=1||l(h,k,d,lm,lx,ly)!=1)return -1;
 for(int r=0;r<3;r++)for(int o=0;o<3;o++)for(int s=0;s<2;s++)for(int q=0;q<3;q++){if(f(h,r,o,s,q,p,4)!=1)return -2;p+=4;}
 for(int e=0;e<6;e++)for(int s=0;s<2;s++)for(int r=0;r<2;r++)for(int a=0;a<3;a++)for(int b=0;b<3;b++){if(g(h,e,s,r,a,b,m,55)!=1)return -3;m+=55;}
 for(int e=0;e<6;e++)for(int o=0;o<3;o++)for(int s=0;s<2;s++)for(int r=0;r<2;r++)for(int a=0;a<3;a++)for(int b=0;b<3;b++){if(j(h,e,o,s,r,a,b,c,9)!=1)return -4;c+=9;}
 return 1;
}
