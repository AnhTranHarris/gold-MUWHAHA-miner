#pragma once
#include "../LN36/forward.hpp"
#include "../LN37/impulse.hpp"
#include "../LN38/path.hpp"
#include "../LN39/context.hpp"
#include "voter.hpp"
// Common quote runtime and three existing forests. The four independent
// admission states retain their original cooldowns; no duplicated inference.
struct Entry40 {
 MarketRuntime runtime;Impulse impulse;PathState path;Context39 ctx;Forest d,c,fast;
 double prev=0;I prev_t=-1000000000000000000LL;
 std::array<I,4> last;std::array<double,4> thresholds{-0.15332501384136776,-0.15250396728515625,-0.14721107482910156,-0.13872528076171875};
 EntryVoter voter;
 explicit Entry40(const std::string& dir,int quorum=3,bool require_base=false):d(dir+"/flow_d.forest"),c(dir+"/flow_c.forest"),fast(dir+"/flow_fast.forest"),voter(quorum,require_base){last.fill(-1000000000000000000LL);}
 struct Decision {I t=0;int side=0;std::array<int,4> votes{};std::array<float,4> score{};};
 Decision observe(Quote q){runtime.observe(q);impulse.observe(q);path.observe(q);ctx.observe(q);MarketRuntime::Snapshot s{};Decision out;out.t=q.t;if(!runtime.snapshot(s,false))return out;
  float dv=d.predict(s.x),cv=c.predict(s.x),fv=fast.predict(s.x);I dt=s.t-prev_t;if(dt>3000)prev=0;else prev*=std::exp(-dt/1200.);double v=.65*dv+.35*fv,sm=.75*v+.25*prev,ag=v*prev>0?1.:.75,g=sm*s.x[123]>0?1.:.85;prev=sm;prev_t=s.t;
  auto i=impulse.features();auto p=path.features();auto h=ctx.features();bool cont=i[12]*sm>0&&i[0]*sm>0&&i[15]<.33&&i[18]>.25,fail=i[12]*sm>0&&(i[15]>.45||i[0]*sm<0);double g37=g;g37*=cont?1.18:fail?.72:1.;
  double pv=sm*ag*g,sh=p[0]+.5*p[10],pull=-p[31]-.5*p[32],vel=sh/(.15+p[13]);if(pull*vel>0)pv+=.12*std::tanh(pull)*std::tanh(std::abs(vel))*(vel>0?1.:-1.);
  double rec=std::tanh((p[0]+.5*p[10])/(.15+p[13])),tr=std::tanh(3*h[16]),tr15=std::tanh(3*h[24]),sg=rec>0?1.:rec<0?-1.:0.,align=rec*std::max(0.,tr*sg),pull39=std::max(0.,-p[31]*sg);double d39=float(sm*ag*g);d39+=.15*align*(.5+.5*std::max(0.,tr15*sg))*(.5+.5*std::tanh(2*pull39));
  out.score={float(cv+std::abs(sm)*ag*g),float(cv+std::abs(sm)*ag*g37),float(cv+std::abs(pv)),float(cv+std::abs(d39))};std::array<int,4> sides{sm>=0?1:-1,sm>=0?1:-1,pv>=0?1:-1,d39>=0?1:-1};for(int j=0;j<4;++j)if(out.score[j]>=thresholds[j]&&s.t-last[j]>=1500){out.votes[j]=sides[j];last[j]=s.t;}out.side=voter.decide(s.t,out.votes);return out;
 }
};
