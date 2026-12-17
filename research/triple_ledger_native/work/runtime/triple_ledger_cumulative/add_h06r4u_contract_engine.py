"""Append read-only event observer for the original 4U one-shot contract menu."""
from pathlib import Path
import re,sys
p=Path(sys.argv[1]);s=p.read_text();original=Path('original_h06r_cycle4u_4x/H06R4U/contracts.cpp').read_text()
horizons=re.search(r'const int horizon\[6\]=\{([^}]+)\}',original).group(1)
assert horizons=='2000,5000,8000,8000,5000,10000'
assert 'if(w>=target||w<=floor||q[j].t>=deadline)break;' in original
assert 'return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;' in original
# All prices and horizons are exact source expressions; observer only.
def put(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
put('using H06R4TFill =', '''using H06R4UObserve = int(*)(int,int,int,int,int,int,int*);
using H06R4UResolved = int(*)(int,int,int,int,int,const int*);
struct H06R4UActive {int id,fill,actual_side,side,observed=-1;std::array<int,26> bar{};std::array<int,13> req{};std::array<bool,13> done{};};
using H06R4TFill =''')
put(' int64_t h06r4t_deliveries=0;', ''' int64_t h06r4t_deliveries=0;
 H06R4UObserve h06r4u_observe=nullptr; H06R4UResolved h06r4u_resolved=nullptr;
 std::vector<H06R4UActive> h06r4u_active;
 int64_t h06r4u_observations=0,h06r4u_resolutions=0;
''')
put('      h06r4r_active.push_back({int(a.id),int(a.fill),int(a.side),0});', '''      if(h06r4u_observe)for(int side=0;side<2;side++){
        H06R4UActive u{int(a.id),int(a.fill),int(a.side),side};u.req.fill(-1);h06r4u_active.push_back(u);
      }
      h06r4r_active.push_back({int(a.id),int(a.fill),int(a.side),0});''')
# Anchor to the next line of the generated 4R block's enclosing quote loop.
mark='  }\n\n }\n next=limit;'
assert s.count(mark)==1
put(mark,'''  }
  // 4U: first actual quote at/after 5 seconds, no later than 6.5 s.
  // Virtual paths are observed without knowing their eventual extrema.
  // Independently resolve every original candidate contract at its first
  // observed trigger or timer; no replan or actual order execution.
  if(h06r4u_observe){
    constexpr int horizon[]={'''+horizons+'''};
    for(auto it=h06r4u_active.begin();it!=h06r4u_active.end();){
      auto &a=*it;const int f=a.fill,side=a.side;int64_t age=now-q[f].t;
      if(j==f){++it;continue;}
      if(a.observed<0){
        if(gap||age>6500){it=h06r4u_active.erase(it);continue;}
        if(age<5000){++it;continue;}
        const auto p=std::find_if(open.begin(),open.end(),[&](const Position&p){return p.i==a.id;});
        bool actual_open=p!=open.end()&&p->phase!=3;
        if(!h06r4u_observe(a.id,f,side,j,a.actual_side,int(actual_open),a.bar.data()))throw std::runtime_error("4U observation rejected");
        a.observed=j;a.req[0]=j-f;a.done[0]=true;++h06r4u_observations;++it;continue;
      }
      const int w=side?q[f].b-q[j].a-2:q[j].b-q[f].a-2;
      bool all=true;
      for(int action=1;action<13;action++){
        if(!a.done[action]){
          const int target=a.bar[action*2],floor=a.bar[action*2+1];
          const int64_t deadline=std::min(q[a.observed].t+horizon[(action-1)%6],q[f].t+28000);
          if(gap||age>30000){a.done[action]=true;}
          else if(w>=target||w<=floor||now>=deadline){a.req[action]=j-f;a.done[action]=true;}
        }
        all=all&&a.done[action];
      }
      if(all){if(!h06r4u_resolved(a.id,f,side,a.observed,j,a.req.data()))throw std::runtime_error("4U contract resolution rejected");++h06r4u_resolutions;it=h06r4u_active.erase(it);}
      else ++it;
    }
  }
 }
 next=limit;''')
s+='''
extern "C" int hg_h06r4u_bind(void*p,H06R4UObserve obs,H06R4UResolved res){
 if(!p||!obs||!res)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(a.next!=a.start_j||a.finalized||a.failed||!a.h06r4t_fill||a.h06r4u_observe)return 0;
 a.h06r4u_observe=obs;a.h06r4u_resolved=res;return 1;
}
extern "C" int64_t hg_h06r4u_count(void*p,int kind){if(!p)return -1;auto&a=*static_cast<ReplayState*>(p);return kind==0?a.h06r4u_observations:kind==1?a.h06r4u_resolutions:-1;}
'''
p.write_text(s)
