#pragma once
#include "flow.hpp"
struct EventClock {
 int regime=0; I last=0;
 // Hysteretic two-sided quote transition: synchronized displacement, not single-side spread moves.
 bool observe(const Flow& f){const auto&v=f.s[0];const auto&w=f.s[1];float db=v[0],da=v[1],coh=(db+da)/(.01f+v[2]);int d=(coh>.58f&&db>.035f&&da>.035f)?1:(coh<-.58f&&db<-.035f&&da<-.035f)?-1:0;
 if(std::abs(coh)<.25f||std::abs(db+da)<.035f)regime=0;
 if(d==0||d==regime)return false;
 // fast reversal of 1.5s pressure is admissible; slower agreement is not mandatory.
 if(std::abs(w[0]+w[1])<.02f||f.last.a-f.last.b>50||f.last.t-last<750)return false;
 regime=d;last=f.last.t;return true;}
 void reset(){regime=0;last=0;}
};
