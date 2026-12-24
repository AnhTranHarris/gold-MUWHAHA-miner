"""Replace paired trail-frame history with a source-owned live lookup."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
rep('bool qualified_trail(int i)const{return !native_trail_valid||(i>=0&&i<native_trail_rows&&native_trail_valid[i]);}', '''using NativeTrailLookup=const float*(*)(void*,int);
 NativeTrailLookup native_trail_lookup=nullptr;void*native_trail_context=nullptr;
 bool qualified_trail(int i)const{return native_trail_lookup?native_trail_lookup(native_trail_context,i)!=nullptr:!native_trail_valid||(i>=0&&i<native_trail_rows&&native_trail_valid[i]);}
 const float* trail_source_frame(int i)const{
  if(native_trail_lookup)return native_trail_lookup(native_trail_context,i);
  return qualified_trail(i)&&hgtrail::entry&&i<hgtrail::entry_n?hgtrail::entry+int64_t(i)*hgtrail::ENTRY_F:nullptr;
 }''')
rep('if(qualified_trail(p.i)&&hgtrail::entry&&p.i<hgtrail::entry_n){const float*e=hgtrail::entry+int64_t(p.i)*hgtrail::ENTRY_F;', 'if(const float*e=trail_source_frame(p.i)){')
rep('x[37]=qualified_trail(p.i)&&hgtrail::entry&&p.i<hgtrail::entry_n?(hgtrail::entry[int64_t(p.i)*hgtrail::ENTRY_F+15]==p.s?1.f:-1.f):0.f;', '{const float*e=trail_source_frame(p.i);x[37]=e?(e[15]==p.s?1.f:-1.f):0.f;}')
s+='''\nextern "C" int hg_native_trail_source_bind(void*p,ReplayState::NativeTrailLookup fn,void*ctx){
 if(!p||!fn||!ctx)return 0;auto&r=*static_cast<ReplayState*>(p);
 if(r.next!=r.start_j||r.finalized||r.failed||!r.native_trail_valid||r.native_trail_lookup)return 0;
 r.native_trail_lookup=fn;r.native_trail_context=ctx;return 1;
}\n'''
p.write_text(s)
