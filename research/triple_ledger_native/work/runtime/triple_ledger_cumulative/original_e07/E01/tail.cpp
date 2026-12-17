#include <algorithm>
#include <cstdint>
struct Q {int64_t t;int32_t b,a;};
int pnl(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
// Offline labels only: risk of continuing to the frozen exit. No part of this function is called by replay.
extern "C" void tail(const Q*q,int n,const int*f,const int8_t*s,const int*e,int N,const int*off,const int*ord,float*out){
 for(int i=0;i<N;i++){
   int st=f[i],end=e[i];if(end<st||end>=n)continue;
   int lo=pnl(q,st,end,s[i]),next=end,rec=-1;
   for(int k=off[i+1]-1;k>=off[i];--k){int j=ord[k];if(j>=end)continue;
     while(next>j){int v=pnl(q,st,next,s[i]);lo=std::min(lo,v);if(v>0)rec=next;--next;}
     int current=pnl(q,st,j,s[i]);out[2*k]=std::max(0,current-lo)*.01f;out[2*k+1]=rec<0?30.f:(q[rec].t-q[j].t)*.001f;
   }
 }
}
