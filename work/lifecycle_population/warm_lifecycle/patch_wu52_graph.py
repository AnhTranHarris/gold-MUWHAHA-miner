"""One common native clock scheduler for the complete source maturity chain.
No forecast callback or teacher math is replaced; preserve intra-frontier
teacher/branch ordering and original recovery authority.
"""
from pathlib import Path
import sys,re
root=Path(sys.argv[1]); W=Path(__file__).resolve().parent
(root/'wu52_deadline_calendar.hpp').write_text((W/'wu52_deadline_calendar.hpp').read_text())
def write(path,fn):
 p=root/path;s=p.read_text();n=fn(s);assert n!=s,path
 # Overlay can be a symlink; do not mutate the inherited source.
 if p.is_symlink():p.unlink()
 p.write_text(n)
def one(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
def calendar(s,n):
 s='#include "wu52_deadline_calendar.hpp"\n'+s
 s=re.sub(r'(class Connection\s*\{)',rf'\1\n tlcalendar::Calendar<{n}> cal52;',s,count=1)
 s=one(s,'void wu29_restore(WU29State&&s){','void wu29_restore(WU29State&&s){cal52.invalidate();')
 s=one(s,'void wu30_apply(Connection&&s){','void wu30_apply(Connection&&s){cal52.invalidate();')
 return s
def v12(s):
 s=calendar(s,12)
 s=one(s,'int month=aovl_source_month(q[j].t);\n  for(auto it=pending.begin();it!=pending.end();){auto &r=records.at(*it);if(aovl_source_month(r.dt)!=month){it=pending.erase(it);continue;}',
 '''int month=aovl_source_month(q[j].t);
  if(cal52.month!=month){for(auto it=pending.begin();it!=pending.end();){if(aovl_source_month(records.at(*it).dt)!=month)it=pending.erase(it);else ++it;}cal52.invalidate();cal52.month=month;}
  auto deadline=[&](int id){auto&r=records.at(id);return r.fill<0?r.dt:r.t+32000;};
  auto& due=cal52.collect(pending,deadline,q[j].t);
  for(int id:due){auto&r=records.at(id);''')
 s=one(s,'it=pending.erase(it);}else ++it;\n  }','pending.erase(id);}else cal52.add(id,deadline(id));\n  }')
 s=one(s,'pending.insert(d);}','pending.insert(d);cal52.add(d,q[d].t);}')
 return s
def v13(s):
 s=calendar(s,13)
 s=one(s,'pending.clear();month=m;','pending.clear();cal52.invalidate();month=m;')
 s=one(s,'for(auto it=pending.begin();it!=pending.end();){auto&r=rows.at(*it);if(r.f>=0','''auto deadline=[&](int id)->int64_t{auto&r=rows.at(id);return r.f<0?tlcalendar::never:r.teacher<0?r.t+32000:r.pop!=2?q[j].t:std::max(r.t+35000,r.dt+36000)+1;};
  auto& due=cal52.collect(pending,deadline,q[j].t);
  for(int id:due){auto&r=rows.at(id);if(r.f>=0''')
 s=one(s,'own.push_back(r.d);it=pending.erase(it);}else ++it;}','own.push_back(r.d);pending.erase(id);}else cal52.add(id,deadline(id));}')
 # Next-quote fill remains original and precedes all later stage decisions.
 s=one(s,'throw logic_error("V13 policy");}}','throw logic_error("V13 policy");cal52.add(r.d,deadline(r.d));}}')
 return s
def twophase(s,n):
 s=calendar(s,n)
 s=one(s,'pending.clear();','pending.clear();cal52.invalidate();')
 # V14/15 teacher slippage criteria preserved; V16/17 already filled at insertion.
 field='shadow' if n==14 else 'counter'
 teacher='std::max(r.t+32000,r.dt+35001)' if n==15 else 'r.t+32000'
 counter='r.t+64001' if n==14 else 'r.dt+125001'
 unfilled='r.f<0?tlcalendar::never:' if n in (14,15) else ''
 due=f'''auto deadline=[&](int id)->int64_t{{auto&r=rows.at(id);return {unfilled}r.teacher<0?{teacher}:{counter};}};
  auto& due=cal52.collect(pending,deadline,q[j].t,2);
  for(int d:due)'''
 s=one(s,'for(int d:pending){auto&r=rows.at(d);',due+'{auto&r=rows.at(d);')
 s=one(s,'for(auto it=pending.begin();it!=pending.end();){auto&r=rows.at(*it);','for(int id:due){auto&r=rows.at(id);')
 s=one(s,'own.push_back(r.d);it=pending.erase(it);}else ++it;}','own.push_back(r.d);pending.erase(id);}else cal52.add(id,deadline(id));}')
 if n in (14,15):s=one(s,f'throw logic_error("V{n} policy");}}}}',f'throw logic_error("V{n} policy");cal52.add(r.d,deadline(r.d));}}}}')
 else:
  # V17 inserts before collecting; lazily rebuilt on first use, including the already inserted pending identity.
  s=one(s,'pending.insert(j-1);','pending.insert(j-1);cal52.add(j-1,q[j].t+32000);')
 return s
def v18(s):
 s=calendar(s,18)
 s=one(s,'pending.clear();','pending.clear();cal52.invalidate();')
 s=one(s,'pending.insert(j-1);','pending.insert(j-1);cal52.add(j-1,q[j].t+32000);')
 s=one(s,'qmonth.append();for(auto it=pending.begin();it!=pending.end();){auto&r=rows.at(*it);','''qmonth.append();auto deadline=[&](int id){return q[rows.at(id).f].t+32000;};auto& due=cal52.collect(pending,deadline,q[j].t);
 for(int id:due){auto&r=rows.at(id);''')
 s=one(s,'own.push_back(r.d);it=pending.erase(it);}else ++it;}}','own.push_back(r.d);pending.erase(id);}else cal52.add(id,deadline(id));}}')
 return s
def v19(s):
 # Stage rows are appended in strictly chronological fill ordinal order; pending
 # stores those row indices, so first not-yet-due row bounds all later rows.
 s='#include "wu52_deadline_calendar.hpp"\n'+s
 s=one(s,'void settle(const Q*q,int j){for(auto it=pending.begin();it!=pending.end();){auto&r=rows[*it];if(q[j].t<q[r.f].t+32000){++it;continue;}',
 '''void settle(const Q*q,int j){auto& counts=tlcalendar::stats[19];counts.original_visits+=pending.size();++counts.frontiers;
 for(auto it=pending.begin();it!=pending.end();){auto&r=rows[*it];++counts.due_visits;if(q[j].t<q[r.f].t+32000){break;}''')
 return s
def v11(s):
 # Only source event maturity is scheduled, not the quote clocks or probe calculations.
 s=one(s,'std::set<size_t>v11_event_pending','std::set<size_t>v11_event_pending') if False else s
 # Insert next to existing event pending member (type/spacing pinned by regex).
 pattern=r'((?:std::)?set<[^>]+>\s*v11_event_pending[^;]*;)'
 matches=re.findall(pattern,s);assert len(matches)==1,matches
 s=s.replace(matches[0],matches[0]+'\n tlcalendar::Calendar<11> cal52event;')
 s=one(s,'void wu29_restore(WU29State&&s){','void wu29_restore(WU29State&&s){cal52event.invalidate();')
 s=one(s,'void wu30_apply(Connection&&s,const Q*q,int next){','void wu30_apply(Connection&&s,const Q*q,int next){cal52event.invalidate();')
 a='for(auto it=v11_event_pending.begin();it!=v11_event_pending.end();){auto&e=v11_events[*it];if(aovl_source_month(q[e.decision].t)!=aovl_source_month(q[j].t)){it=v11_event_pending.erase(it);continue;}'
 b='''int cm52=aovl_source_month(q[j].t);if(cal52event.month!=cm52){for(auto it=v11_event_pending.begin();it!=v11_event_pending.end();){if(aovl_source_month(q[v11_events[*it].decision].t)!=cm52)it=v11_event_pending.erase(it);else ++it;}cal52event.invalidate();cal52event.month=cm52;}
  auto deadline52=[&](int id)->int64_t{auto&e=v11_events[id];return e.fill<0?q[e.decision].t:e.ready<0?q[e.fill].t+30001:q[e.fill].t+32000;};
  auto& due52=cal52event.collect(v11_event_pending,deadline52,q[j].t);
  for(int id:due52){auto&e=v11_events[id];'''
 s=one(s,a,b)
 s=one(s,'v11_event_publish_ready.insert(*it);it=v11_event_pending.erase(it);}else ++it;}','v11_event_publish_ready.insert(id);v11_event_pending.erase(id);}else cal52event.add(id,deadline52(id));}')
 s=one(s,'v11_event_pending.insert(v11_events.size());v11_events.push_back(e);','v11_event_pending.insert(v11_events.size());cal52event.add(int(v11_events.size()),q[j].t);v11_events.push_back(e);')
 return s
# Every forecast and learning callback retained, all native stages still run each quote.
write('aovl_native.hpp',v11)
write('v12_received.hpp',v12)
write('v13_received.hpp',v13)
for n in (14,15,16,17):write(f'v{n}_received.hpp',lambda s,n=n:twophase(s,n))
write('v18_received.hpp',v18)
write('v19_received.hpp',v19)
print('Shared due-event scheduler connected across V11–V19; unchanged V20/V21 maturity cursor consumers.')
