"""Preserve compact exact direction/selection decisions, not duplicated raw ticks or feature caches."""
from fit import *
import hashlib,zipfile
models=['R25_joint','R25_conservative','R26_raw','R27_dual','R28_adaptive','R28_cash','R29_expert_reliable','R29_expert_cash','R30_robust','R30_robust_cash','R31_rank_parent','R31_rank_joint']
root=O/'decisions';root.mkdir(exist_ok=True);receipts=[]
for m in range(1,10):
 arrays={}
 for mode in (0,1):
  parent=P/'broad_run' if mode else P
  b=np.fromfile(parent/f'm{m}_R19_tree.bin',U);a=np.fromfile(P/f'input{m}.bin',R);assert len(a)==len(b)
  for name in ['parent']+models:
   o=b if name=='parent' else np.fromfile(T/f'r{mode}/m{m}_{name}.bin',U);assert len(o)==len(a) and np.isin(o['side'],[-1,0,1]).all()
   key=f's{mode}_{name}';x=o['side'].astype('i1');arrays[key+'_chosen']=np.packbits(x>=0);arrays[key+'_sell']=np.packbits(x==1);receipts.append(dict(month=m,schedule=mode,model=name,n=len(x),trades=int((x>=0).sum()),side_sha256=hashlib.sha256(x.tobytes()).hexdigest()))
 arrays['n']=np.array([len(a)],'i4');np.savez_compressed(root/f'month{m:02}.npz',**arrays)
 with np.load(root/f'month{m:02}.npz',allow_pickle=False) as z:
  for k in arrays:assert np.array_equal(z[k],arrays[k])
pd.DataFrame(receipts).to_csv(O/'decision_receipt.csv',index=False)
parent=Path('/mnt/data/AOVL30_v7_asymmetric_corrective_research.zip')
with zipfile.ZipFile(parent) as z:
 assert z.testzip() is None; names=z.namelist();manifest=next(n for n in names if n.endswith('SHA256SUMS'));prefix=manifest[:-len('SHA256SUMS')];n=0
 for line in z.read(manifest).decode().splitlines():
  h,f=line.split(None,1);f=f.lstrip('*').removeprefix('./');assert hashlib.sha256(z.read(prefix+f)).hexdigest()==h;n+=1
with parent.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
pd.DataFrame([dict(archive=parent.name,sha256=h,verified_manifest=n,crc='pass')]).to_csv(O/'parent_receipt.csv',index=False)
print('preserved',len(receipts),'decision streams, parent hashes',n)
