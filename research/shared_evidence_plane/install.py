"""Fail-closed overlay: apply only to exact generated single-owner source.
No protected runtime file is written; no model/ledger/maturity/threshold changes.
Usage: install.py GENERATED_SOURCE_DIR NEW_DIR
"""
from pathlib import Path
import sys,shutil
r=Path(sys.argv[1]);o=Path(sys.argv[2]);o.mkdir(parents=True,exist_ok=True)
here=Path(__file__).resolve().parent
def rep(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f'{name}: expected {n}, found {s.count(a)}: {a[:140]}')
    return s.replace(a,b)
for name in ['v12_received.hpp','v13_received.hpp','v14_received.hpp','v15_received.hpp','v16_received.hpp','v17_received.hpp','v18_received.hpp','v19_received.hpp','v20_received.hpp','v21_received.hpp','aovl_native.hpp']:
    s=(r/name).read_text()
    if name=='v12_received.hpp':
        s=rep(s,'#include "source_quote_view.hpp"','#include "source_quote_view.hpp"\n#include "shared_evidence.hpp"')
        s=rep(s,'inline void label_received(','using Evidence=tlevidence::Plane<SourceQuoteView,Grade>;\ninline void label_received(')
        s=rep(s,'int f,int32_t*out){if(f<1','int f,int32_t*out,Evidence& evidence){if(f<1')
        a=s.index('inline void label_received(');b=s.index('constexpr int WIDTH=',a)
        s=s[:a]+'''inline void label_received(const Q*all,int n,int f,int32_t*out,Evidence&evidence){
 const auto w=evidence.packet(SourceQuoteView(all,n),f,f,n-1);std::copy(w.v12.begin(),w.v12.end(),out);
}
'''+s[b:]
        s=rep(s,'void observe(const Q*q,int j){','void observe(const Q*q,int j,Evidence&evidence){')
        s=rep(s,'label_received(q,j+1,r.fill,r.label.data())','label_received(q,j+1,r.fill,r.label.data(),evidence)')
    if name=='v13_received.hpp':
        s=rep(s,'int pop,const Parent&parent){','int pop,const Parent&parent,hgaovl12::Evidence&evidence){')
        s=rep(s,'auto a=hgaovl12::peak(v,1);','auto a=evidence.path(v,1,r.f,j,hgaovl12::peak);')
        s=rep(s,'auto g=hgaovl12::peak(v,1);','auto g=evidence.path(v,1,f,j,hgaovl12::peak);')
    if name=='v14_received.hpp':
        s=rep(s,'int j,const Parent& parent){','int j,const Parent& parent,hgaovl12::Evidence&evidence){')
        s=rep(s,'auto a=hgaovl12::peak(v,1);','auto a=evidence.path(v,1,r.f,j,hgaovl12::peak);')
    if name=='v15_received.hpp':
        s=rep(s,'const Prior&prior){','const Prior&prior,hgaovl12::Evidence&evidence){')
        s=rep(s,'auto a=hgaovl12::peak(v,1);','auto a=evidence.path(v,1,r.f,j,hgaovl12::peak);')
        s=rep(s,'feature(qmonth,int(qmonth.size())-1,z.data());','evidence.topology(qmonth,int(qmonth.size())-1,j,z.data(),feature);')
    if name=='v16_received.hpp':
        s=rep(s,'const int32_t*parent){','const int32_t*parent,hgaovl12::Evidence&evidence){')
        s=rep(s,'auto y=label(qmonth,r.f-start);r.y={y.valid,y.b,y.s,y.be<0?-1:y.be+start,y.se<0?-1:y.se+start};','r.y=evidence.packet(qmonth,r.f-start,r.f,j).v16;')
    if name=='v17_received.hpp':
        s=rep(s,'const Parent&parent){','const Parent&parent,hgaovl12::Evidence&evidence){')
        s=rep(s,'hgaovl15::feature(qmonth,d,top.data());','evidence.topology(qmonth,d,r.d,top.data(),hgaovl15::feature);')
        s=rep(s,'auto y=hgaovl12::peak(qmonth,r.f-start);','auto y=evidence.path(qmonth,r.f-start,r.f,j,hgaovl12::peak);')
    if name=='v18_received.hpp':
        s=rep(s,'const hgaovl17::Connection&parent){','const hgaovl17::Connection&parent,hgaovl12::Evidence&evidence){')
        s=rep(s,'feature(qmonth,int(qmonth.size())-1,x.data());','evidence.morphology(qmonth,int(qmonth.size())-1,r.d,x.data(),feature);')
        s=rep(s,'labels(qmonth,r.f-start,r.g,r.y.data());','const auto w=evidence.packet(qmonth,r.f-start,r.f,j);if(r.g[0]&&(w.v16[1]!=r.g[1]||w.v16[2]!=r.g[2]))throw logic_error("V18 peak mismatch");r.y=w.v18;')
    if name=='v19_received.hpp':
        s=rep(s,'void settle(const Q*q,int j){','void settle(const Q*q,int j,hgaovl12::Evidence&evidence){')
        a=s.index('int f=r.f;int h=f+1;');b=s.index('r.mature=j;',a)
        s=s[:a]+'r.y=evidence.packet(SourceQuoteView(q,j+1),r.f,r.f,j).v19;'+s[b:]
        s=rep(s,'const hgaovl17::Connection&parent){','const hgaovl17::Connection&parent,hgaovl12::Evidence&evidence){')
        s=rep(s,'settle(q,j);','settle(q,j,evidence);')
    if name=='v21_received.hpp':
        s=rep(s,'const hgaovl18::Connection&pathparent){','const hgaovl18::Connection&pathparent,hgaovl12::Evidence&evidence){')
        s=rep(s,'hgaovl18::feature(monthq,monthq.size()-1,morph.data());','evidence.morphology(monthq,int(monthq.size())-1,r.d,morph.data(),hgaovl18::feature);')
    if name in ('v19_received.hpp','v20_received.hpp','v21_received.hpp'):
        s=rep(s,'for(int v=0;v<POLICIES;v++){int best=-1;','if(first<rows.size())for(int v=0;v<POLICIES;v++){int best=-1;')
    if name=='aovl_native.hpp':
        s=rep(s,'hgaovl12::Connection v12;','mutable tlevidence::Profile profiling;hgaovl12::Evidence evidence;hgaovl12::Connection v12;')
        s=rep(s,'if(!v11_event_cb)return;v12.observe(q,j);','if(!v11_event_cb)return;v12.observe(q,j,evidence);')
        s=rep(s,'void observe_probes(const Q*q,int j){advance_transitions','void observe_probes(const Q*q,int j){evidence.begin(j,q[j].t);advance_transitions')
        s=rep(s,'v16.observe(q,j,mask,par);','v16.observe(q,j,mask,par,evidence);')
        for old,new in [('v13.observe(q,j,nat?0:reason?1:2,v12)','v13.observe(q,j,nat?0:reason?1:2,v12,evidence)'),('v14.observe(q,j,v13)','v14.observe(q,j,v13,evidence)'),('v15.observe(q,j,v14,v13)','v15.observe(q,j,v14,v13,evidence)'),('v17.observe(q,j,v14,v16)','v17.observe(q,j,v14,v16,evidence)'),('v18.observe(q,j,v17)','v18.observe(q,j,v17,evidence)'),('v19.observe(q,j,v17)','v19.observe(q,j,v17,evidence)'),('v21.observe(q,j,v20,v17,v18)','v21.observe(q,j,v20,v17,v18,evidence)')]:
            s=rep(s,old,new)
        s=rep(s,'std::set<size_t> probe_pending;','tlevidence::ProbeAgenda probe_agenda;')
        s=rep(s,'for(auto it=probe_pending.begin();it!=probe_pending.end();){auto&p=probes[*it];if(p.fill<0){p.fill=j;','for(int id:probe_agenda.ready(q[j].t)){auto&p=probes[id];if(p.fill<0){p.fill=j;probe_agenda.filled(id,q[j].t,bool(v4path));')
        s=rep(s,'it=probe_pending.erase(it);}else ++it;}','}}')
        s=rep(s,'probe_pending.insert(probes.size());','probe_agenda.expect_fill(probes.size());',2)
        # V9/V10 share one sealed market witness with V12-V17, but retain
        # their original independent trajectory-output layouts.
        for v in (9,10):
            for target,fill in [('p','p.fill'),('f','fill')]:
                old=f'if(!aovl{v}_path_received(q,j+1,{fill},{target}.v{v}_path.data()))throw std::logic_error("V{v} '+('probe path' if target=='p' else 'frame witness')+'");'
                new=f'{target}.v{v}_path=evidence.packet(SourceQuoteView(q,j+1),{fill},{fill},j).v{v};'
                s=rep(s,old,new)
        # Rewind fallback owns its original static scan. Dispatch before the
        # forward scan, not afterward; retain original historical policy math.
        for v,args in [(9,'q,d,z,y,x,out'),(10,'q,d,z,y,x,w,out'),(11,'q,d,z,y,w,out')]:
            i=s.index(f' void compute_v{v}(');j=s.index('\n }',i)+3
            f=s[i:j];old=f'if(d<pc.frontier)return compute_v{v}_earlier({args});'
            f=rep(f,old,'')
            start=f.index('{\n')+2
            f=f[:start]+f'  if(d<prefix{v}.frontier){{++evidence.rewinds[{v-9}];return compute_v{v}_earlier({args});}}\n'+f[start:]
            s=s[:i]+f+s[j:]
        # Profile actual native stage totals, including their original
        # callbacks. No Python instrumentation around every quote.
        for pattern,index in [('void memory(',0),('void compute_v5(',1),('void compute_local(',2),('void compute_v6(',3),('void compute_v7(',4),('void compute_v8(',5),('void compute_v9(',6),('void compute_v10(',7),('void compute_v11(',8)]:
            a=s.index(pattern);b=s.index('{',a)+1;s=s[:b]+f'auto timing=profiling.time({index});'+s[b:]
        for call,index in [('v12.observe(q,j,evidence)',9),('v13.observe(q,j,nat?0:reason?1:2,v12,evidence)',10),('v14.observe(q,j,v13,evidence)',11),('v15.observe(q,j,v14,v13,evidence)',12),('v16_observe(q,j)',13),('v17.observe(q,j,v14,v16,evidence)',14),('v18.observe(q,j,v17,evidence)',15),('v19.observe(q,j,v17,evidence)',16),('v20.observe(q,j,v19,v17)',17),('v21.observe(q,j,v20,v17,v18,evidence)',18)]:
            s=rep(s,call+';',f'{{auto timing=profiling.time({index});{call};}}')
        s=rep(s,'evidence.begin(j,q[j].t);advance_transitions(q,j);','evidence.begin(j,q[j].t);{auto timing=profiling.time(19);advance_transitions(q,j);}')
        s=rep(s,'if(v8)advance_v8_stress(q,j);','if(v8){auto timing=profiling.time(20);advance_v8_stress(q,j);}')
        s=rep(s,'for(int id:probe_agenda.ready(q[j].t)){','{auto timing=profiling.time(21);for(int id:probe_agenda.ready(q[j].t)){')
        s=rep(s,'int64_t evbucket=q[j].t/30000;','} int64_t evbucket=q[j].t/30000;')
        # Destruction-only diagnostic, no reference computations in hot path.
        s=rep(s,'~Connection(){','~Connection(){profiling.report();fprintf(stderr,"SHARED_EVIDENCE path_hits=%llu path_scans=%llu partial=%llu expired=%llu peak=%llu topology_hits=%llu topology_scans=%llu morphology_hits=%llu morphology_scans=%llu rewinds=%llu,%llu,%llu\\n",(unsigned long long)evidence.path_hits,(unsigned long long)evidence.path_scans,(unsigned long long)evidence.partial_scans,(unsigned long long)evidence.expired,(unsigned long long)evidence.max_resident,(unsigned long long)evidence.topology_hits,(unsigned long long)evidence.topology_scans,(unsigned long long)evidence.morphology_hits,(unsigned long long)evidence.morphology_scans,(unsigned long long)evidence.rewinds[0],(unsigned long long)evidence.rewinds[1],(unsigned long long)evidence.rewinds[2]);')
    (o/name).write_text(s)
shutil.copy2(here/'shared_evidence.hpp',o/'shared_evidence.hpp')
