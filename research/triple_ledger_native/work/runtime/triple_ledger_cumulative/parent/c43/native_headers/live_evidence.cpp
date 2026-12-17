// Incremental transport prototype: no market predictions, order routing or future arrays.
// Each group consumes a state-aligned actual/reference outcome plus independent alternatives.
// Single owner thread. All times/ordinals assigned by the caller at OBSERVATION, not server timestamp.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <map>
#include <limits>
#include <new>
#include <queue>
#include <tuple>
#include <vector>
namespace hg_evidence {
constexpr int A=3, H=2, C=2, W=4; // BUY/SELL/ABSTAIN; 30/180s; base BUY/SELL; memories
constexpr double tau[W]={45000.,180000.,1800000.,21600000.};
// Status: 1 settled; 2 infeasible; 3 censored direct; 4 abstained.
// Source: 1 broker-confirmed actual; 2 replay actual (research only); 3 virtual corrective.
struct Outcome {int status=0,source=0,direct_known=0,portfolio_known=0;int64_t direct=0,portfolio=0,quote=-1,event=-1,ms=-1;};
struct Group {uint64_t id=0,token=0;int side=0,h=0;int64_t start_quote=-1,start_event=-1,start_ms=-1;std::array<Outcome,A> out{};};
struct Moment {double mass=0,sum=0,sq=0;int64_t ms=-1;uint64_t n=0;void add(int64_t t,double x,double k){double a=ms<0?0:std::exp(-double(t-ms)/k);mass=a*mass+1;sum=a*sum+x;sq=a*sq+x*x;ms=t;++n;}};
struct Bridge {size_t capacity;bool research;uint64_t last_id=0;int64_t event=-1,quote=-1,ms=-1;std::map<uint64_t,Group> active;std::priority_queue<std::pair<int64_t,uint64_t>,std::vector<std::pair<int64_t,uint64_t>>,std::greater<std::pair<int64_t,uint64_t>>> ready;std::array<std::array<std::array<std::array<std::array<Moment,W>,2>,2>,C>,H> m{}; // h, base side, opposite/abstain, direct/portfolio, memory
 uint64_t published=0,censored=0;Bridge(size_t cap,bool r):capacity(cap),research(r){}
 bool clock(int64_t e,int64_t q,int64_t t){if(e<=event||q<quote||t<ms||q<0||t<0||t>INT64_MAX-180000)return false;event=e;quote=q;ms=t;return true;}
};
}
namespace hg_evidence {
extern "C" void* hg_new(int cap,int research){if(cap<=0||cap>100000||!(research==0||research==1))return nullptr;return new(std::nothrow) Bridge(cap,research);}
extern "C" void hg_free(void*p){delete static_cast<Bridge*>(p);}
extern "C" int hg_clock(void*p,int64_t event,int64_t quote,int64_t ms){return p&&static_cast<Bridge*>(p)->clock(event,quote,ms)?1:0;}
// ID is a monotone runtime group ID, not an order/deal ticket. Token identifies a verified common state.
// Buffer full means explicitly no new shadow sample; never blocks the original execution path.
extern "C" int hg_begin(void*p,uint64_t id,uint64_t token,int side,int horizon){if(!p)return -1;auto&b=*static_cast<Bridge*>(p);if(!token||!id||id<=b.last_id||side<0||side>1||horizon<0||horizon>=H||b.quote<0)return -1;if(b.active.size()>=b.capacity)return -2;Group g;g.id=id;g.token=token;g.side=side;g.h=horizon;g.start_quote=b.quote;g.start_event=b.event;g.start_ms=b.ms;b.active.emplace(id,g);b.last_id=id;return 1;}
extern "C" int hg_record(void*p,uint64_t id,uint64_t token,int action,int status,int source,int dk,int pk,int64_t d,int64_t v){if(!p)return -1;auto&b=*static_cast<Bridge*>(p);auto it=b.active.find(id);if(it==b.active.end())return -2;auto&g=it->second;if(d>1000000000000LL||d< -1000000000000LL||v>1000000000000LL||v< -1000000000000LL||token!=g.token||action<0||action>=A||status<1||status>4||dk<0||dk>1||pk<0||pk>1)return -1;if(b.event<=g.start_event||b.quote<g.start_quote||b.ms<g.start_ms+(g.h?180000:30000))return -1;
 if(action==g.side){if(source!=1&&!(b.research&&source==2))return -1;}else if(source!=3)return -1;
 if((action==2&&status!=4&&status!=3)||(action!=2&&status==4)||(dk&&status!=1&&status!=4)||(status==1&&!dk)||(status==4&&!dk)||(action==2&&dk&&d!=0)||(!dk&&d!=0)||(!pk&&v!=0))return -1;
 auto&o=g.out[action];if(o.status){return o.status==status&&o.source==source&&o.direct_known==dk&&o.portfolio_known==pk&&o.direct==d&&o.portfolio==v?2:-3;}
 o={status,source,dk,pk,d,v,b.quote,b.event,b.ms};if(std::all_of(g.out.begin(),g.out.end(),[](const Outcome&x){return x.status!=0;})){int64_t last=-1;for(auto&x:g.out)last=std::max(last,x.quote);b.ready.push({last,g.id});}return 1;}
// Only publish after a strictly later quote than every outcome AND after its observation event.
// Output 12 signed integers/group. No trading signal emitted; no independent-copy double counting.
extern "C" int hg_publish(void*p,int64_t*out,int room){if(!p||!out||room<=0)return -1;auto&b=*static_cast<Bridge*>(p);int n=0;while(!b.ready.empty()&&b.ready.top().first<b.quote&&n<room){auto id=b.ready.top().second;b.ready.pop();auto it=b.active.find(id);if(it==b.active.end())return -2;auto&g=it->second;for(auto&o:g.out)if(!o.status||o.quote>=b.quote||o.event>=b.event)return -2;auto&a=g.out[g.side];auto&opp=g.out[1-g.side];auto&skip=g.out[2];int flags=0;int64_t delta[4]{};auto diff=[&](int i,const Outcome&x,bool direct){bool eligible=direct?(a.direct_known&&x.direct_known):(a.portfolio_known&&x.portfolio_known&&a.status!=2&&x.status!=2);if(!eligible)return;flags|=1<<i;delta[i]=direct?x.direct-a.direct:x.portfolio-a.portfolio;for(int k=0;k<W;++k)b.m[g.h][g.side][i/2][i%2][k].add(b.ms,delta[i],tau[k]);};diff(0,opp,true);diff(1,opp,false);diff(2,skip,true);diff(3,skip,false);
 auto*r=out+12LL*n;r[0]=g.id;r[1]=g.side;r[2]=g.h;r[3]=flags;r[4]=delta[0];r[5]=delta[1];r[6]=delta[2];r[7]=delta[3];r[8]=b.quote;r[9]=a.status;r[10]=opp.status;r[11]=skip.status;++b.published;if(flags!=15)++b.censored;++n;b.active.erase(it);}
 return n;}
extern "C" int hg_stats(void*p,int h,int side,int alt,int target,int horizon,double*out){if(!p||!out||h<0||h>=H||side<0||side>=C||alt<0||alt>=2||target<0||target>=2||horizon<0||horizon>=W)return 0;auto&b=*static_cast<Bridge*>(p);auto&m=b.m[h][side][alt][target][horizon];double decay=m.ms<0?0:std::exp(-double(b.ms-m.ms)/tau[horizon]);out[0]=m.n;out[1]=decay*m.mass;out[2]=m.mass?m.sum/m.mass:0.;out[3]=m.mass?std::max(0.,m.sq/m.mass-out[2]*out[2]):0.;return 1;}
extern "C" int64_t hg_pending(void*p){return p?static_cast<Bridge*>(p)->active.size():-1;}

} // namespace hg_evidence
