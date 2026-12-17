#include <algorithm>
#include <cstdint>
struct Q{int64_t t;int32_t b,a;};
// Retrospective labels only. Counts disjoint profitable episodes before the mapped exit.
extern "C" void source_relapse(const Q*q,const int*f,const int*e,const int8_t*s,int n,int*out){for(int i=0;i<n;i++){int peak=-1000000000,episodes=0,positive=0,first=-1,last=-1,draw=0;bool in=false;for(int j=f[i];j<e[i];j++){int v=s[i]?q[f[i]].b-q[j].a-2:q[j].b-q[f[i]].a-2;peak=std::max(peak,v);draw=std::max(draw,peak-v);if(v>0){positive++;if(!in){episodes++;if(first<0)first=int(q[j].t-q[f[i]].t);last=int(q[j].t-q[f[i]].t);}in=true;}else in=false;}auto*r=out+6LL*i;r[0]=peak;r[1]=episodes;r[2]=positive;r[3]=first;r[4]=last;r[5]=draw;}}
