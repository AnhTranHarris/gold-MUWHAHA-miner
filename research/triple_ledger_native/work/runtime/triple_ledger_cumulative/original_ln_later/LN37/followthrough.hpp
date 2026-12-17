#pragma once
#include "profit_engine.hpp"
// One independently tracked pending signal; immutable anchor, causal confirmation.
// The two opposite barriers use observed executable quote-side displacement.
struct FollowThrough {
 Quote anchor{};int side=0;float score=0;bool active=false;I last=0;
 void begin(Quote q,int d,float s){anchor=q;side=d;score=s;active=true;last=q.t;}
 // +1 confirmed continuation, -1 confirmed failure, 0 pending, 2 expired.
 int update(Quote q){if(!active)return 2;if(q.t<last)throw std::runtime_error("pending chronology");if(q.t-anchor.t>1250||q.t-last>MAX_GAP){active=false;return 2;}last=q.t;
  int b=side*(q.b-anchor.b),a=side*(q.a-anchor.a);
  if(std::min(b,a)>=5){active=false;return 1;}if(std::max(b,a)<=-8){active=false;return -1;}return 0;}
};
