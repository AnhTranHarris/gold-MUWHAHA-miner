from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def sub(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError(a)
 s=s.replace(a,b)
sub('struct ReplayState {','''using NativeProtectionSource=int(*)(void*,int,int,int,int,int*,float*);
using NativeCapitalSource=int(*)(void*,int,int,float*);
struct ReplayState {
 NativeProtectionSource protection_source=nullptr;NativeCapitalSource capital_source=nullptr;void*protection_context=nullptr;
''')
# The native callback is consulted only when an open trade would reach the original
# protection policy. No archived opportunity/forecast schedule is required.
sub('while(p.rowE<offE[i+1]&&jE[p.rowE]<j)++p.rowE;\n   if(earlyMode&&!p.gap&&p.rowE<offE[i+1]&&jE[p.rowE]==j){\n    int h=p.rowE,kind=eventE[h],age=int(now-q[p.f].t);const float*z=forecastE+(seqRoute?65:60)*int64_t(h);float local[60];',
'''float liveE[65];int kind=-1;bool pevent=false;
   if(earlyMode&&!p.gap&&protection_source){int v=protection_source(protection_context,i,p.f,p.s,j,&kind,liveE);if(v<0)throw std::logic_error("PLERCI source");pevent=v>0;}
   else{while(p.rowE<offE[i+1]&&jE[p.rowE]<j)++p.rowE;pevent=earlyMode&&!p.gap&&p.rowE<offE[i+1]&&jE[p.rowE]==j;if(pevent)kind=eventE[p.rowE];}
   if(pevent){
    int h=p.rowE,age=int(now-q[p.f].t);const float*z=protection_source?liveE:forecastE+(seqRoute?65:60)*int64_t(h);float local[60];''')
sub('const float* e=entry_util+5LL*i;double u=utility_at(e,reserve);',
'''float live_cap[5];const float*e;
    if(capital_source){if(!capital_source(protection_context,j-1,side[i],live_cap))throw std::logic_error("capital source");e=live_cap;}else e=entry_util+5LL*i;double u=utility_at(e,reserve);''')
# Protection learns from the same two-minute operational memory contract.
sub('for(auto &r:pa)prot_actual[r.first].push_back(r.second);pa.clear();for(auto&r:pc)prot_correct[r.first].push_back(r.second);pc.clear();',
'''for(auto &r:pa)prot_actual[r.first].push_back(r.second);pa.clear();for(auto&r:pc)prot_correct[r.first].push_back(r.second);pc.clear();
  if(protection_source){
    for(auto*bs:{&ca,&cc})for(auto&b:*bs)while(!b.empty()&&now-b.front().t>120000)b.pop_front();
    for(auto*bs:{&prot_actual,&prot_correct})for(auto&b:*bs)while(!b.empty()&&now-b.front().t>120000)b.pop_front();
  }''')
# Fixed diagnostic size, independent of balance; original R03 ladder preserved.
sub('cap_mode==1&&st.bal<10000000.?1:3','(cap_mode==3||(cap_mode==1&&st.bal<10000000.))?1:3')
# Native only: observer-mode context is invariant between first visits. Preserve
# every visit's extrema without reconstructing full geometry on each quote.
sub('hgtrail::Context c;c.side=p.s;c.group=hgtrail::state_group(p.phase,mark,int(now-q[p.f].t));',
'''hgtrail::Context c;c.side=p.s;c.group=hgtrail::state_group(p.phase,mark,int(now-q[p.f].t));
    if(protection_source&&hgtrail::mode==1&&p.trailing.visits[c.group].used){
      for(auto&u:p.trailing.visits)if(u.used){u.e.peak=std::max(u.e.peak,mark);u.e.minmark=std::min(u.e.minmark,mark);u.e.giveback=std::max(u.e.giveback,u.e.peak-mark);}
      return;
    }''')
sub('extern "C" int hg_native_lifecycle_bind(','''extern "C" int hg_native_protection_bind(void*p,NativeProtectionSource src,NativeCapitalSource cap,void*ctx,double weight,double buffer0){
 if(!p||!src||!cap||!ctx||!std::isfinite(weight)||!std::isfinite(buffer0)||buffer0<=0)return 0;
 std::lock_guard<std::mutex>lk(event_mutex);auto&v=*static_cast<ReplayState*>(p);
 if(v.next!=v.start_j||v.finalized||v.failed||v.protection_source)return 0;
 v.protection_source=src;v.capital_source=cap;v.protection_context=ctx;v.earlyMode=12;v.seqRoute=true;v.loss_weight=weight;v.buffer=buffer0;return 1;
}
extern "C" int hg_native_lifecycle_bind(''')
sub('||static_cast<ReplayState*>(p)->hft_source)return nullptr;', '||static_cast<ReplayState*>(p)->hft_source||static_cast<ReplayState*>(p)->protection_source)return nullptr;')
p.write_text(s)
