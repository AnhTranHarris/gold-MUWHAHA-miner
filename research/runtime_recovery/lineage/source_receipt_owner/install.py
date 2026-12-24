"""Overlay only the authenticated isolated source build stage; no protected writes."""
from pathlib import Path
import sys,shutil
s=Path(sys.argv[1]).resolve();d=Path(__file__).resolve().parent
if not (s/'.build_native_retention.sh').is_file():raise ValueError('private generated stage required')
def patch(p,fn):
 p=s/p;t=p.read_text();v=fn(t)
 if p.is_symlink():p.unlink()
 p.write_text(v)
def rep(t,a,b):
 if t.count(a)!=1:raise ValueError((a,t.count(a)))
 return t.replace(a,b)
q=s/'parent/dual/active_source_rows.hpp'
if q.is_symlink():q.unlink()
shutil.copyfile(d/'active_rows.hpp',q)
def specialist(t):
 t=rep(t,'#include <algorithm>','#include <algorithm>\n#include "active_source_rows.hpp"')
 t=rep(t,'vector<Context> records; vector<double> trace;', '''vector<Context> records; vector<double> trace;ActiveSourceRows<Context> active;bool bounded=false;
 size_t slot(size_t k)const{return bounded?0:k;}
 const Context& context(size_t k)const{return bounded?active.at(k):records.at(k);}
 const Context* prior(size_t k)const{return bounded?active.get(k):k<records.size()?&records[k]:nullptr;}
 void grow(size_t n){if(!bounded){records.resize(n);trace.resize(n*12);}}
 size_t resident()const{return bounded?active.live.size():records.size();}
 size_t peak()const{return bounded?active.peak:records.size();}''')
 t=rep(t,'const int8_t*l){mode=m;advice=a;original_state=st;group=g;legacy=l;records.resize(n);trace.assign(12LL*n,0);}', 'const int8_t*l,bool compact=false){mode=m;advice=a;original_state=st;group=g;legacy=l;bounded=compact;if(!bounded)records.resize(n);trace.assign(12LL*(bounded?1:n),0);}')
 t=rep(t,'auto& c=records[k];c.valid=true;c.group=group[k];','auto& c=bounded?active.create(k,books):records[k];const size_t sk=slot(k);c.valid=true;c.group=group[sk];')
 t=rep(t,'advice+(7LL*k+st)*K,advice+(7LL*k+st+1)*K','advice+(7LL*sk+st)*K,advice+(7LL*sk+st+1)*K')
 t=rep(t,'if(a.fill>=ordinal||a.id<0||size_t(a.id/2)>=records.size())continue;auto&old=records[a.id/2];if(!old.valid)continue;', 'if(a.fill>=ordinal||a.id<0)continue;auto*p=prior(a.id/2);if(!p||!p->valid)continue;const auto&old=*p;')
 t=rep(t,'legacy[2*k+chosen]','legacy[2*sk+chosen]');t=rep(t,'trace.data()+12LL*k','trace.data()+12LL*sk')
 return t
patch('parent/dual/specialist.hpp',specialist)
def route(t):
 t=rep(t,'std::vector<Record> records;','std::vector<Record> records;ActiveSourceRows<Record> active;size_t limit=0;bool bounded=false;')
 t=rep(t,'void init(size_t n){if(active_||!n)throw std::logic_error("route connection init");records.resize(n);active_=true;}','void init(size_t n,bool compact=false){if(active_||!n)throw std::logic_error("route connection init");bounded=compact;limit=n;if(!bounded)records.resize(n);active_=true;}')
 t=rep(t,'void grow_forward(size_t n){if(!active_||n<records.size())throw std::logic_error("forward route growth");records.resize(n);}', 'void grow_forward(size_t n){if(!active_||n<limit)throw std::logic_error("forward route growth");limit=n;if(!bounded)records.resize(n);}\n size_t resident()const{return bounded?active.live.size():records.size();}\n size_t peak()const{return bounded?active.peak:records.size();}')
 t=rep(t,'const auto&r=records.at(k);','const auto&r=bounded?active.at(k):records.at(k);')
 t=rep(t,'size_t(k)>=records.size()','size_t(k)>=limit')
 t=rep(t,'auto& cur=records[k];','auto& cur=bounded?active.create(k,dual):records[k];')
 t=rep(t,'if(old>=records.size()||records[old].ordinal<0||records[old].ordinal>=d)continue;\n   const auto&prev=records[old];','const auto*pr=bounded?active.get(old):old<records.size()?&records[old]:nullptr;if(!pr||pr->ordinal<0||pr->ordinal>=d)continue;\n   const auto&prev=*pr;')
 return t
