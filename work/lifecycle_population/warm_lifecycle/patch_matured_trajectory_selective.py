"""Selective economic path: cache only V12 valid-label builds; V18-only
misses execute the unmodified inherited V18 target routine."""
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

patch('matured_trajectory.hpp',[
 ('enum Work {VISITS,HIGH_WATER,EXPIRED,MAX_AGE,WORKS};','enum Work {VISITS,HIGH_WATER,EXPIRED,MAX_AGE,FALLBACK_VISITS,WORKS};'),
 ('const Packet* query(const tlquote::View& v,int f,Lane lane){\n  auto& c=counts[lane];++c[REQUEST];int fill,end;',
  'const Packet* query(const tlquote::View& v,int f,Lane lane,bool valid){\n  auto& c=counts[lane];++c[REQUEST];int fill,end;\n  if(lane==V12&&!valid){++c[FALLBACK];return nullptr;}'),
 ('}else{\n   Packet p;\n   if(!accumulate(q,fill,end,p))','}else{\n   if(lane==V18){++c[FALLBACK];return nullptr;}\n   Packet p;\n   if(!accumulate(q,fill,end,p))'),
 ('inline const Packet* query(const tlquote::View& v,int f,Lane lane){return active?active->query(v,f,lane):nullptr;}',
  'inline const Packet* query(const tlquote::View& v,int f,Lane lane,bool valid=true){return active?active->query(v,f,lane,valid):nullptr;}\ninline void fallback_visits(Lane lane,int n){if(active){if(n<0)throw std::logic_error("negative trajectory length");counts[lane][ORIGINAL_VISITS]+=n;work[FALLBACK_VISITS]+=n;}}')])
patch('v12_received.hpp',[
 ('tltrajectory::query(q,f,tltrajectory::V12);','tltrajectory::query(q,f,tltrajectory::V12,g.valid);'),
 ('for(int j=f+1;j<int(q.size())&&q[j].t-q[f].t<=30000;j++){','int j=f+1;for(;j<int(q.size())&&q[j].t-q[f].t<=30000;j++){'),
 ('if(packet){if(std::memcmp(out+3,packet->v12.data(),12*sizeof(int32_t)))','if(!packet)tltrajectory::fallback_visits(tltrajectory::V12,j-f-1);if(packet){if(std::memcmp(out+3,packet->v12.data(),12*sizeof(int32_t)))')])
patch('v18_received.hpp',[
 ('if(packet){if(std::memcmp(y,packet->v18.data(),24*sizeof(float)))','if(!packet)tltrajectory::fallback_visits(tltrajectory::V18,hi-f-1);if(packet){if(std::memcmp(y,packet->v18.data(),24*sizeof(float)))')])
