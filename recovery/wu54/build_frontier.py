#!/usr/bin/env python3
"""Compile a replacement native lifecycle scheduler, preserving all lifecycle
contract actions, clock conditions, causal read boundaries and journal order."""
from pathlib import Path
import subprocess,sys,hashlib
root=Path(__file__).resolve().parents[2]
w=root/'work/lifecycle_population/warm_lifecycle'; overlay=w/'native_overlay_wu40'
source=w/'generated_wu40.cpp'
if hashlib.sha256(source.read_bytes()).hexdigest()!='d985becb50a197a20f7da1b5154ece8e22e5b719a64b7898e086d78b7cc2799d':raise SystemExit('wrong protected generated engine; restore WU44 first')
s=source.read_text()
def one(a,b,n=1):
 global s
 if s.count(a)!=n:raise RuntimeError((a,s.count(a),n))
 s=s.replace(a,b)
def block(start,end,fn):
 global s
 a=s.index(start);b=s.index(end,a);s=s[:a]+fn(s[a:b])+s[b:]
one('struct H06R4BActive {','#include "'+str(root/'recovery/wu54/lifecycle_frontier.hpp')+'"\nstruct H06R4BActive {')
one('std::vector<H06R4FPending> seq_pending;};','std::vector<H06R4FPending> seq_pending;tl54::Frontier deadline;tl54::SurfaceSchedule surface_schedule;};')
one('std::vector<H06R4BActive> h06r4b_active;','std::vector<H06R4BActive> h06r4b_active;tl54::Range event_ranges;tl54::Counts event_counts;')
one('  if(h06r4b_observe){\n    for(auto it=h06r4b_active.begin();','  if(h06r4b_observe){\n    event_ranges.add(q,j);\n    for(auto it=h06r4b_active.begin();')
# Atlas: preserve exact original chronological row emission and retain original
# state. Scan only if an immediate, trigger or later deadline is due.
def atlas(x):
 x=x.replace('if(h06r4e_observe)for(auto k=a.atlas.begin();k!=a.atlas.end();){','''if(h06r4e_observe&&now>=a.deadline.atlas){
        event_counts.atlas_steps+=a.atlas.size();a.deadline.atlas=tl54::Frontier::NEVER;
        for(auto k=a.atlas.begin();k!=a.atlas.end();){''')
 x=x.replace('}++k;\n      }','''}
        if(k->immediate<0)a.deadline.atlas=std::min(a.deadline.atlas,q[k->event].t+k->latency);
        if(k->trigger<0)a.deadline.atlas=std::min(a.deadline.atlas,k->target);
        else if(k->later<0)a.deadline.atlas=std::min(a.deadline.atlas,q[k->trigger].t+k->latency);
        ++k;
      }
      }else if(h06r4e_observe)event_counts.atlas_skips+=a.atlas.size();''')
 return x
block('      if(h06r4e_observe)for(auto k=a.atlas.begin();','      // Original 4D horizon labels',atlas)
# Surface: one range query per settling contract, shared bid/ask index instead
# of maintaining thousands of duplicate running extrema at every quote.
def surface(x):
 return """      if(h06r4d_enabled){
        auto&calendar=a.surface_schedule;calendar.prepare(a.surface,q,now);
        event_counts.surface_steps+=calendar.ready.size();
        event_counts.surface_skips+=calendar.live-calendar.ready.size();
        for(size_t i:calendar.ready){
          auto&k=a.surface[i];
          if(k.trigger<0&&now>=k.target)k.trigger=j;
          if(k.trigger>=0&&j>k.trigger&&(!k.nominal||now>=q[k.trigger].t+1000)){
            tl54::marks(event_ranges,q,f,side,wu34_quote_base,k.event,j,k.minimum,k.maximum);
            if(!k.nominal){h06r4d_rows.push_back({a.id,side,k.event,k.horizon,0,k.trigger,j,v-k.base,k.minimum-k.base,k.maximum-k.base});k.nominal=true;}
            if(now>=q[k.trigger].t+1000){h06r4d_rows.push_back({a.id,side,k.event,k.horizon,1,k.trigger,j,v-k.base,k.minimum-k.base,k.maximum-k.base});calendar.complete(i);continue;}
          }
          calendar.rearm(i,k,q);
        }
        calendar.retire(a.surface,q);
      }
"""
block('      if(h06r4d_enabled){\n       size_t keep=0;','      wu40_rows.clear();',surface)
# Competing barriers: if no outstanding threshold/time can fire, the exact
# state transition is identity. Recompute the envelope only after changes.
def contracts(x):
 x=x.replace('      wu40_rows.clear();','''      wu40_rows.clear();
      if(a.deadline.triggered||now>=a.deadline.contract||v>=a.deadline.up||v<=a.deadline.down){
      event_counts.contract_steps+=a.contracts.size();
      a.deadline.contract=tl54::Frontier::NEVER;a.deadline.up=INT_MAX;a.deadline.down=INT_MIN;a.deadline.triggered=false;''')
 x=x.replace('        if(wu40_keep!=wu40_i)a.contracts[wu40_keep]=*k;','''        if(k->trigger>=0)a.deadline.triggered=true;
        else{a.deadline.up=std::min(a.deadline.up,k->up);a.deadline.down=std::max(a.deadline.down,k->down);a.deadline.contract=std::min(a.deadline.contract,k->until);}
        if(wu40_keep!=wu40_i)a.contracts[wu40_keep]=*k;''')
 x=x.replace('      a.contracts.resize(wu40_keep);','      a.contracts.resize(wu40_keep);\n      }else event_counts.contract_skips+=a.contracts.size();')
 return x
