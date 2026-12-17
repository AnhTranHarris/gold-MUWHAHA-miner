#pragma once
#include "../LN36/profit_engine.hpp"
// Causal entry timing. No virtual-exit objective change, no orders or historical re-entry.
struct EntrySeek39 {
 Quote anchor{};I last=0,deadline=0;int side=0,target=0,mode=0;float score=0;bool active=false;
 void begin(Quote q,int d,float s,int m){if(active||!(d==1||d==-1)||m<1||m>6)throw std::runtime_error("pending state");anchor=q;side=d;score=s;mode=m;last=q.t;deadline=q.t+(m==6?750:1250);target=m==1?5:m==2?10:m==3?20:std::max(5,std::min(15,(q.a-q.b)/3));active=true;}
 // 1: emit now; -1: cancel due to stale quotes; 0: remain pending.
 int observe(Quote q){if(!active)return 0;if(q.t<last)throw std::runtime_error("chronology");if(q.t-last>MAX_GAP){active=false;return -1;}last=q.t;
  int cheap=side==1?anchor.a-q.a:q.b-anchor.b;int other=side==1?anchor.b-q.b:q.a-anchor.a;
  bool ok=cheap>=target;if(mode==5)ok=ok&&other>=0&&q.a-q.b<=anchor.a-anchor.b+2;
  if(mode==6)ok=false; // fixed 750ms timing comparator
  if(ok||q.t>=deadline){active=false;return 1;}return 0;
 }
};
