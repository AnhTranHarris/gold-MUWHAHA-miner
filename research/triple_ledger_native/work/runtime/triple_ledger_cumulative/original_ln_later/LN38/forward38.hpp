#pragma once
#include "path.hpp"
#include "../LN36/forward.hpp"
// Lightweight evidence-driven reclaim: no new tree at runtime, parent and virtual ledger retained.
struct Forward38 {
 Forward parent; PathState path;double previous=0;I prev_t=-1000000000000000000LL,last=-1000000000000000000LL;double threshold;int mode;
 Forward38(const std::string&dir,double th,int m):parent(dir,"confirmed",th),threshold(th),mode(m){if(m!=0&&m!=6)throw std::runtime_error("unsupported mode");}
 void observe(Quote q){path.observe(q);}
 Forward::Decision decide(const MarketRuntime::Snapshot&s){if(s.channel!=0)return{s.t,0,-1e6f,false};auto p=path.features();double dv=parent.d.predict(s.x),cv=parent.c.predict(s.x),f=parent.fast.predict(s.x);I dt=s.t-prev_t;if(dt>3000)previous=0;else previous*=std::exp(-dt/1200.);double v=.65*dv+.35*f,sm=.75*v+.25*previous,ag=v*previous>0?1.:.75,cf=sm*s.x[123]>0?1.:.85,pv=sm*ag*cf;previous=sm;prev_t=s.t;
  if(mode==6){double sh=p[0]+.5*p[10],pull=-p[31]-.5*p[32],vel=sh/(.15+p[13]);if(pull*vel>0)pv+=.12*std::tanh(pull)*std::tanh(std::abs(vel))*(vel>0?1.:-1.);}
  float score=float(cv+std::abs(pv));int side=pv>=0?1:-1;bool ok=score>=threshold&&s.t-last>=1500;if(ok)last=s.t;return{s.t,side,score,ok};}
};
