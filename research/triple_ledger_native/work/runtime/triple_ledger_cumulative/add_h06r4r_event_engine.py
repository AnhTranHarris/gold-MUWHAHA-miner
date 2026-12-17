"""Generate additive read-only 4R native observer from pinned parent source."""
from pathlib import Path
import re,sys
p=Path(sys.argv[1]);s=p.read_text()
ages=re.search(r'ages\[A\]=\{([^}]+)\}',Path('original_h06r_cycle4p/H06R4Q/race.cpp').read_text()).group(1)
assert ages=='1000,3000,5000,10000,15000,20000,25000'
def put(mark,replace):
 global s
 assert s.count(mark)==1,mark
 s=s.replace(mark,replace)
put('struct ReplayState {','''using H06R4RObserve = int(*)(int,int,int,int,unsigned,int);
struct H06R4RActive {int id,fill,side,next_age=0;};
struct ReplayState {''')
mark=' std::vector<hgtrail::Episode> episodes;std::vector<int64_t> evidence_out;'
put(mark,mark+'''
 H06R4RObserve h06r4r_observe=nullptr;
 std::vector<H06R4RActive> h06r4r_active;
 size_t h06r4r_seen=0;
 int64_t h06r4r_deliveries=0;
''')
mark='  if(stage19.enabled())stage19.receive(j,now,q[j].b,q[j].a);'
put(mark,mark+'''
  // At the end of each real quote event, dispatch observed evidence only.
  // Virtual observations remain live after Actual settles. Their eventual
  // extrema and label eligibility are not read here.
  if(h06r4r_observe){
    constexpr int ages[]={'''+ages+'''};
    while(h06r4r_seen<dl41.actual.size()){
      const auto&a=dl41.actual[h06r4r_seen++];
      if(a.fill!=j)throw std::logic_error("4R missed native fill");
      h06r4r_active.push_back({int(a.id),int(a.fill),int(a.side),0});
    }
    for(auto it=h06r4r_active.begin();it!=h06r4r_active.end();){
      auto &a=*it;
      if(a.fill==j){++it;continue;}
      const int64_t age=now-q[a.fill].t;
      if(gap||age>30000||a.next_age==7){it=h06r4r_active.erase(it);continue;}
      unsigned mask=0;
      while(a.next_age<7&&age>=ages[a.next_age])mask|=1u<<a.next_age++;
      if(mask){
        const auto p=std::find_if(open.begin(),open.end(),[&](const Position&p){return p.i==a.id;});
        const bool actual_open=p!=open.end()&&p->phase!=3;
        if(!h06r4r_observe(a.id,a.fill,a.side,j,mask,int(actual_open)))throw std::runtime_error("4R read-only consumer rejected event");
        ++h06r4r_deliveries;
      }
      ++it;
    }
  }
''')
mark='static_cast<ReplayState*>(p)->finalized||static_cast<ReplayState*>(p)->failed'
put(mark,mark+'||static_cast<ReplayState*>(p)->h06r4r_observe')
s+='''
extern "C" int hg_h06r4r_observed_bind(void*p,H06R4RObserve cb){
 if(!p||!cb)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(a.next!=a.start_j||a.finalized||a.failed||a.h06r4r_observe||!a.dl41.enabled||!a.loss_book.enabled||!a.reciprocal.enabled())return 0;
 a.h06r4r_observe=cb;return 1;
}
extern "C" int64_t hg_h06r4r_observed_count(void*p){return p?static_cast<ReplayState*>(p)->h06r4r_deliveries:-1;}
'''
p.write_text(s)
