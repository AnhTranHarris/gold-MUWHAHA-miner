// Use the exact original V17 slot-state and offer functions.
#include "original_v17/engine.cpp"
extern "C" int v17_route_step(int64_t dt,int64_t t,int8_t p,const float*sc,const double*th,int mode,int allowed,int64_t*slots){S s{slots[0],slots[1],slots[2]};int j=avail(s,dt);if(j<0||t-dt>2000)return -1;int v=offer(0,state(s,dt),&p,sc,th,mode,allowed);if(v>=0)slots[j]=t+30000;return v;}
