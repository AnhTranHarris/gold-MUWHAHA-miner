"""Read-only original 4A adaptive clock and 4B competing-hazard observer."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
h=Path('original_h06r_cycle4b/hazard.cpp').read_text()
assert 'int z=max(cost,int(round(.382*width)))' in h
assert 'int c=w>=up?1:w<=down?0:q[l].t>=until?2:3' in h
assert 'cash[ia]=mark(l+1);req[ia]=l-u' in h

def put(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
put('using H06R4NObserve =', '''using H06R4BObserve=int(*)(int,int,int,int,int,int,int,int,int);
using H06R4BResolved=int(*)(int,int,int,int,int,int,int,int,int);
struct H06R4BContract {int event,action,up,down,trigger=-1,type=3;int64_t until;};
struct H06R4BClock {int lastj,lastband,laststate,count;};
struct H06R4BActive {int id,fill,actual,side,hi,lo,lastj,lastband=0,laststate=-1,count=0;bool ever=false;int strict_hi=INT32_MIN,strict_lo=INT32_MAX;std::vector<H06R4BContract> contracts;std::vector<H06R4BClock> branches;};
using H06R4NObserve =''')
put(' int64_t h06r4n_deliveries=0;', ''' int64_t h06r4n_deliveries=0;
 H06R4BObserve h06r4b_observe=nullptr; H06R4BResolved h06r4b_resolved=nullptr;
 std::vector<H06R4BActive> h06r4b_active;
 int64_t h06r4b_events=0,h06r4b_resolutions=0;''')
put('      if(h06r4n_observe)h06r4n_active.push_back', '''      if(h06r4b_observe)for(int side=0;side<2;side++){
        int f=int(a.fill),v=q[f].b-q[f].a-2;
        h06r4b_active.push_back({int(a.id),f,int(a.side),side,v,v,f});
      }
      if(h06r4n_observe)h06r4n_active.push_back''')
mark='  // Deliver only evidence strictly earlier than the current quote.'
put(mark,'''  // Natural adaptive grid and original 4B six-contract resolver.
  // Endpoint probes are separate terminal branches, never clock mutations.
  if(h06r4b_observe){
    for(auto it=h06r4b_active.begin();it!=h06r4b_active.end();){
      auto &a=*it;const int f=a.fill,side=a.side;
      if(j==f){++it;continue;}
      const int64_t age=now-q[f].t;
      if(gap||age>30000){it=h06r4b_active.erase(it);continue;}
      const int cost=std::max(10,q[f].a-q[f].b+2);
      const int v=side?q[f].b-q[j].a-2:q[j].b-q[f].a-2;
      for(auto k=a.contracts.begin();k!=a.contracts.end();){
        if(k->trigger>=0){
          if(!h06r4b_resolved(a.id,f,side,k->event,k->action,k->trigger,j,k->type,v))throw std::runtime_error("4B contract settlement rejected");
          ++h06r4b_resolutions;k=a.contracts.erase(k);continue;
        }
        int c=v>=k->up?1:v<=k->down?0:now>=k->until?2:3;
        if(c!=3){k->trigger=j;k->type=c;}++k;
      }
      // The protected virtual books also begin strict extrema at f+2.
      // Capture those endpoint candidates even if f+1 exceeded them.
      const bool extreme=v>a.hi||v<a.lo||(j>=f+2&&(v>a.strict_hi||v<a.strict_lo));
      if(j>=f+2){a.strict_hi=std::max(a.strict_hi,v);a.strict_lo=std::min(a.strict_lo,v);}
      a.hi=std::max(a.hi,v);a.lo=std::min(a.lo,v);a.ever|=v>0;
      const int st=v>0?2:a.ever?1:0,band=int(std::floor(v/double(cost)));
      const bool natural=age>=250&&((now-q[a.lastj].t>=1500)||(now-q[a.lastj].t>=500&&(band!=a.lastband||st!=a.laststate)));
      const auto pos=std::find_if(open.begin(),open.end(),[&](const Position&p){return p.i==a.id;});
      const bool actual_open=pos!=open.end()&&pos->phase!=3;
      const bool actual_request=a.actual==side&&((pos!=open.end()&&pos->phase==3&&pos->order.ord==j)||row(a.id)[2]==j);
      // Retain every causal adaptive clock induced by a potential endpoint.
      // Subsequent observations on such a branch remain hypothetical, never orders.
      bool branch_event=false;
      for(auto &c:a.branches){
        bool ev=c.count<64&&age>=250&&((now-q[c.lastj].t>=1500)||(now-q[c.lastj].t>=500&&(band!=c.lastband||st!=c.laststate)));
        if(ev){branch_event=true;c.lastj=j;c.lastband=band;c.laststate=st;++c.count;}
      }
      if(a.count<64&&(extreme||actual_request)&&!natural)a.branches.push_back({j,band,st,a.count+1});
      std::sort(a.branches.begin(),a.branches.end(),[](auto &x,auto &y){return std::tie(x.lastj,x.lastband,x.laststate,x.count)<std::tie(y.lastj,y.lastband,y.laststate,y.count);});
      a.branches.erase(std::unique(a.branches.begin(),a.branches.end(),[](auto &x,auto &y){return std::tie(x.lastj,x.lastband,x.laststate,x.count)==std::tie(y.lastj,y.lastband,y.laststate,y.count);}),a.branches.end());
      if((a.count<64&&(natural||extreme||actual_request))||branch_event){
        const int flags=int(natural)|(int(extreme)<<1)|(int(actual_request)<<2)|(int(branch_event)<<3);
        if(!h06r4b_observe(a.id,f,side,j,a.actual,int(actual_open),flags,a.hi,a.lo))throw std::runtime_error("4B observed grid rejected");
        ++h06r4b_events;
        if(natural){a.lastj=j;a.lastband=band;a.laststate=st;++a.count;}
        // Original 4A immediate action; next executable quote, separate
        // from the six original 4B competing-event contracts.
        a.contracts.push_back({j,6,0,0,j,2,now});
        const int width=std::max(cost,a.hi-a.lo);
        for(int b=0;b<6;b++){
          int h=b%3;int64_t until=now+(h==0?1000:h==1?3000:5000);
          if(until>q[f].t+29000)continue;
          int up=v+cost,down=v-cost;
          if(b>=3){int z=std::max(cost,int(std::round(.382*width)));up=v>0?std::max(v+cost,a.hi+z):std::max(cost,v+z);down=v>0?std::max(0,v-z):std::min(v-cost,a.lo-z);}
          a.contracts.push_back({j,b,up,down,-1,3,until});
        }
      }
      ++it;
    }
  }
'''+mark)
s+='''
extern "C" int hg_h06r4b_bind(void*p,H06R4BObserve obs,H06R4BResolved res){
 if(!p||!obs||!res)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(a.next!=a.start_j||a.finalized||a.failed||!a.h06r4n_observe||a.h06r4b_observe)return 0;
 a.h06r4b_observe=obs;a.h06r4b_resolved=res;return 1;
}
extern "C" int64_t hg_h06r4b_count(void*p,int kind){if(!p)return -1;auto&a=*static_cast<ReplayState*>(p);return kind==0?a.h06r4b_events:kind==1?a.h06r4b_resolutions:-1;}
'''
p.write_text(s)
