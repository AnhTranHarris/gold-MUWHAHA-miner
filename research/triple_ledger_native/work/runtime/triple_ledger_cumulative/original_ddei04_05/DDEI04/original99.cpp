#define main original_v16_main
#include "scan.cpp"
#undef main
extern "C" void scan99(const Q*data,int n,const int*at,int N,float*out){vector<Q> q(data,data+n);for(int i=0;i<N;i++)feature(q,at[i],out+i*NF);}
