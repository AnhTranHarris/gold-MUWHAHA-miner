"""Add storage-only growth to the original paired hold/PLERCI runner."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text();d=Path(__file__).resolve().parent
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
h=(d.parent/'runtime/triple_ledger_cumulative/e07_received.hpp').read_text()
mark=' bool enabled()const{return pred!=nullptr;}'
assert h.count(mark)==1
h=h.replace(mark,mark+'\n void grow_forward(size_t n){if(!enabled()||n<byid.size())throw std::logic_error("E07 storage growth");byid.resize(n);}')
header=d/'e07_received_grow.hpp';header.write_text(h)
rep('#include "e07_received.hpp"',f'#include "{header}"')
rep('r.range05full.enabled()||r.e07.enabled()||r.e07policy.enabled()', 'r.range05full.enabled()||r.e07policy.enabled()')
rep('r.cap31_chosen.resize(k,-1);r.cap31_trace.resize(k*12);', '''if(r.e07.enabled())r.e07.grow_forward(Nnew);
   if(!r.vm7.empty()){r.vm7.resize(Nnew);r.vm9.resize(Nnew);r.vmE.resize(Nnew);}
   r.cap31_chosen.resize(k,-1);r.cap31_trace.resize(k*12);''')
s+='''
extern "C" int hg_bl_pair_grow(void*obs,void*act,int n,const int*ff,const int8_t*ss,const int*off,const float*score,const int8_t*old,const float*ep,const float*entry){
 std::lock_guard<std::mutex> lock(event_mutex);
 if(!obs||!act||!ff||!ss||!off||!score||!old||!ep||!entry||n<=0||n%2)return 0;
 auto&o=*static_cast<ReplayState*>(obs);auto&a=*static_cast<ReplayState*>(act);
 if(o.failed||a.failed||o.finalized||a.finalized||o.native_forward_schedule||!a.native_forward_schedule||o.cursor!=a.cursor||o.next!=a.next||n!=a.N||n<o.N||o.q!=a.q||o.n!=a.n||o.lane_mode!=1||a.lane_mode!=4||o.cap31_cond||o.cap31_mode)return 0;
 try{
  for(int k=0;k<o.cursor;k++)if(ff[k]!=a.f[k]||ss[k]!=a.side[k])return 0;
  for(int k=o.cursor;k<n;k++)if(ff[k]!=a.n||ss[k]!=k%2)return 0;
  int oldN=o.N;o.receipt.resize(size_t(n)*COLS);for(int k=oldN;k<n;k++)std::fill_n(o.receipt.data()+size_t(k)*COLS+1,4,-1);
  o.cap31_chosen.resize(n/2,-1);o.cap31_trace.resize(12LL*(n/2));
  o.f=ff;o.side=ss;o.off7=o.off9=o.offE=off;o.cap31_old=old;o.cap31_scores=score;o.N=n;
  {ReplayState::Activation active(o);entry_util=ep;hgtrail::entry=entry;hgtrail::entry_n=n;}
  {ReplayState::Activation active(a);entry_util=ep;hgtrail::entry=entry;hgtrail::entry_n=n;}
  return 1;
 }catch(const std::exception&e){o.failed=a.failed=true;fprintf(stderr,"paired storage grow: %s\\n",e.what());return 0;}
}
'''
p.write_text(s)
