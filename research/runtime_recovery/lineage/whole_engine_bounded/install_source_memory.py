"""Use sparse current source packets, fixed sentinels and a prefix-only tape extension."""
from pathlib import Path
import sys,subprocess
s=Path(sys.argv[1]);d=Path(__file__).resolve().parent
subprocess.run([sys.executable,str(d/'install_pair_memory.py'),str(s)],check=True)
p=s/'engine_aovl.cpp';t=p.read_text()
def rep(a,b):
 global t
 assert t.count(a)==1,(a,t.count(a));t=t.replace(a,b)
# Source grow should not recreate view history once the normal production packet
# owner is selected. Historical compatibility remains explicitly available.
rep('r.dl41_views.resize(k*hg41::View{}.size());r.loss_views.resize(k*hg41::View{}.size());r.dl41_authority.resize(k*3,-1);','if(!r.current_packet_only){r.dl41_views.resize(k*hg41::View{}.size());r.loss_views.resize(k*hg41::View{}.size());r.dl41_authority.resize(k*3,-1);}')
rep('r.sense42_features.resize(k*180);r.sense42_clocks.resize(k*80);','if(!r.current_packet_only){r.sense42_features.resize(k*180);r.sense42_clocks.resize(k*80);}')
rep('r.cap31_chosen.resize(k,-1);r.cap31_trace.resize(k*12);','if(!r.current_packet_only){r.cap31_chosen.resize(k,-1);r.cap31_trace.resize(k*12);}')
# Keep unused ordinals permanently unscheduled instead of rewriting the
# whole free tail on every quote-storage/frontier expansion.
rep('r.native_dynamic_fills.assign(r.N,r.n);','r.native_dynamic_fills.assign(r.N,INT_MAX);')
rep('r.native_dynamic_fills.resize(Nnew,quote_capacity);','r.native_dynamic_fills.resize(Nnew,INT_MAX);')
rep('std::fill(r.native_dynamic_fills.begin()+r.cursor,r.native_dynamic_fills.end(),quote_capacity);r.f=', 'r.f=')
# Extend only the actual received prefix. This ABI cannot move the quote pointer,
# touch existing offer state or publish future decisions.
t+='''\nextern "C" int hg3_native_forward_extend(void*p,const Q*q,int n){
 if(!p||!q)return 0;std::lock_guard<std::mutex> lk(event_mutex);auto&r=*static_cast<ReplayState*>(p);
 if(!r.native_forward_schedule||r.failed||r.finalized||r.q!=q||r.next!=r.n||n<r.n||r.joint_entry_live)return 0;
 r.n=r.real_n=n;return 1;
}
'''
p.write_text(t)
