#pragma once
#include "state.hpp"
#include "forest.hpp"
struct Event43 {
 static constexpr int N=41;
 State43 st;int dm=0,db=0,da=0,ds=0;I dt=0,last_eval=-1;int last_mark=0;
 void start(Quote q,int s){st.start(q,s);dm=db=da=ds=0;dt=0;last_eval=q.t;last_mark=st.h.mark;}
 void observe(Quote q){dm=st.h.value(q)-st.h.mark;db=st.h.side*(q.b-st.h.last.b);da=st.h.side*(q.a-st.h.last.a);ds=(q.a-q.b)-(st.h.last.a-st.h.last.b);dt=q.t-st.h.last.t;st.observe(q);}
 bool trigger()const{return (st.h.peak>=25&&st.h.peak-st.h.mark>=100)||st.h.mark<=-200;}
 bool evaluation(Quote q){if(trigger()||q.t-last_eval>=250||(q.t-last_eval>=100&&std::abs(st.h.mark-last_mark)>=25)){last_eval=q.t;last_mark=st.h.mark;return true;}return false;}
 std::array<float,N> features()const{auto a=st.features(st.h.last.t);std::array<float,N>x{};std::copy(a.begin(),a.end(),x.begin());auto sat=[](double x){return float(std::tanh(x));};x[33]=sat(dm/25.);x[34]=sat(db/25.);x[35]=sat(da/25.);x[36]=sat(ds/25.);x[37]=sat(dt/250.);x[38]=float(trigger());x[39]=sat((st.h.last.a-st.h.last.b)/25.);x[40]=sat((db+da)/50.);return x;}
};
struct EventPolicy43 {
 Event43 state;const Forest43 *shortmodel=nullptr,*longmodel=nullptr,*barrier=nullptr;int mode=0;bool pending=false,closed=false,failed=false;I req=-1,ex=-1,age=-1,rescue_t=-1;int mark=0,mae=0,rescue_mark=0;
 void start(Quote q,int s){state.start(q,s);pending=closed=failed=false;req=ex=age=rescue_t=-1;mark=mae=0;}
 void request(I t){pending=true;req=t;}
 void quote(Quote q,I ord){if(closed||failed)return;I end=state.st.h.entry.t+30000;if(!pending&&q.t>=end-2000)request(end-2000);if(q.t>end){failed=true;return;}if(pending){closed=true;ex=ord;age=q.t-state.st.h.entry.t;mark=state.st.h.value(q);mae=std::min(state.st.h.trough,mark);return;}state.observe(q);bool trigger=state.trigger();if(!trigger)rescue_t=-1;bool eval=state.evaluation(q);if(!eval)return;auto x=state.features();double s=shortmodel->predict(x.data()),l=longmodel->predict(x.data()),p=barrier->predict(x.data());int v=state.st.h.mark;
 // Two materially different tasks: preserve a developing recovery after an LN42 stop trigger;
 // harvest before a forecast adverse event on profitable trades. The risk reserve is bounded.
 bool recovery=(s>0&&l>.02&&p>.50);bool harvest=(v>2&&s<-.015&&l<-.025&&p<.48);
 if(mode==3){recovery=(s>.025&&l>.04&&p>.52);harvest=(v>2&&s<-.025&&l<-.04&&p<.46);}
 if(trigger){if(mode==1){request(q.t);return;}if(rescue_t<0){if(!recovery){request(q.t);return;}rescue_t=q.t;rescue_mark=v;}else if(!recovery||q.t-rescue_t>=1000||v<rescue_mark-75){request(q.t);return;}}
 if((mode==1||mode==2||mode==3)&&harvest)request(q.t);
 }
};
