"""Add original 4N landmark notifications without modifying order authority."""
from pathlib import Path
import re,sys
p=Path(sys.argv[1]);s=p.read_text();ages=re.search(r'age\[A\]=\{([^}]+)\}',Path('original_h06r_cycle4n/dehv.cpp').read_text()).group(1)
assert ages=='500,1000,2000,3000,5000,8000,12000,18000,24000,27000'
def put(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
put('using H06R4RObserve =','using H06R4NObserve = int(*)(int,int,int,int,unsigned,int);\nstruct H06R4NActive {int id,fill,side,next_age=0;};\nusing H06R4RObserve =')
put(' H06R4RObserve h06r4r_observe=nullptr;',' H06R4RObserve h06r4r_observe=nullptr;\n H06R4NObserve h06r4n_observe=nullptr;\n std::vector<H06R4NActive> h06r4n_active;\n int64_t h06r4n_deliveries=0;')
put('      h06r4r_active.push_back({int(a.id),int(a.fill),int(a.side),0});','      if(h06r4n_observe)h06r4n_active.push_back({int(a.id),int(a.fill),int(a.side),0});\n      h06r4r_active.push_back({int(a.id),int(a.fill),int(a.side),0});')
mark='  // Deliver only evidence strictly earlier than the current quote.'
put(mark,'''  // 4N source-exact landmark notification. No future extrema or settled labels.
  if(h06r4n_observe){
    constexpr int ages[]={'''+ages+'''};
    for(auto it=h06r4n_active.begin();it!=h06r4n_active.end();){
      auto&a=*it;
      if(a.fill==j){++it;continue;}
      int64_t age=now-q[a.fill].t;
      if(gap||age>30000||a.next_age==10){it=h06r4n_active.erase(it);continue;}
      unsigned mask=0;
      while(a.next_age<10&&age>=ages[a.next_age]){if(age<=ages[a.next_age]+1000)mask|=1u<<a.next_age;++a.next_age;}
      if(mask){
        const auto p=std::find_if(open.begin(),open.end(),[&](const Position&p){return p.i==a.id;});
        bool actual_open=p!=open.end()&&p->phase!=3;
        if(!h06r4n_observe(a.id,a.fill,a.side,j,mask,int(actual_open)))throw std::runtime_error("4N observation rejected");
        ++h06r4n_deliveries;
      }
      ++it;
    }
  }
'''+mark)
s+='''
extern "C" int hg_h06r4n_bind(void*p,H06R4NObserve cb){
 if(!p||!cb)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(a.next!=a.start_j||a.finalized||a.failed||!a.h06r4w_mature||a.h06r4n_observe)return 0;
 a.h06r4n_observe=cb;return 1;
}
extern "C" int64_t hg_h06r4n_count(void*p){return p?static_cast<ReplayState*>(p)->h06r4n_deliveries:-1;}
'''
p.write_text(s)
