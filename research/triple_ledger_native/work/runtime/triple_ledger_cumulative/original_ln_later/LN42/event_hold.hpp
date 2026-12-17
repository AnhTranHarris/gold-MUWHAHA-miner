#pragma once
#include "hold.hpp"
// Event-triggered survival/harvest: independent of virtual ledger. Units cents.
struct EventHold42 {
 Hold42 state;double absstep=0;int mode=0;bool pending=false,closed=false,failed=false;I requested=-1,exit_ord=-1,age=-1;int mark=0,mae=0;
 void start(Quote q,int s){state.start(q,s);absstep=0;pending=closed=failed=false;requested=exit_ord=age=-1;mark=mae=0;}
 void request(I t){pending=true;requested=t;}
 void timer(I now){if(!pending&&!closed&&!failed&&now>=state.entry.t+28000)request(state.entry.t+28000);}
 void quote(Quote q,I ord){if(closed||failed)return;if(q.t>state.entry.t+30000){failed=true;return;}if(pending){closed=true;exit_ord=ord;age=q.t-state.entry.t;mark=state.value(q);mae=std::min(state.trough,mark);return;}
  double dt=q.t-state.last.t;int delta=std::abs(state.value(q)-state.mark);double a=std::exp(-std::max(20.,dt)/1000.);absstep=a*absstep+(1-a)*delta;state.observe(q);int peak=state.peak,v=state.mark,sp=state.entry.a-state.entry.b;double trail=100,stop=200,activation=25;
  if(mode==1){trail=std::clamp(0.35*std::max(0,peak)+4*absstep+sp,40.,150.);stop=std::clamp(4.*sp+10*absstep,100.,250.);activation=50;}
  if(mode==2){trail=std::clamp(.25*std::max(0,peak)+3*absstep+sp,25.,100.);stop=std::clamp(3.*sp+8*absstep,75.,200.);activation=35;}
  if(mode==3){trail=std::clamp(.5*std::max(0,peak)+6*absstep+sp,60.,200.);stop=std::clamp(5.*sp+12*absstep,150.,300.);activation=75;}
  if((peak>=activation&&peak-v>=trail)||v<=-stop)request(q.t);
 }
};
