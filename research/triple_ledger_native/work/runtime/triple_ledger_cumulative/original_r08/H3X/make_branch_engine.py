"""Build an opt-in R08 research branch from the exact preserved H3 archive.
No default behavior changes; source and model parents are hash-pinned separately.
"""
from pathlib import Path
import hashlib,json,zipfile,shutil,argparse
D=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,default=D.parent/'HybridGate_R08_H3_Sequential_Policy_Lifecycle_Checkpoint_20261201.zip');p.add_argument('--out',type=Path,required=True);a=p.parse_args()
proof=json.loads((D/'audit.json').read_text())['manifests']['H3'];assert hashlib.file_digest(a.archive.open('rb'),'sha256').hexdigest()==proof['sha256'];out=a.out;out.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(a.archive) as z:
 for n in z.namelist():
  if n.startswith('nativeH/') and '/integrated_lanes/' not in n and not n.endswith('/'):
   dest=out/n.removeprefix('nativeH/');dest.parent.mkdir(exist_ok=True,parents=True);dest.write_bytes(z.read(n))
shutil.copyfile(D/'authority_replay.hpp',out/'authority_replay.hpp')
def one(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b,1)
f=out/'cooperative_trail.hpp';s=f.read_text();s=one(s,'#include <cstring>','#include <cstring>\n#include "authority_replay.hpp"')
s=one(s,'int transport_prior(Track&t,const Context&c,int f,int j,int64_t now,int mark,int spread,int units){','int transport_prior(Track&t,const Context&c,int f,int j,int64_t now,int mark,int spread,int units,const hgbranch::Evidence& authority={}){')
s=one(s,'if(n>0&&l>0&&score>best&&floor>t.floor&&floor<mark){best=score;select=k;}','if(n>0&&l>0&&score>best&&floor>t.floor&&floor<mark&&hgbranch::distinct_floor(floor,authority)){best=score;select=k;}')
s=one(s,'if(select>=0){t.floor=mark-std::max(spread,distance(scale,select));++stats[7];}','if(select>=0){t.floor=mark-std::max(spread,distance(scale,select));++stats[7];hgbranch::committed();}')
s=one(s,'int transport(Track&t,const Context&c,int j,int64_t now,int mark,int spread){','int transport(Track&t,const Context&c,int j,int64_t now,int mark,int spread,const hgbranch::Evidence& authority={}){')
s=one(s,'if(net>0&&loss>0&&score>best){best=score;selected=k;}','if(net>0&&loss>0&&score>best&&hgbranch::distinct_floor(floor,authority)){best=score;selected=k;}')
s=one(s,'if(selected>=0){t.floor=mark-std::max(spread,distance(scale,selected));++stats[7];}','if(selected>=0){t.floor=mark-std::max(spread,distance(scale,selected));++stats[7];hgbranch::committed();}')
s=one(s,'bool gap,bool inherited_latch){','bool gap,bool inherited_latch,const hgbranch::Evidence& authority={}){')
s=one(s,'if(mode==1)return NONE;\n  if(t.floor!=NONE&&mark<=t.floor){++stats[5];t.triggered=true;return t.floor;}','if(mode==1)return NONE;\n  if(!hgbranch::grant(i,j,fresh,gap,remaining,authority))return NONE;\n  if(t.floor!=NONE&&mark<=t.floor){++stats[5];t.triggered=true;hgbranch::triggered(inherited_latch);return t.floor;}')
# There are two prior calls in observe, both must see exact inherited floor.
assert s.count('transport_prior(t,c,f,j,now,mark,spread,units)')==2
s=s.replace('transport_prior(t,c,f,j,now,mark,spread,units)','transport_prior(t,c,f,j,now,mark,spread,units,authority)').replace('transport(t,c,j,now,mark,spread)','transport(t,c,j,now,mark,spread,authority)');f.write_text(s)
f=out/'stream_release.cpp';s=f.read_text();s=one(s,'int action=trail.observe(p.trailing,c,p.i,p.f,j,now,mark,p.hi,p.units,q[j].a-q[j].b,int(p.due-now),p.gap,latch);','''hgbranch::Evidence a{};a.phase=p.phase;a.act7=p.act7;a.act9=p.act9;a.base_floor=p.floor;a.target=p.target;a.early_current=p.coop_eord==j;a.cliff_current=p.coop_cord==j;a.latch=latch;a.pending=p.phase==3;a.group=c.group;a.side=p.s;a.mark=mark;a.units=p.units;a.open_count=int(open.size());a.now=now;a.due=p.due;a.balance=st.bal;a.equity=eqm.first;a.margin=eqm.second;
    int action=trail.observe(p.trailing,c,p.i,p.f,j,now,mark,p.hi,p.units,q[j].a-q[j].b,int(p.due-now),p.gap,latch,a);''');f.write_text(s)
print('source-exact native branch generated',out)
