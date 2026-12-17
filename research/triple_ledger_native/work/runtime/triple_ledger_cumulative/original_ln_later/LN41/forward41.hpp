#pragma once
#include "../LN40/entry.hpp"
#include "clean_path.hpp"
// All original admissions and virtual-memory updates remain unchanged.
// New economic selector can admit only at an observed native union event.
struct Forward41 {
 Entry40 parent;Forest clean;double threshold;I last=-1000000000000000000LL;
 struct Decision {I t,ord;int side;float buy,sell;bool admit;};
 Forward41(const std::string&p,const std::string&n,double th):parent(p,3,false),clean(n+"/clean.forest"),threshold(th){}
 Decision observe(Quote q){auto v=parent.observe(q);Decision z{q.t,parent.runtime.ord,0,0,0,false};if(!std::any_of(v.votes.begin(),v.votes.end(),[](int s){return s!=0;}))return z;
  for(int s:{1,-1}){auto x=CleanPath::features(parent.runtime.history,parent.runtime.history.size()-1,s,v.votes);std::array<float,124> a{};std::copy(x.begin(),x.end(),a.begin());float p=clean.predict(a);if(s==1)z.buy=p;else z.sell=p;}
  z.side=z.buy>=z.sell?1:-1;if(std::max(z.buy,z.sell)>=threshold&&q.t-last>=1500){z.admit=true;last=q.t;}return z;
 }
};
struct Broad41 {
 MarketRuntime runtime;Forest d,c;double threshold;I last=-1000000000000000000LL;
 struct Decision{I ord,t;float d,c;int side;bool admit;};
 Broad41(const std::string&p,double th):d(p+"/broad_d.forest"),c(p+"/broad_c.forest"),threshold(th){}
 Decision observe(Quote q){runtime.observe(q);MarketRuntime::Snapshot s{};Decision z{runtime.ord,q.t,0,0,0,false};if(!runtime.snapshot(s,false))return z;z.d=d.predict(s.x);z.c=c.predict(s.x);z.side=z.d>=0?1:-1;if(double(z.c)+std::abs(double(z.d))>=threshold&&q.t-last>=1500){z.admit=true;last=q.t;}return z;}
};
