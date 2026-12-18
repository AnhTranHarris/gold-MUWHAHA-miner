"""Share one exact matured source packet between adjacent V5 and Local calls.
The prior population, source order, all labels, and each original model ABI are
identical. No cross-quote cache, model merger, or learning state change.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def one(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError((a[:100],s.count(a)))
 s=s.replace(a,b)
start=s.index(' void compute_v5(const Q*q')
end=s.index('\n }',start)+3
v5=s[start:end]
start2=s.index(' void compute_local(const Q*q')
end2=s.index('\n',start2)
local=s[start2:end2]
guard='if(p.fill<0||p.fill>d||p.fill==last||q[p.fill].t+32000>q[d].t||p.v4path.h30<0||p.v4path.h30>d)continue;'
base='last=p.fill;m.insert(m.end(),{q[p.decision].t,q[p.fill].t,p.fill});raw.insert(raw.end(),p.v5.begin()+342,p.v5.begin()+372);'
labels='labels.insert(labels.end(),p.v4path.a30.begin(),p.v4path.a30.end());'
seq='seq.insert(seq.end(),p.v5.begin()+132,p.v5.begin()+342);'
loop='for(const auto&p:probes){'+guard+base+labels+'}'
loop_local='for(const auto&p:probes){'+guard+base+seq+labels+'}'
assert loop in v5 and loop_local in local
assert 'if(v5(q[d].t,d,x.data(),seq.data(),v.data(),int(m.size()/3),m.data(),raw.data(),labels.data(),out.data())!=1)' in v5
assert 'if(local(q[d].t,d,v.data()+342,v.data()+132,int(m.size()/3),m.data(),raw.data(),seq.data(),labels.data(),out.data())!=1)' in local
# Build the shared packet with original Local eligibility and order. Stack
# lifetime: never retain rows after the two adjacent original consumers.
code='''
 void compute_v5_local_pair(const Q*q,int d,const R2&x,const V4&v,V5&out,V5Local&local_out){
  const char* enabled=std::getenv("TL_CAUSAL_V5_PACKET");
  if(!local||!enabled||enabled[0]!='1'||enabled[1]!='\\0'){compute_v5(q,d,x,v,out);if(local)compute_local(q,d,out,local_out);return;}
  std::array<float,210> current_seq{};if(aovl5_sequence_received(q,d+1,current_seq.data())!=1)throw std::logic_error("original sequence scanner");
  std::vector<int64_t> m;std::vector<double> raw,seq;std::vector<int32_t> labels;int64_t last=-1;
  LOOP
  const char* check=std::getenv("TL_CAUSAL_V5_VERIFY");
  if(check&&check[0]=='1'&&check[1]=='\\0'){
   decltype(m) rm;decltype(raw) rr;decltype(seq) rs;decltype(labels) ry;int64_t rlast=-1;
   ORIG_V5
   const auto equal=[](const auto&a,const auto&b){return a.size()==b.size()&&(a.empty()||std::memcmp(a.data(),b.data(),a.size()*sizeof(a[0]))==0);};
   if(!equal(m,rm)||!equal(raw,rr)||!equal(labels,ry))throw std::logic_error("V5 shared prefix mismatch");
   rm.clear();rr.clear();ry.clear();rlast=-1;
   ORIG_LOCAL
   if(!equal(m,rm)||!equal(raw,rr)||!equal(labels,ry)||!equal(seq,rs))throw std::logic_error("Local shared prefix mismatch");
   ++tlv5pair::verified;
  }
  if(v5(q[d].t,d,x.data(),current_seq.data(),v.data(),int(m.size()/3),m.data(),raw.data(),labels.data(),out.data())!=1)throw std::logic_error("V5 original authority failed");
  for(int i=0;i<210;i++)if(out[132+i]!=current_seq[i])throw std::logic_error("V5 original sequence parity");
  if(local(q[d].t,d,out.data()+342,out.data()+132,int(m.size()/3),m.data(),raw.data(),seq.data(),labels.data(),local_out.data())!=1)throw std::logic_error("local authority failed");
  ++tlv5pair::packets;tlv5pair::rows+=m.size()/3;tlv5pair::probes_avoided+=probes.size();
 }
'''
def oracle(loop):
 return loop.replace('p.fill==last','p.fill==rlast').replace('last=p.fill','rlast=p.fill').replace('m.insert(m.end()','rm.insert(rm.end()').replace('raw.insert(raw.end()','rr.insert(rr.end()').replace('labels.insert(labels.end()','ry.insert(ry.end()').replace('seq.insert(seq.end()','rs.insert(rs.end()')
# Confirm the complete v5 body contained only original preparation/call/check;
# no hidden optimizer or state update may be lost.
assert v5.count('\n')==6,v5
code=code.replace('LOOP',loop_local).replace('ORIG_V5',oracle(loop)).replace('ORIG_LOCAL',oracle(loop_local))
# Add namespace instrumentation ahead of the original declarations, preserving
# include guard. Both counters belong to this single native translation unit.
s='#include <cstdlib>\n#include <cstring>\n#include <cstdint>\nnamespace tlv5pair { inline uint64_t packets=0,rows=0,probes_avoided=0,verified=0; }\n'+s
one(v5,v5+'\n'+code)
one('compute_v5(q,d,f.r2,f.v4,f.v5);if(local)compute_local(q,d,f.v5,f.local);','compute_v5_local_pair(q,d,f.r2,f.v4,f.v5,f.local);')
one('compute_v5(q,j,p.x,p.v4,p.v5);if(local)compute_local(q,j,p.v5,p.local);','compute_v5_local_pair(q,j,p.x,p.v4,p.v5,p.local);')
# The header in the isolated generated overlay can be a symlink; never modify
# the inherited source in place.
if p.is_symlink():p.unlink()
p.write_text(s)
print('V5/Local shared causal prefix generation passed')
