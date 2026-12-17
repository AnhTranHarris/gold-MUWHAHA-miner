"""Read-only maturity callback for the original 4W 32-second memory boundary."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def put(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
put('using H06R4UObserve =','using H06R4WMature = int(*)(int,int,int,int,int,int,const int64_t*);\nusing H06R4UObserve =')
put(' int64_t h06r4u_observations=0,h06r4u_resolutions=0;', ''' int64_t h06r4u_observations=0,h06r4u_resolutions=0;
 H06R4WMature h06r4w_mature=nullptr;
 std::deque<size_t> h06r4w_pending;
 int64_t h06r4w_deliveries=0;''')
put('      if(h06r4u_observe)for(int side=0;side<2;side++){','      if(h06r4w_mature)h06r4w_pending.push_back(h06r4r_seen-1);\n      if(h06r4u_observe)for(int side=0;side<2;side++){')
put('  // 4U: first actual quote at/after 5 seconds, no later than 6.5 s.', '''  // Deliver only evidence strictly earlier than the current quote.
  // Source 4W maturity uses fill time + 32000, never eventual settlement.
  if(h06r4w_mature){
    while(!h06r4w_pending.empty()){
      size_t i=h06r4w_pending.front();const auto&a=dl41.actual.at(i);
      if(now<=a.ms+32000)break;
      for(int b=0;b<3;b++)for(int s=0;s<2;s++){
        if(b==0&&s!=a.side)continue;
        auto e=hgtrain::get(dl41,loss_book,i,b,s,b==0?0:2,j);
        int request=b==0?int(row(a.id)[2]):int(e[10]);
        if(!h06r4w_mature(int(a.id),int(a.fill),b,s,j,request,e.data()))throw std::runtime_error("4W maturity rejected");
        ++h06r4w_deliveries;
      }
      h06r4w_pending.pop_front();
    }
  }
  // 4U: first actual quote at/after 5 seconds, no later than 6.5 s.''')
s+='''
extern "C" int hg_h06r4w_bind(void*p,H06R4WMature cb){
 if(!p||!cb)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(a.next!=a.start_j||a.finalized||a.failed||!a.h06r4u_observe||a.h06r4w_mature)return 0;
 a.h06r4w_mature=cb;return 1;
}
extern "C" int64_t hg_h06r4w_count(void*p){return p?static_cast<ReplayState*>(p)->h06r4w_deliveries:-1;}
'''
p.write_text(s)
