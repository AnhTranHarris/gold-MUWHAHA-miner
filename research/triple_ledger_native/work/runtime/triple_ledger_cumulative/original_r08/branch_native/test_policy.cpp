
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <cassert>
#include <iostream>
struct Q{int64_t t;int32_t b,a;};
int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
#include "cooperative_trail.hpp"
using namespace hgtrail;
int main(){
 Q q[16];int vals[]={1000,1000,1050,990,970,930,900,950,960,999,999,999,999,999,999,999};
 for(int j=0;j<16;++j)q[j]={100000+1000*j,vals[j],vals[j]+2};
 assert(age_band(999)==0&&age_band(1000)==1&&age_band(20000)==5);
 assert(state_group(2,10,20000)==35&&state_group(0,-1,0)==0);
 Episode e{};e.i=7;e.f=1;e.anchor=2;e.end=6;e.request=5;e.request_time=q[5].t;e.s=0;e.net=cash(q,1,6,0);e.mark=cash(q,1,2,0);e.time=q[6].t;e.units=1;e.group=7;e.ctx.side=0;e.ctx.group=7;
 auto p=path_values(q,8,e);
 assert(p.valid[0]&&p.net[0]==70&&p.loss[0]==70&&p.worst[0]==70);
 // Delayed activation occurs at quote 3; it cannot fill at quote 3.
 auto expected=corridor(q,8,e,3,0);assert(expected.known&&expected.net==p.wait_net[0]);
 Q changed[16];std::copy(q,q+16,changed);changed[8].b=-999999;changed[9].a=999999;
 auto x=path_values(changed,8,e);assert(x.valid==p.valid&&x.net==p.net&&x.wait_net==p.wait_net);
 Episode trunc=e;trunc.research_trigger=1;auto ct=path_values(q,8,trunc);for(auto a:ct.valid)assert(!a);
 Episode priority=e;priority.request=3;priority.request_time=q[3].t;auto ip=path_values(q,8,priority);assert(ip.valid[0]&&ip.net[0]==0&&ip.wait_net[0]==0);
 // Corrective data matures independently of any actual admission or settlement.
 mode=4;variant=3;shadow=&e;shadow_n=1;Learner L;L.quotes=q;L.mature(7);
 assert(L.correct.cells[0][7].empty());L.mature(8);assert(L.correct.cells[0][7].size()==1);
 assert(L.actual.cells[0][7].empty()&&L.correct.cells[1][7].empty());
 L.mature(10);assert(L.correct.cells[0][7].size()==1);
 // Actual trajectory cut off by experimental trailing is retained as an actual
 // settlement, but cannot fabricate a post-close continuation label.
 L.waiting.push_back({trunc,{},6,false,e.time+1000});L.mature(8);
 assert(L.actual.cells[0][7].size()==1);for(auto a:L.actual.cells[0][7].front().path.valid)assert(!a);
 // Distinct BUY and SELL causal books, no learning from future mutation.
 Q r[16];for(int j=0;j<16;++j)r[j]={q[j].t,2000-vals[j],2002-vals[j]};
 Episode sell=e;sell.s=1;sell.ctx.side=1;sell.net=cash(r,1,6,1);sell.mark=cash(r,1,2,1);
 auto vs=path_values(r,8,sell);assert(vs.valid[0]&&vs.net[0]==70);
 Context c=e.ctx;Track tr;tr.floor=40;
 assert(L.observe(tr,c,7,1,9,q[9].t,30,100,1,2,1000,false,false)==40&&tr.triggered);
 // First landmark, no repeated selection inside same phase/age group.
 mode=2;Track tr2;Learner U;U.quotes=q;Context c2=e.ctx;
 auto old=stats[4];U.observe(tr2,c2,8,1,2,q[2].t,100,100,1,2,1000,false,false);
 U.observe(tr2,c2,8,1,3,q[3].t,110,110,1,2,1000,false,false);
 assert(stats[4]==old+1);
 mode=1;Track tr3;auto save=stats[4];assert(U.observe(tr3,c2,8,1,3,q[3].t,110,110,1,2,1000,false,false)==NONE&&tr3.floor==NONE&&stats[4]==save);
 // Paired error weighting must favor the accurate forecast, shrink at cold start,
 // and forget stale evidence. Test against correlated equal-error witnesses.
 PairMoment pm;assert(pm.weight()==.5);for(int k=0;k<128;++k)pm.add(0.,10.,k*1000,120000.);
 assert(pm.weight()>.5&&pm.weight()<1.);double prev=pm.weight();pm.decay(999999999,120000.);assert(pm.weight()==.5);
 PairMoment tied;for(int k=0;k<100;++k)tied.add(3.,3.,k,120000.);assert(tied.weight()==.5);
 Reliability rel;PathValues y{},a{},b{};y.valid[0]=1;a.valid[0]=b.valid[0]=1;b.net[0]=10.;for(int k=0;k<128;++k)rel.add(e,y,a,b,1000000+k*1000,0.);
 assert(rel.weight(e.s,e.group,0,0,1128000)>.5);assert(rel.weight(1-e.s,e.group,0,0,1128000)==.5);assert(rel.weight(e.s,e.group,1,0,1128000)==.5);
 std::cout<<"PASS paired covariance reliability, cold start, correlated forecasts, stale decay and side/action isolation\n";
 std::cout<<"PASS age-state partition, subsequent-quote outcomes, waiting alternative, future mutation, truncated path censorship, inherited priority, independent corrective maturity, side separation, monotone committed floor, no repeated within-cell activation, observation-only\n";
}
