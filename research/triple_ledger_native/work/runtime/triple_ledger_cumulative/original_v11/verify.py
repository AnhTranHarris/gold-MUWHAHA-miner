"""Verify sealed parent, exact raw hashes, new path/event alignment and scalar quote outcomes."""
from pathlib import Path
import zipfile,hashlib,io,subprocess
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl11');P=Path('/tmp/aovl7');RAW=Path('/tmp/aovl2/raw');A=O.parent/'AOVL30_v10_competitive_entry_research.zip'
R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('group','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True);E=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('reason','<i4'),('native','<i4'),('y','<i4',(2,))],align=True);Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);root='AOVL30_v10/'
with zipfile.ZipFile(A) as z:
 assert z.testzip() is None;lines=z.read(root+'SHA256SUMS').decode().splitlines();loose=[]
 for line in lines:
  h,f=line.split(maxsplit=1);f=f.lstrip('*');assert hashlib.sha256(z.read(root+f)).hexdigest()==h
  q=O.parent/root/f
  if not q.exists() or hashlib.sha256(q.read_bytes()).hexdigest()!=h:loose.append(f)
 pins=pd.read_csv(io.BytesIO(z.read(root+'source_receipt.csv')))
(O/'parent_receipt.txt').write_text(f'{A.name} SHA256 {hashlib.file_digest(A.open("rb"),"sha256").hexdigest()}\nCRC pass; {len(lines)} manifest matches; loose differences {loose}\n')
rng=np.random.default_rng(1101);sources=[];checks=[];prefix=[];event_receipts=[];scan=np.loadtxt(T/'scan.log',delimiter=',',dtype='i8');evscan=np.loadtxt(T/'events.log',delimiter=',',dtype='i8')
for m in range(1,10):
 p=RAW/f'month{m:02}.bin';h=hashlib.file_digest(p.open('rb'),'sha256').hexdigest();assert h==pins[pins.month==m].sha256.iloc[0];q=np.memmap(p,Q,'r');a=np.fromfile(P/f'input{m}.bin',R);e=np.fromfile(T/f'e{m}.events',E);assert np.array_equal(q['t'][e['f']],e['t']) and np.array_equal(q['t'][e['f']-1],e['dt']);assert np.array_equal(q['t'][a['f']],a['t']) and np.array_equal(q['t'][a['f']-1],a['dt']);assert not np.intersect1d(a['f'],e['f']).size;assert np.all(np.diff(e['f'])>0);sources.append(dict(month=m,quotes=len(q),native_candidates=len(a),native_strict=int(a['valid'].sum()),new_events=len(e),event_strict=int(e['valid'].sum()),sha256=h,trajectory_prefix_comparisons=int(scan[m-1,3])));event_receipts.append(dict(month=m,rows=len(e),metadata_sha256=hashlib.file_digest((T/f'e{m}.events').open('rb'),'sha256').hexdigest(),feature_sha256=hashlib.file_digest((T/f'e{m}.features').open('rb'),'sha256').hexdigest(),native_feature_sha256=hashlib.file_digest((T/f'e{m}.native').open('rb'),'sha256').hexdigest(),trajectory_sha256=hashlib.file_digest((T/f'm{m}.feat').open('rb'),'sha256').hexdigest()))
 # Independent NumPy scalar oracle on random strict and unresolved events, and native paths.
 ts=np.array(q['t']);
 for label,ar in [('event',e),('native',a)]:
  ix=np.r_[rng.choice(np.flatnonzero(ar['valid']>0),150,False),rng.choice(np.flatnonzero(ar['valid']==0),50,False)]
  for i in ix:
   f=int(ar['f'][i]);end=np.searchsorted(ts,ts[f]+30000,side='right');valid=end<len(q) and end>f+1 and np.max(np.diff(ts[f:end+1]))<=2000;assert bool(ar['valid'][i])==valid,(m,label,i,'valid')
   if valid:
    y=[int(q['b'][f+1:end].max())-int(q['a'][f])-2,int(q['b'][f])-int(q['a'][f+1:end].min())-2];assert np.array_equal(y,ar['y'][i]),(m,label,i,'oracle')
   checks.append(dict(month=m,population=label,candidate=int(i),strict=int(valid),comparisons=3 if valid else 1))
 # Full-prefix event-generation replay: exact event ordinals/reasons and 60 features, no future outcome condition.
 limit=min(250000,len(q));target=T/f'prefix{m}';subprocess.run([str(T/'events'),str(P/f'input{m}.bin'),str(p),str(target),str(limit)],check=True,capture_output=True);v=np.fromfile(str(target)+'.events',E);n=np.searchsorted(e['f'],limit,side='left');assert len(v)==n;assert np.array_equal(v[['dt','t','f','reason']],e[:n][['dt','t','f','reason']]);z=np.fromfile(str(target)+'.features','f4').reshape(-1,60);x=np.memmap(T/f'e{m}.features','f4','r').reshape(-1,60);assert np.array_equal(z,x[:n]);k=np.searchsorted(a['f'],limit,side='left');nz=np.fromfile(str(target)+'.native','f4').reshape(-1,60);nx=np.memmap(T/f'e{m}.native','f4','r').reshape(-1,60);assert np.array_equal(nz,nx[:k]);prefix.append(dict(month=m,event_candidates=n,native_candidates=k,feature_comparisons=(n+k)*60));print('verified',m,len(e),n,k,flush=True)
for name,r in [('source_receipt',sources),('oracle_qa',checks),('event_prefix_qa',prefix),('candidate_receipt',event_receipts)]:pd.DataFrame(r).to_csv(O/f'{name}.csv',index=False)
