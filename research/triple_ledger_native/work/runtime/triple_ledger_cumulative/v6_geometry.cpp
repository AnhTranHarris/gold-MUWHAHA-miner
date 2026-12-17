#define main v6_original_geometry_main
#include "original_v6/decision.cpp"
#undef main
extern "C" int aovl6_geometry_received(const Q*q,int n,float*x){try{if(!q||n<=0||!x)return 0;vector<Q>v(q,q+n);feat(v,n-1,x);return 1;}catch(...){return 0;}}
