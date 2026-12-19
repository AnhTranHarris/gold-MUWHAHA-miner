"""WU30 preserves owned inference storage; source views and callbacks stay bound.
All added surfaces are serialization/rehydration only. No policy changes.
"""
from pathlib import Path
import re,sys
p=Path(sys.argv[1])
def edit(f,fn):
 q=p/f;s=fn(q.read_text())
 if q.is_symlink():q.unlink()
 q.write_text(s)
def after(s,pattern,code):
 m=list(re.finditer(pattern,s))
 if len(m)!=1:raise RuntimeError((pattern,len(m)))
 j=m[0].end();return s[:j]+code+s[j:]
def member(s,typ,fields,pattern=None):
 return after(s,pattern or r'\bstruct '+typ+r'\s*\{',' template<class A>void wu27_state(A&_a){_a('+','.join(fields.split())+');}')
def namespace_code(s,ns,defs):
 # Insert into selected namespace's own type definitions.
 k=s.index('namespace '+ns);end=s.find('\nnamespace ',k+10)
 if end<0:end=len(s)
 t=s[k:end]
 for typ,fields in defs.items():t=member(t,typ,fields)
 return s[:k]+t+s[end:]
# Native original V6/V7 data shapes and independent learning books.
edit('tl_v67_steps_generated.hpp',lambda s:namespace_code(namespace_code(s,'tlv6',{
 'Row':'dt t f valid sel base_side g p y','Stat':'last n rw ru vn vr','Book':'stat','Feature':'x','Head':'w v','Expert':'last loss n','SideAuthority':'last an aw au vn vl','StreamBook':'hit cash perfect e asym'}),'tlv7',{
 'Row':'dt t f valid sel base_side g p y','Heads':'p','Stat2':'last an aw au vn vs','Memory':'s'}))
edit('tl_v8_steps_generated.hpp',lambda s:namespace_code(namespace_code(s,'tlv8router',{'Row':'dt t f valid sel base_side g p y','State':'n win cash vn vs last','Event':'r s','Engine':'book pending'}),'tlv8experts',{'Stats':'n w u v c last','Feedback':'t valid y side f ctx advice','Experts':'b pending'}))
def delta(s):
 for typ,fields in {'Pending':'row side','S6':'row side feature','S7':'row side head','Lane':'state pending slots','State6':'basic stream base_slots bundle committed','State7':'lanes bundle committed'}.items():s=member(s,typ,fields)
 return after(s,r'template<class S> struct Cursor\s*\{',' template<class A>void wu27_state(A&_a){_a(pos,last,calls,rows,commits,checks);bool has=bool(persistent);_a(has);if constexpr(A::reading){if(has)persistent=std::make_shared<S>();else persistent.reset();}if(has)_a(*persistent);}')
edit('v67_delta.hpp',delta)
edit('v8_delta.hpp',lambda s:member(s,'State','routers experts slots bundle committed'))
# Shared extrema/cache owners, not the tape pointer.
def witness(s):
 for typ,fields in {'Result':'h h1 h5 b s valid','Extrema':'maxb minb mina maxa gap any','Entry':'time b a value','BlockEntry':'time value'}.items():s=member(s,typ,fields)
 return after(s,r'class Service\s*\{','public: template<class A>void wu27_state(A&_a){_a(frontier,now,entries,sums);if(entries.size()>CAP||sums.size()>CAP)throw std::runtime_error("matured witness capacity");} void wu30_apply(Service&&s){frontier=s.frontier;now=s.now;entries=std::move(s.entries);sums=std::move(s.sums);} private:')
edit('matured_witness.hpp',witness)
# V11 event clock uses the same already-received tape view as V12-V21.
def clock(s):
 s=s.replace('#pragma once','#pragma once\n#include "tl_received_view.hpp"',1)
 s=s.replace('const vector<Q>&q','const tlquote::View&q').replace('vector<Q> q;','tlquote::View q;').replace('ordinal=j;q.push_back(all[j]);','ordinal=j;q.rebind_before(all,j);q.append();')
 s=member(s,'Window','ms l lo hi tv')
 return member(s,'Clock','w es ea em last month ordinal x reason')
edit('v11_event_clock.hpp',clock)
def project(s):
 s=member(s,'Matrix','bundle last cursor mature rows parent stat paths refs')
 return member(s,'Two','store recent')
edit('projection.hpp',project)
# Existing mature inference owners: no raw quote vectors or frozen heads.
for n in range(12,22):
 def stage(s,n=n):
  f=['records' if n==12 else 'rows']
  if n>=13:f+=['own']
  if 13<=n<=18:f+=['inputs']
  if n==19:f+=['gaps']
  if n==21:f+=['record_by_prior','record_by_origin']
  a=','.join(f)
  code=f'\n template<class A>void wu30_storage(A&_a){{_a({a});}}\n bool wu30_matches(const Connection&s)const{{return '+'&&'.join(f'{x}.size()==s.{x}.size()' for x in f)+';}\n void wu30_apply(Connection&&s){'+''.join(f'{x}=std::move(s.{x});' for x in f)+'}\n'
  k=s.index('class Connection');i=s.index('public:',k)+7
  return s[:i]+code+s[i:]
 edit(f'v{n}_received.hpp',stage)
