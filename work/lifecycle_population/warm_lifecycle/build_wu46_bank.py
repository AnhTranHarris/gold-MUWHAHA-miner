"""Whole paired engine native residency. Build from the exact WU40 generated
source (after its normal restore/build), leaving the WU44 control untouched."""
from pathlib import Path
import subprocess,shlex
W=Path(__file__).resolve().parent;P=W/'native_overlay_wu40';C=W/'c42_overlay_wu40';A=P/'addenda/advanced_sources/advisers'
s=(W/'generated_wu40.cpp').read_text()
def one(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError((a,s.count(a)))
 s=s.replace(a,b,1)
one(' GlobalBank bank;', ''' struct BankOwner {
  std::unique_ptr<GlobalBank> p=std::make_unique<GlobalBank>();
  BankOwner()=default;
  BankOwner(const BankOwner& x):p(std::make_unique<GlobalBank>(*x.p)){}
  BankOwner& operator=(const BankOwner& x){if(this!=&x)p=std::make_unique<GlobalBank>(*x.p);return *this;}
  BankOwner(BankOwner&&)=default;BankOwner& operator=(BankOwner&&)=default;
  GlobalBank* operator->(){return p.get();}
 } bank;''')
assert s.count('a.bank.exchange()')==2
s=s.replace('a.bank.exchange()','a.bank->exchange()')
one(' void advance(int limit){if(finalized||failed||limit<next||limit>n)throw std::invalid_argument("invalid frontier");Activation active(*this);auto*out=receipt.data();auto*diag=diagnostics.data();',
''' void advance(int limit){if(finalized||failed||limit<next||limit>n)throw std::invalid_argument("invalid frontier");Activation active(*this);advance_resident(limit);}
 void advance_resident(int limit){if(finalized||failed||limit<next||limit>n)throw std::invalid_argument("invalid resident frontier");auto*out=receipt.data();auto*diag=diagnostics.data();''')
anchor='extern "C" int hg_forward_protected_pair(void*obs,void*act,int limit){'
one(anchor,'''// Resident pair transaction: independent role banks exchange directly.
// The default context is always held in the active owner's bank pointer;
// swapping owners restores the same inactive-owner bank identity as Activation.
// All pointer bindings are scoped, including original model eligibility.
struct WU46PairScope {
 ReplayState* active=nullptr;
 int64_t* oldrt=rt_results;
 const hgsource::Catalog* old_catalog=hgsource::active;
 decltype(hgtrail::incremental_sink) old_sink=hgtrail::incremental_sink;
 static inline uint64_t switches=0,full=0,blocks=0,deliveries=0;
 void bind(ReplayState& x){
  rt_results=x.evidence_out.data();
  hgsource::active=x.source_catalog.empty()?nullptr:&x.source_catalog;
  hgtrail::incremental_sink=hgtrail::mode?&x.episodes:nullptr;
 }
 void enter(ReplayState& x){x.bank->exchange();active=&x;bind(x);++full;}
 void change(ReplayState& x){
  if(active==&x)return;
  if(!active){enter(x);return;}
  x.bank->exchange();std::swap(active->bank,x.bank);active=&x;bind(x);++switches;
 }
 void leave(){if(active){active->bank->exchange();active=nullptr;++full;}
  rt_results=oldrt;hgsource::active=old_catalog;hgtrail::incremental_sink=old_sink;
 }
 explicit WU46PairScope(ReplayState& a){++blocks;enter(a);}
 ~WU46PairScope(){leave();}
 WU46PairScope(const WU46PairScope&)=delete;WU46PairScope& operator=(const WU46PairScope&)=delete;
};
extern "C" int hg_wu46_bank_stats(uint64_t*out){if(!out)return 0;out[0]=WU46PairScope::switches;out[1]=WU46PairScope::full;out[2]=WU46PairScope::blocks;out[3]=WU46PairScope::deliveries;return 1;}
'''+anchor)
one('''  for(int j=a.next;j<limit;++j){
   int before=a.cursor;a.advance(j+1);''','''  WU46PairScope scope(a);
  for(int j=a.next;j<limit;++j){
   int before=a.cursor;a.advance_resident(j+1);''')
one('''   o.advance(j+1);
   if(o.cursor!=a.cursor)throw std::logic_error("native paired cursor");
   deliver(a,o,j);''','''   scope.change(o);o.advance_resident(j+1);
   if(o.cursor!=a.cursor)throw std::logic_error("native paired cursor");
   scope.change(a);
   // Deliver original mature episodes under the original default global context.
   // No-op deliver calls need no extra default context; delivery order unchanged.
   if(a.source_cursor!=o.episodes.size()){scope.leave();deliver(a,o,j);++WU46PairScope::deliveries;scope.enter(a);}''')
out=W/'generated_wu46_bank.cpp';out.write_text(s)
base=next(v for v in (P/'build_h06r4r_event_engine.sh').read_text().splitlines() if v.startswith('g++ '))
base=base.replace('g++ -O2','g++ -O3 -march=native -fno-fast-math -ffp-contract=off -fno-semantic-interposition -flto=auto')
base=base.replace('-std=c++17',f'-std=c++17 -I{shlex.quote(str(C))}')
base=base.replace('"$scratch/engine.cpp"',shlex.quote(str(out))).replace('"$scratch/engine.so"',shlex.quote(str(W/'engine_wu46_bank.so')))
base+=' -lz -lcrypto'
env='P="$PWD/parent"; A="$PWD/addenda/advanced_sources/advisers"; '
subprocess.run(['bash','-c',env+base],cwd=P,check=True)