block('      wu40_rows.clear();\n      size_t wu40_keep','      if(!wu40_rows.empty()){',contracts)
# Sequence pending uses same deadline envelope, no model change.
def seq(x):
 x=x.replace('        for(auto k=a.seq_pending.begin();','''        if(now>=a.deadline.sequence){
        event_counts.sequence_steps+=a.seq_pending.size();a.deadline.sequence=tl54::Frontier::NEVER;
        for(auto k=a.seq_pending.begin();''')
 x=x.replace('if(k->mask==7)k=a.seq_pending.erase(k);else ++k;','''if(k->mask==7)k=a.seq_pending.erase(k);else{
            for(int l=0;l<3;l++)if(!(k->mask&(1u<<l)))a.deadline.sequence=std::min(a.deadline.sequence,q[r.event].t+latencies[l]);++k;
          }''')
 x=x.replace('        }\n      }','        }\n        }else event_counts.sequence_skips+=a.seq_pending.size();\n      }')
 return x
block('        for(auto k=a.seq_pending.begin();','      const bool extreme=',seq)
# Invalidate the relevant envelope once at event creation, never lose an action.
one('a.seq_pending.push_back({h06r4f_rows.size(),0});','a.deadline.sequence=tl54::Frontier::INVALID;a.seq_pending.push_back({h06r4f_rows.size(),0});')
one('for(int lat:ls)a.atlas.push_back({j,ai,hz,lat,-1,-1,-1,now+hz});','for(int lat:ls){a.deadline.atlas=tl54::Frontier::INVALID;a.atlas.push_back({j,ai,hz,lat,-1,-1,-1,now+hz});}')
one('a.surface.push_back({j,v,v,v,b,b==0?j:-1,target,false});','a.surface.push_back({j,v,v,v,b,b==0?j:-1,target,false});a.surface_schedule.created(a.surface,q);')
one('a.contracts.push_back({j,6,0,0,j,2,now});','a.deadline.contract=tl54::Frontier::INVALID;a.contracts.push_back({j,6,0,0,j,2,now});')
# Exact quotient of hypothetical clocks. No change to canonical natural clock.
start=s.index('      bool branch_event=false;');end=s.index('      if((a.count<64&&(natural||extreme||actual_request))||branch_event)',start)
s=s[:start]+'''      event_counts.clock_before+=a.branches.size();
      bool branch_event=tl54::branches(a.branches,q,j,age,band,st,a.count,(extreme||actual_request)&&!natural);
      event_counts.clock_after+=a.branches.size();
'''+s[end:]
# Materialize original horizon extrema at checkpoint export, without changing
# the serialized format. Ephemeral deadline/range state is rebuilt on restore.
one('s.b=r.h06r4b_active;s.u=r.h06r4u_active;', '''s.b=r.h06r4b_active;s.u=r.h06r4u_active;
 for(auto&a:s.b){a.surface_schedule.compact(a.surface);for(auto&k:a.surface)tl54::marks(r.event_ranges,r.q,a.fill,a.side,wu34_quote_base,k.event,r.next-1,k.minimum,k.maximum);}''',2)
s+='''
extern "C" int hg_wu54_event_counts(void*p,uint64_t*out){
 if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);auto&c=r.event_counts;
 uint64_t v[]={c.surface_steps,c.atlas_steps,c.contract_steps,c.sequence_steps,c.surface_skips,c.atlas_skips,c.contract_skips,c.sequence_skips,c.clock_before,c.clock_after,r.event_ranges.updates,r.event_ranges.indexed,r.event_ranges.fallback,r.event_ranges.cache_hits};
 std::copy_n(v,14,out);return 1;
}
'''
out=root/'recovery/wu54/generated_frontier_v2.cpp';out.write_text(s)
# Exact WU40 build contract, but a new separately compiled candidate.
cmd=next(l for l in (overlay/'build_h06r4r_event_engine.sh').read_text().splitlines() if l.startswith('g++ '))
cmd=cmd.replace('g++ -O2','g++ -O3 -march=native -fno-fast-math -ffp-contract=off').replace('"$scratch/engine.cpp"',str(out)).replace('"$scratch/engine.so"',str(w/'engine_wu54_frontier_v2.so'))
# Include generated advanced sources overlay and the same library RPATH as protected engine.
cmd=cmd.replace('-I"$PWD"','-I"'+str(w/'c42_overlay_wu40')+'" -I"$PWD"').replace("-Wl,-rpath,'$ORIGIN'","-Wl,-rpath,'$ORIGIN' -Wl,-rpath,'"+str(overlay)+"'")
cmd+=' -lz -lcrypto'
subprocess.run(['bash','-c','P="$PWD/parent"; A="$PWD/addenda/advanced_sources/advisers"; '+cmd],cwd=overlay,check=True)
