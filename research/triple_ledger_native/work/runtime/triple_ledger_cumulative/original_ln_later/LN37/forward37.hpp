#pragma once
#include "forward.hpp"
#include "impulse.hpp"
// Separate portable numerical forest; parent forest and virtual ledger unchanged.
struct ImpulseForest {
 using Node=Forest::Node; std::vector<std::vector<Node>> trees;
 explicit ImpulseForest(const std::string&p){std::ifstream in(p);int nf,n,nc,mode;if(!(in>>nf>>n>>nc>>mode)||nf!=160||n<1||nc!=1||mode!=0)throw std::runtime_error("forest format: "+p);trees.resize(n);for(auto&tr:trees){int k;in>>k;if(k<=0)throw std::runtime_error("empty tree");tr.resize(k);for(auto&x:tr){in>>x.feature>>x.left>>x.right>>x.default_left>>x.value;if(x.feature>=nf||(x.feature>=0&&(x.left<0||x.right<0||x.left>=k||x.right>=k)))throw std::runtime_error("bad node");}}if(!in)throw std::runtime_error("forest read");}
 double predict(const std::array<float,160>&x)const{double y=0;for(auto&tr:trees){int k=0;while(tr[k].feature>=0){auto&n=tr[k];double v=x[n.feature];k=(std::isnan(v)?n.default_left:v<=n.value)?n.left:n.right;}y+=tr[k].value;}return y;}
};
struct Forward37 {
 Forest d,c,fast;ImpulseForest id,ic,ifast;float weight;int rule;double threshold;I last=-1000000000000000000LL,prev_t=-1000000000000000000LL;double previous=0;
 Forward37(const std::string&p,const std::string&n,float w,int r,double th):d(p+"/flow_d.forest"),c(p+"/flow_c.forest"),fast(p+"/flow_fast.forest"),id(n+"/imp_d.forest"),ic(n+"/imp_c.forest"),ifast(n+"/imp_fast.forest"),weight(w),rule(r),threshold(th){}
 Forward::Decision decide(const MarketRuntime::Snapshot&s,const std::array<float,36>&i){if(s.channel!=0)return{s.t,0,-1e6f,false};std::array<float,160>x;std::copy(s.x.begin(),s.x.end(),x.begin());std::copy(i.begin(),i.end(),x.begin()+124);
 float dv=d.predict(s.x),cv=c.predict(s.x),fv=fast.predict(s.x);if(weight!=0){dv=(1-weight)*dv+weight*float(id.predict(x));cv=(1-weight)*cv+weight*float(ic.predict(x));fv=(1-weight)*fv+weight*float(ifast.predict(x));}I dt=s.t-prev_t;if(dt>3000)previous=0;else previous*=std::exp(-dt/1200.);double v=.65*dv+.35*fv,sm=.75*v+.25*previous,agreement=v*previous>0?1.:.75,g=sm*s.x[123]>0?1.:.85;
 bool cont=i[12]*sm>0&&i[0]*sm>0&&i[15]<.33&&i[18]>.25,fail=i[12]*sm>0&&(i[15]>.45||i[0]*sm<0);if(rule==1)g*=cont?1.18:(fail?.72:1.);else if(rule==2){g*=cont?1.12:(fail?.8:1.);g*=i[17]>8&&i[15]>.3?.85:1.;}float score=float(cv+std::abs(sm)*agreement*g);previous=sm;prev_t=s.t;bool ok=score>=threshold&&s.t-last>=1500;if(ok)last=s.t;return{s.t,sm>=0?1:-1,score,ok};}
};
