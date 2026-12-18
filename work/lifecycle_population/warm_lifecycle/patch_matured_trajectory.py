from pathlib import Path
import sys
root=Path(sys.argv[1])
def patch(name,subs):
 p=root/name;s=p.read_text()
 for old,new in subs:
  if s.count(old)!=1:raise RuntimeError((name,old,s.count(old)))
  s=s.replace(old,new,1)
 if p.is_symlink():p.unlink()
 p.write_text(s)
v12_query='''
 const auto* packet=tltrajectory::query(q,f,tltrajectory::V12);
 if(packet){
  if(g.valid&&(std::max(-100000,packet->raw_peak[0])!=g.y[0]||std::max(-100000,packet->raw_peak[1])!=g.y[1]))throw runtime_error("oracle mismatch");
  if(!tltrajectory::verify){out[0]=g.valid;out[1]=g.y[0];out[2]=g.y[1];copy(packet->v12.begin(),packet->v12.end(),out+3);return;}
 }
'''
v12_check='''if(packet){if(std::memcmp(out+3,packet->v12.data(),12*sizeof(int32_t)))throw logic_error("V12 trajectory parity");tltrajectory::verified(tltrajectory::V12);}'''
patch('v12_received.hpp',[
 ('#include "matured_witness.hpp"','#include "matured_witness.hpp"\n#include "matured_trajectory.hpp"'),
 ('auto g=shared_peak(q,f,tlwitness::V12);','auto g=shared_peak(q,f,tlwitness::V12);'+v12_query),
 ('out[3+6*s+k]=y[s][k];}','out[3+6*s+k]=y[s][k];'+v12_check+'}')])
v18_query='''
 const auto* packet=tltrajectory::query(q,f,tltrajectory::V18);
 if(packet){
  for(int s=0;s<2;++s)if(packet->raw_peak[s]!=g[s+1])throw logic_error("V18 peak mismatch");
  if(!tltrajectory::verify){copy(packet->v18.begin(),packet->v18.end(),y);return;}
 }
'''
v18_check='''if(packet){if(std::memcmp(y,packet->v18.data(),24*sizeof(float)))throw logic_error("V18 trajectory parity");tltrajectory::verified(tltrajectory::V18);}'''
patch('v18_received.hpp',[
 ('throw logic_error("V18 early path");int hi=f+1;','throw logic_error("V18 early path");'+v18_query+'int hi=f+1;'),
 ('y[12*s+11]=trough[s];}}','y[12*s+11]=trough[s];}'+v18_check+'}')])
patch('aovl_native.hpp',[
 ('tlwitness::Service matured_witness;','tlwitness::Service matured_witness;tltrajectory::Service matured_trajectory;'),
 ('tlwitness::Scope witness_scope(matured_witness,q,j);','tlwitness::Scope witness_scope(matured_witness,q,j);tltrajectory::Scope trajectory_scope(matured_trajectory,q,j);')])
(root/'matured_trajectory.hpp').write_bytes(Path(__file__).with_name('matured_trajectory.hpp').read_bytes())
