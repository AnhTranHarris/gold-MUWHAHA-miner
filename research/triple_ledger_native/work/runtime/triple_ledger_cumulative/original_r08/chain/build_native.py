"""Patch an exact H3R native source copy. Never modify the original checkpoint."""
from pathlib import Path
import shutil,sys,hashlib,json
D=Path(__file__).resolve().parent;P=Path('/tmp/h3r/native');O=Path(sys.argv[1]);O.mkdir(parents=True,exist_ok=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
# Verify H3R extension headers against its original pins before deriving new native source.
pins=json.loads(Path('/mnt/data/R08_H3R_20261201/source_pins.json').read_text())
for n,r in pins.items():assert sha(P/n)==r['extension_sha256'],n
for p in P.iterdir():
 if p.is_file():shutil.copyfile(p,O/p.name)
shutil.copyfile(D/'opportunity.hpp',O/'opportunity.hpp')
a=O/'authority_replay.hpp';s=a.read_text();old=s
s=s.replace('static int mode=0,target_i=-1,target_j=-1,nonoverlap=0;','static int mode=0,target_i=-1,target_j=-1,nonoverlap=0; static bool chain_allow=false;');s=s.replace('m>3||distinct','m>4||distinct').replace('(m&&(i<0||j<0))','(m&&m!=4&&(i<0||j<0))');s=s.replace('if(mode==0)return true;','if(mode==0)return true;\n if(mode==4)return chain_allow;');assert s!=old;a.write_text(s)
p=O/'stream_release.cpp';s=p.read_text();s=s.replace('#include "cooperative_trail.hpp"','#include "cooperative_trail.hpp"\n#include "opportunity.hpp"',1)
old='int action=trail.observe(p.trailing,c,p.i,p.f,j,now,mark,p.hi,p.units,q[j].a-q[j].b,int(p.due-now),p.gap,latch,a);'
new='''if(hgbranch::mode==4){
     bool already=hgchain::granted.size()==size_t(N)&&hgchain::granted[p.i];
     bool fresh=!p.trailing.visits[c.group].used;
     hgbranch::chain_allow=already;
     if(!already&&fresh&&!p.gap&&!latch&&p.due>now&&hgchain::model_mode){
       hgchain::X z{};std::copy(c.x.begin(),c.x.end(),z.begin());
       hgchain::features(q,f,side,out,cursor,j,p.i,p.s,st.bal,eqm.first,eqm.second,p.units,chain_reserve.data(),buffer,z.data()+40);
       hgbranch::chain_allow=hgchain::gate(p.i,N,p.s,c.group,now,z,true,j,p.units,st.bal,eqm.first,eqm.second);
     }
    }
    '''+old
assert s.count(old)==1;s=s.replace(old,new);p.write_text(s)
(D/'native_source_pins.json').write_text(json.dumps({n:{'parent_sha256':sha(P/n),'extension_sha256':sha(O/n)} for n in ['stream_release.cpp','authority_replay.hpp','cooperative_trail.hpp']},indent=2));print('native source patched')
