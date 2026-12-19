"""Opt-in native stage timers, distinct trading role and early/mature scopes."""
import sys
from pathlib import Path
p=Path(sys.argv[1]);s=p.read_text()
def one(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b,1)
one('#include <map>','#include <map>\n#include <chrono>')
one('struct Activation{ReplayState& a;', '''// Diagnostics only; not serialized, never consumed by trade logic.
 uint64_t wu40_ns[2][9]{};
 struct Activation{ReplayState& a;''')
one('  int route31_pick=-1; if(advanced.enabled())advanced.advance(q[j].t);','''  auto wu40_start=std::chrono::steady_clock::now();int wu40_phase=j>=25093;
  auto wu40_mark=[&](int k){auto n=std::chrono::steady_clock::now();wu40_ns[wu40_phase][k]+=std::chrono::duration_cast<std::chrono::nanoseconds>(n-wu40_start).count();wu40_start=n;};
  int route31_pick=-1; if(advanced.enabled())advanced.advance(q[j].t);''')
for k,anchor in enumerate(['  const bool scheduled_offer=','  int64_t now=q[j].t;sp43.records.expire(now);','  // Separate protective ledger:','  // Timed orders may become due','  // Account metrics and existing archived','  // Frozen approved entry requests','  if(reciprocal.aovl().enabled())reciprocal.observe_aovl','  if(received_lifecycle.enabled())received_lifecycle.receive','  wu34_frame(j,gap);dispatch_h06(j,gap);wu35_seal();']):
 if k==8:one(anchor,anchor+'wu40_mark(8);')
 else:one(anchor,f'  wu40_mark({k});\n'+anchor)
one('extern "C" int hg_wu40_stats(void*p,uint64_t*out){','''extern "C" int hg_wu40_native_profile(void*p,uint64_t*out){
 if(!p||!out)return 0;auto&a=*static_cast<ReplayState*>(p);
 std::memcpy(out,a.wu40_ns,sizeof(a.wu40_ns));return 1;
}
extern "C" int hg_wu40_stats(void*p,uint64_t*out){''')
p.write_text(s)
