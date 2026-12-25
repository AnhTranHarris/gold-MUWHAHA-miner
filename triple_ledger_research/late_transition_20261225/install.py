"""Exact, source-owned cooperative late transitions (isolated generated stage)."""
from pathlib import Path
import sys, re
s=Path(sys.argv[1])
def get(name):return (s/name).read_text()
def put(name,x):
 p=s/name
 if p.is_symlink():p.unlink()
 p.write_text(x)
def rep(x,a,b,n=1):
 if x.count(a)!=n:raise RuntimeError((a[:160],x.count(a),n))
 return x.replace(a,b)
# Eliminate mirrored directional-change state: preserve both original output orders.
name='v12_received.hpp';x=get(name)
x=rep(x,'void write(float*&o,double p,int64_t t,int h){*o++=dir;*o++=tanh((p-anchor)/h);*o++=tanh((p-ex)/h);','void write(float*&o,double p,int64_t t,int h,bool invert=false){*o++=invert?-dir:dir;*o++=tanh((p-(invert?-anchor:anchor))/h);*o++=tanh((p-(invert?-ex:ex))/h);')
x=rep(x,'DC dc[2][2][4],float*out','DC dc[2][4],float*out')
x=rep(x,'dc[s][k][j].write(out,k?c:p,q[i].t,hs[j]);','dc[s?1-k:k][j].write(out,k?c:p,q[i].t,hs[j],s!=0);')
x=rep(x,'DC dc[2][2][4]{};','DC dc[2][4]{};')
x=rep(x,'for(auto &ss:dc)for(auto &cc:ss)for(auto &d:cc)d=DC{};','for(auto &cc:dc)for(auto &d:cc)d=DC{};',2)
x=rep(x,'for(int s=0;s<2;s++)for(int c=0;c<2;c++){int k=s?1-c:c;double p=(k?q[i].a:q[i].b)*(s?-1:1);auto range=market[k].signed_range(s);for(int h=0;h<4;h++)dc[s][c][h].add(p,q[i].t,hs[h],range);}', 'for(int k=0;k<2;k++){double p=k?q[i].a:q[i].b;auto range=market[k].signed_range(false);for(int h=0;h<4;h++)dc[k][h].add(p,q[i].t,hs[h],range);}')
# Current fill is delivered once, not copied as a 631-feature diagnostic record.
x=rep(x,'int received=-1,active_month=-1;','int received=-1,active_month=-1;const Record* filled=nullptr;')
x=rep(x,'clock.observe(q,j);received=j;','clock.observe(q,j);received=j;filled=nullptr;')
x=rep(x,'if(pending.count(j-1)){auto&r=records.at(j-1);','if(!records.empty()&&records.rbegin()->first==j-1&&pending.count(j-1)){auto&r=records.rbegin()->second;')
x=rep(x,'labels.add(r.t+32000,r.decision);','labels.add(r.t+32000,r.decision);filled=&r;')
a='if(records.empty()||records.rbegin()->first<d)return false;auto it=records.rbegin()->first==d?std::prev(records.end()):records.find(d);if(it==records.end()||it->second.fill!=j)return false;out[0]=it->second.final[8];out[1]=it->second.final[19];'
x=rep(x,a,'if(!filled||filled->decision!=d||filled->fill!=j)return false;out[0]=filled->final[8];out[1]=filled->final[19];')
put(name,x)
# Common received-clock state for V13 and V14; both observers are bound before
# reception. Their unrelated finite moments and independent triggers stay local.
put('late_transition.hpp','''#pragma once
#include "rolling_market.hpp"
#include "source_quote_view.hpp"
namespace tl_late_transition {
struct Market {
 SourceQuoteView q;int month=-1,oldest=0;double b=0,a=0,sp=0,db=0,da=0,volume=0,spr=0;bool gap=false;tl_continuity::EMA<1> spread;
 void receive(const Q* all,int j) {
  const Q& v=all[j];int m=aovl_source_month(v.t);
  if(m!=month){month=m;oldest=0;q.clear();spread.seed(v.t,{double(v.a-v.b)});}
  q.receive(all,j);const int i=int(q.size())-1;
  oldest=std::max(oldest,std::max(0,i-512));while(oldest<i&&q[oldest].t<v.t-tl_continuity::horizon)++oldest;
  b=v.b;a=v.a;sp=a-b;db=i>oldest?b-q[i-1].b:0;da=i>oldest?a-q[i-1].a:0;volume=.5*(std::abs(db)+std::abs(da));gap=i&&v.t-q[i-1].t>2000;
  spread.add(v.t,.02,{sp});spr=spread.get(0,sp);
 }
};
}
''')
for k in (13,14):
 name=f'v{k}_received.hpp';x=get(name)
 x=rep(x,'#include "rolling_market.hpp"','#include "late_transition.hpp"')
 x=rep(x,'SourceQuoteView q;','')
 x=rep(x,'tl_continuity::EMA<1> spread;','') if k==13 else rep(x,'tl_continuity::EMA<1>spread;','')
 x=rep(x,'spread.seed(t,{double(sp)});','')
 x=rep(x,'q.clear();','')
 if k==13:
  x=rep(x,'int oldest=0;','');x=rep(x,'oldest=0;','')
  a='''int observe(const Q* all,int j,bool parent,float*x){const Q& v=all[j];int m=aovl_source_month(v.t);if(m!=month)reset(m,v.a-v.b,v.t);q.receive(all,j);int i=q.size()-1;
oldest=max(oldest,max(0,i-512));while(oldest<i&&q[oldest].t<v.t-tl_continuity::horizon)++oldest;
double b=q[i].b,A=q[i].a,sp=A-b,db=i>oldest?b-q[i-1].b:0,da=i>oldest?A-q[i-1].a:0;bool gap=i&&q[i].t-q[i-1].t>2000;'''
  b='''int observe(const tl_late_transition::Market&src,bool parent,float*x){const auto&q=src.q;const Q&v=q.back();if(src.month!=month)reset(src.month,v.a-v.b,v.t);int i=q.size()-1,oldest=src.oldest;double b=src.b,A=src.a,sp=src.sp,db=src.db,da=src.da;bool gap=src.gap;'''
  x=rep(x,a,b)
  x=rep(x,'.5*(abs(db)+abs(da))','src.volume')
  x=rep(x,'spread.add(v.t,.02,{sp});spr=spread.get(0,sp);','spr=src.spr;')
  x=rep(x,'if(r.pop!=2){int64_t z[5];double x[631];int32_t o[28],y[15];if(!parent.read(r.d,j,z,x,o,y)||z[1]!=j)throw logic_error("V13 parent frontier");r.p={o[8],o[19]};','if(r.pop!=2){if(!parent.v16_new_offer(r.d,j,r.p.data()))throw logic_error("V13 parent frontier");')
  x=rep(x,'clock.observe(q,j,pop!=2,g.data())','clock.observe(src,pop!=2,g.data())')
 else:
  x=rep(x,',month=-1,oldest=0',',month=-1');x=rep(x,'oldest=0;','')
  a='''int observe(const Q* all,int j,bool inherited,float*x){const Q& in=all[j];int m=aovl_source_month(in.t);if(m!=month)reset(m,in.a-in.b,in.t);q.receive(all,j);int i=int(q.size())-1;
auto &z=q[i];oldest=max(oldest,max(0,i-512));while(oldest<i&&q[oldest].t<z.t-tl_continuity::horizon)++oldest;double sp=z.a-z.b,db=i>oldest?z.b-q[i-1].b:0,da=i>oldest?z.a-q[i-1].a:0;bool gap=i==0||z.t-q[i-1].t>2000;'''
  b='''int observe(const tl_late_transition::Market&src,bool inherited,float*x){const auto&q=src.q;const Q&z=q.back();if(src.month!=month)reset(src.month,z.a-z.b,z.t);int i=int(q.size())-1,oldest=src.oldest;double sp=src.sp,db=src.db,da=src.da;bool gap=i==0||src.gap;'''
  x=rep(x,a,b)
  x=rep(x,'.5*(abs(db)+abs(da))','src.volume')
  x=rep(x,'spread.add(z.t,.02,{sp});spr=spread.get(0,sp);','spr=src.spr;')
  x=rep(x,'clock.observe(q,j,inherited,g.data())','clock.observe(src,inherited,g.data())')
  x=rep(x,'for(int s=0;s<2;s++){int zm=0;for(int k=0;k<3;k++){double h=max(4.,(1.+spr+5*v[1])*(.55+1.05*k));int r=l[s][k].update(pp[s],cc[s],h,z.t,gap);','double h[3];for(int k=0;k<3;k++)h[k]=max(4.,(1.+spr+5*v[1])*(.55+1.05*k));for(int s=0;s<2;s++){int zm=0;for(int k=0;k<3;k++){int r=l[s][k].update(pp[s],cc[s],h[k],z.t,gap);')
 x=rep(x,'hgaovl12::Evidence&evidence){if(!stat)return;','hgaovl12::Evidence&evidence,const tl_late_transition::Market&src){if(!stat)return;')
 x=rep(x,'int m=aovl_source_month(q[j].t);','int m=src.month;')
 put(name,x)
