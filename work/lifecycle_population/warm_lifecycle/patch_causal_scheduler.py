"""Generate resident paired scheduler from the original 83 context slots.
No state field, policy operation, quote or source callback may be skipped.
"""
from pathlib import Path
import re,sys
p=Path(sys.argv[1]);s=p.read_text()
def replace(old,new):
    global s
    if s.count(old)!=1:raise RuntimeError((old[:100],s.count(old)))
    s=s.replace(old,new,1)
s='#include <chrono>\n#include <cstdlib>\n#include <utility>\n'+s
# Locate the existing bank exchange; derive the transfer from all slots, not
# a hand-selected subset. The ambient slot rotates between active owners.
pattern=r' void exchange\(\)\{using std::swap;\n((?:swap\(v\d+,[^\n]+\);\n)+)\}'
m=re.search(pattern,s);assert m is not None
slots=re.findall(r'swap\((v\d+),([^\n]+)\);',m.group(1))
assert [v for v,_ in slots]==[f'v{i}' for i in range(83)]
rotation='\n void transfer_to(GlobalBank& incoming){\n'+''.join(f'  rotate_slot({v},incoming.{v},{name});\n' for v,name in slots)+' }'
replace(m.group(0),m.group(0)+rotation)
replace('struct GlobalBank {','''// Three-way movement: current bank holds ambient state; global holds
// current owner; incoming bank holds next owner. Equivalent to two exchanges.
// For arrays, move exactly every element. No numeric arithmetic is introduced.
template<class T>inline void rotate_slot(T& old,T& incoming,T& live){
 if constexpr(std::is_array_v<T>){for(size_t i=0;i<std::extent_v<T>;++i)rotate_slot(old[i],incoming[i],live[i]);}
 else {T tmp=std::move(live);live=std::move(incoming);incoming=std::move(old);old=std::move(tmp);}
}
struct GlobalBank {''')
anchor=' void advance(int limit){if(finalized||failed||limit<next||limit>n)throw std::invalid_argument("invalid frontier");Activation active(*this);auto*out=receipt.data();auto*diag=diagnostics.data();'
replace(anchor,''' void advance(int limit){if(finalized||failed||limit<next||limit>n)throw std::invalid_argument("invalid frontier");Activation active(*this);advance_active(limit);}
 // The original body is compiled once, and invoked with the owner selected.
 void advance_active(int limit){if(finalized||failed||limit<next||limit>n)throw std::invalid_argument("invalid frontier");auto*out=receipt.data();auto*diag=diagnostics.data();''')
# Preserve original entry point for control and reject non-protected modes.
mark='extern "C" int hg_forward_protected_pair(void*obs,void*act,int limit){'
assert s.count(mark)==1
block=s[s.index(mark):]
# Exact original function body anchors (other functions can follow).
a='''  for(int j=a.next;j<limit;++j){
   int before=a.cursor;a.advance(j+1);'''
b='''   o.advance(j+1);
   if(o.cursor!=a.cursor)throw std::logic_error("native paired cursor");
   deliver(a,o,j);'''
assert block.count(a)==block.count(b)==1
# Instrument at the actual execution boundaries; no clock calls when disabled.
pre='''// Causal resident scheduler. Only used inside the existing event_mutex
// protected pair. The ambient state is restored even if a callback throws.
namespace causal_scheduler {
using Clock=std::chrono::steady_clock;
static uint64_t counts[8]{},elapsed[8]{};
static bool enabled(const char* key){const char* p=std::getenv(key);return p&&p[0]=='1'&&p[1]=='\\0';}
struct Span {
 bool on;int k;Clock::time_point start;
 Span(bool enabled,int which):on(enabled),k(which){if(on)start=Clock::now();}
 ~Span(){if(on){++counts[k];elapsed[k]+=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();}}
};
struct Resident {
 ReplayState* current=nullptr;
 const hgsource::Catalog* ambient_catalog=hgsource::active;
 int64_t* ambient_rt=rt_results;
 bool trace;
 explicit Resident(bool t):trace(t){}
 void select(ReplayState& next){
  if(current==&next)return;
  Span t(trace,0);
  if(current)current->bank.transfer_to(next.bank);
  else next.bank.exchange();
  current=&next;
  hgsource::active=next.source_catalog.empty()?nullptr:&next.source_catalog;
  hgtrail::incremental_sink=hgtrail::mode?&next.episodes:nullptr;
  rt_results=next.evidence_out.data();
 }
 ~Resident(){
  if(current){Span t(trace,5);hgtrail::incremental_sink=nullptr;rt_results=ambient_rt;current->bank.exchange();hgsource::active=ambient_catalog;}
 }
 Resident(const Resident&)=delete;Resident& operator=(const Resident&)=delete;
};
}
// Diagnostics: stage counts and ns, independent of decisions. Read only when
// pair is inactive. Trace is never enabled for the throughput gate.
extern "C" int hg_causal_scheduler_stats(uint64_t* out,int n){
 if(!out||n!=16)return 0;
 for(int k=0;k<8;++k){out[k]=causal_scheduler::counts[k];out[8+k]=causal_scheduler::elapsed[k];}
 return 1;
}
'''
# Check that calling deliver outside ambient scope is safe: it only consumes
# own member data and strictly matured observer episode values.
deliver=s[s.index('static void deliver('):s.index('extern "C" int hg_event_pair_advance')]
assert 'a.trail.ingest(e,j)' in deliver and 'hgtrail::Learner::episode_key' in deliver
start=s.index(mark)
block=block.replace(a,'''  const bool trace=causal_scheduler::enabled("TL_CAUSAL_TRACE");
  const bool resident=causal_scheduler::enabled("TL_CAUSAL_RESIDENT");
  causal_scheduler::Span pair(trace,6);
  causal_scheduler::Resident scheduler(trace);
  for(int j=a.next;j<limit;++j){
   int before=a.cursor;
   if(resident)scheduler.select(a);
   {causal_scheduler::Span t(trace,1);if(resident)a.advance_active(j+1);else a.advance(j+1);}
   {causal_scheduler::Span t(trace,2);''',1)
block=block.replace(b,'''   }
   if(resident)scheduler.select(o);
   {causal_scheduler::Span t(trace,3);if(resident)o.advance_active(j+1);else o.advance(j+1);}
   if(o.cursor!=a.cursor)throw std::logic_error("native paired cursor");
   {causal_scheduler::Span t(trace,4);deliver(a,o,j);}''',1)
s=s[:start]+pre+block
p.write_text(s)
print('resident scheduler generated:',len(slots),'context slots')
