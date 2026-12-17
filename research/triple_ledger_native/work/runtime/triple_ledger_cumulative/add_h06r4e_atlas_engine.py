"""Add a read-only common-clock observer and paired execution journal to 4D."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text();orig=Path('original_h06r_cycle4e/atlas.cpp').read_text()
for witness in ('ages[AG]={1000,3000,5000,10000,15000,20000}','hs[HH]={1000,3000,5000,8000}','ls[LL]={0,1000}','q[j].t>t+500','target>q[u].t+29000','d>25','d<-25','382LL','618LL'):assert witness in orig,witness
def put(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
put('struct H06R4DRow {', '''using H06R4EObserve=int(*)(int,int,int,int,int,int,int,int,int,int,int,int,int,int,int);
struct H06R4EPair {int event,age,horizon,latency,immediate=-1,trigger=-1,later=-1;int64_t target;};
struct H06R4ERow {int32_t id,side,event,age,horizon,latency,immediate,trigger,later,now_cash,later_cash;};
struct H06R4DRow {''')
put('std::vector<H06R4DContract> surface;};','std::vector<H06R4DContract> surface;int atlas_age=0;std::vector<H06R4EPair> atlas;};')
put(' bool h06r4d_enabled=false;std::vector<H06R4DRow> h06r4d_rows;', ''' bool h06r4d_enabled=false;std::vector<H06R4DRow> h06r4d_rows;
 H06R4EObserve h06r4e_observe=nullptr;int64_t h06r4e_events=0;std::vector<H06R4ERow> h06r4e_rows;''')
mark='      // Original 4D horizon labels; ordered quote resolution and running minimum.'
put(mark,'''      // 4E same-latency paired immediate/future execution. A request is not a fill.
      if(h06r4e_observe)for(auto k=a.atlas.begin();k!=a.atlas.end();){
        if(k->immediate<0&&j>k->event&&now>=q[k->event].t+k->latency)k->immediate=j;
        if(k->trigger<0&&now>=k->target){if(age>29000){k=a.atlas.erase(k);continue;}k->trigger=j;}
        if(k->trigger>=0&&j>k->trigger&&now>=q[k->trigger].t+k->latency)k->later=j;
        if(k->immediate>=0&&k->later>=0){
          const int c0=side?q[f].b-q[k->immediate].a-2:q[k->immediate].b-q[f].a-2;
          const int c1=side?q[f].b-q[k->later].a-2:q[k->later].b-q[f].a-2;
          h06r4e_rows.push_back({a.id,side,k->event,k->age,k->horizon,k->latency,k->immediate,k->trigger,k->later,c0,c1});k=a.atlas.erase(k);continue;
        }++k;
      }
'''+mark)
mark='      // Retain every causal adaptive clock induced by a potential endpoint.'
put(mark,'''      // Original 4E common-clock observations: use only the current prefix.
      if(h06r4e_observe){
        constexpr int ages[6]={1000,3000,5000,10000,15000,20000},hs[4]={1000,3000,5000,8000},ls[2]={0,1000};
        while(a.atlas_age<6&&age>=ages[a.atlas_age]){
          int ai=a.atlas_age++;if(age>ages[ai]+500)continue;
          auto prior=[&](int64_t t){return std::max(f,int(std::lower_bound(q+f,q+j+1,t,[](const Q&v,int64_t x){return v.t<x;})-q)-1);};
          int j1=prior(now-1000),j3=prior(now-3000),sg=side?-1:1;
          int d1=sg*((q[j].a+q[j].b)-(q[j1].a+q[j1].b)),d3=sg*((q[j].a+q[j].b)-(q[j3].a+q[j3].b));
          int ren=(d1>0&&d3>0)?2:(d1<0&&d3<0)?0:1;
          int ad=a.lo<=-100,range=std::max(1,a.hi-a.lo);
          int fib=st==2?1000LL*(a.hi-v)>=382LL*range:1000LL*(v-a.lo)>=618LL*range;
          int sp=q[j].a-q[j].b>q[f].a-q[f].b;
          if(!h06r4e_observe(a.id,f,side,j,a.actual,int(actual_open||actual_request),ai,st,ad,ren,fib,sp,v,a.hi,a.lo))throw std::runtime_error("4E observed common clock rejected");
          ++h06r4e_events;
          for(int hz:hs)if(now+hz<=q[f].t+29000)for(int lat:ls)a.atlas.push_back({j,ai,hz,lat,-1,-1,-1,now+hz});
        }
      }
'''+mark)
s+='''
extern "C" int hg_h06r4e_bind(void*p,H06R4EObserve cb){if(!p||!cb)return 0;auto&a=*static_cast<ReplayState*>(p);if(a.next!=a.start_j||a.finalized||a.failed||!a.h06r4d_enabled||a.h06r4e_observe)return 0;a.h06r4e_observe=cb;return 1;}
extern "C" int64_t hg_h06r4e_count(void*p,int kind){if(!p)return -1;auto&a=*static_cast<ReplayState*>(p);return kind==0?a.h06r4e_events:kind==1?a.h06r4e_rows.size():-1;}
extern "C" int hg_h06r4e_copy(void*p,int32_t*out,int64_t n){if(!p||!out)return 0;auto&a=*static_cast<ReplayState*>(p);if(n!=int64_t(a.h06r4e_rows.size()))return 0;static_assert(sizeof(H06R4ERow)==11*sizeof(int32_t),"row layout");std::memcpy(out,a.h06r4e_rows.data(),n*sizeof(H06R4ERow));return 1;}
'''
p.write_text(s)