patch('parent/route_connection/route_connection.hpp',route)
def engine(t):
 # source only. Keep external historical source readers available in dense mode.
 for a,b in [('e.advice=specialist.records[k].a;','e.advice=specialist.context(k).a;'),('specialist.group[k]','specialist.group[specialist.slot(k)]'),('specialist.trace.data()+12LL*k','specialist.trace.data()+12LL*specialist.slot(k)'),('r.top43.assign(84LL*(r.N/2),0)','r.top43.assign(84LL*r.packet_count(),0)'),('if(r.sp43.advice)r.top43.resize(k*84);','if(r.sp43.advice&&!r.current_packet_only)r.top43.resize(k*84);'),('s.records.resize(k);s.trace.resize(k*12);','s.grow(k);'),('r.route_source=provider;r.routes.init(r.N/2);','r.route_source=provider;r.routes.init(r.N/2,r.current_packet_only);')]:t=rep(t,a,b)
 for name in ('sp43','loss_specialist','dual_on_loss','loss_on_dual'):
  t=t.replace(name+'.original_state[k]',name+'.original_state[packet_slot(k)]')
  # Source bank current slot (four independent Context objects, same immutable adviser inputs).
 import re
 t,n=re.subn(r'(r\.(?:sp43|loss_specialist|dual_on_loss|loss_on_dual)\.init\(r\.N/2,[^;]+?)\);',r'\1,r.current_packet_only);',t);assert n==5,n
 t=t.replace('loss_available[k]','loss_available[packet_slot(k)]').replace('loss_fit_end[k]','loss_fit_end[packet_slot(k)]')
 t=t.replace('top43.data()+84LL*k','top43.data()+84LL*packet_slot(k)')
 # Allocate topology once; reuse precisely the already computed peer topology.
 t=rep(t,'if(reciprocal.enabled()){\n     std::array<float,84> peer_top{};', 'std::array<float,84> peer_top{};\n   if(reciprocal.enabled()){')
 t=rep(t,'auto*top=top43.data()+84LL*packet_slot(k);hg43::feature(sense42.clocks.q,int(sense42.clocks.q.size())-1,top);','auto*top=top43.data()+84LL*packet_slot(k);if(reciprocal.enabled())std::copy(peer_top.begin(),peer_top.end(),top);else hg43::feature(sense42.clocks.q,int(sense42.clocks.q.size())-1,top);')
 t=rep(t,'else hg43::feature(sense42.clocks.q,int(sense42.clocks.q.size())-1,loss_top.data());','else if(reciprocal.enabled())std::copy(peer_top.begin(),peer_top.end(),loss_top.data());else hg43::feature(sense42.clocks.q,int(sense42.clocks.q.size())-1,loss_top.data());')
 for name in ('sp43_read','ml_specialist_read'):
  l=next(l for l in t.splitlines() if l.startswith('extern "C" int '+name+'('));t=rep(t,l,l.replace('if(n!=r.N/2','if(r.current_packet_only||n!=r.N/2',1))
 t+='''\nextern "C" int64_t hg_source_active_stat(void*p,int k){if(!p)return -1;auto&r=*static_cast<ReplayState*>(p);switch(k){case 0:return r.sp43.resident()+r.dual_on_loss.resident()+r.loss_specialist.resident()+r.loss_on_dual.resident();case 1:return r.sp43.peak()+r.dual_on_loss.peak()+r.loss_specialist.peak()+r.loss_on_dual.peak();case 2:return r.routes.resident();case 3:return r.routes.peak();case 4:return sizeof(hg43::Context);case 5:return sizeof(hgroute3::Record);case 6:return r.sp43.trace.capacity()+r.loss_specialist.trace.capacity()+r.dual_on_loss.trace.capacity()+r.loss_on_dual.trace.capacity();default:return -1;}}\n'''
 return t
patch('engine_aovl.cpp',engine)
