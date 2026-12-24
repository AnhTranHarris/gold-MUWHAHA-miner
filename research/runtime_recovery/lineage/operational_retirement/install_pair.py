"""One current native order schedule plus obligation-owned shadow rows.

Preserve the dense historical ABI for callers without the explicit pair bind.
All connected H7/H9 and protection consumers keep their independent evidence.
"""
from pathlib import Path
import re,sys,shutil
p=Path(sys.argv[1]);s=p.read_text();d=Path(__file__).resolve().parent

def rep(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
rep('struct ReplayState {\n OrderReceiptOwner order_receipts;', '''#include "active_shadow.hpp"
struct ReplayState {
 OrderReceiptOwner order_receipts;
 struct PairSchedule{int ordinal=-1,fill=INT_MAX,chosen=-1;};
 PairSchedule pair_owned_schedule;const PairSchedule* pair_schedule=nullptr;
 int fill_at(int id)const{return pair_schedule?(id>=0&&id/2==pair_schedule->ordinal?pair_schedule->fill:INT_MAX):f[id];}
 int side_at(int id)const{return pair_schedule?id%2:side[id];}
 int parent_at(int id)const{return pair_schedule?pair_schedule->chosen:cap31_old[id];}
''')
# Replace only the execution transition reads. Legacy external readers cannot
# be called with the private paired mode; their old contract remains unchanged.
a=s.index(' void advance(int limit)');b=s.index(' void finish(){',a);body=s[a:b]
body=re.sub(r'(?<![\w.])f\[([^\[\]]+)\]',r'fill_at(\1)',body)
body=re.sub(r'(?<![\w.])side\[([^\[\]]+)\]',r'side_at(\1)',body)
body=body.replace('cap31_old[k]','parent_at(k)')
body=body.replace('f[a.id]!=a.f||side[a.id]!=a.s','(!pair_schedule&&f[a.id]!=a.f)||side[a.id]!=a.s') if False else body
# HFT07 holds the original absolute ID, fill, side and anchor in its forward
# path witness; validate this explicit active witness, not a historical schedule.
old='fill_at(a.id)!=a.f||side_at(a.id)!=a.s';assert body.count(old)==1
body=body.replace(old,'(!pair_schedule&&f[a.id]!=a.f)||side_at(a.id)!=a.s||(pair_schedule&&(!hold.paths.count(a.id)||hold.paths.at(a.id).f!=a.f||hold.paths.at(a.id).s!=a.s))')
body=body.replace('p.row7=off7[i];p.rowE=offE[i];','p.row7=pair_schedule?0:off7[i];p.rowE=pair_schedule?0:offE[i];')
s=s[:a]+body+s[b:]
# Every counterfactual shadow is separately retained only until its genuine
# counterfactual and its actual settlement (or supersession) are resolved.
for typ,name in [('Shadow','shadows'),('CliffShadow','cs'),('ProtectShadow','ps')]:
 rep(f'std::vector<{typ}> {name};',f'ActiveShadowRows<{typ}> {name};')
rep('z.actual_done=true;z.actual=net;}}','z.actual_done=true;z.actual=net;ps.settle(p.protect_shadow);}}')
rep('double(v.anchor)});}', 'double(v.anchor)});cs.settle(p.cliff_shadow);}')
rep('shadows[p.sh].actual_done=true;shadows[p.sh].actual=net;}}','shadows[p.sh].actual_done=true;shadows[p.sh].actual=net;shadows.settle(p.sh);}}')
for name,arr in [('shadows','active_shadows'),('cs','active_cs'),('ps','active_ps')]:
 rep(f'{arr}[k]={arr}.back();{arr}.pop_back();',f'{name}.mature({arr}[k]);{arr}[k]={arr}.back();{arr}.pop_back();')
for name,field in [('shadows','sh'),('cs','cliff_shadow'),('ps','protect_shadow')]:
 rep(f'p.{field}={name}.size();',f'if(p.{field}>=0){name}.settle(p.{field});p.{field}={name}.size();')
# New pair schedule has no dense offset/sides/parent/fill arrays to expand.
# N is a logical bound only; both underlying ID stores are sparse.
s+='''
extern "C" int hg_pair_identity_bind(void*obs,void*act){
 if(!obs||!act||obs==act)return 0;auto&o=*static_cast<ReplayState*>(obs);auto&a=*static_cast<ReplayState*>(act);
 if(o.n!=a.n||a.n>INT_MAX/2||a.n<2)return 0;
 for(auto*r:{&o,&a})if(!r->order_receipts.enabled()||r->next!=r->start_j||r->cursor||r->pair_schedule||r->native_forward_schedule||r->cap31_mode||r->cap31_cond||!r->native_trail_lookup||!r->hft_source||!r->protection_source||r->rt.p||r->sp43.advice||r->loss_specialist.advice||r->routes.enabled()||r->advanced.enabled()||r->range05.enabled()||r->range05full.enabled())return 0;
 try{for(auto*r:{&o,&a}){int bound=2*r->n;r->dl41.by_id.resize(bound,-1);r->loss_book.grow_forward(bound);r->reciprocal.reserve_pair_ids(bound/2);r->N=bound;r->pair_schedule=&a.pair_owned_schedule;}return 1;}catch(...){return 0;}
}
extern "C" int hg_pair_identity_issue(void*obs,void*act,int fill,int side){
 if(!obs||!act||side<0||side>1)return 0;auto&o=*static_cast<ReplayState*>(obs);auto&a=*static_cast<ReplayState*>(act);auto&v=a.pair_owned_schedule;
 if(o.pair_schedule!=&v||a.pair_schedule!=&v||a.failed||o.failed||a.finalized||o.finalized||fill!=a.next||fill!=o.next||fill>=a.n||a.cursor!=o.cursor||a.cursor!=2*(v.ordinal+1)||(v.ordinal>=0&&fill<=v.fill))return 0;
 v={v.ordinal+1,fill,side};return 1;
}
extern "C" int64_t hg_pair_active_identity_stat(void*p,int k){if(!p)return -1;auto&r=*static_cast<ReplayState*>(p);switch(k){case 0:return r.pair_schedule?1:0;case 1:return r.pair_schedule?r.pair_schedule->ordinal+1:0;case 2:return r.shadows.resident()+r.cs.resident()+r.ps.resident();case 3:return r.shadows.peak()+r.cs.peak()+r.ps.peak();case 4:return r.shadows.size()+r.cs.size()+r.ps.size();default:return -1;}}
'''
# Native trail and order output is optional test evidence, not a production archive.
rep('uint64_t native_drained=0;', 'uint64_t native_drained=0,native_trail_digest=14695981039346656037ULL;')
rep('if(!obs||!act||obs==act||!of||!af)return 0;', 'if(!obs||!act||obs==act||((!of||!af)&&(!tl_rolling::operational()||of||af)))return 0;')
rep('if((!o.episodes.empty()&&fwrite(o.episodes.data(),sizeof(hgtrail::Episode),o.episodes.size(),of)!=o.episodes.size())||\n (!a.episodes.empty()&&fwrite(a.episodes.data(),sizeof(hgtrail::Episode),a.episodes.size(),af)!=a.episodes.size()))return 0;', '''if(of){if((!o.episodes.empty()&&fwrite(o.episodes.data(),sizeof(hgtrail::Episode),o.episodes.size(),of)!=o.episodes.size())||(!a.episodes.empty()&&fwrite(a.episodes.data(),sizeof(hgtrail::Episode),a.episodes.size(),af)!=a.episodes.size()))return 0;}
 else if(tl_rolling::witness()){for(auto*r:{&o,&a})r->native_trail_digest=tl_rolling::receipt_hash(r->native_trail_digest,r->episodes.data(),r->episodes.size()*sizeof(hgtrail::Episode));}
''')
s+='''
extern "C" uint64_t hg_pair_operational_stat(void*p,int k){if(!p)return 0;auto&r=*static_cast<ReplayState*>(p);switch(k){case 0:return r.order_receipts.first*sizeof(OrderReceiptOwner::Row);case 1:return r.order_receipts.hash;case 2:return r.native_drained*sizeof(hgtrail::Episode);case 3:return r.native_trail_digest;default:return 0;}}
'''
# Preserve legacy direct ABI but fail closed if someone tries to rebind the
# old dense arrays while the direct schedule is installed.
rep('if(!r.current_packet_only||r.finalized||r.failed||r.native_forward_schedule||n<r.N','if(!r.current_packet_only||r.finalized||r.failed||r.native_forward_schedule||r.pair_schedule||n<r.N')
# The paired mode has no reads from a retired fill ID or old offset array.
p.write_text(s)
shutil.copyfile(d/'active_shadow.hpp',Path.cwd()/'active_shadow.hpp')
