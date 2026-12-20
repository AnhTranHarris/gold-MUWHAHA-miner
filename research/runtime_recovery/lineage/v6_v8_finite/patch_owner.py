"""Replace only V6–V8 policy execution; no operational prefix-replay fallback."""
from pathlib import Path
import sys, subprocess
D=Path(__file__).resolve().parent
stage=Path(sys.argv[1]);h=stage/'aovl_native.hpp';s=h.read_text()
subprocess.run([sys.executable,str(D/'generate.py'),str(stage/'source_policy.hpp'),str(D/'source_policy.hpp')],check=True)
(stage/'source_policy.hpp').write_text((D/'source_policy.hpp').read_text())
def rep(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError(f'owner anchor {s.count(a)}: {a[:120]}')
 s=s.replace(a,b)
def remove(a):
 global s
 i=s.index(a);j=s.index('{',i);depth=1;k=j+1
 while depth:
  if s[k]=='{':depth+=1
  if s[k]=='}':depth-=1
  k+=1
 s=s[:i]+s[k:]
for n in ('void compute_v6_reference(','void compute_v7_reference(','void compute_v8_reference(','void v6_policy(','void source_compare(','bool source_check('):remove(n)
rep('if(!v7||!v8||!v6_source_state_replay)return compute_v6_reference(q,d,x,v,out);','if(!v7||!v8)throw std::logic_error("V6-V8 cooperative source plane required");')
rep('if(!source_fast){source_fallback++;return compute_v6_reference(q,d,x,v,out);}','if(!source_fast)throw std::logic_error("V6-V8 chronological plane rejected event");')
rep('if(!source_fast)return compute_v7_reference(q,d,v,z,out);','if(!source_fast)throw std::logic_error("V7 missing source transaction");')
rep('if(!source_fast)return compute_v8_reference(q,d,z,y,out);','if(!source_fast)throw std::logic_error("V8 missing source transaction");')
for line in [l for l in s.splitlines() if 'if(source_check())' in l]:
 rep(line,'')
rep('FastInput a{};a.id=id;', 'FastInput a{};a.id=id;a.decision=d;')
rep('input8(a,p.v8,p.v7_final.data());return a;', '''input8(a,p.v8,p.v7_final.data());
  for(int k=0;k<16;k++)a.issued6[k]=int(p.v6[460+4*k]);
  for(int k=0;k<24;k++){a.issued7[k]=int(p.v7[314+4*k]);a.issued8[k]=int(p.v8[424+4*k]);}
  return a;''')
rep('auto label=[&](size_t i,V6Row&r){const auto&p=probes[i];if(p.v4path.h30>=0&&p.v4path.h30<=d&&r.t+32000<=q[d].t){r.valid=p.v4path.a30[11];r.y[0]=p.v4path.a30[1];r.y[1]=p.v4path.a30[6];}};', '''auto label=[&](size_t i,V6Row&r,int eligible){const auto&p=probes[i];if(p.v4path.h30<0||p.v4path.h30>eligible||r.t+32000>q[eligible].t)return false;r.valid=p.v4path.a30[11];r.y[0]=p.v4path.a30[1];r.y[1]=p.v4path.a30[6];return true;};''')
# Keep the older footer contract and add bounded event telemetry.
a=s.index('~Connection(){');b=s.index('\n',a)
s=s[:b]+s[b:] # footer is a single line
line=s[a:b]
assert 'EVENT_POLICY' in line
idx=line.rfind('}')
line=line[:idx]+'''if(source_plane){auto&s=*source_plane.operator->();fprintf(stderr,"FINITE_678 added=%llu expired=%llu stale=%llu late_waits=%llu peak_impulses=%llu resident=%zu pending=%zu impulse_bytes=%zu pending_bytes=%zu issued_commits=%llu preview_commits=%llu rewinds=%llu\\n",(unsigned long long)s.added,(unsigned long long)s.expired,(unsigned long long)s.stale,(unsigned long long)s.late,(unsigned long long)s.peak_impulses,s.impulses.size()-s.expired_head,s.queue.size()-s.head,sizeof(tl_event_policy::EvidencePacket),sizeof(tl_event_policy::Pending),(unsigned long long)s.issued_commits,(unsigned long long)s.preview_commits,(unsigned long long)s.rewinds);}'''+line[idx:]
s=s[:a]+line+s[b:]
h.write_text(s)
(D/'aovl_native_finite678.hpp').write_text(s)