# Map walks removed from all immediate adjacent-quote handoffs. Direct
# pointers exist only for current and previous event, renewed every receive;
# retirement is chronological and cannot invalidate the current pending fill.
for k in (13,14,15):
 name=f'v{k}_received.hpp';x=get(name)
 x=rep(x,'TLRetainedOrdinals inputs,own;','TLRetainedOrdinals inputs,own;const Record* issued=nullptr;Record* filled=nullptr;')
 x=rep(x,'received=j;retention_frontier=', 'received=j;issued=nullptr;filled=nullptr;retention_frontier=')
 x=rep(x,'auto it=rows.find(j-1);if(it!=rows.end()&&pending.count(j-1))','auto it=rows.empty()?rows.end():std::prev(rows.end());if(it!=rows.end()&&it->first==j-1&&pending.count(j-1))')
 x=rep(x,'if(r.f<0){r.f=j;','if(r.f<0){filled=&r;r.f=j;')
 x=rep(x,'rows.emplace(j,std::move(r));','issued=&rows.emplace(j,std::move(r)).first->second;')
 a='if(rows.empty()||rows.rbegin()->first<d)return false;auto i=rows.rbegin()->first==d?std::prev(rows.end()):rows.find(d);if(i==rows.end()||i->second.f!=j||!out)return false;auto&r=i->second;'
 x=rep(x,a,'if(!filled||filled->d!=d||filled->f!=j||!out)return false;auto&r=*filled;')
 if k in (13,14):
  x=rep(x,'auto i=rows.find(d);if(i==rows.end()||i->second.f!=j||!p)return false;auto&r=i->second;','if(!filled||filled->d!=d||filled->f!=j||!p)return false;auto&r=*filled;')
 if k==13:
  x=rep(x,'auto i=rows.find(d);if(i==rows.end())throw logic_error("V15 missing V13 mask");return i->second.mask;','if(!issued||issued->d!=d)throw logic_error("V15 missing V13 mask");return issued->mask;')
  x=rep(x,'auto i=rows.find(d);return i==rows.end()?-1:i->second.pop;','return issued&&issued->d==d?issued->pop:-1;')
 if k==14:
  x=rep(x,'auto i=rows.find(d);if(i==rows.end()||!x)return false;auto&r=i->second;','const Record*rptr=issued&&issued->d==d?issued:filled&&filled->d==d?filled:nullptr;if(!rptr||!x)return false;auto&r=*rptr;')
 put(name,x)
