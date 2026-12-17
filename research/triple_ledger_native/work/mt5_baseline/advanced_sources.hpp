#pragma once
#include "original_math.hpp"
#include "families/native_families.hpp"
#include "training_evidence.hpp"
// Independent original source inputs, not another entry policy. One shared observation,
// recipient-specific matured outcomes, original models retained as original entry evidence.
namespace hgadvanced {
struct Frame {
 int64_t ordinal=-1,time=-1,decision=-1,decision_time=-1;
 float ln15[320]{},ln16[416]{},ln04[360]{},ln12[112]{};
 // Exact original direct, arrival/direction/formation, barrier, 4 grid models,
 // R1 ternary model heads and original specialist/hybrid fusion probabilities.
 double raw15[8]{},raw16[8]{},raw04[3]{},raw12[3]{},fusion[4]{};
 std::array<hg3::Signals,3> peer_publications{};
 hgroute3::Frame route_publication{};
 bool connected=false;
};
struct Target {int64_t ordinal=-1,cash=0,exit=-1,units=0;int32_t available=0,positive=0,negative=0,unique=0;};
using Targets=std::array<Target,18>;
class Source {
 hgfamily::Bank families;
 bool active=false; ln15::Market m15; ln16::Market m16; lnr1::Market m1; lnr1::Observer obs;
 std::array<ln15::Forest,5> f15;std::array<ln16::Forest,4> f16;lnr1::Forest f04,f12;
 int64_t last=-1,t=-1,grid=-1,prior=-1,committed=-1,scored=-1;int b=0,a=0;double origin=0;Frame latest;
 std::vector<Frame> frames;std::vector<Targets> targets;size_t matured_cursor=0;
 // Exact grade.py nonlinear fusion; all original input channels retained.
 template<class T>static void fusion(const double*p,const int*ix,const T*mu,const T*sd,const T*w0,const T*b0,const T*w1,const T*b1,int n,double*out){double x[8],h[24],z[3];for(int i=0;i<n;i++){double q=std::clamp(p[ix[i]],1e-6,1.-1e-6);x[i]=(log(q/(1-q))-mu[i])/sd[i];}for(int i=0;i<24;i++){double v=b0[i];for(int j=0;j<n;j++)v+=w0[i*n+j]*x[j];h[i]=v/(1+exp(-v));}for(int i=0;i<3;i++){z[i]=b1[i];for(int j=0;j<24;j++)z[i]+=w1[i*24+j]*h[j];}double m=*std::max_element(z,z+3),sum=0;for(auto&v:z)sum+=(v=exp(v-m));out[0]=z[1]/sum;out[1]=z[2]/sum;}
 void score(Frame&f){double p[3];f15[0].score(f.ln15,p);f.raw15[0]=p[1];f.raw15[1]=p[2];for(int j=1;j<4;j++){f15[j].score(f.ln15,p);f.raw15[j+1]=1/(1+exp(-p[0]));}f15[4].score(f.ln15,p);f.raw15[5]=p[1];f.raw15[6]=p[2];f.raw15[7]=p[0];for(int j=0;j<4;j++){f16[j].score(f.ln16,p);f.raw16[2*j]=p[1];f.raw16[2*j+1]=p[2];}f04.score(f.ln04,f.raw04);f12.score(f.ln12,f.raw12);
 {using namespace specialists_original;fusion(f.raw15,ix,mu,sd,w0,b0,w1,b1,sizeof(ix)/sizeof(int),f.fusion);}
 {using namespace hybrid_original;fusion(f.raw15,ix,mu,sd,w0,b0,w1,b1,sizeof(ix)/sizeof(int),f.fusion+2);}}
 static Target convert(const hg3::Outcome&o){return {o.ordinal,o.cash,o.exit,o.units,o.available,o.positive,o.negative,o.unique};}
public:
 bool enabled()const{return active;}
 bool forward_grow_supported()const{return active&&!families.enabled();}
 void grow_forward(size_t n){if(!forward_grow_supported()||n<frames.size()||n<targets.size())throw std::logic_error("advanced forward growth domain");frames.resize(n);targets.resize(n);}
 void attach_families(const std::string&path){if(!active||last>=0)throw std::logic_error("family attachment must precede quote receive");families.open(path,frames.size());}
 void attach_families_warmed(const std::string&path){if(!active||std::any_of(frames.begin(),frames.end(),[](const Frame&f){return f.decision>=0;}))throw std::logic_error("family attachment must precede decisions");families.open(path,frames.size());}
 size_t family_count()const{return families.families();}
 size_t family_width(size_t family)const{return families.width(family);}
 int64_t family_ordinal(size_t row,size_t family)const{return families.ordinal(row,family);}
 bool family_read(size_t row,size_t family,float*out,size_t capacity){return families.read(row,family,out,capacity);}
 bool family_pair(size_t row,size_t family,int edge,int teacher_side,int recipient_side,int teacher_horizon,int recipient_horizon,float*out,size_t capacity,Target*teacher,Target*recipient){
  if(!teacher||!recipient||edge<0||edge>=hg3::E||teacher_side<0||teacher_side>=2||recipient_side<0||recipient_side>=2||teacher_horizon<0||teacher_horizon>=3||recipient_horizon<0||recipient_horizon>=3)return false;
  auto b=hg3::edges[edge];const auto&t=target(row,b[0],teacher_side,teacher_horizon);const auto&r=target(row,b[1],recipient_side,recipient_horizon);
  if(!t.available||!r.available||t.ordinal>=families.last()||r.ordinal>=families.last())return false;
  if(!families.read(row,family,out,capacity,true))return false;*teacher=t;*recipient=r;return true;
 }
 // Full source data for native training; no new model fitting or trade authority.
 // Cutoff is a received quote ordinal, not a row number or historical file size.
 int64_t received()const{return last;}
 hgtrain::Evidence full_evidence(const hg41::Ledger&d,const maxloss::Ledger&l,size_t trade,int book,int side,int horizon,int64_t cutoff)const{
  if(!active||cutoff>last||cutoff<0||!hgtrain::aligned(d,l,trade))throw std::invalid_argument("training source unavailable");const auto&a=d.actual.at(trade);size_t row=a.id/2;if(row>=frames.size()||frames[row].decision<0||frames[row].decision>=cutoff||frames[row].decision>=a.fill)throw std::invalid_argument("training source not observed");return hgtrain::get(d,l,trade,book,side,horizon,cutoff);
 }
 bool full_pair(const hg41::Ledger&d,const maxloss::Ledger&l,size_t trade,size_t family,int edge,int ts,int rs,int th,int rh,int64_t cutoff,float*out,size_t cap,hgtrain::Evidence*teacher,hgtrain::Evidence*recipient,hgtrain::PairClock*clock){
  if(!teacher||!recipient||!clock||edge<0||edge>=hg3::E||!hgtrain::aligned(d,l,trade)||cutoff>last||cutoff<0)return false;const auto&a=d.actual.at(trade);size_t row=a.id/2;if(row>=frames.size()||frames[row].decision<0||frames[row].decision>=cutoff)return false;
  auto b=hg3::edges[edge];auto t=full_evidence(d,l,trade,b[0],ts,th,cutoff),r=full_evidence(d,l,trade,b[1],rs,rh,cutoff);if(!t[7]||!r[7])return false;
  auto ord=families.ordinal_at(row,family,cutoff-1);if(ord<0||!families.read_at(row,family,cutoff-1,out,cap))return false;
  // Separate entry learning and delayed retrospective observations. Delayed
  // context is never silently substituted for the original decision frame.
  *clock={frames[row].decision,a.fill,ord,cutoff,ord==frames[row].decision,ord<t[8]&&ord<r[8],ord<t[10]&&ord<r[10]};*teacher=t;*recipient=r;return true;
 }
 void init(size_t n,const std::string&root){if(active||!n)throw std::logic_error("advanced source init");auto a=root+"/original/LN15_LN16/",b=root+"/original/LN04_LN12_R1/trained/";const char* x[]={"direct.txt","arrival.txt","direction.txt","formation.txt","barrier.txt"};const char*y[]={"rolling_control.txt","fib_grid.txt","lattice.txt","lattice_only.txt"};for(int i=0;i<5;i++)f15[i].read((a+x[i]).c_str());for(int i=0;i<4;i++)f16[i].read((a+y[i]).c_str());f04.read((b+"LN04_R1.txt").c_str());f12.read((b+"LN12_R1.txt").c_str());frames.resize(n);targets.resize(n);active=true;}
 // Commit only the last quote of a completed equal-time group. Original 250ms sample
 // cadence is retained. No bid/ask from the next quote is read here.
 void advance(int64_t next_time){if(t<0||next_time==t)return;if(next_time<t)throw std::logic_error("source clock reversed");if(committed==t)return;committed=t;double mid=.5*(b+a)-origin;m15.push(t,mid,a-b);m16.push(t,mid,a-b);m1.push(t,mid,a-b);if(t/250==grid)return;grid=t/250;Frame f;f.ordinal=last;f.time=t;m15.feat(t,f.ln15);m16.feat(t,f.ln16);lnr1::features(obs,m1,t,prior<0?0:t-prior,f.ln04,f.ln12);prior=t;latest=f;}
 void receive(int64_t ordinal,int64_t time,int bid,int ask){if(!active)return;if(ordinal!=last+1||bid<=0||ask<bid||time<t)throw std::logic_error("source quote order");if(last<0)origin=.5*(bid+ask);else advance(time);obs.push({time,bid,ask});t=time;b=bid;a=ask;last=ordinal;}
 void publish(int k,int64_t d,int64_t dt,const hg41::Ledger&dual,const maxloss::Ledger&loss){if(k<0||size_t(k)>=frames.size()||last!=d||latest.ordinal>d||latest.time>dt||dual.size()!=loss.size())throw std::logic_error("advanced frontier");auto& f=frames[k];if(f.decision>=0)throw std::logic_error("duplicate source");if(latest.ordinal>=0&&scored!=latest.ordinal){score(latest);scored=latest.ordinal;}f=latest;f.decision=d;f.decision_time=dt;families.publish(k,d);
  // Read only prior matured observations; preserve actual, profit and loss target
  // identities and side/horizon distinctions. No coefficients are fitted.
  for(size_t i=dual.size();i>0;){--i;const auto&a=dual.actual[i];if(dt-a.ms>120000)break;if(a.fill>=d)continue;size_t old=a.id/2;if(old>=frames.size()||frames[old].decision<0||frames[old].decision>=d)continue;const auto&p=dual.perfect[i];const auto&l=loss.virtual_at(i);for(int s=0;s<2;s++){auto put=[&](int b,int h,const hg3::Outcome&o){if(o.available){if(o.ordinal>=d)throw std::logic_error("future label");targets[old][(b*2+s)*3+h]=convert(o);}};put(0,0,hg3::actual_outcome(a,s,d));for(int h=1;h<3;h++){put(1,h,hg3::virtual_outcome(p,s,h,d,false));put(2,h,hg3::virtual_outcome(l,s,h,d,true));}}}
 }
 // The same native decision-frontier publication carries the complete existing
 // per-recipient reciprocal forecasts and the original R99/R61 head channels.
 void bind_learning(int k,const hg3::Framework&fw,const hgroute3::Connection&routes){auto&f=frames.at(k);if(f.decision<0||fw.last_frontier()!=f.decision||routes.publication(k).fill!=f.decision+1)throw std::logic_error("source learning frontier");for(int b=0;b<3;b++){f.peer_publications[b]=fw.learner(b).published;for(const auto&by_side:f.peer_publications[b])for(const auto&by_horizon:by_side)for(const auto&forecast:by_horizon)if(forecast.known()&&forecast.latest>=f.decision)throw std::logic_error("future peer forecast");}f.route_publication=routes.publication(k);f.connected=true;}
 const Frame&at(int k)const{return frames.at(k);}const Target&target(int k,int b,int s,int h)const{if(b<0||b>=3||s<0||s>=2||h<0||h>=3)throw std::logic_error("target range");return targets.at(k).at((b*2+s)*3+h);}
};
}
