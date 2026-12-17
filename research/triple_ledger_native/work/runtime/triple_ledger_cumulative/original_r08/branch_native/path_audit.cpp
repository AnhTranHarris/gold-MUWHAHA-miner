#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <vector>
#include <cstdio>
#include <cstdlib>
struct Q{int64_t t;int32_t b,a;};int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
#include "cooperative_trail.hpp"
extern "C" void path_audit(const Q*q,int current,const hgtrail::Episode*e,double*out){
 auto z=hgtrail::path_values(q,current,*e);for(int k=0;k<hgtrail::ACTIONS;k++){out[7*k]=z.valid[k];out[7*k+1]=z.net[k];out[7*k+2]=z.loss[k];out[7*k+3]=z.worst[k];out[7*k+4]=z.wait_net[k];out[7*k+5]=z.wait_loss[k];out[7*k+6]=z.wait_worst[k];}}
