#pragma once
#include <cstring>
#include <map>
#include <stdexcept>
#include "authority_replay.hpp"
#include "geometry.hpp"
// Research extension to the original native lifecycle; no authority in mode 0 or 1.
// Inputs and monetary units: native cents per 0.01 lot; original entry/hold/exit
// model decisions, not their retrospective labels. Independent shadow lane runs
// the complete inherited account engine and publishes only completed episodes.
namespace hgtrail {
constexpr int K=36, F=40, MAX_BOOK=96;
static int age_band(int age){return age<1000?0:age<3000?1:age<7000?2:age<14000?3:age<20000?4:5;}
static int state_group(int phase,int mark,int age){return (2*std::clamp(phase,0,2)+(mark>0))*6+age_band(age);}
constexpr int NONE=INT32_MIN;
struct Context {std::array<float,F> x{};int group=0,side=0;};
} // namespace hgtrail
#include "trajectory_prior.hpp"
namespace hgtrail {
struct Episode {
 int i=-1,f=-1,s=-1,group=-1,anchor=-1,end=-1,units=0,mark=0,peak=0,minmark=0,giveback=0,net=0;
 int64_t time=0; Context ctx{}; int request=-1; int64_t request_time=-1; int research_trigger=0;
};
struct Visit {bool used=false;Episode e;};
struct Track {std::array<Visit,K> visits{};int floor=NONE,last_j=-1,last_group=-1;int64_t last_t=-1;bool triggered=false;int policy_route=-1,first_commit=-1;Episode policy_start{};};
struct Pending {Episode a,c;int maturity=-1;bool paired=false;int64_t mature_time=-1;bool unresolved=false;};
constexpr int ACTIONS=5;
static int variant=3;
// H2: concave marginal value of account capital, expressed in cents-equivalent
// per 0.01 lot. Recover recorded decision balance from the inherited transform.
static double capital_value(const Episode&e,int v){
 double z=std::clamp(double(e.ctx.x[39]),0.,.999999);
 double b=100.*std::expm1(10.*std::atanh(z));
 double u=std::max(1,e.units);
 // One-dollar smoothing keeps the utility defined for insolvent outcomes.
 return (b+100.)/u*std::log1p(std::max(0.,b+u*v)/100.);
}
struct PathValues {std::array<double,ACTIONS> net{},loss{},worst{},wait_net{},wait_loss{},wait_worst{};std::array<unsigned char,ACTIONS> valid{};};
#include "trail_received.hpp"
struct Sample {Episode e;double relative=0;PathValues path{},prior{};};
// The risk unit is the executable quote-side range in the immediately preceding
// second, floored by observed spread. Five relative corridors are action hypotheses,
// not universal stop distances or acceptance criteria.
static int scale_at(const Q*q,int j,int side){int v=side?q[j].a:q[j].b,lo=v,hi=v;for(int k=j-1;k>=0&&q[k].t>=q[j].t-1000;--k){int x=side?q[k].a:q[k].b;lo=std::min(lo,x);hi=std::max(hi,x);}return std::max({1,q[j].a-q[j].b,hi-lo});}
static int distance(int scale,int a){constexpr double m[]={.5,1.,2.,4.,8.};return std::max(1,int(std::ceil(scale*m[a])));}
// A completed historical trajectory can teach all candidate corridors. An alternative
// request must beat the original request; once requested it settles on a subsequent
// real quote, not at the original exit cap. No witness >= current ordinal is read.
// D/E historical policies: activate now, or wait 1 second and recompute
// the corridor using the quote at that decision. Both retain inherited exit priority.
// Never extrapolate an alternative beyond a research-triggered actual lifecycle.
struct Outcome {bool known=false; double net=0,loss=0,worst=0;};
static Outcome corridor(const Q*q,int current,const Episode&e,int at,int a){
 if(at<e.anchor || at>=current)return {};
 int last=e.request>=0?e.request: int(std::lower_bound(q,q+current,e.request_time,[](const Q&x,int64_t tm){return x.t<tm;})-q);
 if(at>=last || at>=e.end)return {true,0,0,0};
 int mark=cash(q,e.f,at,e.s),floor=mark-std::max(q[at].a-q[at].b,hggeo::width(q,at,e.s,a,distance(scale_at(q,at,e.s),a)));
 int hit=-1;for(int k=at+1;k<std::min(last,e.end+1);++k){if(cash(q,e.f,k,e.s)<=floor){hit=k;break;}}
 if(hit<0)return {true,0,0,0};
 double n=0,l=0,r=1e30;
 for(int latency:{0,250,1000}){
  auto p=std::lower_bound(q+hit+1,q+current,q[hit].t+latency,[](const Q&x,int64_t tm){return x.t<tm;});
  if(p==q+current || p->t-q[e.f].t>=30000)return {};
  // The earlier alternative request owns the order; settle at the actual
  // later quote, even beyond the inherited settlement ordinal.
  int v=cash(q,e.f,int(p-q),e.s);
  double d=variant==10?capital_value(e,v)-capital_value(e,e.net):v-e.net;n+=d;l+=std::max(0,-e.net)-std::max(0,-v);r=std::min(r,d);
 }
 return {true,n/3.,l/3.,r};
}
static PathValues path_values(const Q*q,int current,const Episode&e){
 PathValues out;
 if(!q||e.research_trigger||e.anchor<e.f||e.end>=current||e.request_time<0)return out;
 int later=int(std::lower_bound(q+e.anchor+1,q+current,q[e.anchor].t+1000,[](const Q&x,int64_t tm){return x.t<tm;})-q);
 for(int a=0;a<ACTIONS;++a){
  auto n=corridor(q,current,e,e.anchor,a);
  auto l=later>=current?Outcome{}:corridor(q,current,e,later,a);
  // A known inherited exit before the waiting landmark gives exactly the
  // inherited settlement, even if the next quote is not yet available.
  if(later>=current && e.request_time<=q[e.anchor].t+1000)l={true,0,0,0};
  if(n.known&&l.known){out.valid[a]=1;out.net[a]=n.net;out.loss[a]=n.loss;out.worst[a]=n.worst;out.wait_net[a]=l.net;out.wait_loss[a]=l.loss;out.wait_worst[a]=l.worst;}
 }
 return out;
}
static PathValues prior_values(const Q*q,const Episode&e,int book){
 PathValues p;if(!trajectory::ready)return p;
 int at=e.anchor;
 auto x=trajectory::features(e.ctx,e.mark,scale_at(q,at,e.s),q[at].a-q[at].b,int(q[at].t-q[e.f].t),e.units);
 auto y=trajectory::models[book*2+e.s].predict(x);
 for(int a=0;a<ACTIONS;++a){auto*v=y.data()+a*8;p.valid[a]=1;p.net[a]=v[0]-v[1];p.loss[a]=v[2]-v[3];p.wait_net[a]=p.net[a]-v[4];p.wait_loss[a]=p.loss[a]-v[5];p.worst[a]=v[6];p.wait_worst[a]=v[6]-v[7];}return p;
}
#include "reliability.hpp"
} // namespace hgtrail
#include "policy_lifecycle.hpp"
namespace hgtrail {
struct Book {
 std::array<std::array<std::deque<Sample>,K>,2> cells;
 void add(const Episode&e,double relative=0,const PathValues&pv={},const PathValues&prior={}){if(e.s<0||e.s>1||e.group<0||e.group>=K)return;auto&b=cells[e.s][e.group];b.push_back({e,relative,pv,prior});if(b.size()>MAX_BOOK)b.pop_front();}
};
static double inherited_loss_weight=0;
extern "C" void hg_trail_set_variant(int v,double w){if(v<3||v>16)std::abort();variant=v;inherited_loss_weight=w;}
static int mode=0; // 0 disabled; 1 observe-only; 2 actual; 3 corrective; 4 both
static const float* entry=nullptr;static int entry_n=0;constexpr int ENTRY_F=16;
static const Episode* shadow=nullptr;static int shadow_n=0;
static FILE* out=nullptr;static FILE* commits=nullptr;static std::vector<Episode>* incremental_sink=nullptr;
extern "C" int hg_commit_open(const char*path){if(commits){fclose(commits);commits=nullptr;}if(path){commits=fopen(path,"wb");if(!commits)return 0;}return 1;}
extern "C" int hg_commit_finish(){if(commits){int r=fclose(commits);commits=nullptr;return r==0;}return 1;}

static int64_t stats[24]{};
extern "C" int hg_trail_configure(int m,const float*e,int ne,const void*sh,int ns,const char*path){
 if(out){fclose(out);out=nullptr;}mode=0;entry=nullptr;entry_n=0;shadow=nullptr;shadow_n=0;std::fill(std::begin(stats),std::end(stats),0);
 hgwide::cache.clear();hgwide::source=nullptr;
 if(m<0||m>4||ne<0||ns<0||(m>=2&&(!e||ne==0))||(m>=3&&(!sh||ns==0)))return 0;
 if(path){out=fopen(path,"wb");if(!out)return 0;}entry=e;entry_n=ne;shadow=static_cast<const Episode*>(sh);shadow_n=ns;mode=m;return 1;
}
extern "C" int hg_trail_episode_size(){return sizeof(Episode);}
extern "C" int64_t hg_trail_stat(int k){return k>=0&&k<24?stats[k]:-1;}
extern "C" void hg_trail_finish(){if(out){if(fclose(out)!=0)std::abort();out=nullptr;}}
// Independent lane outcome table is indexed by original opportunity AND context;
// its own fill, side, and visit identity must match. No read into learning books
// until the actual and alternative outcomes are both strictly prior to current j.
struct Learner {
 TrailJournal journal;
 Book actual,correct,regret; Reliability reliability;policy_lifecycle::Learner policy;std::vector<Pending> waiting;const Q* quotes=nullptr;
 std::vector<int> shadow_order;size_t cursor=0;bool initialized=false;
 // Incremental observer episode stream. Only settlements from already-processed
 // quote ordinals are ingested. No preloaded future episode table in this mode.
 bool online=false;std::deque<Episode> incoming;std::map<int64_t,Episode> observed;
 std::deque<std::pair<int64_t,int64_t>> expiry;
 uint64_t ingested=0,published=0;
 static int64_t episode_key(int i,int group){return int64_t(i)*K+group;}
 void ingest(const Episode&e,int last_observed){
  if(!online||e.end>last_observed||e.end<e.anchor||e.group<0||e.group>=K)throw std::invalid_argument("invalid observer episode");
  auto key=episode_key(e.i,e.group);if(!observed.emplace(key,e).second)throw std::invalid_argument("duplicate observer episode");
  if(!incoming.empty()&&std::make_pair(incoming.back().end,episode_key(incoming.back().i,incoming.back().group))>std::make_pair(e.end,key))throw std::invalid_argument("observer order");
  incoming.push_back(e);expiry.push_back({e.time,key});++ingested;
  for(auto&r:waiting)if(r.unresolved&&episode_key(r.a.i,r.a.group)==key){
   if(e.f==r.a.f&&e.s==r.a.s&&e.anchor==r.a.anchor&&e.end>e.anchor){r.c=e;r.maturity=std::max(r.a.end,e.end);r.mature_time=std::max(r.a.time,e.time)+1000;r.unresolved=false;}
  }
 }

