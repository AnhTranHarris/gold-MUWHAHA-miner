// Compile against the original, hash-verified V16 scan.cpp.
#define main archived_scan_main
#include "scan.cpp"
#undef main
extern "C" void project(const Q*q,int n,const int32_t*d,int N,float*out){vector<Q> v(q,q+n);for(int i=0;i<N;i++)feature(v,d[i],out+i*NF);}
