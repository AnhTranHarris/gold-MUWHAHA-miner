"""Connect the original protected V5/R03 lifecycle to actual native offers.
The V5 corrective observer is the ORIGINAL mode-1 account, not the hindsight teacher."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def put(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b)
# Native causal event cadence from original PLERCI shock scanner. The source
# forecasts are evaluated only at original eligible event ordinals.
put('struct Position {hgtrail::Track trailing;', '''struct Position {unsigned native_plerci_seen=0;int native_plerci_first=-1,native_plerci_relmark=0;bool native_plerci_reclaimed=false;hgtrail::Track trailing;''')
put('ForwardHft forward_hft=nullptr;', '''ForwardHft forward_hft=nullptr;
 using ForwardProtection=int(*)(int,int,int,int,int,float*);
 ForwardProtection forward_protection=nullptr;
 float plerci_forecast[65]{};
 int64_t plerci_forecast_count=0;
 int native_protection_event(Position&p,int j,int mark){
   const int age=int(q[j].t-q[p.f].t);
   if(age>=CUT||p.gap)return -1;
   const int peak=p.hi;
   if(p.native_plerci_first>=0&&j>p.native_plerci_first&&mark>=0)p.native_plerci_reclaimed=true;
   auto fresh=[&](int k){return !(p.native_plerci_seen&(1u<<k));};
   int ev=-1;
   if(fresh(0)&&peak<25&&mark<0&&age>=3000)ev=0;
   if(fresh(1)&&peak>=25&&mark>=0&&peak-mark>=std::max(10,int(std::ceil(.382*peak))))ev=1;
   if(fresh(2)&&peak>=25&&mark<0){ev=2;p.native_plerci_first=j;p.native_plerci_relmark=mark;}
   if(fresh(3)&&p.native_plerci_first>=0&&j>p.native_plerci_first&&mark<0&&(mark<=p.native_plerci_relmark-50||q[j].t-q[p.native_plerci_first].t>=2000))ev=3;
   if(fresh(4)&&p.native_plerci_first>=0&&p.native_plerci_reclaimed&&mark<0&&j>p.native_plerci_first)ev=4;
   if(fresh(5)&&peak<25&&mark<0&&age>=7000)ev=5;
   if(ev<0&&fresh(6)&&age>=500)ev=6;
   if(ev<0&&fresh(7)&&age>=1000)ev=7;
   if(ev<0)return -1;
   p.native_plerci_seen|=1u<<ev;
   if(forward_protection(p.i,p.f,p.s,j,ev,plerci_forecast)!=1)throw std::runtime_error("original PLERCI forecast unavailable");
   ++plerci_forecast_count;return ev;
 }
''')
put('if(r.next!=r.start_j||!r.native_forward_schedule||r.forward_hft||!r.hold.enabled()||r.mode!=2)return 0;', 'if(r.next!=r.start_j||(!r.native_forward_schedule&&r.lane_mode!=1)||r.forward_hft||!r.hold.enabled()||r.mode!=2)return 0;')
put('while(p.rowE<offE[i+1]&&jE[p.rowE]<j)++p.rowE;\n   if(earlyMode&&!p.gap&&p.rowE<offE[i+1]&&jE[p.rowE]==j){\n    int h=p.rowE,kind=eventE[h],age=int(now-q[p.f].t);const float*z=forecastE+(seqRoute?65:60)*int64_t(h);float local[60];','''int native_kind=forward_protection?native_protection_event(p,j,mark):-1;
   if(!forward_protection)while(p.rowE<offE[i+1]&&jE[p.rowE]<j)++p.rowE;
   if(earlyMode&&!p.gap&&(forward_protection?native_kind>=0:(p.rowE<offE[i+1]&&jE[p.rowE]==j))){
    int h=forward_protection?int(plerci_forecast_count-1):p.rowE,kind=forward_protection?native_kind:eventE[h],age=int(now-q[p.f].t);const float*z=forward_protection?plerci_forecast:forecastE+(seqRoute?65:60)*int64_t(h);float local[60];''')
# Use precisely the original policy=1, so exit_util is not consulted. No
# changes to original predictive weights, execution, expiry or authorization.
s+='''
extern "C" int hg_forward_protection_bind(void*p,ReplayState::ForwardProtection cb){
 if(!p||!cb)return 0;auto&r=*static_cast<ReplayState*>(p);
 if(r.next!=r.start_j||!r.seqRoute||r.forward_protection||(!r.native_forward_schedule&&r.lane_mode!=1))return 0;
 r.forward_protection=cb;return 1;
}
extern "C" int64_t hg_forward_protection_count(void*p){return p?static_cast<ReplayState*>(p)->plerci_forecast_count:-1;}
// The original mode-1 independently settled V5 account observes the actual
// engine's issued native choice and current real quote, then provides only
// already settled episodes. It has its own balance, admissions and learners.
// It never supplies a different entry side or an oracle opportunity.
extern "C" int hg_forward_protected_pair(void*obs,void*act,int limit){
 std::lock_guard<std::mutex> lk(event_mutex);if(!obs||!act||obs==act)return 0;
 auto&o=*static_cast<ReplayState*>(obs);auto&a=*static_cast<ReplayState*>(act);
 if(o.finalized||a.finalized||o.failed||a.failed||o.lane_mode!=1||a.lane_mode!=4||!a.trail.online||!a.native_forward_schedule||o.native_forward_schedule||o.q!=a.q||o.n!=a.n||o.N!=a.N||o.next!=a.next||a.source_cursor!=o.episodes.size()||o.cursor!=a.cursor||limit<a.next||limit>a.n)return 0;
 try{
  for(int j=a.next;j<limit;++j){
   int before=a.cursor;a.advance(j+1);
   if(a.cursor!=before){
    if(a.cursor!=before+2||a.f[before]!=j||a.f[before+1]!=j)throw std::logic_error("native paired identity");
    auto*f=const_cast<int*>(o.f);f[before]=f[before+1]=j;
    const_cast<int8_t*>(o.cap31_old)[before/2]=a.cap31_chosen[before/2];
   }
   o.advance(j+1);
   if(o.cursor!=a.cursor)throw std::logic_error("native paired cursor");
   deliver(a,o,j);
  }
  return 1;
 }catch(const std::exception&e){a.failed=o.failed=true;fprintf(stderr,"forward protected pair: %s\\n",e.what());return 0;}
}
'''
p.write_text(s)
