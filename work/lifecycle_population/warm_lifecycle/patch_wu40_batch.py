"""Stable one-quote hazard settlement packet, independent original events."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def one(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError((a,s.count(a)))
 s=s.replace(a,b)
one(' H06R4BObserve h06r4b_observe=nullptr; H06R4BResolved h06r4b_resolved=nullptr;',
''' H06R4BObserve h06r4b_observe=nullptr; H06R4BResolved h06r4b_resolved=nullptr;
 using WU40Batch=int(*)(const int32_t*,int);
 WU40Batch wu40_batch=nullptr;std::vector<std::array<int32_t,9>> wu40_rows;
 uint64_t wu40_calls=0,wu40_records=0;''')
# Each packet covers only one trade × side × current quote. Never combine across
# observations or maturity times. Stable compaction avoids repeated memmove.
a='''      for(auto k=a.contracts.begin();k!=a.contracts.end();){
        if(k->trigger>=0){
          if(!h06r4b_resolved(a.id,f,side,k->event,k->action,k->trigger,j,k->type,v))throw std::runtime_error("4B contract settlement rejected");
          wu34_call(4,j,{a.id,f,side,k->event,k->action,k->trigger,j,k->type,v});++h06r4b_resolutions;k=a.contracts.erase(k);continue;
        }
        int c=v>=k->up?1:v<=k->down?0:now>=k->until?2:3;
        if(c!=3){k->trigger=j;k->type=c;}++k;
      }'''
b='''      wu40_rows.clear();
      size_t wu40_keep=0;
      for(size_t wu40_i=0;wu40_i<a.contracts.size();++wu40_i){
        auto *k=&a.contracts[wu40_i];
        if(k->trigger>=0){
          if(wu40_batch)wu40_rows.push_back({a.id,f,side,k->event,k->action,k->trigger,j,k->type,v});
          else if(!h06r4b_resolved(a.id,f,side,k->event,k->action,k->trigger,j,k->type,v))throw std::runtime_error("4B contract settlement rejected");
          wu34_call(4,j,{a.id,f,side,k->event,k->action,k->trigger,j,k->type,v});++h06r4b_resolutions;continue;
        }
        int c=v>=k->up?1:v<=k->down?0:now>=k->until?2:3;
        if(c!=3){k->trigger=j;k->type=c;}
        if(wu40_keep!=wu40_i)a.contracts[wu40_keep]=*k;
        ++wu40_keep;
      }
      a.contracts.resize(wu40_keep);
      if(!wu40_rows.empty()){
        if(!wu40_batch(wu40_rows.front().data(),int(wu40_rows.size())))throw std::runtime_error("4B batch settlement rejected");
        ++wu40_calls;wu40_records+=wu40_rows.size();
      }'''
one(a,b)
# Same stable compaction for per-horizon label clocks. No change in event
# order, latency or running min/max; old structs and persistence stay intact.
a='''      if(h06r4d_enabled)for(auto k=a.surface.begin();k!=a.surface.end();){
        k->minimum=std::min(k->minimum,v);k->maximum=std::max(k->maximum,v);
        if(k->trigger<0&&now>=k->target)k->trigger=j;
        if(k->trigger>=0&&j>k->trigger){
          if(!k->nominal){h06r4d_rows.push_back({a.id,side,k->event,k->horizon,0,k->trigger,j,v-k->base,k->minimum-k->base,k->maximum-k->base});k->nominal=true;}
          if(now>=q[k->trigger].t+1000){h06r4d_rows.push_back({a.id,side,k->event,k->horizon,1,k->trigger,j,v-k->base,k->minimum-k->base,k->maximum-k->base});k=a.surface.erase(k);continue;}
        }++k;
      }'''
b='''      if(h06r4d_enabled){
       size_t keep=0;
       for(size_t i=0;i<a.surface.size();++i){
        auto*k=&a.surface[i];
        k->minimum=std::min(k->minimum,v);k->maximum=std::max(k->maximum,v);
        if(k->trigger<0&&now>=k->target)k->trigger=j;
        if(k->trigger>=0&&j>k->trigger){
          if(!k->nominal){h06r4d_rows.push_back({a.id,side,k->event,k->horizon,0,k->trigger,j,v-k->base,k->minimum-k->base,k->maximum-k->base});k->nominal=true;}
          if(now>=q[k->trigger].t+1000){h06r4d_rows.push_back({a.id,side,k->event,k->horizon,1,k->trigger,j,v-k->base,k->minimum-k->base,k->maximum-k->base});continue;}
        }
        if(keep!=i)a.surface[keep]=*k;
        ++keep;
       }
       a.surface.resize(keep);
      }'''
one(a,b)
# No new batch state is persisted. The buffer contains only callback transport
# and is empty logically after the synchronous delivery completes.
a='extern "C" int64_t hg_h06r4b_count'
b='''extern "C" int hg_wu40_bind_4b(void*p,ReplayState::WU40Batch cb){
 if(!p||!cb)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(a.finalized||a.failed||!a.h06r4b_resolved||a.wu40_batch)return 0;
 a.wu40_batch=cb;return 1;
}
extern "C" int hg_wu40_stats(void*p,uint64_t*out){
 if(!p||!out)return 0;auto&a=*static_cast<ReplayState*>(p);out[0]=a.wu40_calls;out[1]=a.wu40_records;return 1;
}
'''+a
one(a,b)
p.write_text(s)
