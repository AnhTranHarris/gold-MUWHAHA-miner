from pathlib import Path
import hashlib,zipfile,io,subprocess
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl12');V=Path('/tmp/aovl11');P=Path('/tmp/aovl7');raw=Path('/tmp/aovl2/raw');A=O.parent/'AOVL30_v11_trajectory_opportunity_research.zip';rows=[];hashes=[]
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 return h.hexdigest()
with zipfile.ZipFile(A) as z:
 assert z.testzip() is None
 lines=z.read('AOVL30_v11/SHA256SUMS').decode().splitlines();assert all(hashlib.sha256(z.read('AOVL30_v11/'+v.split(maxsplit=1)[1].lstrip('*'))).hexdigest()==v.split()[0] for v in lines);print('parent manifest',len(lines),flush=True)
 src=pd.read_csv(io.BytesIO(z.read('AOVL30_v11/source_receipt.csv')))
 for m in range(1,10):
  q=raw/f'month0{m}.bin';h=sha(q);assert h==src.sha256[m-1];hashes.append((h,q));a=P/f'input{m}.bin';e=V/f'e{m}.events';hashes.extend([(sha(a),a),(sha(e),e)])
  for suffix in ('native','features'):
   p=V/f'e{m}.{suffix}';hashes.append((sha(p),p))
  p=T/f'prefix{m}';s=subprocess.check_output([str(T/'scan'),str(a),str(e),str(q),str(p),'100001']).decode().strip();n,nn,ee,ss=map(int,s.split(','));ncheck=0
  for suf,nr in [('native',nn),('event',ee)]:
   v=np.fromfile(str(p)+'.'+suf,'f4');b=np.memmap(T/f'm{m}.{suf}',dtype='f4',mode='r');assert len(v)==nr*160;assert np.array_equal(v,b[:len(v)]);ncheck+=len(v)
  rows.append(dict(month=m,quote_sha256=h,quote_count=q.stat().st_size//16,native_prefix=nn,event_prefix=ee,feature_comparisons=ncheck));print('verified',m,ncheck,flush=True)
for p in (A,O.parent/'AOVL30_v8/scan.cpp',O.parent/'AOVL30_v6/replay.cpp'):
 hashes.append((sha(p),p))
(O/'DEPENDENCIES.sha256').write_text(''.join(f'{h}  {p}\n' for h,p in hashes));pd.DataFrame(rows).to_csv(O/'source_qa.csv',index=False)
