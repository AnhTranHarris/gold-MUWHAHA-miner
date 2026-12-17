#include "stream_release.cpp"
#include <cassert>
#include <iostream>
int main(){
 // Boundary test: same original gates, same action menu. Near a gate, a matured
 // corrective record is capable of changing the selected contract independently.
 Q q[]={{100000,300000,300010},{101000,300070,300080}};
 Position p{};p.f=0;p.s=0; int o[]={0,1};int8_t a[]={29},tr[]={0};
 float pred[]={.295f,.295f,.36f};HoldBook h;h.mode=3;h.off=o;h.act=a;h.trend=tr;h.pred=pred;
 assert(h.choose(p,0,1,q,0,0)==0);
 for(int k=0;k<20;k++)h.correct[1].push_back({29,58,1000,0,500,1.f,100000});
 assert(h.choose(p,0,1,q,0,0)==29);assert(h.stats[6]>0);
 // Actual-only feedback also has decision authority; no change to coefficients.
 h.correct[1].clear();pred[0]=.29f;pred[1]=.29f;pred[2]=.34f;
 for(int k=0;k<20;k++)h.actual[1].push_back({29,58,1000,0,500,1.f,100000});
 assert(h.choose(p,0,1,q,0,0)==29);assert(h.stats[5]>0);
 std::cout<<"PASS: independent actual and corrective gate authority (synthetic boundary test)\n";
}
