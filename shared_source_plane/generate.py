"""Generate the replacement source data plane from the protected original headers.
No specialist weights, features, policies, or callback signatures are changed."""
import sys,re
from pathlib import Path
root=Path(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
files=['v12_received.hpp','v13_received.hpp','v14_received.hpp','v15_received.hpp','v16_received.hpp','v16_scanner_received.hpp','v17_received.hpp','v17_regime_received.hpp','v18_received.hpp','v19_received.hpp','v20_received.hpp','v21_received.hpp']
def rep(s,a,b,count=1):
    assert s.count(a)==count, (name,a,s.count(a),count)
    return s.replace(a,b)
for name in files:
    s=(root/name).read_text()
    # View replaces both persistent duplicate stores and temporary path copies.
    s=s.replace('const vector<Q>&','const SourceQuoteView&')
    s=re.sub(r'vector<Q>\s*(qmonth|monthq|q)\s*;',r'SourceQuoteView \1;',s)
    s=s.replace('vector<Q>q(all,all+n);','SourceQuoteView q(all,n);')
    s=s.replace('vector<Q>v(q+r.f-1,q+j+1);','SourceQuoteView v(q+r.f-1,j-r.f+2);')
    s=s.replace('vector<Q>v(q+f-1,q+j+1);','SourceQuoteView v(q+f-1,j-f+2);')
    s=s.replace('qmonth.push_back(q[j]);','qmonth.receive(q,j);').replace('qmonth.push_back(v);','qmonth.receive(q,j);').replace('monthq.push_back(q[j]);','monthq.receive(q,j);')
    if name=='v12_received.hpp':
        s=rep(s,'#pragma once','#pragma once\n#include "source_quote_view.hpp"')
        s=rep(s,'q.push_back(all[j]);','q.receive(all,j);')
        s=rep(s,'set<int> pending;int received=-1;','set<int> pending;SourceAgenda labels;int received=-1,active_month=-1;')
        a=s.index('  for(auto it=pending.begin();',s.index('void observe(const Q*q,int j)'))
        b=s.index('\n }\n void decision',a)
        # Old ascending pending order: mature all older rows, then fill newest.
        s=s[:a]+'''  if(active_month!=month){pending.clear();labels.clear();active_month=month;}
  for(int d:labels.ready(q[j].t)){auto&r=records.at(d);
   label_received(q,j+1,r.fill,r.label.data());r.teacher=j;if(!teach(r.month,r.group,r.dt,r.t,r.decision,r.teacher,r.x.data(),r.parent.data(),r.final.data(),r.label.data(),r.targets.data()))throw logic_error("V12 matured teacher callback");pending.erase(d);}
  if(pending.count(j-1)){auto&r=records.at(j-1);if(r.fill<0){
   r.fill=j;r.t=q[j].t;auto par=r.parent;if(r.t-r.dt>2000)par.fill(-1);r.parent=par;
   if(!policy(r.month,r.group,r.dt,r.t,r.decision,r.fill,r.x.data(),r.parent.data(),r.final.data()))throw logic_error("V12 policy callback");
   labels.add(r.t+32000,r.decision);}}
'''+s[b:]
    if name in ('v13_received.hpp','v14_received.hpp'):
        var='v' if name.startswith('v13') else 'in'
        s=rep(s,'const Q&'+('v' if var=='v' else ' in')+',bool','const Q* all,int j,bool')
        s=rep(s,'float*x){int m=aovl_source_month('+var+'.t);','float*x){const Q& '+var+'=all[j];int m=aovl_source_month('+var+'.t);')
        s=rep(s,'q.push_back('+var+');','q.receive(all,j);')
        s=rep(s,'clock.observe(q[j],','clock.observe(q,j,')
    if name.startswith('v13_received'):
        s=rep(s,'set<int> pending;','set<int> pending;SourceAgenda agenda;')
        s=rep(s,'pending.clear();','pending.clear();agenda.clear();')
        s=rep(s,'for(auto it=pending.begin();it!=pending.end();){auto&r=rows.at(*it);','for(int d:agenda.ready(q[j].t)){if(!pending.count(d))continue;auto&r=rows.at(d);')
        s=rep(s,'it=pending.erase(it);}else ++it;}','pending.erase(d);}}')
        s=rep(s,'r.f=j;r.t=q[j].t;','r.f=j;r.t=q[j].t;agenda.add(r.t+32000,r.d);if(r.pop==2)agenda.add(max(r.t+35000,r.dt+36000)+1,r.d);')
    if name in ('v14_received.hpp','v15_received.hpp','v16_received.hpp','v17_received.hpp'):
        s=re.sub(r'set<int>\s*pending;',r'set<int> pending;SourceAgenda labels,finals;',s,count=1)
        s=rep(s,'pending.clear();','pending.clear();labels.clear();finals.clear();')
        s=rep(s,'for(int d:pending){','for(int d:labels.ready(q[j].t)){')
        s=rep(s,'for(auto it=pending.begin();it!=pending.end();){auto&r=rows.at(*it);','for(int d:finals.ready(q[j].t)){auto&r=rows.at(d);')
        s=rep(s,'it=pending.erase(it);}else ++it;}','pending.erase(d);}else throw logic_error("source agenda final frontier");}')
        if name.startswith(('v14','v15')):
            l='r.t+32000' if name.startswith('v14') else 'max(r.t+32000,r.dt+35001)'
            f='r.t+64001' if name.startswith('v14') else 'max(max(r.t+32000,r.dt+35001),r.dt+125001)'
            s=rep(s,'r.f=j;r.t=q[j].t;',f'r.f=j;r.t=q[j].t;labels.add({l},r.d);finals.add({f},r.d);')
        else:
            s=rep(s,'rows.emplace(r.d,std::move(r));', 'labels.add(r.t+32000,r.d);finals.add(max(r.t+32000,r.dt+125001),r.d);rows.emplace(r.d,std::move(r));')
    if name.startswith('v18_received'):
        s=rep(s,'set<int>pending;','set<int>pending;SourceAgenda agenda;')
        s=rep(s,'pending.clear();','pending.clear();agenda.clear();')
        s=rep(s,'rows.emplace(r.d,std::move(r));','agenda.add(q[j].t+32000,r.d);rows.emplace(r.d,std::move(r));')
        s=rep(s,'for(auto it=pending.begin();it!=pending.end();){auto&r=rows.at(*it);','for(int d:agenda.ready(q[j].t)){auto&r=rows.at(d);')
        s=rep(s,'it=pending.erase(it);}else ++it;}','pending.erase(d);}else throw logic_error("source path maturity frontier");}')
    if name.startswith('v19_received'):
        s=rep(s,'{++it;continue;}int f=r.f;','{break;}int f=r.f;')
    # Refresh the pointer before any preceding-prefix read in the forward path.
    if name.startswith(('v17_received','v18_received','v19_received','v20_received','v21_received')):
        s=rep(s,'received=j;int m=aovl_source_month(q[j].t);','received=j;'+('monthq' if name.startswith('v21') else 'qmonth')+'.refresh(q);int m=aovl_source_month(q[j].t);')
    (out/name).write_text(s)
# A single append/maturity packet representation per consumer, rather than
# reconstructing the entire source population for every observation. Policy
# callbacks still retain their original interface; a preview row is ephemeral.
name='aovl_native.hpp'
s=(root/name).read_text()
mark=' std::vector<Probe,tlspool::Allocator<Probe>> probes;'
assert s.count(mark)==1
s=s.replace(mark,''' template<class Parent,class Stat>struct SourcePrefix{
  int month=-1,last=-1;size_t cursor=0,mature=0;
  std::vector<V6Row> rows;std::vector<Parent> parent;std::vector<Stat> stat;
  std::vector<int32_t> paths;std::vector<size_t> ids;
  void select(int m){if(month!=m){month=m;last=-1;mature=0;rows.clear();parent.clear();stat.clear();paths.clear();ids.clear();}}
 };
 SourcePrefix<int32_t,double> prefix9;
 SourcePrefix<float,float> prefix10,prefix11;
'''+mark)
for v,width,ps,paths in [(9,40,2,True),(10,244,4,False),(11,32,10,False)]:
    i=s.index(f' void compute_v{v}(');j=s.index('\n }',i)+3
    f=s[i:j]
    a=f.index('  std::vector<V6Row>');b=f.index('\n  auto add=',a)
    f=f[:a]+f'''  auto& pc=prefix{v};pc.select(month);auto& rows=pc.rows;auto& parent=pc.parent;auto& stat=pc.stat;'''+('auto& paths=pc.paths;' if paths else '')+f[b:]
    a=f.index('  for(auto&p:probes)');b=f.index('\n  std::array<float,96>',a)
    old=f[a:b]; add=old[old.index('add(p.decision'):old.rindex('}')];src=9 if v==9 else 10
    f=f[:a]+f'''  for(;pc.cursor<probes.size();++pc.cursor){{auto&p=probes[pc.cursor];
   if(p.fill<0||p.fill>d)break;
   if(p.fill==pc.last||aovl_source_month(q[p.decision].t)!=month)continue;
   pc.last=p.fill;if(p.v{v}_filled!=p.fill)throw std::logic_error("source prefix parent fill");pc.ids.push_back(pc.cursor);{add}}}
  while(pc.mature<pc.ids.size()){{
   size_t k=pc.mature;auto&r=rows[k];auto&p=probes[pc.ids[k]];
   if(r.t+32000>q[d].t||p.v{src}_ready<0||p.v{src}_ready>d||p.v4path.h30<0||p.v4path.h30>d)break;
   r.valid=p.v4path.a30[11];r.y[0]=p.v{src}_path[0];r.y[1]=p.v{src}_path[{4 if paths else 6}];
   '''+('if(r.valid)std::copy(p.v9_path.begin(),p.v9_path.end(),paths.begin()+8*k);' if paths else '')+'''
   ++pc.mature;
  }'''+f[b:]
    # Current decision is only a preview: remove all ephemeral fields once
    # the original callback returns. No future timestamp is available.
    f=f[:-3]+f'''  rows.pop_back();parent.resize(parent.size()-{ps});'''+(f'stat.resize(stat.size()-{width});paths.resize(paths.size()-8);' if paths else f'if(m>1)stat.resize(stat.size()-{width});')+'\n }'
    s=s[:i]+f+s[j:]
(out/name).write_text(s)
