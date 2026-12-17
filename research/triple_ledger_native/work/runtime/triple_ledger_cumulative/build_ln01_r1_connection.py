"""Compile original LN01 and R1 sources, plus output-only LN01 forecast tap."""
from pathlib import Path
import hashlib, subprocess, zipfile,json
W=Path(__file__).resolve().parent;O=W/'original_ln/original';A=W.parent
ARCHIVES={'LN01':'LN01_independent_ledger_native_research.zip','LN04_LN12_R1':'LN04_R1_LN12_R1_FULL_TRAINED_RECONSTRUCTION_20261126.zip','LN04_LN12_R1_SOURCE':'LN04_R1_LN12_R1_SOURCE_REBUILD_20261126.zip'}
PINS={'LN01':'acae828e0892a62b93b48232101f8e6cf59d2f2029525bf960a9de4023d24e50','LN04_LN12_R1':'8476ae831c861e561482223f396f39721f75d81ecc382683600e788015c34164','LN04_LN12_R1_SOURCE':'44fdc9f8a67ab5a3e42e3f43ddbeafcecf0d2689ac74a75b3a05b4586cdffdcb'}
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def recover():
 for d,fn in ARCHIVES.items():
  p=A/fn;assert sha(p)==PINS[d]
  with zipfile.ZipFile(p) as z:
   m=json.loads(z.read('MANIFEST.json'));assert set(z.namelist())==set(m)|{'MANIFEST.json'}
   for k,v in m.items():assert hashlib.sha256(z.read(k)).hexdigest()==(v if isinstance(v,str) else v['sha256']),k
   for k in z.namelist():
    dst=O/d/k;data=z.read(k)
    if dst.exists():assert dst.read_bytes()==data,(d,k)
    else:dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data)
def build():
 for name,src in [('ln01_source_scan',O/'LN01/scan.cpp'),('ln01_source_run',O/'LN01/run.cpp'),('ln01_source_portfolio',O/'LN01/portfolio.cpp'),('ln01_source_verify',O/'LN01/verify.cpp'),('ln_r1_source_rebuild',O/'LN04_LN12_R1/rebuild.cpp')]:
  subprocess.run(['g++','-O3','-std=c++17',str(src),'-lz','-o',str(W/name)],check=True)
 # The exact original 250ms event clock, original observer and native trees.
 # Add output only. Existing score train path stays available in separate binary.
 src=(O/'LN01/scan.cpp').read_text();src=src.replace('(!train&&argc!=5)','(!train&&argc!=7)').replace('Forest entry,hold;','Forest entry,hold,fav,adv;').replace('hold.read(argv[4]);','hold.read(argv[4]);fav.read(argv[5]);adv.read(argv[6]);')
 anchor='fwrite(ps,4,5,stdout);';assert src.count(anchor)==1
 src=src.replace(anchor,anchor+'fwrite(x,4,NF,stdout);double out[6];for(int s=0;s<2;s++){hx[NF]=s==0?1:-1;hold.score(hx,v);out[s*3]=v[0];fav.score(hx,v);out[s*3+1]=v[0];adv.score(hx,v);out[s*3+2]=v[0];}fwrite(out,8,6,stdout);')
 tap=W/'ln01_recipient_tap.cpp';tap.write_text(src)
 subprocess.run(['g++','-O3','-std=c++17','-I',str(O/'LN01'),str(tap),'-lz','-o',str(W/'ln01_recipient_tap')],check=True)
if __name__=='__main__':recover();build()