name='aovl_native.hpp';x=get(name)
x=rep(x,'hgaovl13::Connection v13;','tl_late_transition::Market v1314_market;hgaovl13::Connection v13;')
x=rep(x,'{auto timing=profiling.time(10);v13.observe(q,j,nat?0:reason?1:2,v12,evidence);}{auto timing=profiling.time(11);v14.observe(q,j,v13,evidence);}', '{auto timing=profiling.time(10);if(v13.enabled())v1314_market.receive(q,j);v13.observe(q,j,nat?0:reason?1:2,v12,evidence,v1314_market);}{auto timing=profiling.time(11);v14.observe(q,j,v13,evidence,v1314_market);}')
put(name,x)
# Chronological retention: recipient ordinals cannot become stale unless a row
# actually retired. Do not run tree membership queries for an unchanged book.
for k in (17,18):
 name=f'v{k}_received.hpp';x=get(name)
 x=rep(x,'void retire(const Q*q,int64_t stable){while(!rows.empty())','void retire(const Q*q,int64_t stable){bool changed=false;while(!rows.empty())')
 x=rep(x,'rows.erase(it);}while(!inputs.empty()','rows.erase(it);changed=true;}if(!changed)return;while(!inputs.empty()')
 put(name,x)
# Generic admission owner. The row-major pass preserves every policy's original
# tie-break, independent cooldown and priority, but origin membership is read once.
put('late_admission.hpp','''#pragma once
#include <array>
#include <map>
#include <limits>
#include <algorithm>
#include <cstdint>
namespace tl_late_transition {
template<size_t N>struct Admission {
 static_assert(N<=64);std::array<std::array<int64_t,3>,N>slots{};std::map<int,uint64_t> selected;int64_t next_prune=0;
 void reset(){for(auto&s:slots)s.fill(-1);selected.clear();}
 template<class Rows>void admit(Rows&rows,size_t first,int64_t decision,int64_t fill){
  if(first==rows.size())return;
  std::array<int,N> best,slot;best.fill(-1);std::array<float,N>val;val.fill(-std::numeric_limits<float>::infinity());uint64_t free=0;
  for(size_t v=0;v<N;v++){auto&s=slots[v];auto it=std::min_element(s.begin(),s.end());if(*it<decision){free|=uint64_t(1)<<v;slot[v]=int(it-s.begin());}}
  if(free)for(size_t i=first;i<rows.size();i++){auto&r=rows[i];if(!r.eligible)continue;auto it=selected.find(r.origin);auto active=free&~(it==selected.end()?uint64_t(0):it->second);
   while(active){int v=__builtin_ctzll(active);active&=active-1;if(r.offer[v]>=0&&r.priority[v]>val[v]){best[v]=int(i);val[v]=r.priority[v];}}
  }
  for(size_t v=0;v<N;v++)if(best[v]>=0){auto&r=rows[best[v]];r.admit[v]=r.offer[v];selected[r.origin]|=uint64_t(1)<<v;slots[v][slot[v]]=fill+30000;}
 }
 void prune(const Q*q,int64_t stable){if(stable>=next_prune){next_prune=stable+1000;while(!selected.empty()&&stable-q[selected.begin()->first].t>120000)selected.erase(selected.begin());}}
 size_t identities()const{size_t ids=0;for(const auto&e:selected)ids+=__builtin_popcountll(e.second);return ids;}
};
}
''')
for k in (19,20,21):
 name=f'v{k}_received.hpp';x=get(name)
 x=rep(x,'#include "source_records.hpp"','#include "source_records.hpp"\n#include "late_admission.hpp"')
 if k==20:
  a='int64_t next_selected_prune=0;array<array<int64_t,3>,POLICIES>slots{};// One chronological origin identity; 40 independent admission authorities.\n static_assert(POLICIES<=64);map<int,uint64_t>selected;'
  x=rep(x,a,'tl_late_transition::Admission<POLICIES> admission;')
  a=x.index(' if(first<rows.size()){\n  array<int,POLICIES>best,slot;')
  b=x.index('\n auto v=q[j];',a)
  x=x[:a]+' admission.admit(rows,first,j>0?q[j-1].t:q[j].t,q[j].t);'+x[b:]
  x=rep(x,'for(auto&s:slots)s.fill(-1);selected.clear();','admission.reset();')
  x=rep(x,'if(stable>=next_selected_prune){next_selected_prune=stable+1000;while(!selected.empty()&&stable-q[selected.begin()->first].t>120000)selected.erase(selected.begin());}','admission.prune(q,stable);')
  x=rep(x,'size_t ids=0;for(const auto&entry:selected)ids+=__builtin_popcountll(entry.second);','size_t ids=admission.identities();')
 else:
  common='array<array<int64_t,3>,POLICIES>slots{};array<set<int>,POLICIES>selected;'
  x=rep(x,common,'tl_late_transition::Admission<POLICIES> admission;')
  x=rep(x,'int64_t next_selected_prune=0;','')
  x=rep(x,'for(auto&s:slots)s.fill(-1);for(auto&s:selected)s.clear();','admission.reset();')
  a=x.index('if(first<rows.size())for(int v=0;v<POLICIES;v++)')
  b=x.index('*it=q[j].t+30000;}',a)+len('*it=q[j].t+30000;}')
  x=x[:a]+('admission.admit(rows,first,q[d].t,q[j].t);' if k==19 else 'admission.admit(rows,first,j>0?q[j-1].t:q[j].t,q[j].t);')+x[b:]
  x=rep(x,'if(stable>=next_selected_prune){next_selected_prune=stable+1000;for(auto&s:selected)while(!s.empty()&&stable-q[*s.begin()].t>120000)s.erase(s.begin());}','admission.prune(q,stable);')
  x=rep(x,'size_t ids=0;for(const auto&s:selected)ids+=s.size();','size_t ids=admission.identities();')
 put(name,x)
print('Exact V12 mirrored paths, V13/V14 source market clock, direct current offers, V17/V18 retirement, V19–V21 shared admission implementation installed')