 const Episode* lookup(int i,int group)const{
  if(online){auto it=observed.find(episode_key(i,group));return it==observed.end()?nullptr:&it->second;}
  if(!shadow||shadow_n<=0)return nullptr;
  int64_t key=int64_t(i)*K+group;
  auto it=std::lower_bound(shadow,shadow+shadow_n,key,[](const Episode&e,int64_t k){return int64_t(e.i)*K+e.group<k;});
  return it!=shadow+shadow_n&&int64_t(it->i)*K+it->group==key?it:nullptr;
 }
 void mature(int j){
  if(!quotes||j<=0)return;
  if(variant>=11&&mode>=2)policy.mature(quotes,j);
  if(online){
   while(!incoming.empty()){
    const auto&e=incoming.front();if(e.end>=j||quotes[j-1].t<e.time+1000)break;
   auto pv=path_values(quotes,j,e);for(auto v:pv.valid)++stats[v?10:11];
   auto cp=variant>=5?prior_values(quotes,e,1):PathValues{};
   if(variant>=7){auto ap=prior_values(quotes,e,0);double risk=std::max(0.,inherited_loss_weight)*(1.+std::max(0.,double(e.ctx.x[22])));reliability.add(e,pv,ap,cp,quotes[j].t,risk);++stats[16];}
   correct.add(e,0,pv,cp);journal.sample(1,e,j,quotes[j].t,pv,cp,variant,mode);++stats[1];++stats[12];
    ++published;incoming.pop_front();
   }
   // A valid observer episode cannot be settled after the inherited 30s cap.
   // Keep observed entries conservatively for 31s after their own settlement.
   while(!expiry.empty()&&quotes[j-1].t-expiry.front().first>31000){observed.erase(expiry.front().second);expiry.pop_front();}
  }else{
  if(!initialized){initialized=true;shadow_order.reserve(shadow_n);for(int k=0;k<shadow_n;++k)shadow_order.push_back(k);
   std::sort(shadow_order.begin(),shadow_order.end(),[](int a,int b){return shadow[a].end<shadow[b].end||(shadow[a].end==shadow[b].end&&a<b);});}
  // Independent corrective account: publish its own admitted and settled
  // opportunities even when the actual account never admitted them.
  while(cursor<shadow_order.size()){
   const auto&e=shadow[shadow_order[cursor]];
   if(e.end>=j||quotes[j-1].t<e.time+1000)break;
   auto pv=path_values(quotes,j,e);for(auto v:pv.valid)++stats[v?10:11];
   auto cp=variant>=5?prior_values(quotes,e,1):PathValues{};
   if(variant>=7){auto ap=prior_values(quotes,e,0);double risk=std::max(0.,inherited_loss_weight)*(1.+std::max(0.,double(e.ctx.x[22])));reliability.add(e,pv,ap,cp,quotes[j].t,risk);++stats[16];}
   correct.add(e,0,pv,cp);journal.sample(1,e,j,quotes[j].t,pv,cp,variant,mode);++cursor;++stats[1];++stats[12];
  }
  }
  for(size_t k=0;k<waiting.size();){
   auto&r=waiting[k];if(r.unresolved){if(quotes[j-1].t-quotes[r.a.f].t<=MAXAGE+1000){++k;continue;}waiting[k]=waiting.back();waiting.pop_back();continue;}if(r.maturity>=j||quotes[j-1].t<r.mature_time){++k;continue;}
   if(r.paired){regret.add(r.a,double(r.a.net-r.c.net));journal.pair(r.a,r.c,j,quotes[j].t,variant,mode);++stats[3];}
   else {auto pv=path_values(quotes,j,r.a);for(auto v:pv.valid)++stats[v?10:11];auto prior=variant>=5?prior_values(quotes,r.a,0):PathValues{};actual.add(r.a,0,pv,prior);journal.sample(0,r.a,j,quotes[j].t,pv,prior,variant,mode);++stats[0];if(r.a.research_trigger)++stats[13];}
   waiting[k]=waiting.back();waiting.pop_back();
  }
 }
 void settle(Track&t,int i,int f,int s,int j,int64_t now,int units,int net,bool censored,int req=-1,int64_t reqtime=-1){
  if(mode==0)return;
  if(commits){int row[]={i,t.first_commit};if(fwrite(row,sizeof(int),2,commits)!=2)std::abort();}
  if(variant>=11&&mode>=2&&t.policy_route>=0&&!censored){auto e=t.policy_start;e.end=j;e.time=now;e.net=net;policy.pending.push_back({e,t.policy_route});}
  for(auto&v:t.visits){if(!v.used)continue;Episode e=v.e;e.i=i;e.f=f;e.s=s;e.end=j;e.time=now;e.units=units;e.net=net;e.request=req;e.request_time=reqtime;e.research_trigger=t.triggered;
   e.minmark=std::min(e.minmark,net);e.giveback=std::max(e.giveback,std::max(0,e.peak-net));
   if(censored){journal.landmark(7,e,j,now,-1,variant,mode);++stats[8];continue;}
   if(incremental_sink){incremental_sink->push_back(e);++stats[2];}else if(out){if(fwrite(&e,sizeof(e),1,out)!=1)std::abort();++stats[2];}
   if(mode==2||mode==4)waiting.push_back({e,{},j,false,e.time+1000});
   // A paired realized contrast is only a reliability diagnostic, not a
   // counterfactual label. Require the same entry and decision ordinal.
   if(mode==4&&e.research_trigger){const auto*c=lookup(i,e.group);
    if(c&&c->f==f&&c->s==s&&c->anchor==e.anchor&&c->end>c->anchor)
      waiting.push_back({e,*c,std::max(j,c->end),true,std::max(now,c->time)+1000});
    else if(online&&!c)waiting.push_back({e,{},INT32_MAX,true,INT64_MAX,true});}
  }
 }
 static double kernel(const Context&a,const Context&b){double d=0;for(int k=0;k<F;++k){double z=double(a.x[k])-b.x[k];d+=std::min(4.,z*z);}return std::exp(-d/8.);}
 static double weight(const Context&c,const Episode&e,int64_t now){
  if(e.time>now)return 0.;double dt=double(now-e.time);
  return kernel(c,e.ctx)*hggeo::similarity(hggeo::source,e.anchor,e.s)*(std::exp(-dt/7000.)+std::exp(-dt/14000.)+std::exp(-dt/45000.)+std::exp(-dt/180000.)+std::exp(-dt/120000.)+std::exp(-dt/1800000.)+std::exp(-dt/21600000.))/7.;
 }
 struct Evidence {
  double w=0,w2=0,sum=0,sum2=0;
  void add(double wt,double v){w+=wt;w2+=wt*wt;sum+=wt*v;sum2+=wt*v*v;}
  double mean()const{return w?sum/w:0;}
  double se()const{return w&&w2?std::sqrt(std::max(0.,sum2/w-mean()*mean())*w2/(w*w)):1e30;}
  double lower()const{return mean()-se();}
 };
 struct Values {Evidence net,loss,utility,advantage;};
 using Surface=std::array<Values,ACTIONS>;
 static void value_surface(Surface&v,const Book&book,const Context&c,int64_t now,double risk,bool robust){
  for(const auto&z:book.cells[c.side][c.group]){
   double wt=weight(c,z.e,now);if(wt<=0)continue;
   for(int a=0;a<ACTIONS;++a)if(z.path.valid[a]){
    auto&p=z.path;double n=robust?p.worst[a]:p.net[a],wn=robust?p.wait_worst[a]:p.wait_net[a];
    double u=n+risk*p.loss[a],wu=wn+risk*p.wait_loss[a];
    v[a].net.add(wt,p.net[a]);v[a].loss.add(wt,p.loss[a]);v[a].utility.add(wt,u);v[a].advantage.add(wt,u-wu);
   }
  }
 }
 static double regret_penalty(const Book&book,const Context&c,int64_t now){
  Evidence r;for(const auto&z:book.cells[c.side][c.group]){double w=weight(c,z.e,now);if(w>0)r.add(w,z.relative);}
  return r.w?std::max(0.,-r.mean()):0.;
 }
 struct Cal {Evidence net,loss,adv;};
 using Calibration=std::array<Cal,ACTIONS>;
 static void calibrate(Calibration&v,const Book&book,const Context&c,int64_t now,double risk){
  for(const auto&z:book.cells[c.side][c.group]){
   double wt=weight(c,z.e,now);if(wt<=0)continue;
   for(int a=0;a<ACTIONS;++a)if(z.path.valid[a]&&z.prior.valid[a]){
    const auto&p=z.path;const auto&b=z.prior;
    double nd=p.net[a]-b.net[a],ld=p.loss[a]-b.loss[a];
    double adv=(p.net[a]-p.wait_net[a])-(b.net[a]-b.wait_net[a])+risk*((p.loss[a]-p.wait_loss[a])-(b.loss[a]-b.wait_loss[a]));
    v[a].net.add(wt,nd);v[a].loss.add(wt,ld);v[a].adv.add(wt,adv);
   }
  }
 }
 // Effective sample-size shrinkage uses the prior forest's minimum leaf
 // population (64) as a regularization hypothesis, not a promotion threshold.
 static double adjustment(const Evidence&e){double n=e.w2?e.w*e.w/e.w2:0.;return e.mean()*n/(n+64.);}
 int transport_prior(Track&t,const Context&c,int f,int j,int64_t now,int mark,int spread,int units,const hgbranch::Evidence& authority={}){
  if(!trajectory::ready){++stats[9];return NONE;}
  bool haveA=mode==2||mode==4,haveC=mode==3||mode==4;
  double risk=std::max(0.,inherited_loss_weight)*(1.+std::max(0.,double(c.x[22])));
  Calibration ca,cc;if(haveA)calibrate(ca,actual,c,now,risk);if(haveC)calibrate(cc,correct,c,now,risk);
  int scale=scale_at(quotes,j,c.side);auto x=trajectory::features(c,mark,scale,spread,int(now-quotes[f].t),units);
  trajectory::Value a{},b{};if(haveA)a=trajectory::models[c.side].predict(x);if(haveC)b=trajectory::models[2+c.side].predict(x);
  double penalty=mode==4&&variant==5?regret_penalty(regret,c,now):0.,best=0.;int select=-1;
  for(int k=0;k<ACTIONS;++k){
   auto calc=[&](const trajectory::Value&p,const Cal&z){const float*v=p.data()+8*k;double n=v[0]-v[1]+adjustment(z.net),l=v[2]-v[3]+adjustment(z.loss),adv=v[4]+risk*v[5]+adjustment(z.adv);return std::array<double,3>{n,l,adv};};
   auto aa=calc(a,ca[k]),bb=calc(b,cc[k]);double count=double(haveA)+double(haveC);
   double n=(haveA*aa[0]+haveC*bb[0])/count,l=(haveA*aa[1]+haveC*bb[1])/count,adv=(haveA*aa[2]+haveC*bb[2])/count;
   std::array<double,3> journal_weights{};
   if(mode==4&&variant>=7){std::array<double,3> mix{};for(int z=0;z<3;++z){double w=reliability.weight(c.side,c.group,k,z,now);journal_weights[z]=w;mix[z]=w*aa[z]+(1.-w)*bb[z];++stats[17+z];stats[20+z]+=int64_t(std::llround(w*1000000.));}n=mix[0];l=mix[1];adv=mix[2];}
   double disagreement=mode==4&&variant==5?.5*std::abs(aa[0]+risk*aa[1]-bb[0]-risk*bb[1]):0.;
   double score=std::min(n+risk*l,adv)-disagreement-penalty;
   int floor=mark-std::max(spread,distance(scale,k));
   bool qualifies=n>0&&l>0&&score>best&&floor>t.floor&&floor<mark&&hgbranch::distinct_floor(floor,authority);
   if(journal.enabled){const auto&e=t.visits[c.group].e;auto r=journal.make(4,e,j,j,now,k,variant,mode,1);
    for(int z=0;z<8;++z)TrailJournal::append(r,{a[k*8+z],b[k*8+z]});TrailJournal::append(r,aa);TrailJournal::append(r,bb);TrailJournal::append(r,journal_weights);
    TrailJournal::append(r,{n,l,adv,score,double(floor),risk,penalty,disagreement,double(haveA),double(haveC),best,double(t.floor),double(qualifies),double(scale),double(spread)});journal.rows.push_back(r);}
   if(qualifies){best=score;select=k;}
  }
  if(select>=0){t.floor=mark-std::max(spread,distance(scale,select));journal.landmark(6,t.visits[c.group].e,j,now,select,variant,mode,{double(t.floor),best});++stats[7];hgbranch::committed();}else{++stats[6];++stats[14];}
  return NONE;
 }
 int transport(Track&t,const Context&c,int j,int64_t now,int mark,int spread,const hgbranch::Evidence& authority={}){
  hggeo::set(quotes,j,c.side);Surface a,b;double risk=std::max(0.,inherited_loss_weight)*(1.+std::max(0.,double(c.x[22])));
  bool robust=variant==4,haveA=mode==2||mode==4,haveC=mode==3||mode==4;
  if(haveA)value_surface(a,actual,c,now,risk,robust);
  if(haveC)value_surface(b,correct,c,now,risk,robust);
  double penalty=mode==4?regret_penalty(regret,c,now):0.;
  int scale=scale_at(quotes,j,c.side),selected=-1;double best=0.;
  for(int k=0;k<ACTIONS;++k){
   const auto&x=a[k];const auto&y=b[k];double wa=x.utility.w,wb=y.utility.w,w=wa+wb;
   auto emit=[&](bool eligible,double net,double loss,double score,int floor,bool qualifies){if(!journal.enabled)return;const auto&e=t.visits[c.group].e;auto r=journal.make(4,e,j,j,now,k,variant,mode,0);
    for(const auto*z:{&x,&y})for(const auto*ev:{&z->net,&z->loss,&z->utility,&z->advantage})TrailJournal::append(r,{ev->w,ev->w2,ev->sum,ev->sum2});
    TrailJournal::append(r,{wa,wb,net,loss,score,double(floor),risk,penalty,double(eligible),double(qualifies),best,double(t.floor),double(scale),double(spread)});journal.rows.push_back(r);};
   if((haveA&&wa<=0)||(haveC&&wb<=0)||w<=0){emit(false,0,0,0,NONE,false);continue;}
   auto pooled=[&](const Evidence&u,const Evidence&v){return (u.sum+v.sum)/w;};
   double net=pooled(x.net,y.net),loss=pooled(x.loss,y.loss);
   auto bound=[&](const Evidence&u,const Evidence&v){
    if(robust)return std::min(wa?u.lower():1e30,wb?v.lower():1e30);
    double error=(wa?wa*u.se():0.)+(wb?wb*v.se():0.);
    return pooled(u,v)-error/w;
   };
   double score=std::min(bound(x.utility,y.utility),bound(x.advantage,y.advantage))-penalty;
   int floor=mark-std::max(spread,hggeo::width(quotes,j,c.side,k,distance(scale,k)));
   if(floor<=t.floor||floor>=mark){emit(true,net,loss,score,floor,false);continue;}
   bool qualifies=net>0&&loss>0&&score>best&&hgbranch::distinct_floor(floor,authority);emit(true,net,loss,score,floor,qualifies);
   if(qualifies){best=score;selected=k;}
  }
  if(selected>=0){t.floor=mark-std::max(spread,hggeo::width(quotes,j,c.side,selected,distance(scale,selected)));journal.landmark(6,t.visits[c.group].e,j,now,selected,variant,mode,{double(t.floor),best});++stats[7];hgbranch::committed();}
  else {++stats[6];++stats[14];}
  return NONE;
 }
 int observe(Track&t,const Context&c,int i,int f,int j,int64_t now,int mark,int hi,int units,int spread,int remaining,bool gap,bool inherited_latch,const hgbranch::Evidence& authority={}){
  if(mode==0)return NONE;
  auto&v=t.visits[c.group];bool fresh=!v.used;
  if(fresh){v.used=true;v.e.i=i;v.e.f=f;v.e.s=c.side;v.e.group=c.group;v.e.anchor=j;v.e.units=units;v.e.mark=mark;v.e.peak=hi;v.e.minmark=mark;v.e.ctx=c;}
  // Only episode-level extrema are needed after recording the landmark.
  for(auto&u:t.visits)if(u.used){u.e.peak=std::max(u.e.peak,mark);u.e.minmark=std::min(u.e.minmark,mark);u.e.giveback=std::max(u.e.giveback,u.e.peak-mark);}
  if(fresh)journal.landmark(3,v.e,j,now,-1,variant,mode,{double(spread),double(remaining),double(gap),double(inherited_latch),double(t.floor)});
  if(mode==1)return NONE;
  if(!hgbranch::grant(i,j,fresh,gap,remaining,authority,c.x.data()))return NONE;
  if(t.floor!=NONE&&mark<=t.floor){journal.landmark(5,v.e,j,now,-1,variant,mode,{double(mark),double(t.floor)});++stats[5];t.triggered=true;hgbranch::triggered(inherited_latch);return t.floor;}
  if(gap||inherited_latch||remaining<=0)return NONE;
  // Only intervene at the same landmark class on which historical labels were
  // collected. Do not repeatedly tighten on unrepresented within-cell revisits.
  if(!fresh){++stats[15];return NONE;}
  if(variant>=14&&t.first_commit<0){if(t.policy_route<0)t.policy_start=v.e;t.policy_route=0;if(!policy.choose(quotes,v.e,variant,now))return NONE;int r=transport_prior(t,c,f,j,now,mark,spread,units,authority);if(t.floor!=NONE){t.first_commit=j;t.policy_route=1;t.policy_start=v.e;}return r;}
  if(variant>=11&&variant<14){if(t.policy_route<0){t.policy_start=v.e;t.policy_route=policy.choose(quotes,t.policy_start,variant,now);}if(!t.policy_route)return NONE;}
  ++stats[4];int r=variant>=5?transport_prior(t,c,f,j,now,mark,spread,units,authority):transport(t,c,j,now,mark,spread,authority);if(t.floor!=NONE&&t.first_commit<0)t.first_commit=j;return r;
 }
};
} // namespace hgtrail
