#pragma once
#include "runtime.hpp"
#include <fstream>
#include <string>
#include <vector>
#include <limits>
// Flat numerical trees: portable to native MQL5 arrays; no Python at inference.
struct Forest {
 struct Node{int feature,left,right,default_left;double value;};int nf=0;std::vector<std::vector<Node>> trees;
 explicit Forest(const std::string& p){std::ifstream in(p);int n,nc,mode;if(!(in>>nf>>n>>nc>>mode)||nf<1||nf>124||n<1||nc!=1||mode!=0)throw std::runtime_error("forest format: "+p);trees.resize(n);for(auto&tr:trees){int k;in>>k;if(k<=0)throw std::runtime_error("empty tree");tr.resize(k);for(auto&x:tr){in>>x.feature>>x.left>>x.right>>x.default_left>>x.value;if(x.feature>=nf||(x.feature>=0&&(x.left<0||x.right<0||x.left>=k||x.right>=k)))throw std::runtime_error("bad node");}}if(!in)throw std::runtime_error("forest read");}
 float predict(const std::array<float,124>&x)const{double y=0;for(auto&tr:trees){int k=0;while(tr[k].feature>=0){auto&n=tr[k];double v=x[n.feature];k=(std::isnan(v)?n.default_left:v<=n.value)?n.left:n.right;}y+=tr[k].value;}return float(y);}
};
struct Forward {
 std::string mode;Forest d,c,fast,ed,ec;double threshold;I cooldown,last=-1000000000000000000LL,previous_t=-1000000000000000000LL;double previous=0;
 Forward(const std::string&dir,const std::string&m,double th,I cd=1500):mode(m),d(dir+"/flow_d.forest"),c(dir+"/flow_c.forest"),fast(dir+"/flow_fast.forest"),ed(dir+"/event_d.forest"),ec(dir+"/event_c.forest"),threshold(th),cooldown(cd){if(m!="confirmed"&&m!="native"&&m!="transfer"&&m!="specialist"&&m!="event_only"&&m!="blend")throw std::runtime_error("invalid mode");}
 struct Decision{I t;int side;float score;bool admit;};
 Decision decide(const MarketRuntime::Snapshot&s){if((s.channel==1&&(mode=="native"||mode=="confirmed"))||(s.channel==0&&mode=="event_only"))return {s.t,0,-1e6f,false};float dv=d.predict(s.x),cv=c.predict(s.x);int side;float score;
  if(s.channel==1){if(mode=="event_only"||mode=="specialist"){dv=ed.predict(s.x);cv=ec.predict(s.x);}else if(mode=="blend"){dv=.5f*(dv+ed.predict(s.x));cv=.5f*(cv+ec.predict(s.x));}}
  if(mode=="confirmed"){I dt=s.t-previous_t;if(dt>3000)previous=0;else previous*=std::exp(-dt/1200.);double v=.65*dv+.35*fast.predict(s.x),sm=.75*v+.25*previous;double agreement=v*previous>0?1.:.75,g=sm*s.x[123]>0?1.:.85;score=float(cv+std::abs(sm)*agreement*g);side=sm>=0?1:-1;previous=sm;previous_t=s.t;}
  else{score=cv+std::abs(dv);side=dv>=0?1:-1;}
  bool ok=score>=threshold&&s.t-last>=cooldown;if(ok)last=s.t;return {s.t,side,score,ok};
 }
};
