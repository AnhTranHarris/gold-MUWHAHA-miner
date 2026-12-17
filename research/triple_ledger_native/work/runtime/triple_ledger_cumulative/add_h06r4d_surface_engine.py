"""Add original 4D horizon resolver without altering existing event decisions."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
source=Path('original_h06r_cycle4d/surface.cpp').read_text()
for witness in ('hs[H]={0,250,1000,3000,5000,8000,12000}','ls[L]={0,1000}','if(target>end-1000)continue','int e=r+1','mins[z]=mn-now'):assert witness in source,witness
def put(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
put('struct H06R4BActive {','''struct H06R4DRow {int32_t id,side,event,horizon,latency,trigger,settle,delta,minimum,maximum;};
struct H06R4DContract {int event,base,minimum,maximum,horizon,trigger=-1;int64_t target;bool nominal=false;};
struct H06R4BActive {''')
put('std::vector<H06R4BClock> branches;};','std::vector<H06R4BClock> branches;std::vector<H06R4DContract> surface;};')
put(' int64_t h06r4b_events=0,h06r4b_resolutions=0;',''' int64_t h06r4b_events=0,h06r4b_resolutions=0;
 bool h06r4d_enabled=false;std::vector<H06R4DRow> h06r4d_rows;''')
mark='      for(auto k=a.contracts.begin();k!=a.contracts.end();){'
put(mark,'''      // Original 4D horizon labels; ordered quote resolution and running minimum.
      if(h06r4d_enabled)for(auto k=a.surface.begin();k!=a.surface.end();){
        k->minimum=std::min(k->minimum,v);k->maximum=std::max(k->maximum,v);
        if(k->trigger<0&&now>=k->target)k->trigger=j;
        if(k->trigger>=0&&j>k->trigger){
          if(!k->nominal){h06r4d_rows.push_back({a.id,side,k->event,k->horizon,0,k->trigger,j,v-k->base,k->minimum-k->base,k->maximum-k->base});k->nominal=true;}
          if(now>=q[k->trigger].t+1000){h06r4d_rows.push_back({a.id,side,k->event,k->horizon,1,k->trigger,j,v-k->base,k->minimum-k->base,k->maximum-k->base});k=a.surface.erase(k);continue;}
        }++k;
      }
'''+mark)
mark='        ++h06r4b_events;'
put(mark,mark+'''
        if(h06r4d_enabled){
          constexpr int horizons[7]={0,250,1000,3000,5000,8000,12000};
          for(int b=0;b<7;b++){
            int64_t target=now+horizons[b];if(target>q[f].t+29000)continue;
            a.surface.push_back({j,v,v,v,b,b==0?j:-1,target,false});
          }
        }
''')
s+='''
extern "C" int hg_h06r4d_enable(void*p){if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j||a.finalized||a.failed||!a.h06r4b_observe||a.h06r4d_enabled)return 0;a.h06r4d_enabled=true;return 1;}
extern "C" int64_t hg_h06r4d_count(void*p){if(!p)return -1;auto&a=*static_cast<ReplayState*>(p);return a.h06r4d_rows.size();}
extern "C" int hg_h06r4d_copy(void*p,int32_t*out,int64_t n){if(!p||!out)return 0;auto&a=*static_cast<ReplayState*>(p);if(n!=int64_t(a.h06r4d_rows.size()))return 0;static_assert(sizeof(H06R4DRow)==10*sizeof(int32_t),"row layout");std::memcpy(out,a.h06r4d_rows.data(),n*sizeof(H06R4DRow));return 1;}
'''
p.write_text(s)
