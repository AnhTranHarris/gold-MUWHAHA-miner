#pragma once
#include "../LN36/profit_engine.hpp"
#include <array>
#include <algorithm>
#include <cmath>
// Standalone position state. Pure causal observations; no oracle or ledger access.
struct Hold42 {
 static constexpr int N=17,S=11;
 static constexpr std::array<I,S> clock{250,500,1000,3000,5000,8000,12000,16000,20000,24000,28000};
 Quote entry{},last{}; int side=0,mark=0,peak=0,trough=0,count=0; I peak_t=0; double fast=0,slow=0,activity=0; bool active=false;
 void start(Quote q,int s){entry=last=q;side=s;mark=peak=trough=q.b-q.a;peak_t=q.t;count=0;fast=slow=activity=0;active=true;}
 int value(Quote q)const{return side==1?q.b-entry.a:entry.b-q.a;}
 void observe(Quote q){if(!active||q.t<last.t)throw std::runtime_error("hold chronology");int v=value(q);double dt=double(q.t-last.t);double a=std::exp(-dt/500.),b=std::exp(-dt/3000.);fast=fast*a+v-mark;slow=slow*b+v-mark;activity=activity*b+1;mark=v; if(v>peak){peak=v;peak_t=q.t;}trough=std::min(trough,v);last=q;++count;}
 static double sat(double v){return std::tanh(v);}
 std::array<float,N> features(I due)const{double p=mark/100.,h=peak/100.,l=trough/100.,s=(last.a-last.b)/100.,e=(entry.a-entry.b)/100.;return {1.f,float(sat(p)),float(sat(h)),float(sat(l)),float(sat(h-p)),float(sat(p-l)),float(sat(fast/50)),float(sat(slow/100)),float(sat(s)),float(sat(e)),float(sat((due-peak_t)/3000.)),float(sat((due-last.t)/500.)),float(sat(activity/30)),float(sat(count/100.)),float(sat(p)*sat(fast/50)),float(sat(h-p)*sat(slow/100)),float(p>0)};}
};
struct HoldPolicy42 {
 std::array<std::array<double,Hold42::N>,Hold42::S-1> coeff{};double margin=0;
 bool close(int stage,const std::array<float,Hold42::N>&x)const{if(stage>=Hold42::S-1)return true;double v=0;for(int j=0;j<Hold42::N;++j)v+=coeff[stage][j]*x[j];return v<=margin;}
};
// Timer requests and modeled fills are separate. Live adapter must call timer
// from a monotonic fill-relative clock and confirm close via broker transaction.
struct HoldController42 {
 Hold42 state;HoldPolicy42 policy;int stage=0,mode=0;bool pending=false,closed=false,deadline_failure=false;I requested=-1,exit_ord=-1,exit_age=-1;int exit_mark=0,exit_mae=0;
 // mode 0 fitted continuation, mode 1 trailing/stop, mode 2 fixed 28s
 void start(Quote q,int side){state.start(q,side);stage=0;pending=closed=deadline_failure=false;requested=exit_ord=exit_age=-1;exit_mark=exit_mae=0;}
 void timer(I now){if(closed||pending||deadline_failure)return;while(stage<Hold42::S&&state.entry.t+Hold42::clock[stage]<=now){I due=state.entry.t+Hold42::clock[stage];bool close=stage==Hold42::S-1;if(!close){if(mode==0)close=policy.close(stage,state.features(due));else if(mode==1)close=(state.peak>=25&&state.peak-state.mark>=100)||state.mark<=-200;}++stage;if(close){pending=true;requested=due;return;}}}
 // In replay, timer events at this timestamp precede the quote. Only an already
 // requested exit can fill here. A missing timely quote is a failure, not a fill.
 void quote(Quote q,I ord){if(closed||deadline_failure)return;if(q.t>state.entry.t+30000){deadline_failure=true;return;}if(pending){exit_ord=ord;exit_age=q.t-state.entry.t;exit_mark=state.value(q);exit_mae=std::min(state.trough,exit_mark);closed=true;return;}state.observe(q);}
};