# Complete legacy frame/probe/event records, recipient-lane indexes, matrices.
def aovl(s):
 common='v11_event v11 v11_final v11_filled v10 v10_final v10_path v10_filled v10_ready v9 v9_final v9_path v9_filled v9_ready v8 v8_final v8_filled v8_stress v7 v7_final v7_filled v6 v6_final v6_filled local transitions decision'
 lane=['range05_source_inputs','range05_source_targets']
 for n in range(21,12,-1):lane += [f'v{n}_inputs',f'v{n}_own',f'v{n}_incoming']
 lane+=['event_inputs','event_own','event_incoming','decisions','own','incoming']
 for typ,fields in {'V6Row':'dt t f valid sel base_side g p y','V11NativeEvent':'kind x proposal final filled','V8Stress':'fill ready grade','Transition':'trigger fill expiry score path','Frame':common+' history r1 r1_ready r2 r2_ready r3 r4 r3_ready r4_ready r5a r5a_ready r5b r5b_ready r5cde r5cde_ready v4 v4_ready v5 v5_ready','Probe':common+' fill ready kind x y meta r3 r4 r5a r5b r5cde v4 v5 v4path exec exits','EventRow':'dt t f valid reason native y','Event':'decision fill ready teacher reason valid y x proposal final path','UnionMatrix':'bundle last np ep nr er ns es','Lane':' '.join(lane),'Recipient':'sides'}.items():
  s=member(s,typ,fields)
 # For fresh decode, quote view length is separate metadata; view is never
 # copied from a live engine. Rebind it to an already-received destination.
 fields='frames probes v11_events mat9 mat10 mat11 matunion delta6 delta7 v8_cursor v8_last_fill v11_clock matured_witness'.split()
 stages=range(12,22)
 code=f'''
 size_t wu30_clock_count=0;
 template<class A>void wu30_storage(A&_a){{
   if constexpr(!A::reading){{if(v11_clock.q.size())wu30_clock_count=v11_clock.q.size();}}
   _a(wu30_clock_count,{','.join(fields)});
   bool has=bool(v8_delta);_a(has);if constexpr(A::reading){{if(has)v8_delta=std::make_shared<tlv8delta::State>();else v8_delta.reset();}}if(has)_a(*v8_delta);
   {' '.join(f'v{n}.wu30_storage(_a);' for n in stages)}
   if(frames.size()>_a.max_slots||v11_clock.ordinal>=int64_t(_a.frontier)||wu30_clock_count>_a.frontier||(wu30_clock_count&&int64_t(wu30_clock_count)>int64_t(v11_clock.ordinal)+1)||v8_cursor>probes.size())throw std::runtime_error("inference owner bounds");
 }}
 bool wu30_matches(const Connection&s)const{{return frames.size()==s.frames.size()&&probes.size()==s.probes.size()&&v11_events.size()==s.v11_events.size()&&v11_clock.q.size()==s.wu30_clock_count&&{ '&&'.join(f'v{n}.wu30_matches(s.v{n})' for n in stages)};}}
 void wu30_apply(Connection&&s,const Q*q,int next){{
  {' '.join(f'{x}=std::move(s.{x});' for x in fields if x not in ('v11_clock','matured_witness'))}
  v8_delta=std::move(s.v8_delta);
  auto n=s.wu30_clock_count;
  v11_clock=std::move(s.v11_clock);wu30_clock_count=n;if(n)v11_clock.q=tlquote::View(q+v11_clock.ordinal+1-n,n);
  matured_witness.wu30_apply(std::move(s.matured_witness));
  {' '.join(f'v{n}.wu30_apply(std::move(s.v{n}));' for n in stages)}
 }}
 std::array<int64_t,7> wu30_counts()const{{return {{int64_t(frames.size()),int64_t(probes.size()),int64_t(v11_events.size()),int64_t(wu30_clock_count?v11_clock.q.size()?v11_clock.q.size():wu30_clock_count:v11_clock.q.size()),int64_t(v8_delta? v8_delta->committed:0),int64_t(delta6.persistent?delta6.persistent->committed:0),int64_t(delta7.persistent?delta7.persistent->committed:0)}};}}
'''
 return after(s,r'(?= struct WU27Rolling \{)',code)
edit('aovl_native.hpp',aovl)
def cooperation(s):
 b='''
 template<class A>void wu30_lanes(A&_a){for(auto&student:students)_a(student.aovl_source);}
 void wu30_apply_lanes(Framework&&s){for(size_t k=0;k<students.size();++k)students[k].aovl_source=std::move(s.students[k].aovl_source);}
'''
 # Use fresh lane array, not a Framework that requires model construction.
 b='''
 using WU30Lanes=std::array<hgaovl::Recipient,B>;
 WU30Lanes wu30_capture_lanes()const{WU30Lanes v;for(size_t k=0;k<students.size();++k)v[k]=students[k].aovl_source;return v;}
 template<class A>void wu30_write_lanes(A&_a){for(auto&student:students)_a(student.aovl_source);}
 void wu30_apply_lanes(WU30Lanes&&s){for(size_t k=0;k<students.size();++k)students[k].aovl_source=std::move(s[k]);}
'''
 return after(s,r'(?= struct WU27Student \{)',b)
edit('cooperative_learning.hpp',cooperation)
